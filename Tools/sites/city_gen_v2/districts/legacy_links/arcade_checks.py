"""A venue must work even with its queue, staff and neighbouring booths occupied."""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from ...urban_blocks.verify.replay import REACH
from .. import aisle_clearance as ac, aisles, walkways
from . import geometry


@dataclass
class Bank:
    public: np.ndarray  # From customer back to a numbered concourse knot
    hand: np.ndarray  # Survey only. The service limit is never a walk stop.
    sides: list  # One set of candidate lanes per additional slot


def _options(p, row, raw, refs):
    """Keep both the approach and the exact original surface contact.

    A queue blocks a straight line down the middle of the booth. Bend before
    the queue, and start the separate reach test at that same signed bend.
    Only the last hand leg lies at the original service datum.
    """
    customer = p["slots"][0]
    if customer["use"] != "customer" or tuple(row[-1]) != tuple(customer["approach"]):
        raise ValueError(("Mismatched customer", p["id"]))
    for cut, tip in aisles._tips(p, row[::-1], refs):
        lane = np.vstack((tip, row[::-1][cut + 1 :]))
        a, b = lane[1:3]
        probe = np.array([b, (*a[:2], raw[-1, 2]), raw[-1]])
        sides = [list(aisles._branches(p, slot, tip)) for slot in p["slots"][1:]]
        yield Bank(lane, probe, sides)


def plan(job):
    paths = [np.asarray(walkways._points(r)) for r in job["walks"]]
    refs = Counter(tuple(k) for p, r in zip(paths, job["walks"]) if r[1] != 4 for k in p)
    queries = paths.copy()
    options = {}
    counters = dict(job["counters"])
    used = set()
    for place in job["activity"]:
        i = place["walk"]
        if place["kind"] == "counter":
            key = counters.get(i + 1)
            if (
                not key
                or not key.startswith(("tn50_", "nl41_"))
                or job["walks"][i][1] != 14
                or job["walks"][i + 1][1] != 4
                or job["labels"][i + 1] != key + " at counter"
            ):
                raise ValueError(("Unknown counter probe", place["id"]))
            options[i] = list(_options(place, paths[i], paths[i + 1], refs))
            for choice in options[i]:
                queries.extend((aisles._sweep(place["slots"][0], choice.public), choice.hand))
                for slot, lanes in zip(place["slots"][1:], choice.sides, strict=True):
                    queries.extend(aisles._sweep(slot, p) for p in lanes)
            used.update([i, i + 1])
        else:
            for j, slot in enumerate(place["slots"], i):
                if job["walks"][j][1] != 15 or tuple(paths[j][0]) != tuple(slot["approach"]):
                    raise ValueError(("Changed civic stop", place["id"]))
                queries.append(aisles._sweep(slot, paths[j]))
                used.add(j)
    core = [i for i, label in enumerate(job["labels"]) if label.startswith("arcade ")]
    if (
        used.intersection(core)
        or used.union(core) != set(range(len(paths)))
        or any(job["walks"][i][1] != 15 for i in core)
    ):
        raise ValueError(("Unclassified arcade walk", job["bid"]))
    return core, paths, options, queries


def _seat(scene, host, slot):
    """Anchor a seated torso to its own fitted cushion, clear of the backrest.

    The landmark is scaled, the resident isn't. Test the swept upper body as
    they back into the chair, then sample the actual top rather than assuming
    the new centre is still supported. Keep the original standing approach.
    """
    a = np.asarray(slot["approach"])
    f = np.asarray(slot["facing"])
    h = slot["seat_height"]
    n = np.array([f[1], -f[0], 0.0])
    for step in range(11):
        point = np.round(slot["point"] + 0.02 * step * f, 5)
        hull = np.array([a, point]) + [0.0, 0.0, h + 0.03]
        if next(ac.body_hits(scene, [hull], ac.RADIUS, 1.24, tolerance=0.0), None) is not None:
            continue
        for offset in (0.0 * f, 0.05 * f, -0.05 * f, 0.12 * n, -0.12 * n):
            d, face = scene.ray(point + offset + [0.0, 0.0, h + 0.15], np.array([0.0, 0.0, -1.0]), 0.18)
            if (
                face is None
                or abs(d - 0.15) > 0.004
                or scene.owner(face).part.plot != f"base[{host.address}]"
            ):
                break
        else:
            slot["point"] = point.tolist()
            return 20 * step
    return None


