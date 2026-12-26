"""Locate and check seats on the exported bench slats and real tea upholstery."""

from __future__ import annotations

from dataclasses import dataclass
from math import copysign

import numpy as np

from ...urban_blocks.verify.geometry import Triangles, body_hits, matrix, rounded
from .. import aisle_clearance as ac
from .seat_links import PADS, SEAT

DOWN = np.array((0.0, 0.0, -1.0))
# Five rays span the person's support. Gaps between the six wooden slats
# and the two end armrests leave only a few suitable longitudinal positions.
PATCH = np.array(
    [[0.0, 0.0, 0.0], [-0.12, 0.0, 0.0], [0.12, 0.0, 0.0], [0.0, 0.05, 0.0], [0.0, -0.05, 0.0]]
)
# The actual tea fabric crowns 4 cm above its simpler solid underneath.
BACKING = 0.044
# SpaceQuarterPatrons places the hip 25 mm above the measured surface.
HIP = 0.025


def solve(key, visual, proxy):
    """Fit contact height from the render GLB. Require independent support."""
    for x, y in PADS[key]:
        point = np.array((x, y, 0.0))
        top = []
        for pos in PATCH + point + [0.0, 0.0, 0.665]:
            shown, face = visual.ray(pos, DOWN, 0.23)
            backing, body = proxy.ray(pos, DOWN, 0.23)
            if face is None or body is None or abs(shown - backing) > BACKING:
                raise ValueError(("Unbacked verge cushion", key, x, y))
            top.append(0.665 - shown)
        if max(top) - min(top) > 0.006:
            raise ValueError(("Uneven verge cushion", key, x, y))
        # SpaceBenchWorld checks the hip in the standing pose frame.
        if not 0.34 < top[0] + HIP < 0.58:
            raise ValueError(("Invalid seated height", key, x, y))
        yield x, y, round(top[0], 5)


def fit(district, keys):
    def mesh(file):
        surface = Triangles()
        surface.index_faces(district.assets.triangles(file))
        return surface

    return {
        key: tuple(solve(key, mesh(district.assets.files[key]), mesh(district.files[key])))
        for key in sorted(keys)
    }


@dataclass
class Seat:
    slot: dict
    lane: np.ndarray
    body: np.ndarray


def make(front, anchor):
    x, y, height = anchor
    # Face out along the bench curvature, or slightly towards the shared tea table.
    aim = x * 0.089 if front.asset == SEAT else -copysign(0.22, x)
    direction = np.array((aim, -1.0, 0.0))
    direction /= np.linalg.norm(direction)
    facing = direction @ matrix(front.pose[3])
    # Stay on the rise animation axis. A straight-out world offset on
    # these curved seats exceeds SpaceBenchFeet's 5 cm lateral allowance.
    u, v, _ = np.array((x, y, 0.0)) + direction * (0.80 if front.asset == SEAT else 0.92)
    foot = front.place(u, v)
    point = front.place(x, y)
    slot = dict(
        use="seat",
        point=rounded(point),
        approach=rounded(foot),
        seat_height=height,
        facing=np.round(facing, 6).tolist(),
    )
    lane = np.array(
        [foot, front.at(u), front.centre] if abs(front.meeting - u) > 0.01 else [foot, front.centre]
    )
    return Seat(slot, lane, np.array([foot, point]))


def arrivals(front, anchor):
    seat = make(front, anchor)
    yield seat
    if len(seat.lane) > 2:
        # At a kerb the square turn can lose supporting floor, while the
        # inside diagonal remains a full-radius walk on the deck.
        yield Seat(seat.slot, seat.lane[[0, -1]], seat.body)


def test(scene, fixtures, occupants, front, seat, index):
    """Check the seated torso and backing motion as well as the standing lane."""
    identity = (front.uid, index)
    reason = ac.assess(scene, fixtures, occupants, identity, seat.lane)
    if reason:
        return reason
    if next(occupants.others(identity, seat.body), None):
        return "occupied seating"
    h = seat.slot["seat_height"]
    for p in PATCH @ matrix(front.pose[3]) + seat.body[-1] + [0.0, 0.0, h + 0.12]:
        d, face = scene.ray(p, DOWN, 0.18)
        if face is None or abs(d - 0.12) > BACKING or scene.owner(face).key != front.asset:
            return "seat support"
        if tuple(scene.owner(face).part.pose) != front.pose:
            return "wrong support"
    # Check both resting soles using RestL and RestR in SpaceBenchFeet.
    # The standing route stops in front of the bench, so its ordinary
    # full-height sweep never tests the ground underneath the seated feet.
    facing = np.asarray(seat.slot["facing"])
    side = np.array([-facing[1], facing[0], 0.0])
    feet = np.array([seat.body[-1] + 0.536 * facing + t * side for t in (-0.164, 0.164)])
    for sole in feet:
        d, face = scene.ray(sole + [0.0, 0.0, 0.16], DOWN, 0.25)
        if face is None or abs(d - 0.16) > 0.041:
            return "unsupported boot"
    if (
        next(body_hits(scene, [feet + [0.0, 0.0, ac.SHOE]], 0.088, 0.416, tolerance=0.0), None)
        is not None
    ):
        return "lower leg"
    upper = seat.body + [0.0, 0.0, h + HIP]
    if next(body_hits(scene, [upper], ac.RADIUS, 1.24, tolerance=0.0), None) is not None:
        return "seated torso"
    if key := fixtures.obstruction(upper, shoe=0.0, height=1.24):
        return "seated art " + key
    return ""
