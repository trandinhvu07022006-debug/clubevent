"""Extract one measurement for every licensed sample from measure_cv.py output."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def collect(log, manifest, model):
    encoded = log.read_bytes()
    content = encoded.decode("utf-16" if encoded.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    expected = {row["id"]: row for row in json.loads(manifest.read_text(encoding="utf-8"))}
    measured = {}
    model_sha = hashlib.sha256(model.read_bytes()).hexdigest()
    for line in content.splitlines():
        if not line.lstrip().startswith("{"):
            continue
        item = json.loads(line)
        if "infer_ms" not in item:
            continue
        sample = item["id"]
        if sample in measured or sample not in expected or item["target"] != expected[sample]["target"]:
            raise ValueError(f"Duplicate or mismatched sample {sample}")
        if not math.isfinite(item["infer_ms"]) or item["infer_ms"] < 0:
            raise ValueError(f"Invalid latency for {sample}")
        measured[sample] = dict(id=sample, image_sha256=expected[sample]["sha256"], model_sha256=model_sha,
                                target=item["target"], infer_ms=item["infer_ms"], init_ms=item["init_ms"],
                                api_status=item.get("api_status"), api_ms=item.get("api_ms"),
                                landmarks=sum(item["hands"]), verdict=item.get("verdict") or "no_api_result",
                                ground_truth="photo label only")
    if len(expected) != 27 or measured.keys() != expected.keys():
        raise ValueError(f"Measurement incomplete: {len(measured)}/{len(expected)}")
    return [measured[key] for key in sorted(expected)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("log", "manifest", "model", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    rows = collect(args.log, args.manifest, args.model)
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
