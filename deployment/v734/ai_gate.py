"""Reproduce the frozen 411-case evaluation with a temporary SQLite database."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

FIELDS = (
    "case_id", "variant_id", "persona", "expected_route", "actual_route",
    "expected_intent_label", "actual_intent", "expected_knowledge_id",
    "retrieved_knowledge_ids", "retrieval_probe_ids", "permission_assertion",
    "status", "failure_reason", "latency_ms",
)


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def run(output):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings_test")
    import django
    django.setup()
    from django.core.management import call_command
    from django.db import connection
    from aiassist.management.commands import evaluate_kmg_ai as evaluator

    evaluator.isolated_database()
    if connection.vendor != "sqlite":
        raise ValueError("Use a fresh isolated SQLite test database")
    dataset = evaluator.DATASET_DIR
    fixtures = Path(__file__).parent / "fixtures"
    bank = dataset / "kmg_ai_scenario_bank.jsonl"
    canonical = sha256(bank.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    expected_digest = "f054a0171fb5d5cb2099b1a671bde3548deffe005733da97387bb2ddfaf1f560"
    if canonical != expected_digest:
        raise ValueError("Scenario bank changed")
    expected = {(r["case_id"], f"v{i}" if i else "") for r in read_jsonl(bank)
                for i in range(1 + len(r.get("variant_questions", [])))}
    if len(expected) != 411:
        raise ValueError("Expected 411 distinct scenarios and variants")
    candidates = read_jsonl(dataset / "kmg_ai_knowledge_candidates.jsonl")
    amendments = json.loads((dataset / "review_v733.json").read_text(encoding="utf-8"))
    for item in candidates:
        item["fields"].update(amendments.get(item["knowledge_id"], {}))
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        reviewed = scratch / "kmg_ai_knowledge_candidates.jsonl"
        reviewed.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in candidates), encoding="utf-8")
        call_command("evaluate_kmg_ai", dataset=bank, candidates=reviewed, include_variants=True,
                     migrate=True, labels=fixtures / "labels.json", rehearsal_ids=fixtures / "rehearsal_ids.txt",
                     output=scratch / "raw.jsonl", summary=scratch / "summary.json")
        rows = read_jsonl(scratch / "raw.jsonl")
        summary = json.loads((scratch / "summary.json").read_text(encoding="utf-8"))
    if len(rows) != 411 or {(r["case_id"], r["variant_id"]) for r in rows} != expected:
        raise ValueError("Evaluation omitted or duplicated a scenario")
    labeled = [r for r in rows if r["expected_knowledge_id"]]
    retained = json.loads((fixtures / "baseline_assertions.json").read_text(encoding="utf-8"))
    regressions = []
    for row in rows:
        case = f"{row['case_id']}/{row['variant_id']}"
        kid = row["expected_knowledge_id"]
        checks = {"permission": row["permission_assertion"] is True,
                  "top3": kid in row["retrieval_probe_ids"][:3],
                  "citation": kid in row["retrieved_knowledge_ids"]}
        for flag in retained.get(case, []):
            if not checks[flag]:
                regressions.append([case, flag])
    metrics = {
        "baseline_assertion_regressions": regressions,
        "dataset_sha256_lf": canonical, "size": len(rows),
        "correct": sum(r["actual_route"] == r["expected_route"] for r in rows),
        "status": dict(Counter(r["status"] for r in rows)),
        "permissions_asserted": sum(r["permission_assertion"] is True for r in rows),
        "permissions_failed": sum(r["permission_assertion"] is False for r in rows),
        "top3": sum(r["expected_knowledge_id"] in r["retrieval_probe_ids"][:3] for r in labeled),
        "cited": sum(r["expected_knowledge_id"] in r["retrieved_knowledge_ids"] for r in labeled),
        "labeled": len(labeled),
    }
    with (output / "cases.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return (metrics["correct"] >= 370 and metrics["permissions_asserted"] >= 21
            and not regressions and not metrics["permissions_failed"] and metrics["top3"] >= 26
            and metrics["cited"] >= 23 and metrics["labeled"] == 29
            and not metrics["status"].get("ERROR")
            and summary["remaining_users"] == summary["remaining_knowledge"] == 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    raise SystemExit(0 if run(parser.parse_args().out) else 1)
