"""Generate draft-only guitar annotation suggestions without Django."""

import argparse
import json
from hashlib import file_digest
from math import hypot
from pathlib import Path
from statistics import median

from PIL import Image, ImageOps

from ..detector import DetectorUnavailable, detect
from ..engine import FINGERS
from ..geometry import Fretboard, point
from .pipeline import describe_hands

VERSION = "hand-landmarker-fretwire-peaks-v1"
STRIP_WIDTH = 400
STRIP_HEIGHT = 48


def _midpoint(first, second):
    return tuple((a + b) / 2 for a, b in zip(first, second))


def _distance(first, second):
    return hypot(first[0] - second[0], first[1] - second[1])


def _strip_region(nut, towards, roi):
    first, second = nut
    centre = _midpoint(first, second)
    if towards is not None:
        dx, dy = towards[0] - centre[0], towards[1] - centre[1]
        far = ((first[0] + dx, first[1] + dy), (second[0] + dx, second[1] + dy))
        return [first, second, far[1], far[0]], "manual_direction"
    if roi and len(roi) == 4:
        opposite_pairs = ((roi[:2], roi[2:]), (roi[1:3], [roi[3], roi[0]]))
        ends = list(min(opposite_pairs, key=lambda pair: sum(_distance(*edge) for edge in pair)))
        ends.sort(key=lambda end: _distance(_midpoint(*end), centre))
        near, far = ends
        if _distance(_midpoint(*near), centre) > _distance(first, second):
            return None, "nut_far_from_roi_end"
        vector = (second[0] - first[0], second[1] - first[1])
        far.sort(key=lambda p: p[0] * vector[0] + p[1] * vector[1])
        # The polygon labels the wood outline. Inset is a heuristic, separate from the manual nut intersections.
        near_width, nut_width = _distance(*near), _distance(first, second)
        if near_width == 0 or not .45 <= nut_width / near_width <= 1.1:
            return None, "nut_width_disagrees_with_roi"
        inset = max(0, (1 - nut_width / near_width) / 2)
        far_first, far_second = far
        far = [tuple(v + inset * (w - v) for v, w in zip(a, b))
               for a, b in ((far_first, far_second), (far_second, far_first))]
        return [first, second, far[1], far[0]], "source_polygon_roi"
    return None, "need_body_guide"


def _fretwire_peaks(strip):
    pixels = strip.tobytes()
    profiles = []
    for x in range(3, STRIP_WIDTH - 3):
        evidence = []
        for y in range(6, STRIP_HEIGHT - 6, 2):
            i = y * STRIP_WIDTH + x
            evidence.append(abs(pixels[i] - (pixels[i - 3] + pixels[i + 3]) / 2))
        profiles.append((x, median(evidence)))
    typical = median(score for _, score in profiles)
    mad = median(abs(score - typical) for _, score in profiles)
    cutoff = max(8, typical + 5 * max(mad, 1))
    groups = []
    for x, score in profiles:
        if x < 14 or score < cutoff:
            continue
        if not groups or x - groups[-1][-1][0] > 6:
            groups.append([])
        groups[-1].append((x, score))
    peaks = []
    for cluster in groups:
        highest = max(score for _, score in cluster)
        top = [x for x, score in cluster if score >= .7 * highest]
        peaks.append(median(top) / STRIP_WIDTH)
    return peaks


def suggest_fretboard(image, nut=None, towards=None, roi=None):
    if nut is None or nut == []:
        return {"corners": None, "reason": "need_nut_intersections"}
    if not isinstance(nut, (list, tuple)) or len(nut) != 2:
        raise ValueError("Cần hai điểm đầu lược, theo thứ tự dây 6 rồi dây 1.")
    nut = list(map(point, nut))
    towards = point(towards) if towards is not None else None
    roi = list(map(point, roi)) if roi else None
    region, reason = _strip_region(nut, towards, roi)
    if region is None:
        return {"corners": None, "reason": reason}
    try:
        checked = list(map(point, region))
        Fretboard(checked)
    except ValueError:
        return {"corners": None, "reason": "invalid_strip"}
    points = tuple(value for x, y in checked for value in (x * image.width, y * image.height))
    strip = image.convert("L").transform((STRIP_WIDTH, STRIP_HEIGHT), Image.Transform.QUAD,
                                         points, Image.Resampling.BILINEAR)
    peaks = _fretwire_peaks(strip)
    if len(peaks) < 4:
        return {"corners": None, "reason": "too_few_wire_peaks", "peaks": peaks}
    first, second, third, fourth = peaks[:4]
    intervals = (second - first, third - second, fourth - third)
    if not .065 <= first <= .28 or not all(.63 * first <= width <= 1.28 * first for width in intervals):
        return {"corners": None, "reason": "ambiguous_spacing", "peaks": peaks}
    wire_ends = [tuple(x + third * (y - x) for x, y in zip(near, far))
                 for near, far in zip(reversed(nut), checked[2:])]
    markers = [*nut, *wire_ends]
    try:
        Fretboard(markers)
    except ValueError:
        return {"corners": None, "reason": "invalid_calibration", "peaks": peaks}
    return {"corners": markers, "reason": "verify_wire_3_and_outer_strings", "guide": reason, "peaks": peaks}