class Survey:
    def __init__(self, world, hosts, jobs, data, traffic):
        self.world = world
        self.fixtures = ac.Furnishings(world.district, jobs)
        self.stats = Counter()
        self.blocked = set()
        for host, job in zip(hosts, jobs, strict=True):
            seats = [
                (p["id"], i, u)
                for p in job["activity"]
                for i, u in enumerate(p["slots"])
                if u["use"] == "seat"
            ]
            if seats:
                scene = world.scene([np.array([u["point"], u["approach"]]) for _, _, u in seats])
                for name, i, u in seats:
                    shift = _seat(scene, host, u)
                    if shift is None:
                        self.blocked.add((name, i))
                    elif shift:
                        self.stats["seats_fitted"] += 1
                        self.stats["max_shift_mm"] = max(self.stats["max_shift_mm"], shift)
        self.people = ac.Occupants(jobs)
        # A new occupied spot must never close an already signed route.
        walks = data["walks"]
        for i in (*traffic["paths"], *traffic.get("galleries", ())):
            line = np.asarray(walkways._points(walks[i]))
            self.blocked.update((k, n) for k, n, _ in self.people.others(None, line))

    def check(self, path, place=None, number=0, key=None, pose=None):
        identity = (place["id"], number) if place else None
        service = geometry.service(key, path[-2:].ravel())
        if identity in self.blocked:
            return "unavailable position"
        if key and (path[-2, 2] != path[-1, 2] or np.linalg.norm(path[-1] - path[-2]) < 0.96):
            return "invalid final service leg"
        body = geometry.public(path, service)
        if place and place["slots"][number]["use"] == "seat":
            seat = place["slots"][number]
            sit = np.array([seat["point"], seat["approach"]])
            if self.world.occupants.intersects(sit) or any(self.people.others(identity, sit)):
                return "occupied seat"

        # Also prove the walk from the exported approach up to the standing
        # position. A seated approach deliberately ends before the cushion.
        leg = aisles._sweep(place["slots"][number], body) if place and not key else body
        if not geometry.course_ok(leg) or not geometry.course_ok(path):
            return "grade"
        if self.world.occupants.intersects(leg):
            return "reserved"
        if place:
            reason = ac.assess(self.scene, self.fixtures, self.people, identity, leg)
            if reason:
                return reason
        else:
            if any(self.people.others(identity, leg)):
                return "occupied arcade"
            if fixture := self.fixtures.obstruction(leg):
                return "fixture " + fixture
        checks = [
            geometry.Walk(0, 4 if key else 15, path, service),
            geometry.Walk(1, 15, leg[::-1], None),
        ]
        issue = geometry.measure(self.scene, checks)["failures"]
        if issue:
            return issue[0]["kind"]
        if next(geometry.grade.floor_gaps(self.scene, leg), None) is not None:
            return "support"
        if key:
            # Two identical kiosks may share one wall. Check which instance
            # serves this particular stop in addition to the runtime mesh ID.
            direction = path[-1] - path[-2]
            direction /= np.linalg.norm(direction)
            aim = path[-1] - geometry.SETBACK * direction + [0.0, 0.0, 0.70]
            _, face = self.scene.ray(aim, direction, REACH)
            if face is None or self.scene.owner(face).part.pose != tuple(pose):
                return "different worktop"
        self.stats["continuous_segments"] += len(leg) - 1
        self.stats["sweeps"] += len(leg) + len(path) - 2
        if key:
            self.stats["hands"] += 1
        return ""
