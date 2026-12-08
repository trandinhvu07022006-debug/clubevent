"""Reproduce the locked exploratory baseline and score independently reviewed labels."""

import argparse
import io
import json
import platform
import sys
from collections import Counter
from hashlib import file_digest, sha256
from importlib.metadata import version
from math import ceil
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns

from PIL import Image, ImageOps

from ..detector import decode_jpeg, detect
from ..engine import FINGERS, assess
from .annotations import SPLITS, validate_splits, verified_media
from .pipeline import (
    compare,
    detection_reason,
    detector_tips,
    pixel_error,
    project_fingertips,
)

ROOT = Path(__file__).resolve().parents[3]
REGRESSION = ROOT / "docs/music-coach-qa/PHOTO_MANIFEST.json"
BASELINE_COMMIT = "66612ef594eea5a856459170cf2c6248fb4cba1a"


def duration_ms(started):
    return (perf_counter_ns() - started) / 1_000_000


def latency(values):
    ordered = sorted(values)
    return {
        "n": len(ordered),
        "p50_ms": round(median(ordered), 3) if ordered else None,
        "p95_ms": round(ordered[ceil(len(ordered) * .95) - 1], 3) if ordered else None,
    }


def open_frame(path):
    # Match the legacy exploratory run, EXIF orientation, 960px and JPEG quality 90.
    with Image.open(path) as source:
        if source.width * source.height > 24_000_000:
            raise ValueError("Source image exceeds 24 megapixels.")
        im = ImageOps.exif_transpose(source).convert("RGB")
        im.thumbnail((960, 960))
    output = io.BytesIO()
    im.save(output, format="JPEG", quality=90)
    return decode_jpeg(output.getvalue())


def run_variant(method, annotation, hands):
    start = perf_counter_ns()
    tips = detector_tips(hands)
    reason = detection_reason(hands)
    if method == "B":
        fingers = annotation["fingers"]
        tips = {key: label["tip"] for key, label in fingers.items()
                if int(key) in FINGERS and label["visibility"] in ("visible", "partial") and label.get("tip") is not None}
        reason = {"none": "no_hand", "multiple": "multiple_hands", "unknown": "incomplete_landmarks"}.get(
            annotation["hand_count"]
        )
    if annotation["corners"] is None:
        return {"status": "insufficient_evidence", "reason": "missing_calibration",
                "cells_by_tip": {}, "calibration": None, "geometry_ms": duration_ms(start)}
    geometry = project_fingertips(annotation["corners"], tips, method, annotation.get("wire_ends"))
    mapped = {str(trace["index"]): trace["cell"] for trace in geometry["traces"] if trace["cell"] is not None}
    verdict = compare(annotation["target_chord"], list(mapped.values()), reason)
    return {**verdict, "cells_by_tip": mapped, "calibration": geometry["calibration"],
            "tip_reasons": {str(trace["index"]): trace["reason"] for trace in geometry["traces"]},
            "geometry_ms": duration_ms(start)}


def _ratio(count, total):
    return round(count / total, 6) if total else None


def _matches_positions(outcome, expected):
    return (outcome["calibration"] is not None
            and outcome["reason"] not in ("no_hand", "multiple_hands", "incomplete_landmarks")
            and set(map(tuple, outcome["cells_by_tip"].values())) == expected)


