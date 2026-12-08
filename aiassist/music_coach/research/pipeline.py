"""Inspect the production geometry and an experimental, measured-fret variant."""

from math import hypot, isfinite
from time import perf_counter_ns

from ..engine import ALTERNATIVES, CHORDS, FINGERS
from ..geometry import Fretboard


class MeasuredFretboard(Fretboard):
    """Rectify with the four corners and optionally measure the interior fret wires."""

    def __init__(self, corners, wire_ends=None):
        super().__init__(corners)
        self.wires = [(u, u) for u in self.boundaries]
        if not wire_ends:
            return
        if not isinstance(wire_ends, dict) or set(wire_ends) != {"1", "2"}:
            raise ValueError("Mark both interior fret wires or leave both unmeasured.")
        for fret in (1, 2):
            ends = wire_ends[str(fret)]
            if not isinstance(ends, list) or len(ends) != 2:
                raise ValueError("Mark each fret wire from string 6 to string 1.")
            (left_u, left_v), (right_u, right_v) = map(self.project, ends)
            if abs(left_v) > .12 or abs(right_v - 1) > .12:
                raise ValueError("The ends of the measured wires must be on the outer strings.")
            slope = (right_u - left_u) / (right_v - left_v)
            at_left = left_u - slope * left_v
            self.wires[fret] = (at_left, at_left + slope)
        for first, second in zip(self.wires, self.wires[1:]):
            if min(end - start for start, end in zip(first, second)) < .07:
                raise ValueError("The fret wires must be ordered and must not cross.")

    def boundaries_at(self, v):
        return [left + (right - left) * v for left, right in self.wires]


def _image_point(board, u, v):
    a, b, c, d, e, f, g, h = board.h
    a, b, d, e = a - u*g, b - u*h, d - v*g, e - v*h
    denominator = a*e - b*d
    if abs(denominator) < 1e-12:
        raise ValueError("The projected grid is unstable.")
    return ((e*(u-c) - b*(v-f)) / denominator, (a*(v-f) - d*(u-c)) / denominator)


def _grid(board):
    wires = getattr(board, "wires", [(u, u) for u in board.boundaries])
    return {
        "strings": [{"string": 6 - i, "points": [_image_point(board, u, i / 5) for u in (0, 1)]}
                    for i in range(6)],
        "fret_wires": [{"fret": i, "points": [_image_point(board, left, 0), _image_point(board, right, 1)]}
                       for i, (left, right) in enumerate(wires)],
        "rectified_wires": wires,
    }


def _candidate(board, projected, original):
    u, v = projected
    if not 0 < u < 1 or not -.06 <= v <= 1.06:
        return None, "outside_fretboard"
    if isinstance(board, MeasuredFretboard):
        boundaries = board.boundaries_at(min(1, max(0, v)))
        fret = next(i for i in range(1, 4) if u < boundaries[i])
        start, end = boundaries[fret-1:fret+1]
        near_wire = min(u - start, end - u) < .045 * (end - start)
    else:
        near_wire = min(abs(u - edge) for edge in board.boundaries) < .015
    if near_wire:
        return None, "near_fret_wire"
    nearest = round(v * 5)
    if not 0 <= nearest <= 5 or abs(v * 5 - nearest) > .30:
        return None, "between_strings"
    return ((6 - nearest, fret) if isinstance(board, MeasuredFretboard) else board.locate(original)), "accepted"


def _finite_xy(value):
    return (
        isinstance(value, (list, tuple)) and len(value) == 2
        and all(type(v) in (int, float) and -10 <= v <= 10 and isfinite(v) for v in value)
    )


def describe_hands(hands):
    if not isinstance(hands, list) or len(hands) > 2:
        raise ValueError("Supply up to two detected hands.")
    described = []
    for hand in hands:
        if not isinstance(hand, list) or len(hand) != 21 or not all(_finite_xy(xy) for xy in hand):
            raise ValueError("A detected hand must include 21 finite coordinates.")
        xs, ys = zip(*hand)
        described.append({"landmarks": hand, "bbox": [min(xs), min(ys), max(xs), max(ys)]})
    return described


