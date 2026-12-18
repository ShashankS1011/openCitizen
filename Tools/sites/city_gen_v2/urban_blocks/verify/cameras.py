"""Static exposures and camera walks, independent of the frame sampling rate."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import numpy as np

from .layout import numbers
from .visual import eye_clearance

# Match SpaceQuarterSurvey::View and WalkFor on the full signed document.
SUITES = {113: (540, 549), 701: (552, 561)}
FILMS = {key: bid for bid, (_, first) in SUITES.items() for key in range(first, first + 3)}


@dataclass(frozen=True)
class Camera:
    """Local eye positions, plus a fixed target or a duration for a walking shot."""

    name: str
    eyes: tuple
    target: tuple | None = None
    seconds: float = 0.0
    fov: float = 75.0

    def array(self):
        p = np.asarray(self.eyes, dtype=float)
        if p.ndim != 2 or p.shape[1] != 3 or not len(p) or not np.isfinite(p).all():
            raise ValueError(f"Invalid camera positions for {self.name}")
        if not math.isfinite(self.seconds) or self.seconds < 0.0:
            raise ValueError(f"Invalid camera duration for {self.name}")
        if not 0.0 < self.fov < 180.0:
            raise ValueError(f"Invalid camera field of view for {self.name}")
        if self.seconds:
            if (
                self.seconds <= 0.8
                or len(p) < 2
                or np.any(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1) < 0.001)
            ):
                raise ValueError(f"Invalid walking path for {self.name}")
        if self.target is not None:
            target = np.asarray(self.target, dtype=float)
            if (
                target.shape != (3,)
                or not np.isfinite(target).all()
                or math.dist(target, p[0]) < 0.001
            ):
                raise ValueError(f"Invalid target for {self.name}")
        return p


def exposures(scene, data):
    surveyed = {}
    for row in data.get("survey", ()):
        if (
            not numbers(row, 16)
            or len(row) != 16
            or type(row[0]) is not int
            or type(row[1]) is not int
            or row[0] in surveyed
            or not 0.0 < row[-2] < 180.0
        ):
            raise ValueError(f"Malformed or repeated survey shot {row}")
        surveyed[row[0]] = row
    walks = {}
    grouped = Counter(
        tuple(q[2:]) for q in data.get("walks", ()) if tuple(q[:2]) == (scene.block, 12)
    )
    for row in data.get("survey_walks", ()):
        if (
            not numbers(row, 8)
            or (len(row) - 2) % 3
            or type(row[0]) is not int
            or row[0] not in surveyed
            or row[0] in walks
        ):
            raise ValueError(f"Malformed or repeated camera walk {row}")
        walks[row[0]] = row
    if data.get("schema") == "meridian_quarters_v1" and scene.block in SUITES:
        start, first = SUITES[scene.block]
        if (
            len(walks) not in (3, 6)
            or any(FILMS.get(i) != surveyed[i][1] or row[1] != 20.0 for i, row in walks.items())
            or any(i not in walks for i in range(first, first + 3))
            or any(
                i not in surveyed or surveyed[i][1] != scene.block for i in range(start, first + 3)
            )
        ):
            raise ValueError(f"Incomplete camera suite for block {scene.block}")
    actual = Counter()
    for shot, row in surveyed.items():
        if row[1] != scene.block:
            continue
        eye = scene.frame.local(row[2:5])
        if shot in walks:
            _, seconds, *xyz = walks[shot]
            if seconds <= 0.8 or (shot in FILMS and seconds != 20.0):
                raise ValueError(f"Invalid camera duration for shot {shot}")
            eyes = scene.frame.local(np.reshape(xyz, (-1, 3))) + [0.0, 0.0, 1.64]
            if math.dist(eye, eyes[0]) > 0.05:
                raise ValueError(f"Still and walking start differ for shot {shot}")
            actual[tuple(xyz)] += 1
            yield Camera(str(shot), tuple(map(tuple, eyes)), seconds=seconds, fov=row[-2])
        else:
            if shot in FILMS:
                raise ValueError(f"Missing camera walk for shot {shot}")
            target = tuple(map(float, scene.frame.local(row[5:8])))
            eyes = (tuple(eye),)
            # The original moving surveys extend a short way off each end
            # of the timeline during warmup and capture. Include both limits.
            if shot < 540 and any(row[8:11]):
                edge = 0.31 / (2.0 * 3.85)
                delta = np.asarray(row[8:11]) @ scene.frame.rotation.T
                eyes = (tuple(eye - edge * delta), tuple(eye), tuple(eye + (1.0 + edge) * delta))
            yield Camera(str(shot), eyes, target, fov=row[-2])
    if grouped != actual:
        raise ValueError("Camera floor paths differ from group 12 collision sweeps")


def walk_lens(p, seconds):
    """Reconstruct the C++ arc-length clock and gaze at 10 Hz for sightline diagnostics."""
    t = np.linspace(0.0, seconds, math.ceil(10.0 * seconds) + 1)
    delta = np.diff(p, axis=0)
    levels = np.r_[0.0, np.cumsum(np.linalg.norm(delta, axis=1))]
    first = np.minimum(t, 0.4)
    last = np.maximum(t - seconds + 0.4, 0.0)
    mid = np.clip(t - 0.4, 0.0, seconds - 0.8)
    dist = (first**2 / 0.8 + mid + last - last**2 / 0.8) * levels[-1] / (seconds - 0.4)
    eye = np.column_stack([np.interp(dist, levels, axis) for axis in p.T])
    pitch = np.rad2deg(np.arctan2(delta[:, 2], np.linalg.norm(delta[:, :2], axis=1)))
    yaw = np.rad2deg(np.unwrap(np.arctan2(delta[:, 1], delta[:, 0])))

    def aim(values, lead, lag):
        x = np.clip((dist[:, None] - levels[1:-1] + lead) / (lead + lag), 0.0, 1.0)
        return values[0] + (x * x * (3.0 - 2.0 * x)) @ np.diff(values)

    turn = np.deg2rad(aim(yaw, 1.7, 1.1))
    incline = np.deg2rad(np.clip(0.57 * aim(pitch, 2.0, 1.3) - 2.0, -22.0, 18.0))
    direction = np.column_stack((np.cos(turn), np.sin(turn), np.tan(incline)))
    return eye, direction


def camera_check(scene, shots, *, clearance=0.15, envelope=1.75):
    """Intersect every eye-path segment with nearby visible source triangles.

    Forward rays on collision proxies are diagnostic. A nearby display object
    can be intentional. Only an actual violation of eye clearance fails.
    """
    if not math.isfinite(envelope) or not 0.0 < clearance <= envelope:
        raise ValueError("Invalid camera clearance")
    results = {}
    segments = []
    labels = []
    for lens in shots:
        if lens.name in results:
            raise ValueError("Duplicate camera name " + str(lens.name))
        p = lens.array()
        for j in range(max(1, len(p) - 1)):
            segments.append((p[j], p[min(j + 1, len(p) - 1)]))
            labels.append((lens.name, j))
        length = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
        row = dict(length_m=length, seconds=lens.seconds)
        results[lens.name] = row
        if lens.seconds:
            eye, aim = walk_lens(p, lens.seconds)
            row["speed_mps"] = length / (lens.seconds - 0.4)
            limit = 5.0
        elif lens.target is not None:
            eye = p[1:2] if len(p) == 3 else p[:1]
            aim = np.asarray(lens.target) - eye
            limit = 350.0
        else:
            continue
        nearest = {}
        for origin, axis in zip(eye, aim):
            distance, face = scene.ray(origin, axis, limit)
            if face is not None and distance < nearest.get("distance_m", math.inf):
                nearest = dict(distance_m=distance, owner=scene.who(face))
        row["proxy_center_ray"] = nearest or {"clear_to_m": limit}
    if not segments:
        raise ValueError("No camera paths selected")
    closest, cost = eye_clearance(scene, segments, labels, envelope)
    failures = []
    for name, row in results.items():
        row["nearest_visual"] = closest.get(name, {"clear_to_m": envelope})
        if name in closest and closest[name]["distance_m"] < clearance:
            failures.append(dict(kind="camera", label=name, **closest[name]))
    return dict(
        clearance_m=clearance, search_m=envelope, checked=cost, views=results, failures=failures
    )
