"""Validate manually authored Dataset Lab records and split boundaries."""

from datetime import date
from hashlib import file_digest
from pathlib import PurePosixPath
import re

from ..engine import CHORDS, FINGERS
from ..geometry import point
from .pipeline import MeasuredFretboard

SPLITS = ("train", "validation", "test")
TIP_INDICES = {"4", *(str(index) for index in FINGERS)}
VISIBILITY = ("visible", "partial", "occluded", "unknown")
MAX_MEDIA_BYTES = 20_000_000


def _identifier(value, name, limit=64):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", value) or len(value) > limit:
        raise ValueError(f"Invalid {name}. Use a pseudonymous identifier.")


def validate_sample(sample, *, reviewed=True):
    if not isinstance(sample, dict) or type(sample.get("schema_version")) is not int or sample["schema_version"] != 1:
        raise ValueError("Expected Dataset Lab sample schema version 1.")
    _identifier(sample.get("sample_key"), "sample key", 96)
    _identifier(sample.get("subject_code"), "subject code")
    if sample.get("split") not in SPLITS:
        raise ValueError("Invalid dataset split.")
    media_ref = sample.get("media_ref")
    if not isinstance(media_ref, str) or not 1 <= len(media_ref) <= 255 or re.search(r'[:\\\x00-\x1f]', media_ref):
        raise ValueError("Invalid private media key.")
    path = PurePosixPath(media_ref)
    if path.is_absolute() or ".." in path.parts or str(path) != media_ref or not path.name:
        raise ValueError("Media keys must be relative to the private media root.")
    if not isinstance(sample.get("sha256"), str) or not re.fullmatch("[0-9a-f]{64}", sample["sha256"]):
        raise ValueError("Expected a lowercase SHA-256 digest.")

    annotation = sample.get("annotation")
    if not isinstance(annotation, dict):
        raise ValueError("Missing sample annotation.")
    _identifier(annotation.get("session_id"), "recording session")
    if annotation.get("visibility") not in VISIBILITY:
        raise ValueError("Select the frame occlusion level.")
    if annotation.get("hand_count") not in ("none", "one", "multiple", "unknown"):
        raise ValueError("Select the visible hand count.")
    if not isinstance(annotation.get("target_chord"), str) or annotation["target_chord"] not in CHORDS:
        raise ValueError("Select a supported target chord.")
    _identifier(annotation.get("voicing_code"), "target voicing")
    if annotation.get("verdict") not in ("correct", "incorrect", "unknown"):
        raise ValueError("Invalid expert verdict.")
    if type(annotation.get("contact_labels_complete")) is not bool:
        raise ValueError("Specify whether all fretting contacts were reviewed.")
    corners, wire_ends = annotation.get("corners"), annotation.get("wire_ends")
    if corners is not None:
        MeasuredFretboard(corners, wire_ends)
    elif wire_ends:
        raise ValueError("Mark the four calibration corners before interior wires.")

    fingers = annotation.get("fingers")
    if not isinstance(fingers, dict) or set(fingers) - TIP_INDICES:
        raise ValueError("Invalid fingertip IDs.")
    for key, finger in fingers.items():
        if not isinstance(finger, dict) or finger.get("visibility") not in VISIBILITY:
            raise ValueError(f"Missing visibility for fingertip {key}.")
        if finger.get("tip") is not None:
            point(finger["tip"])
        contact = finger.get("contact")
        if not isinstance(contact, dict) or contact.get("state") not in ("pressed", "released", "unknown"):
            raise ValueError(f"Invalid contact state for fingertip {key}.")
        if contact["state"] == "pressed":
            point(contact.get("xy"))
            string, fret = contact.get("string"), contact.get("fret")
            if type(string) is not int or type(fret) is not int or not 1 <= string <= 6 or not 1 <= fret <= 24:
                raise ValueError(f"Supply an independently confirmed string, fret and point for fingertip {key}.")
        elif any(contact.get(field) is not None for field in ("xy", "string", "fret")):
            raise ValueError(f"Clear contact geometry for unconfirmed fingertip {key}.")
    if annotation["contact_labels_complete"]:
        if annotation["hand_count"] != "one" or any(
            fingers.get(str(index), {}).get("contact", {}).get("state") not in ("pressed", "released")
            for index in FINGERS
        ):
            raise ValueError("Complete contacts require a single hand and four confirmed finger states.")

    if reviewed:
        review = annotation.get("review")
        if not isinstance(review, dict) or review.get("source") != "independent_manual":
            raise ValueError("Independent manual review is required.")
        _identifier(review.get("reviewer_id"), "expert reviewer ID")
        if not isinstance(review.get("date"), str) or date.fromisoformat(review["date"]).isoformat() != review["date"]:
            raise ValueError("Use an ISO review date.")
    return annotation


def validate_splits(samples, protected_digests=()):
    """Reject shared people, recording sessions or images across evaluation splits."""
    subjects, sessions, digests, keys = {}, {}, set(protected_digests), set()
    for sample in samples:
        annotation = validate_sample(sample)
        split = sample["split"]
        for groups, value, identity in (
            (subjects, sample["subject_code"], "participant"),
            (sessions, annotation["session_id"], "recording session"),
        ):
            if groups.setdefault(value, split) != split:
                raise ValueError(f"A {identity} crosses splits.")
        if sample["sha256"] in digests or sample["sample_key"] in keys:
            raise ValueError("Duplicate sample ID or media digest, including protected regression photos.")
        digests.add(sample["sha256"])
        keys.add(sample["sample_key"])


def verified_media(root, sample):
    path = (root / sample["media_ref"]).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file() or path.stat().st_size > MAX_MEDIA_BYTES:
        raise ValueError("Missing or oversized private media.")
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    if digest != sample["sha256"]:
        raise ValueError("Private media checksum mismatch.")
    return path
