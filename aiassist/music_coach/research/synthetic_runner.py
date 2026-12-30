"""Chạy bài đánh giá trên dữ liệu tổng hợp bằng một lệnh, dùng bộ xử lý ảnh và WAV sẵn có."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from ..engine import CHORDS
from ..engine import VERSION as ENGINE_VERSION
from .experiment import ROOT, latency
from .pipeline import compare, project_fingertips
from .synthetic_kit import audio_cents_bins, load_kit, sha, validate_kit

METHODS = ("A", "B", "C")
GRADES = ("PASS", "FAIL", "BLOCKED", "NOT RUN")
CV_TOLERANCE = 1e-5
PLANE_CORNERS = ((0, 0), (0, 1), (1, 1), (1, 0))
FRETS = [(1 - 2 ** (-i / 12)) / (1 - 2 ** (-3 / 12)) for i in range(4)]


def grade_counts(rows):
    totals = Counter(row["grade"] for row in rows)
    return {grade: totals[grade] for grade in GRADES}


def _project(matrix, xy):
    x, y = xy
    a, b, c, d, e, f, g, h, i = matrix
    denominator = g * x + h * y + i
    return (a * x + b * y + c) / denominator, (d * x + e * y + f) / denominator


def _max_error(actual, expected):
    return max(abs(first - second) for first, second in zip(actual, expected))


def _geometry(row, method):
    expected_cells = row["expected_cells_by_tip"]
    expected_status = row["expected_status"]
    baseline_shape = {(6 - i, f) for i, f in enumerate(CHORDS[row["target_chord"]]) if f > 0}
    labeled = {tuple(cell) for cell in expected_cells.values()}
    no_hand = row.get("upstream_reason") == "no_hand"
    expected_missing = [] if no_hand else sorted(baseline_shape - labeled, reverse=True)
    expected_extra = [] if no_hand else sorted(labeled - baseline_shape, reverse=True)
    start = perf_counter()
    try:
        tips = row.get("reference_tips", row["tips"]) if method == "B" else row["tips"]
        component_times = {}
        geometry = project_fingertips(row["corners"], tips, method, row["wire_ends"], timings=component_times)
        cells = {str(t["index"]): list(t["cell"]) for t in geometry["traces"] if t["cell"] is not None}
        verdict = compare(row["target_chord"], list(cells.values()), row.get("upstream_reason"))
        corner_error = max(_max_error(_project(geometry["homography"], xy), target)
                           for xy, target in zip(row["corners"], PLANE_CORNERS))
        projected = {}
        errors = {}
        for trace in geometry["traces"]:
            idx = str(trace["index"])
            if idx in expected_cells and trace["board_uv"] is not None:
                string, fret = expected_cells[idx]
                midpoint = ((FRETS[fret - 1] + FRETS[fret]) / 2, (6 - string) / 5)
                projected[idx] = {"expected": midpoint, "actual": trace["board_uv"]}
                errors[idx] = _max_error(trace["board_uv"], midpoint)
        failures = []
        if cells != expected_cells:
            failures.append("String/fret candidates differ.")
        if (verdict["status"] != expected_status or verdict["missing"] != expected_missing
                or verdict["extra"] != expected_extra):
            failures.append("Verdict, missing or extra cells differ.")
        if corner_error > CV_TOLERANCE or set(errors) != set(expected_cells) or any(
            error > CV_TOLERANCE for error in errors.values()
        ):
            failures.append("Projected coordinates differ from the reference plane.")
        grid = geometry["grid"]
        wire_error = max((_max_error(pair, (u, u)) for pair, u in zip(grid["rectified_wires"], FRETS)), default=1)
        if (len(grid["strings"]) != 6 or len(grid["fret_wires"]) != 4
                or wire_error > CV_TOLERANCE or (method == "C" and geometry["calibration"] != "measured_fret_wires")):
            failures.append("Fretboard grid or calibration mode differs.")
        return {"sample_key": row["sample_key"], "method": method, "case": row["case"],
                "target_chord": row["target_chord"], "grade": "FAIL" if failures else "PASS",
                "expected_status": expected_status, "expected_cells": expected_cells, "actual_cells": cells,
                "expected_missing": expected_missing, "expected_extra": expected_extra, "actual": verdict,
                "calibration": geometry["calibration"], "component_ms": component_times,
                "corner_error": corner_error, "wire_error": wire_error,
                "projections": projected, "projection_error": errors,
                "latency_ms": round((perf_counter() - start) * 1000, 4), "failure_details": failures}
    except (ValueError, ArithmeticError) as exc:
        return {"sample_key": row["sample_key"], "method": method, "case": row["case"], "grade": "FAIL",
                "expected_status": expected_status, "latency_ms": round((perf_counter() - start) * 1000, 4),
                "failure_details": [str(exc)]}


def _audio(kit, output):
    node = shutil.which("node")
    if not node:
        return {"status": "BLOCKED", "reason": "Node.js is unavailable.", "samples": []}
    report = subprocess.run([node, str(ROOT / "deployment/music_coach_qa/run_synthetic_audio.mjs"), str(kit.root)],
                            cwd=ROOT, input=json.dumps(kit.audio), capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=120, check=False)
    if report.returncode:
        (output / "audio.log").write_text(report.stderr, encoding="utf-8")
        return {"status": "FAIL", "exit_code": report.returncode, "reason": "Node runner failed. See audio.log.",
                "samples": []}
    result = json.loads(report.stdout)
    rows = result["samples"]
    counts = grade_counts(rows)
    return {**result, "status": "FAIL" if counts["FAIL"] else "PASS", "counts": counts,
            "latency": latency([row["latency_ms"] for row in rows]), "cents_bins": audio_cents_bins(rows)}


def _sql(kit, output, backend, mysqld_path, *, full_suite=False):
    args = [sys.executable, str(ROOT / "deployment/music_coach_qa/check_databases.py"),
            backend, "--synthetic-kit", str(kit.root)]
    if backend == "mysql":
        if not mysqld_path or not mysqld_path.is_file():
            return {"status": "BLOCKED", "reason": "Provide a MySQL 8.4 mysqld executable."}
        args.extend(("--mysqld", str(mysqld_path.resolve())))
        if full_suite:
            args.append("--full-suite")
    start = perf_counter()
    with (output / f"sql-{backend}.log").open("w", encoding="utf-8") as log:
        command = subprocess.run(args, cwd=ROOT, stderr=subprocess.STDOUT, stdout=log,
                                 env=dict(os.environ, KMG_ENV="test"), check=False)
    lines = (output / f"sql-{backend}.log").read_text(encoding="utf-8", errors="replace").splitlines()
    evidence = next((json.loads(line.removeprefix("SYNTHETIC_SQL=")) for line in lines
                     if line.startswith("SYNTHETIC_SQL=")), None)
    success = command.returncode == 0 and evidence and evidence["manifest_sha256"] == kit.fingerprint
    return {"status": "PASS" if success else "FAIL", "exit_code": command.returncode, "evidence": evidence,
            "seconds": round(perf_counter() - start, 3), "log": f"sql-{backend}.log"}


def _markdown(report):
    d = report["dataset"]
    lines = ["# KMG Synthetic Evaluation", "", f"Run `{report['run_id']}` · Git `{report['git']['commit']}`.",
             "", "**Dữ liệu tổng hợp phục vụ kiểm thử thuật toán, không đại diện cho độ chính xác trên guitar thật.**",
             "", f"{d['code']} {d['version']} · {d['images']} PNG, {d['wav']} WAV.", "",
             f"Manifest SHA-256 `{d['manifest_sha256']}`.", "",
             "| Hạng mục | Trạng thái | PASS | FAIL | BLOCKED | NOT RUN |", "|---|---|---:|---:|---:|---:|"]
    for name, stage in [*report["geometry"]["methods"].items(), ("Audio", report["audio"]), *report["sql"].items()]:
        counts = stage.get("counts")
        totals = [str(counts.get(grade, 0)) if counts else "N/A" for grade in GRADES]
        lines.append("| " + " | ".join([name, stage["status"], *totals]) + " |")
    lines.extend(["", f"Real-world benchmark **{report['real_world_benchmark']}**.", "",
                  "A/B/C dùng tọa độ fixture. A và B dùng chung bộ tọa độ trong kit v1. Các ca đa âm là quan sát.",
                  "", "Dữ liệu từng mẫu và chẩn đoán nằm trong `result.json`.", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--mysqld", type=Path)
    parser.add_argument("--full-mysql", action="store_true")
    args = parser.parse_args()
    if not args.out_dir and not args.validate_only:
        parser.error("--out-dir is required for a benchmark.")
    if args.full_mysql and not args.mysqld:
        parser.error("--full-mysql requires --mysqld.")
    try:
        kit = load_kit(args.dataset)
        integrity = validate_kit(kit)
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        print(f"FAIL · {exc}", file=sys.stderr)
        return 1
    if args.validate_only:
        print(json.dumps({"dataset": kit.metadata(), "integrity": integrity}, ensure_ascii=False))
        return 0

    now = datetime.now(UTC)
    run_id = now.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    output = args.out_dir.resolve() / run_id
    output.mkdir(parents=True, exist_ok=False)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    changed = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT))
    samples = [_geometry(row, method) for row in kit.cv for method in METHODS]
    methods = {}
    for method in METHODS:
        rows = [row for row in samples if row["method"] == method]
        counts = grade_counts(rows)
        methods[method] = {"status": "FAIL" if counts["FAIL"] else "PASS", "counts": counts,
                           "latency": latency([row["latency_ms"] for row in rows])}
    try:
        audio = _audio(kit, output)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        audio = {"status": "FAIL", "reason": str(exc), "samples": []}
    sql = {"sqlite": _sql(kit, output, "sqlite", None),
           "mysql": _sql(kit, output, "mysql", args.mysqld, full_suite=args.full_mysql)
           if args.mysqld else {"status": "NOT RUN"}}
    required_statuses = [rollup["status"] for rollup in methods.values()] + [audio["status"], sql["sqlite"]["status"]]
    if args.mysqld:
        required_statuses.append(sql["mysql"]["status"])
    status = "FAIL" if "FAIL" in required_statuses else "BLOCKED" if "BLOCKED" in required_statuses else "PASS"
    report = {
        "schema_version": 1, "run_id": run_id, "created_utc": now.isoformat(), "status": status,
        "git": {"commit": commit, "dirty": changed}, "dataset": kit.metadata(), "integrity": integrity,
        "runtime": {"python": platform.python_version(), "pillow": version("Pillow"), "node": audio.get("runtime")},
        "hardware": {"os": platform.system(), "machine": platform.machine(), "processor": platform.processor(),
                     "logical_cpus": os.cpu_count()},
        "algorithms": {"cv_engine": ENGINE_VERSION, "cv_pipeline_sha256": sha(Path(__file__).with_name("pipeline.py").read_bytes()),
                       "audio_dsp_sha256": sha((ROOT / "static/js/music_audio_dsp.js").read_bytes())},
        "parameters": {"cv_uv_tolerance": CV_TOLERANCE, "audio_tolerances": "audio_manifest.json",
                       "shared_reference_tips_count": sum("reference_tips" not in row for row in kit.cv)},
        "geometry": {"methods": methods, "samples": samples, "counts": grade_counts(samples)},
        "audio": audio, "sql": sql, "real_world_benchmark": "BLOCKED",
    }
    with (output / "result.json").open("x", encoding="utf-8") as record:
        json.dump(report, record, ensure_ascii=False, allow_nan=False, indent=2)
        record.write("\n")
    (output / "report.md").write_text(_markdown(report), encoding="utf-8")
    print(f"{status} · {output}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