def _distance_to_polygon(xy, polygon):
    x, y = xy
    inside = False
    distances = []
    for start, end in zip(polygon, polygon[1:] + polygon[:1]):
        a, b = start
        dx, dy = end[0] - a, end[1] - b
        if (b > y) != (end[1] > y) and x < a + (y - b) * dx / dy:
            inside = not inside
        length_squared = dx * dx + dy * dy
        projection = ((x - a) * dx + (y - b) * dy) / length_squared if length_squared else 0
        step = min(1, max(0, projection))
        distances.append(_distance(xy, (a + step * dx, b + step * dy)))
    return 0 if inside else min(distances)


def _fretting_hand(hands, roi, image_size):
    if not hands:
        return None, "no_hand"
    if not roi or len(roi) < 3:
        return (hands[0], "check_visible_fingertips") if len(hands) == 1 else (None, "multiple_hands")
    width, height = image_size
    polygon = [(x * width, y * height) for x, y in map(point, roi)]
    edges = zip(polygon, polygon[1:] + polygon[:1])
    area = abs(sum(x * q - p * y for (x, y), (p, q) in edges)) / 2
    span = max(_distance(first, second) for first in polygon for second in polygon)
    if span == 0 or area / span < 3:
        return None, "invalid_fretboard_roi"
    tolerance = .30 * area / span
    support = [
        sum(_distance_to_polygon((hand["landmarks"][i][0] * width, hand["landmarks"][i][1] * height), polygon)
            <= tolerance for i in FINGERS)
        for hand in hands
    ]
    best = max(range(len(hands)), key=support.__getitem__)
    if support[best] < 2:
        return None, "no_hand_near_fretboard"
    if len(hands) == 2 and support[best] - support[1 - best] < 2:
        return None, "ambiguous_fretting_hand"
    return hands[best], "roi_selected_fretting_hand"


def suggest_labels(image, model, *, nut=None, towards=None, roi=None):
    frame = ImageOps.exif_transpose(image).convert("RGB")
    frame.thumbnail((960, 960))
    board = suggest_fretboard(frame, nut, towards, roi)
    tips = {}
    try:
        hands = describe_hands(detect(frame, model))
    except DetectorUnavailable:
        hand_reason = "detector_unavailable"
    except ValueError:
        hand_reason = "invalid_landmark_output"
    else:
        hand, hand_reason = _fretting_hand(hands, roi or board["corners"], frame.size)
        if hand is not None:
            for idx in FINGERS:
                try:
                    tips[str(idx)] = point(hand["landmarks"][idx])
                except ValueError:
                    continue
            if not tips:
                hand_reason = "no_in_frame_fingertips"
    return {"schema_version": 1, "algorithm": VERSION, "status": "pending_review",
            "board": board, "fingertips": tips, "hand_reason": hand_reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--guide", type=Path, help='JSON object with "nut", "towards" and/or "roi".')
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    guide = json.loads(args.guide.read_bytes()) if args.guide else {}
    with args.image.open("rb") as data:
        digest = file_digest(data, "sha256").hexdigest()
        data.seek(0)
        with Image.open(data) as image:
            if min(image.size) < 64 or image.width * image.height > 6_000_000 or getattr(image, "is_animated", False):
                parser.error("Supply a single still image, at least 64 px per side and at most 6 MP.")
            suggestion = suggest_labels(image, args.model, **guide)
    suggestion["image_sha256"] = digest
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(suggestion, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
