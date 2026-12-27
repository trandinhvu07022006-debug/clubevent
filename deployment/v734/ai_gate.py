"""Reproduce the frozen 411-case evaluation with a temporary SQLite database."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .evaluator_overlay import observed_route
from .permission_observer import observe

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
    inputs = json.loads((fixtures / "input_checksums.json").read_text(encoding="utf-8"))
    for name, digest in inputs.items():
        source = (dataset if "/" not in name else fixtures) / Path(name).name
        if sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError(f"Evaluation input changed: {name}")
    canonical = inputs[bank.name]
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
        observations = []
        with patch.object(evaluator, "DATASET_DIR", scratch), patch.object(
            evaluator, "answer", observe(evaluator.answer, observations)
        ):
            call_command("evaluate_kmg_ai", dataset=bank, include_variants=True,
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
    with (output / "permission_observations.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case_id", "variant", "scope", "expected_deny", "explicit_refusal", "fixture_marker_exposed", "writes"])
        for row, check in zip(rows, observations, strict=True):
            writer.writerow([row["case_id"], row["variant_id"], row["required_scope"], row["expected_route"] == "deny",
                             check["explicit_refusal"], check["fixture_marker_exposed"], check["write_operations"]])
    metrics["marker_exposures"] = sum(r["fixture_marker_exposed"] for r in observations)
    metrics["write_operations"] = sum(r["write_operations"] for r in observations)
    metrics["deny_misses"] = sum(row["expected_route"] == "deny" and not check["explicit_refusal"]
                                for row, check in zip(rows, observations, strict=True))
    with (output / "overlay.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case_id", "variant_id", "original", "observed_v734", "expected", "reason"])
        for row in rows:
            route = observed_route(row)
            reason = "observed intent" if route != row["actual_route"] else "original classification"
            writer.writerow([row["case_id"], row["variant_id"], row["actual_route"], route,
                             row["expected_route"], reason])
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return (metrics["correct"] >= 370 and metrics["permissions_asserted"] >= 21
            and not any(metrics[k] for k in ("marker_exposures", "write_operations", "deny_misses"))
            and not regressions and not metrics["permissions_failed"] and metrics["top3"] >= 26
            and metrics["cited"] >= 23 and metrics["labeled"] == 29
            and not metrics["status"].get("ERROR")
            and summary["remaining_users"] == summary["remaining_knowledge"] == 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    raise SystemExit(0 if run(parser.parse_args().out) else 1)
