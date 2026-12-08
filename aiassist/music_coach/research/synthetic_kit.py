"""Read the versioned synthetic kit without registering human subjects."""

import hashlib
import json
import math
import re
import wave
from collections import Counter
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image

from ..engine import CHORDS, FINGERS
from ..geometry import point

CODE = "kmg-synthetic-test-kit"
VERSION = "1.0.0"
EXTENSIONS = {"cv": "png", "audio": "wav"}
KINDS = {"cv": "synthetic_geometry", "audio": "synthetic_audio"}
DATASETS = {"cv": "kmg-synthetic-geometry-v1", "audio": "kmg-synthetic-audio-v1"}
CASES = {"match": "position_match", "extra": "position_difference",
         "missing": "insufficient_evidence", "no_hand": "insufficient_evidence"}
CATEGORIES = {"plucked_note": 78, "polyphonic_exploratory": 8, "detuned_note": 6, "sine_reference": 2, "edge": 6}
MAX_ASSET_BYTES = 1_500_000
MAX_REPORT_BYTES = 4_000_000
CORRUPT_SAMPLE = "edge-corrupt"
FINGER_IDS = {str(i) for i in FINGERS}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(data):
    def checked_pairs(items):
        result = dict(items)
        if len(result) != len(items):
            raise ValueError("Duplicate JSON key.")
        return result

    def reject_constant(_):
        raise ValueError("Invalid JSON number.")

    return json.loads(data, object_pairs_hook=checked_pairs, parse_constant=reject_constant)


