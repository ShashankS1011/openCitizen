"""Read original centre lines, then locate actual receptor surfaces in each bridge frame."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math

import numpy as np

from Tools.sites.city_gen_v2.quarters import renewal
from Tools.sites.city_gen_v2.districts._walk_scene import rotation


@dataclass(frozen=True)
class Section:
    span: float
    half: float
    deck: float
    roof: float
    family: str


SECTIONS = {
    "mkvm_open_mezzanine_catwalk_6m": Section(2.97, 1.16, 0.963, 0.0, "walk"),
    "mkvm_enclosed_glass_skybridge_8m": Section(3.98, 1.78, 0.57, 3.08, "lounge"),
    "urb_pedestrian_skywalk_24m": Section(12.0, 2.05, 0.10, 3.31, "walkway"),
    "mc3_armored_skybridge_16m": Section(7.98, 2.20, 0.24, 3.42, "service"),
}


@dataclass
class End:
    number: int
    side: int
    host: int
    address: int
    origin: np.ndarray
    turn: np.ndarray
    length: float
    section: Section

    def put(self, xyz):
        return np.asarray(xyz) @ self.turn + self.origin

    @property
    def yaw(self):
        return math.degrees(math.atan2(self.turn[0, 1], self.turn[0, 0]))


@dataclass
class Span:
    number: int
    key: str
    first: int
    last: int
    ends: tuple


def spans(city, active):
    """Bind the signed host index to real ordered bridge modules, never a nearest building."""
    pairs = json.loads(renewal.INDEX.read_bytes())["spans"]
    tape = city["instances"]
    names = city["block_part_ids"]
    segments = city["stage5_skypath_report"]["span_segments"]
    cursor = next(i for i, row in enumerate(tape) if names[row[0]] in SECTIONS)
    for n, (hosts, line) in enumerate(zip(pairs, segments, strict=True)):
        a, b = np.reshape(line[:4], (2, 2))
        axis = (b - a) / np.linalg.norm(b - a)
        middle = 0.5 * (a + b)
        start = cursor
        key = names[tape[start][0]]
        section = SECTIONS[key]
        while cursor < len(tape):
            pose = tape[cursor]
            offset = pose[2:4] - middle
            if names[pose[0]] != key or np.linalg.norm(offset) > 0.5 * math.dist(a, b) + 2.0:
                break
            if (
                np.linalg.norm(rotation(pose)[0, :2] - axis) > 0.01
                or abs(offset[0] * axis[1] - offset[1] * axis[0]) > 0.03
                or abs(pose[4] - tape[start][4]) > 0.001
            ):
                break
            if active[cursor] != (key, pose):
                raise ValueError(f"Unexpected bridge adjustment at row {cursor}")
            if cursor != start:
                spacing = (np.array(pose[2:4]) - tape[cursor - 1][2:4]) @ axis
                if not 0.01 < spacing < section.span * 2.0:
                    raise ValueError(f"Separated bridge modules in span {n}")
            cursor += 1
        if (
            start == cursor
            or math.dist(np.mean([r[2:4] for r in tape[start:cursor]], 0), middle) > 0.025
        ):
            raise ValueError(f"Cannot associate span {n} with the original bridge assembly")
        length = math.dist(tape[start][2:4], tape[cursor - 1][2:4]) + 2.0 * section.span
        ends = []
        for side, (address, who) in enumerate(zip((start, cursor - 1), hosts)):
            row = tape[address]
            turn = rotation(row)
            if side == 0:
                turn[:2] *= -1.0
            origin = row[2:5] + np.array([section.span, 0.0, section.deck]) @ turn
            ends.append(End(n, side, who, address, origin, turn, length, section))
        yield Span(n, key, start, cursor - 1, tuple(ends))


def variants(city, active, host):
    """Include the unadorned version if a host can be replaced in place."""
    key, row = active[host]
    if len(row) not in (6, 9):
        raise ValueError(f"Vacated bridge host {host}")
    yield key, row
    old = city["instances"][host]
    original = city["block_part_ids"][old[0]]
    if key != original:
        # The sky kit swaps the mesh only, after the street fit. Other
        # branches (e.g. winter gardens) can also adjust the pose.
        yield original, (row if key.startswith("mn35_") else old)
