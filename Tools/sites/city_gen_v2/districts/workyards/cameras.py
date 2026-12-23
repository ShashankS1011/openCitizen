"""Review the new uses from their actual pedestrian approaches."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import cos, dist, radians, sin

import numpy as np

from ...urban_blocks.verify.layout import Walk
from .. import views


# Aim height, ideal stand-off and width of the first-hit test in metres.
FRAMES = {
    "ub49_drydock_rotor": ("Overhaul bay", 3.28, 11.8, 8.4),
    "ub49_awning_arbour": ("Garden café", 2.86, 12.6, 10.0),
    "ub49_drydock_vanebench": ("Vane repair", 1.26, 5.8, 4.28),
    "ub49_square_kettle": ("Under the sail", 1.23, 5.29, 3.1),
    "ub49_drydock_compressor": ("Coolant plant", 1.45, 6.27, 4.68),
}


@dataclass
class Prospect:
    key: str
    bid: int
    index: int
    name: str
    eye: object
    aim: object
    along: object
    score: float

    def note(self, shot, chapter):
        return dict(id=shot, bid=self.bid, subject=FRAMES[self.key][0], route=self.name, district=chapter)

    def camera(self, shot, chapter):
        fov = 75 if FRAMES[self.key][2] > 9.0 else 69
        return [
            shot + 1000 * (chapter - 1),
            self.bid,
            *np.round([*self.eye, *self.aim], 5),
            *([0] * 6),
            fov,
            round(float(self.eye[2] - 1.59), 5),
        ]

    def visible(self, scene):
        # The centre of a hoist or awning can be open to the sky. Test
        # across the full span as well as to the pivot.
        width = FRAMES[self.key][3]
        marks = [self.aim + self.along * d * width for d in (0.0, 0.43, -0.43)]
        mesh = scene.scene([Walk(i, 15, np.stack((self.eye, q)), None) for i, q in enumerate(marks)])
        clear = 0
        for i, q in enumerate(marks):
            ray = q - self.eye
            length = np.linalg.norm(ray)
            hit, face = mesh.ray(self.eye, ray, length)
            if face is None or hit >= length - 1.05 or mesh.owner(face).key == self.key:
                clear += 1
            elif i == 0 or hit < 1.34:
                return False
        return clear >= 2


def _spots(jobs, segments):
    for job in jobs:
        lot = job["bid"]
        samples = []
        for segment in segments:
            if segment.bid != lot:
                continue
            for a, b in zip(segment.points, segment.points[1:]):
                count = max(1, int(dist(a, b) / 0.73))
                samples.extend(
                    (np.asarray(a) + (np.asarray(b) - a) * (i + 0.5) / count, segment.name)
                    for i in range(count)
                )
        if not samples:
            continue
        eyes = np.array([p for p, _ in samples]) + [0.0, 0.0, 1.59]
        for n, (key, at) in enumerate(job["placements"]):
            if key not in FRAMES:
                continue
            x, y, z, yaw = at
            _, h, radius, _ = FRAMES[key]
            along = np.array((cos(radians(yaw)), sin(radians(yaw)), 0.0))
            front = np.array((along[1], -along[0], 0.0))
            aim = np.array((x, y, z + h))
            offset = eyes - aim
            side, reach = offset @ along, offset @ front
            distance = np.linalg.norm(offset, axis=1)
            possible = np.flatnonzero(
                (reach > 0.26 * distance)
                & (reach > 1.9)
                & (abs(eyes[:, 2] - z - 1.59) < 0.83)
                & (distance > 0.62 * radius)
                & (distance < 1.6 * radius)
            )
            loss = abs(distance - radius) + 0.57 * abs(abs(side) - 0.65 * radius)
            for i in possible[np.argsort(loss[possible])[:5]]:
                yield Prospect(key, lot, n, samples[i][1], eyes[i], aim, along, float(loss[i]))


def chapter(jobs, drawings, number):
    """If a smaller survey lacks the kit, retain its standard cameras."""
    plans = {p["bid"]: p for p in drawings}
    blocks = {job["bid"]: job for job in jobs}
    rows = [s for s in views.segments(jobs, plans) if s.group == 15 and s.name.startswith("yard ")]
    long = [s for s in rows if s.length > 14.0 and "-door" not in s.name]
    if len({seg.bid for seg in long}) < 3:
        return [], [], [], []
    choices = list(_spots(jobs, rows))
    if len({(s.bid, s.index) for s in choices}) < 13:
        return [], [], [], []
    # Test the actual walking trace in the very same build. Each clip
    # follows the street past a piece of working equipment or a counter.
    cameras, films, notes = [], [], []
    used = set()
    for key in list(FRAMES)[:3]:
        candidates = []
        for seg in long:
            if seg.bid in used:
                continue
            for q in choices:
                if q.bid != seg.bid or q.name != seg.name:
                    continue
                score = q.score + (0 if q.key == key else 16.0)
                candidates.append((score, seg, q))
        if not candidates:
            return [], [], [], []
        _, seg, q = min(candidates, key=lambda row: row[0])
        distance = dist(seg.points[0][:2], q.eye[:2])
        start = max(0.0, min(distance - 6.8, seg.length - 13.6))
        trace = seg.section(start, 13.6)
        if any(dist(a[:2], b[:2]) < 0.002 for a, b in zip(trace, trace[1:])):
            return [], [], [], []
        # Look towards the subject on approach on the busier side.
        if dist(trace[-1], q.aim) > dist(trace[0], q.aim):
            trace.reverse()
        used.add(seg.bid)
        eye = np.asarray(trace[0]) + [0.0, 0.0, 1.59]
        aim = np.asarray(trace[-1]) + [0.0, 0.0, 1.78]
        shot = 577 + len(cameras)
        ident = shot + 1000 * (number - 1)
        coords = [value for point in trace for value in point]
        films.append([ident, 8.0, *coords])
        cameras.append([ident, seg.bid, *np.round([*eye, *aim], 5), *([0] * 6), 77, trace[0][2]])
        notes.append(
            dict(id=shot, bid=seg.bid, subject=FRAMES[q.key][0] + " walk", route=seg.name, district=number)
        )
    for view, film, note in zip(cameras, films, notes, strict=True):
        bid = view[1]
        blocks[bid]["walks"].append([bid, 12, *film[2:]])
        blocks[bid]["labels"].append("film " + note["subject"])
    return cameras, films, notes, choices


def frames(scene, choices, number):
    if not choices:
        return [], []
    selected = []
    used = set()
    kinds, lots = Counter(), Counter()
    while len(selected) < 13:
        remaining = [q for q in choices if (q.bid, q.index) not in used]
        remaining.sort(key=lambda q: q.score + 1.65 * lots[q.bid] + 4.7 * kinds[q.key])
        pick = next((q for q in remaining[:32] if q.visible(scene)), remaining[0])
        used.add((pick.bid, pick.index))
        selected.append(pick)
        kinds[pick.key] += 1
        lots[pick.bid] += 1
    return (
        [q.camera(i, number) for i, q in enumerate(selected, 564)],
        [q.note(i, number) for i, q in enumerate(selected, 564)],
    )
