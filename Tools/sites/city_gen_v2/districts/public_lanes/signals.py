"""Cross a live service loop only on a signal which controls that lane.

SpaceStreetFlow::FTraffic::Pedestrian sees the current foot and next
knot. A centre on a painted stripe alone would miss the call button.
"""

import numpy as np
import shapely as s

from ...streets.plan import SIGNALS
from ...urban_blocks.verify.replay import RADIUS
from .. import crossings_traffic


def stripes(marks):
    for j, (x, y, z) in enumerate(SIGNALS):
        centre = x, y
        for axis in (0, 1):
            curb = 6. if j == 1 and axis == 0 else 10.
            stripe = 8.25 if j == 1 and axis == 1 else 12.25
            for p in marks:
                across = abs(p[1-axis] - centre[1-axis])
                if (abs(p[axis] - centre[axis]) < .001 and abs(across-stripe) < .001
                        and abs(p[2]-z) < 1.3):
                    yield p, j, axis, curb


def waypoints(route, controls, gates):
    goals = list(controls)
    for p, _, axis, curb in gates:
        for sign in (-1, 1):
            hold = list(p[:2])
            hold[axis] += sign * (curb+.85)
            goals.append(hold)
    return sorted(goals, key=lambda p: route.line.project(s.Point(p)))


def queues(points, gate):
    """Require a callable step on each side after grade fitting and rounding."""
    mark, j, axis, curb = gate
    middle = np.argmin(np.linalg.norm(points[:, :2]-mark[:2], axis=1))
    sides = set()
    for leg in (points[:middle+1], points[middle:][::-1]):
        for start, end in zip(leg, leg[1:]):
            dx, dy = abs(end[:2]-start[:2])
            if (0 if dx > dy else 1) != axis or max(dx, dy) < .48:
                continue
            if abs(start[2]-SIGNALS[j][2]) > 1.55 or abs(start[2]-11.5) > 1.55:
                continue
            along = start[axis]-mark[axis]
            if (curb+.21 <= abs(along) <= curb+1.56 and
                    abs(start[1-axis]-mark[1-axis]) <= 1.97 and
                    abs(end[axis]-mark[axis]) <= curb+.21):
                sides.add(np.sign(along))
                break
    return len(sides) == 2


def clear(corners, services, points, gates):
    """A light on one junction never excuses a crossing of another road.

    Keep each swept vehicle footprint intact, including turns and rear
    overhang. Subtract only the perpendicular, controlled, 2.8 m stripe
    from the foot line. All other steps must clear that complete sweep.
    """
    for gate in gates:
        if not queues(points, gate):
            return False
    path = s.LineString(points[:, :2])
    for i in sorted(corners.active.query(path, predicate='dwithin', distance=5.)):
        if i not in corners.swept:
            poses = corners.routes[i]
            corners.swept[i] = crossings_traffic._sweep(poses[:, :2], poses[:, 3:5])
        swept = corners.swept[i]
        if not swept.dwithin(path, RADIUS):
            continue
        lane = services[i]
        controlled = {stop['signal'] for stop in lane['gates']}
        test = path
        for p, j, axis, curb in gates:
            if lane['axis'] == 1-axis and j in controlled:
                size = [1.4, 1.4]
                size[axis] = curb
                test = test.difference(s.box(*np.subtract(p[:2], size), *np.add(p[:2], size)))
        if swept.dwithin(test, RADIUS):
            return False
    return True