def local_bytes(root, name, limit):
    path = root / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Invalid local file: {name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        raise ValueError(f"Invalid file size: {name}")
    return data


def _row(raw, group):
    if not isinstance(raw, dict):
        raise TypeError("Each sample must be an object.")
    key = raw.get("sample_key")
    if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,79}", key):
        raise ValueError("Invalid synthetic sample ID.")
    if raw.get("media_ref") != f"{group}/{key}.{EXTENSIONS[group]}":
        raise ValueError(f"Unsafe or mismatched media path for {key}.")
    digest = raw.get("sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(f"Invalid SHA-256 for {key}.")
    if (raw.get("synthetic") is not True or raw.get("eligible_for_real_benchmark") is not False
            or raw.get("kind") != KINDS[group]):
        raise ValueError(f"Invalid synthetic designation for {key}.")
    return raw


def _manifest(root, group, size):
    raw = local_bytes(root, f"{group}_manifest.json", 400_000)
    manifest = strict_json(raw)
    if (not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int
            or manifest["schema_version"] != 1 or manifest.get("dataset") != DATASETS[group]
            or manifest.get("synthetic") is not True):
        raise ValueError(f"Unsupported {group} manifest.")
    rows = manifest.get("samples")
    if not isinstance(rows, list) or len(rows) != size:
        raise ValueError(f"Expected {size} {group} samples.")
    checked = [_row(row, group) for row in rows]
    if len({row["sample_key"].casefold() for row in checked}) != size:
        raise ValueError(f"Duplicate {group} sample ID.")
    return tuple(checked), sha(raw)


def _points(values, count):
    if not isinstance(values, list) or len(values) != count:
        raise ValueError(f"Expected {count} normalized coordinates.")
    for value in values:
        point(value)


def _cv_labels(row):
    if (row.get("target_chord") not in CHORDS or row.get("case") not in CASES
            or row.get("expected_status") != CASES[row["case"]] or row.get("review_status") != "not_reviewed"):
        raise ValueError("Invalid synthetic CV expectation.")
    _points(row.get("corners"), 4)
    wires = row.get("wire_ends")
    if not isinstance(wires, dict) or set(wires) != {"1", "2"}:
        raise ValueError("Expected the two internal fret wires.")
    for wire in wires.values():
        _points(wire, 2)
    cells = row.get("expected_cells_by_tip")
    tips = row.get("tips")
    if not isinstance(tips, dict) or not isinstance(cells, dict) or set(tips) != set(cells) or set(tips) - FINGER_IDS:
        raise ValueError("Fingertip and cell labels disagree.")
    reference = row.get("reference_tips", tips)
    if not isinstance(reference, dict) or set(reference) != set(tips):
        raise ValueError("Reference fingertip IDs disagree.")
    for xy in (*tips.values(), *reference.values()):
        point(xy)
    for cell in cells.values():
        if (not isinstance(cell, list) or len(cell) != 2 or any(type(i) is not int for i in cell)
                or not 1 <= cell[0] <= 6 or not 1 <= cell[1] <= 3):
            raise ValueError("Invalid string/fret label.")
    no_hand = row["case"] == "no_hand"
    if row.get("upstream_reason") != ("no_hand" if no_hand else None) or no_hand == bool(tips):
        raise ValueError("Hand-presence expectation and fingertips disagree.")


def _number(value, minimum, maximum):
    return type(value) in (int, float) and minimum <= value <= maximum


def _audio_labels(row):
    category, expected = row.get("category"), row.get("expected")
    if category not in CATEGORIES:
        raise ValueError("Invalid synthetic audio category.")
    if category == "polyphonic_exploratory":
        notes = row.get("midi_notes")
        if expected is not None or row.get("target_chord") not in CHORDS or not isinstance(notes, list) or not notes:
            raise ValueError("Polyphonic samples are exploratory chord fixtures.")
        if any(type(n) is not int or not 0 <= n <= 127 for n in notes):
            raise ValueError("Invalid chord note label.")
    elif not isinstance(expected, dict) or expected.get("status") not in (
        "voiced", "silence", "unvoiced", "short", "rejected",
    ):
        raise ValueError("Missing audio expectation.")
    elif expected["status"] == "voiced" and (
        type(expected.get("midi")) is not int or not 0 <= expected["midi"] <= 127
        or not _number(expected.get("frequency_hz"), 1, 20_000)
        or not _number(expected.get("max_abs_cents"), 1, 100)
    ):
        raise ValueError("Invalid pitch or tolerance label.")
    if category == "plucked_note" and (
        type(row.get("string")) is not int or not 1 <= row["string"] <= 6
        or type(row.get("fret")) is not int or not 0 <= row["fret"] <= 12
    ):
        raise ValueError("Invalid plucked note string/fret.")
    if row["sample_key"] == CORRUPT_SAMPLE:
        if expected != {"status": "rejected"} or category != "edge":
            raise ValueError("Invalid corrupt-WAV fixture declaration.")
    elif (expected and expected["status"] == "rejected" or row.get("sample_rate") != 16_000
          or type(row.get("channels")) is not int or row["channels"] not in (1, 2)
          or not _number(row.get("duration_seconds"), .001, 20)):
        raise ValueError("Invalid WAV metadata.")


@dataclass(frozen=True)
class Kit:
    root: Path
    cv: tuple
    audio: tuple
    manifests: dict

    @property
    def fingerprint(self):
        return sha(("cv:" + self.manifests["cv"] + "\naudio:" + self.manifests["audio"]).encode())

    def metadata(self):
        return {"code": CODE, "version": VERSION, "source_type": "synthetic", "purpose": "software_testing",
                "human_subject": False, "expert_reviewed": False, "eligible_for_real_world_benchmark": False,
                "manifest_sha256": self.fingerprint, "file_manifests": self.manifests,
                "images": len(self.cv), "wav": len(self.audio)}

    def asset(self, row):
        raw = local_bytes(self.root, row["media_ref"], MAX_ASSET_BYTES)
        if sha(raw) != row["sha256"]:
            raise ValueError(f"Checksum mismatch: {row['sample_key']}")
        return raw


def load_kit(directory):
    root = Path(directory).resolve(strict=True)
    cv, cv_hash = _manifest(root, "cv", 96)
    audio, audio_hash = _manifest(root, "audio", 100)
    return Kit(root, cv, audio, {"cv": cv_hash, "audio": audio_hash})


def validate_kit(kit):
    """Verify bytes, labels and media metadata before any benchmark executes."""
    seen_ids, seen_hashes = set(), set()
    sizes, durations, corrupt = set(), [], 0
    for group, rows in (("cv", kit.cv), ("audio", kit.audio)):
        actual_paths = {path.relative_to(kit.root).as_posix() for path in (kit.root / group).iterdir()}
        if actual_paths != {row["media_ref"] for row in rows}:
            raise ValueError(f"Missing or unlisted {group} files.")
        for row in rows:
            key = row["sample_key"]
            if key.casefold() in seen_ids or row["sha256"] in seen_hashes:
                raise ValueError(f"Duplicate synthetic sample ID or content: {key}")
            seen_ids.add(key.casefold())
            seen_hashes.add(row["sha256"])
            raw = kit.asset(row)
            try:
                if group == "cv":
                    _cv_labels(row)
                    with Image.open(BytesIO(raw)) as image:
                        if image.format != "PNG" or image.size != (960, 540) or getattr(image, "is_animated", False):
                            raise ValueError("Expected one 960 × 540 PNG.")
                        sizes.add(image.size)
                        image.verify()
                else:
                    _audio_labels(row)
                    try:
                        with wave.open(BytesIO(raw)) as wav:
                            duration = wav.getnframes() / wav.getframerate()
                            if (wav.getframerate() != row.get("sample_rate") or wav.getsampwidth() != 2
                                    or wav.getnchannels() != row.get("channels")
                                    or abs(duration - row.get("duration_seconds", 0)) > .5 / wav.getframerate()
                                    or len(wav.readframes(wav.getnframes())) != wav.getnframes() * 2 * wav.getnchannels()):
                                raise ValueError("WAV header, duration or frame bytes disagree with manifest.")
                            durations.append(duration)
                    except (wave.Error, EOFError):
                        if key != CORRUPT_SAMPLE:
                            raise ValueError("Unreadable WAV.") from None
                        corrupt += 1
            except (ValueError, TypeError, OSError) as exc:
                raise ValueError(f"{key}: {exc}") from exc
    cases = Counter((row["target_chord"], row["case"]) for row in kit.cv)
    categories = Counter(row["category"] for row in kit.audio)
    notes = {(row["string"], row["fret"]) for row in kit.audio if row["category"] == "plucked_note"}
    if (cases != {(chord, case): 3 for chord in CHORDS for case in CASES} or categories != CATEGORIES
            or len(notes) != 78 or corrupt != 1):
        raise ValueError("Synthetic categories or case counts do not match the kit contract.")
    return {"status": "PASS", "sha256_verified": len(seen_hashes),
            "image_sizes": sorted(sizes), "wav_pcm_rate": 16000, "wav_duration_seconds": [min(durations), max(durations)],
            "declared_corrupt_wav": corrupt, "cv_cases": dict(Counter(row["expected_status"] for row in kit.cv)),
            "audio_categories": dict(categories)}


def audio_cents_bins(rows):
    """Histogram of absolute cents errors for files with an expected nốt đơn."""
    bins = [{"label": label, "count": 0} for label in ("≤ 1", "1–5", "5–10", "10–35", "> 35")]
    for row in rows:
        error = row.get("cents_error")
        if type(error) not in (int, float) or not math.isfinite(error):
            continue
        index = next((i for i, bound in enumerate((1, 5, 10, 35)) if abs(error) <= bound), 4)
        bins[index]["count"] += 1
    return bins