def summary(rows, method, *, reviewed):
    outcomes = [r["variants"][method] for r in rows]
    statuses = Counter(x["status"] for x in outcomes)
    result = {
        "n": len(rows),
        "status_counts": {label: statuses[label] for label in
                          ("position_match", "position_difference", "insufficient_evidence")},
        "reason_counts": dict(Counter(x["reason"] for x in outcomes)),
        "tip_decisions": dict(Counter(reason for outcome in outcomes for reason in outcome.get("tip_reasons", {}).values())),
        "insufficient_evidence_rate": _ratio(statuses["insufficient_evidence"], len(rows)),
        "coverage": _ratio(len(rows) - statuses["insufficient_evidence"], len(rows)),
        "geometry_latency": latency([x["geometry_ms"] for x in outcomes]),
    }
    if not reviewed:
        return result

    string_hits = fret_hits = contacts = exact_hits = complete = 0
    tp = fp = fn = tn = selected = selected_correct = known = 0
    abstentions = Counter()
    selective = Counter()
    for row, outcome in zip(rows, outcomes):
        annotation, actual = row["annotation"], outcome["cells_by_tip"]
        target = {}
        for key, finger in annotation["fingers"].items():
            contact = finger["contact"]
            if int(key) not in FINGERS or contact["state"] != "pressed":
                continue
            expected = (contact["string"], contact["fret"])
            target[key] = expected
            prediction = tuple(actual.get(key, (None, None)))
            string_hits += prediction[0] == expected[0]
            fret_hits += prediction[1] == expected[1]
            contacts += 1
        if annotation["contact_labels_complete"]:
            complete += 1
            exact_hits += _matches_positions(outcome, set(target.values()))
        verdict = annotation["verdict"]
        if verdict == "unknown":
            abstentions["unknown"] += outcome["status"] == "insufficient_evidence"
            continue
        known += 1
        raised = outcome["status"] == "position_difference"
        if verdict == "incorrect":
            tp += raised
            fn += not raised
        elif verdict == "correct":
            fp += raised
            tn += not raised
        if outcome["status"] == "insufficient_evidence":
            abstentions[verdict] += 1
        else:
            selected += 1
            correct = raised == (verdict == "incorrect")
            selected_correct += correct
            selective[("tp" if correct else "fp") if raised else ("tn" if correct else "fn")] += 1
    result.update(
        string_accuracy=_ratio(string_hits, contacts), fret_accuracy=_ratio(fret_hits, contacts),
        labeled_contacts=contacts, exact_match=_ratio(exact_hits, complete), complete_labels=complete,
        precision=_ratio(tp, tp + fp), recall=_ratio(tp, tp + fn), f1=_ratio(2 * tp, 2 * tp + fp + fn),
        false_alarm_rate=_ratio(fp, fp + tn), false_positive_rate=_ratio(fp, fp + tn),
        false_negative_rate=_ratio(fn, fn + tp), selective_accuracy=_ratio(selected_correct, selected),
        selective_labels=selected, known_verdict_count=known, unknown_verdict_count=len(rows) - known,
        labeled_coverage=_ratio(selected, known),
        abstained_by_label={key: abstentions[key] for key in ("correct", "incorrect", "unknown")},
        selective_confusion={key: selective[key] for key in ("tp", "fp", "fn", "tn")},
        confusion={"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    )
    return result


def detector_summary(rows, *, reviewed):
    result = {
        "n": len(rows),
        "one_complete_hand_rate": _ratio(sum(row["one_complete_hand"] for row in rows), len(rows)),
        "inference_with_initialization_latency": latency([row["detect_ms"] for row in rows]),
    }
    if reviewed:
        errors = [error for row in rows for error in row["tip_errors_px"]]
        eligible = [row for row in rows if row["annotation"]["hand_count"] == "one"]
        result.update(
            one_hand_recall=_ratio(sum(row["one_complete_hand"] for row in eligible), len(eligible)),
            one_hand_reference_count=len(eligible),
            visible_tip_targets=sum(row["tip_targets"] for row in rows),
            paired_tip_count=len(errors), mean_tip_error_px=round(mean(errors), 3) if errors else None,
            median_tip_error_px=round(median(errors), 3) if errors else None,
        )
    return result


def evaluate(samples, model, media_root, *, reviewed):
    methods = ("A", "B", "C") if reviewed else ("A", "C")
    rows = []
    for sample in samples:
        image = open_frame(verified_media(media_root, sample))
        annotation = sample["annotation"]
        start = perf_counter_ns()
        hands = detect(image, model)
        inference_ms = duration_ms(start)
        outcomes = {method: run_variant(method, annotation, hands) for method in methods}
        if reviewed:
            contacts = [finger["contact"] for key, finger in annotation["fingers"].items() if int(key) in FINGERS]
            expected = {(contact["string"], contact["fret"]) for contact in contacts if contact["state"] == "pressed"}
            for result in outcomes.values():
                status = result["status"]
                result["verdict_correct"] = (
                    None if annotation["verdict"] == "unknown" or status == "insufficient_evidence"
                    else (status == "position_difference") == (annotation["verdict"] == "incorrect")
                )
                result["position_correct"] = _matches_positions(result, expected) if annotation["contact_labels_complete"] else None
        if annotation["corners"] is not None:
            old = assess(annotation["target_chord"], annotation["corners"], hands)
            old_cells = {(c["string"], c["fret"]) for c in old["candidates"]}
            if (old["status"] != outcomes["A"]["status"]
                    or old_cells != set(outcomes["A"]["cells_by_tip"].values())):
                raise RuntimeError(f"Method A diverged from the production baseline on {sample['sample_key']}.")
        tips = detector_tips(hands)
        reference = {key: item["tip"] for key, item in annotation.get("fingers", {}).items()
                     if int(key) in FINGERS and item["visibility"] in ("visible", "partial") and item.get("tip") is not None}
        errors = [pixel_error(tips[key], point, image.size) for key, point in reference.items()
                  if key in tips and annotation.get("hand_count") == "one"]
        rows.append({"sample_key": sample["sample_key"], "target_chord": annotation["target_chord"],
                     "detected_hands": len(hands), "one_complete_hand": detection_reason(hands) is None,
                     "detect_ms": round(inference_ms, 3), "tip_errors_px": errors,
                     "tip_targets": len(reference), "annotation": annotation, "variants": outcomes})
    return {
        "n": len(rows),
        "detector": detector_summary(rows, reviewed=reviewed),
        "methods": {method: summary(rows, method, reviewed=reviewed) for method in methods},
        "samples": [{key: value for key, value in row.items() if key != "annotation"} for row in rows],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--regression-media", type=Path, required=True)
    parser.add_argument("--reviewed-manifest", type=Path)
    parser.add_argument("--private-media", type=Path)
    parser.add_argument("--split", choices=SPLITS, default="test")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        parser.error("Run research experiments in Python 3.12.")
    if bool(args.reviewed_manifest) != bool(args.private_media):
        parser.error("Supply the reviewed manifest and private media root together.")
    if args.out.exists():
        parser.error("Choose a new output file.")

    manifest_bytes = REGRESSION.read_bytes()
    legacy = json.loads(manifest_bytes)
    regression = [
        {"sample_key": sample["id"], "sha256": sample["sha256"], "media_ref": sample["id"] + ".jpg",
         "annotation": {"target_chord": sample["target"], "corners": sample["corners"]}}
        for sample in legacy if sample["corners"] is not None
    ]
    if len(regression) != 20 or len({s["sha256"] for s in regression}) != 20:
        parser.error("The locked regression corpus must have exactly 20 distinct calibrated images.")
    with args.model.open("rb") as checkpoint:
        model_sha = file_digest(checkpoint, "sha256").hexdigest()
    reviewed = None
    if args.reviewed_manifest:
        content = args.reviewed_manifest.read_bytes()
        manifest = json.loads(content)
        if manifest.get("schema_version") != 1 or manifest.get("rights_reviewed") is not True:
            parser.error("Use an export from an approved Dataset Lab dataset.")
        validate_splits(manifest["samples"], (sample["sha256"] for sample in legacy))
        selected = [sample for sample in manifest["samples"] if sample["split"] == args.split]
        if not selected:
            parser.error("No reviewed images in the selected split.")
        reviewed = {
            "split": args.split, "manifest_sha256": sha256(content).hexdigest(),
            "participants": len({sample["subject_code"] for sample in selected}),
            "capture_sessions": len({sample["annotation"]["session_id"] for sample in selected}),
            **evaluate(selected, args.model, args.private_media, reviewed=True),
        }
    result = {
        "schema_version": 1,
        "baseline_commit": BASELINE_COMMIT,
        "runtime": {"python": platform.python_version(), "mediapipe": version("mediapipe"),
                    "pillow": version("pillow"), "numpy": version("numpy"),
                    "checkpoint_sha256": model_sha},
        "exploratory_regression": {
            "manifest_sha256": sha256(manifest_bytes).hexdigest(),
            "ground_truth": "Author chord labels and approximate manual calibration. Fingertip and contact ground truth unavailable.",
            **evaluate(regression, args.model, args.regression_media, reviewed=False),
        },
        "reviewed_evaluation": reviewed,
        "independent_score_status": "evaluated" if reviewed is not None else "blocked_no_reviewed_labels",
        "blocked_methods": {
            **({"B": "No independently reviewed fingertip dataset supplied."} if reviewed is None else {}),
            "D": "No suitable trained checkpoint and rights-cleared independent guitar benchmark."
        },
    }
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
