"""Append certified tower interiors after the publicly connected exterior replay.

This does not instantiate a second shop, create a new live street portal or
insert a hand probe into the public graph. Existing node and venue IDs stay put.
"""

from collections import Counter, defaultdict

from .. import podia
from . import arcade_checks, geometry, live, verify


def _entrances(data, traffic):
    live_nodes = live.quarter_nodes(data)
    result = defaultdict(set)
    for name, cut in (("gates", slice(-3, None)), ("retained", slice(2, 5))):
        for i in traffic[name]:
            row = data["walks"][i]
            point = tuple(row[cut])
            if point in live_nodes:
                result[row[0]].add(point)
    return result


def _check_layout(data, district, hosts, jobs, *, landmarks=()):
    existing = {p["id"] for p in data["activity"]["places"]}
    if any(p["id"] in existing for j in jobs for p in j["activity"]):
        raise ValueError("Duplicate tower activity")
    keys = data["block_part_ids"]
    actual = Counter((keys[r[0]], tuple(r[2:])) for r in data["instances"])
    expected = Counter((k, tuple(p)) for j in jobs for k, p in j["placements"])
    if missing := expected - actual:
        raise ValueError(("Missing fitted lease", next(iter(missing))))
    poses = {f"base[{h.address}]": h for h in hosts}
    if landmarks:
        if len(poses) != len(hosts) or not {h.bid for h in hosts} <= set(landmarks) <= set(data["sections"]):
            raise ValueError("Expected distinct original landmark towers")
    elif len(poses) != len(hosts) or any(h.bid in data["sections"] for h in hosts):
        raise ValueError("Expected distinct outer towers only")
    for role, (k, row) in zip(district.roles, district.rows, strict=True):
        if role in poses:
            host = poses.pop(role)
            if k != host.key or tuple(row[2:]) != tuple(host.pose):
                raise ValueError(("Changed host pose", role))
    if poses:
        raise ValueError(("Missing arcade shell", next(iter(poses))))


