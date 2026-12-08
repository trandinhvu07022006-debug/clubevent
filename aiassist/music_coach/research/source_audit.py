"""Join the local UT Austin pilot to the correct COCO release without guessing identities."""

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path, PurePosixPath

from PIL import Image

from ..geometry import point
from .annotations import verified_media

PARTITIONS = ("train", "test")
ARCHIVE_ROOT = PurePosixPath("fretboard_dataset/fretboard_dataset")


def read_polygons(directory):
    index, metadata = {}, {}
    for partition in PARTITIONS:
        filename = f"fretboard_labels_{partition}_coco.json"
        raw = (directory / filename).read_bytes()
        coco = json.loads(raw)
        categories = {category["id"] for category in coco["categories"] if category["name"] == "fret"}
        photos = {image["id"]: image for image in coco["images"]}
        partition_keys = set()
        for label in coco["annotations"]:
            photo = photos[label["image_id"]]
            name = photo["file_name"]
            if not re.fullmatch(r"[0-9]+_[0-9]+\.png", name):
                raise ValueError("Unexpected frame filename in the COCO release.")
            key = str(ARCHIVE_ROOT / f"fretboard_frames_{partition}" / name)
            if key in index or label["category_id"] not in categories or label.get("iscrowd") != 0:
                raise ValueError("Ambiguous or unsupported fretboard label.")
            dims = photo["width"], photo["height"]
            if any(type(side) is not int or side <= 0 for side in dims):
                raise ValueError("Invalid source image dimensions.")
            polygons = label["segmentation"]
            if not isinstance(polygons, list) or len(polygons) != 1 or len(polygons[0]) < 6 or len(polygons[0]) % 2:
                raise ValueError("Expected one polygon with at least three vertices.")
            coords = polygons[0]
            outline = [point((x / dims[0], y / dims[1])) for x, y in zip(coords[::2], coords[1::2])]
            edges = zip(outline, outline[1:] + outline[:1])
            if abs(sum(x * q - p * y for (x, y), (p, q) in edges)) <= 1e-8:
                raise ValueError("The source polygon has no measurable area.")
            index[key] = dims, label["id"], outline, partition
            partition_keys.add(photo["id"])
        if len(photos) != len(coco["images"]) or partition_keys != photos.keys():
            raise ValueError("Each source image must have exactly one polygon.")
        metadata[partition] = {"sha256": sha256(raw).hexdigest(), "images": len(photos), "filename": filename}
    return index, metadata


def audit(media_root, manifest_path, labels_directory):
    manifest = json.loads(manifest_path.read_bytes())
    index, metadata = read_polygons(labels_directory)
    rows, seen = [], set()
    for entry in manifest["records"]:
        if entry["sha256"] in seen:
            raise ValueError("Duplicate pilot image digest.")
        seen.add(entry["sha256"])
        path = verified_media(media_root, entry)
        dims, label_id, outline, partition = index[entry["archive_member"]]
        member = PurePosixPath(entry["archive_member"])
        source_video, source_frame = member.stem.split("_")
        if source_video != entry["source_video_id"] or int(source_frame) != entry["frame"]:
            raise ValueError("Manifest capture/frame identifiers disagree with the archive path.")
        with Image.open(path) as photo:
            if photo.size != dims or photo.format != "PNG" or photo.getexif().get(274, 1) != 1:
                raise ValueError("Pilot image dimensions or orientation disagree with the polygon.")
            photo.load()
        rows.append({"media_ref": entry["media_ref"], "sha256": entry["sha256"], "source_partition": partition,
                     "archive_member": entry["archive_member"], "source_video_id": source_video,
                     "frame_index": int(source_frame), "source_annotation_id": label_id,
                     "participant": None, "lab_split": "unassigned", "width": dims[0], "height": dims[1],
                     "board_roi": outline})
    return {"schema_version": 1, "label_kind": "source_fretboard_polygon_roi_only",
            "sources": metadata, "images": len(rows), "source_video_count": len({row["source_video_id"] for row in rows}),
            "matched_by_source_partition": dict(Counter(row["source_partition"] for row in rows)),
            "polygon_vertices": dict(Counter(len(row["board_roi"]) for row in rows)),
            "verified_participants": 0, "aligned_tablature_frames": 0, "records": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--coco-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    result = audit(arguments.media_root, arguments.manifest, arguments.coco_dir)
    with arguments.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "records"}))


if __name__ == "__main__":
    main()