def project_fingertips(corners, fingertips, method="A", wire_ends=None, *, timings=None):
    """Run geometry independently with detector or manually supplied fingertips."""
    if method not in ("A", "B", "C"):
        raise ValueError("Unknown geometry method.")
    if not isinstance(fingertips, dict) or set(fingertips) - {str(i) for i in FINGERS}:
        raise ValueError("Supply coordinates for fingertips 8, 12, 16 and 20.")
    start = perf_counter_ns()
    board = MeasuredFretboard(corners, wire_ends) if method == "C" else Fretboard(corners)
    grid = _grid(board)
    calibration_ms = (perf_counter_ns() - start) / 1_000_000
    projection_ms = mapping_ms = 0
    traces = []
    for index, finger in FINGERS.items():
        raw = fingertips.get(str(index))
        trace = {"index": index, "finger": finger, "image_xy": raw, "board_uv": None,
                 "string_distances": [], "cell": None, "reason": "missing_tip"}
        if raw is not None:
            start = perf_counter_ns()
            try:
                projection = board.project(raw)
            except ValueError:
                trace["reason"] = "invalid_tip_or_projection"
                projection_ms += (perf_counter_ns() - start) / 1_000_000
            else:
                projection_ms += (perf_counter_ns() - start) / 1_000_000
                start = perf_counter_ns()
                cell, reason = _candidate(board, projection, raw)
                trace.update(board_uv=projection, reason=reason, cell=cell,
                             string_distances=[abs(projection[1] - i / 5) for i in range(6)])
                mapping_ms += (perf_counter_ns() - start) / 1_000_000
        traces.append(trace)
    if timings is not None:
        timings.update(calibration=round(calibration_ms, 3), projection=round(projection_ms, 3),
                       mapping=round(mapping_ms, 3))
    return {"corners": corners, "grid": grid, "traces": traces, "homography": [*board.h, 1],
            "calibration": "measured_fret_wires" if method == "C" and wire_ends else "four_corners"}


def detection_reason(hands):
    if not hands:
        return "no_hand"
    if len(hands) > 1:
        return "multiple_hands"
    return None if len(hands[0]) == 21 else "incomplete_landmarks"


def detector_tips(hands):
    if detection_reason(hands):
        return {}
    return {str(index): hands[0][index] for index in FINGERS}


def compare(chord, cells, upstream_reason=None):
    """Use the baseline voicing comparison for all research variants."""
    if not isinstance(chord, str) or chord not in CHORDS:
        raise ValueError("Unsupported chord.")
    if not isinstance(cells, list) or len(cells) > len(FINGERS):
        raise ValueError("Expected up to four accepted cells.")
    for cell in cells:
        if (not isinstance(cell, (tuple, list)) or len(cell) != 2
                or any(type(value) is not int for value in cell)
                or not 1 <= cell[0] <= 6 or not 1 <= cell[1] <= 3):
            raise ValueError("Invalid string/fret cell.")
    if upstream_reason is not None:
        if upstream_reason not in ("no_hand", "multiple_hands", "incomplete_landmarks"):
            raise ValueError("Unknown detector status.")
        return {"status": "insufficient_evidence", "reason": upstream_reason,
                "missing": [], "extra": []}
    observed = set(map(tuple, cells))
    shapes = [{(6-i, fret) for i, fret in enumerate(shape) if fret > 0}
              for shape in [CHORDS[chord], *ALTERNATIVES.get(chord, [])]]
    expected = min(shapes, key=lambda shape: len(shape ^ observed))
    missing, extra = sorted(expected - observed, reverse=True), sorted(observed - expected, reverse=True)
    if extra:
        status, reason = "position_difference", "unexpected_cells"
    elif missing:
        status, reason = "insufficient_evidence", "missing_cells" if observed else "no_accepted_tips"
    else:
        status, reason = "position_match", "matching_cells"
    return {"status": status, "reason": reason, "missing": missing, "extra": extra}


def pixel_error(first, second, image_size):
    return hypot(*((a - b) * length for a, b, length in zip(first, second, image_size)))