class _Append:
    def __init__(self, data, traffic, survey):
        self.data, self.traffic, self.survey = data, traffic, survey
        self.walks, self.counters, self.places = [], [], []
        self.tags = {tag: [] for tag in ("paths", "doors", "stops")}
        self.labels, self.held = [], []
        self.uses = Counter()

    def add(self, group, path, label, *, stop=False, key=None):
        i = len(self.data["walks"]) + len(self.walks)
        self.walks.append([self.host.bid, group, *path.ravel().tolist()])
        self.labels.append([i, self.host.address, label])
        if key is not None:
            self.counters.append([i, key])
        else:
            self.tags["paths"].append(i)
            if group == 14:
                self.tags["doors"].append(i)
            elif stop:
                self.tags["stops"].append(i)
        return i

    def hold(self, place, index, reason):
        self.held.append([place["id"], index, place["slots"][index]["use"], reason])

    def counter(self, place, options, key, pose, labels):
        i = place["walk"]
        slots = place["slots"]
        reason = "no customer lane"
        for choice in options:
            if not self.connected.rooted(choice.public[-1]):
                reason = "no signed door"
                continue
            reason = self.survey.check(choice.public, place) or self.survey.check(
                choice.hand, place, key=key, pose=pose
            )
            if reason:
                continue
            meet = self.add(14, choice.public[::-1], labels[i])
            self.add(4, choice.hand, labels[i + 1], key=key)
            approved = [slots[0]]
            knots = set(map(tuple, choice.public))
            for n, lanes in enumerate(choice.sides, 1):
                pending = "no aisle"
                for lane in lanes:
                    if tuple(lane[-1]) not in knots:
                        continue
                    pending = self.survey.check(lane, place, n)
                    if not pending:
                        self.add(15, lane, f"aisle {place['id']} {n}")
                        approved.append(slots[n])
                        break
                else:
                    self.hold(place, n, pending)
            self.places.append(dict(place, walk=meet, slots=approved))
            self.uses.update(s["use"] for s in approved)
            return
        for n in range(len(slots)):
            self.hold(place, n, reason if not n else "customer lane withheld")

    def civic(self, place, paths, labels):
        approved = []
        for n, slot in enumerate(place["slots"]):
            i = place["walk"] + n
            reason = (
                self.survey.check(paths[i], place, n)
                if self.connected.rooted(paths[i][-1])
                else "no signed aisle"
            )
            if reason:
                self.hold(place, n, reason)
                continue
            index = self.add(15, paths[i], labels[i], stop=not approved)
            if not approved:
                meet = index
            approved.append(slot)
        if approved:
            self.places.append(dict(place, walk=meet, slots=approved))
            self.uses.update(s["use"] for s in approved)

    def tower(self, host, job, starts):
        self.host = host
        core, paths, options, queries = arcade_checks.plan(job)
        self.survey.scene = self.survey.world.scene(queries)
        self.connected = live.Forest()
        for p in starts:
            self.connected.add(None, p)
        base = {}
        labels = job["labels"]
        for i in core:
            base[i] = self.survey.check(paths[i])
            if not base[i]:
                self.connected.path(paths[i])
        for i in core:
            if base[i] or not self.connected.rooted(paths[i][0]):
                self.held.append([host.address, i, labels[i], base[i] or "no signed entrance"])
            else:
                self.add(15, paths[i], labels[i])
        keys = dict(job["counters"])
        tenants = [(k, pose) for k, pose in job["placements"] if k in keys.values()]
        if [k for k, _ in tenants] != list(keys.values()):
            raise ValueError(("Tenant order differs from probe order", host.address))
        matches = dict(zip(keys, tenants, strict=True))
        for p in job["activity"]:
            i = p["walk"]
            if i in options:
                self.counter(p, options[i], *matches[i + 1], labels)
            else:
                self.civic(p, paths, labels)

    def commit(self):
        data, traffic = self.data, self.traffic
        if not self.walks:
            return
        activity = data["activity"]
        places = [*activity["places"], *self.places]
        if activity["version"] != 1 or len({p["id"] for p in places}) != len(places):
            raise ValueError("Incompatible or duplicate arcade activity")
        prospective = dict(
            data,
            walks=data["walks"] + self.walks,
            counters=data["counters"] + self.counters,
            activity=dict(activity, places=places),
        )
        routes = {**traffic, **{k: traffic[k] + v for k, v in self.tags.items()}}
        network = verify.graph(prospective, routes)
        previous = data["walkways"]
        if (
            network["points"][: len(previous["points"])] != previous["points"]
            or network["portals"] != previous["portals"]
        ):
            raise ValueError("Changed a previously issued node or portal")
        network["approaches"] = previous["approaches"]
        prospective["walkways"] = network
        nodes = live.quarter_nodes(prospective)
        for place in self.places:
            row = prospective["walks"][place["walk"]]
            meeting = tuple(row[-3:] if row[1] == 14 else row[2:5])
            if (
                row[0] != place["block"]
                or meeting not in nodes
                or any(tuple(u["approach"]) not in nodes for u in place["slots"])
            ):
                raise ValueError(("Unnumbered arcade activity", place["id"]))
        data.update(prospective)
        traffic.update(routes)


def install(data, traffic, towers, *, folders=(), landmarks=()):
    """Append measured local routes in one transaction. Return a QA sidecar."""
    hosts = list(towers)
    if not hosts:
        return dict(summary={}, labels=[], held=[])
    entrances = _entrances(data, traffic)
    jobs = [podia.branches(h) for h in hosts]
    world = geometry.Geometry(data, folders)
    _check_layout(data, world.district, hosts, jobs, landmarks=landmarks)
    survey = arcade_checks.Survey(world, hosts, jobs, data, traffic)
    result = _Append(data, traffic, survey)
    for host, job in zip(hosts, jobs, strict=True):
        starts = entrances[host.bid].intersection(host.xyz(*p) for p in host.portals())
        result.tower(host, job, starts)
    world.check()
    result.commit()
    summary = dict(
        hosts=len({a for _, a, _ in result.labels}),
        walks=len(result.walks),
        counters=len(result.counters),
        places=len(result.places),
        slots=dict(result.uses),
        **survey.stats,
    )
    return dict(summary=summary, labels=result.labels, held=result.held)
