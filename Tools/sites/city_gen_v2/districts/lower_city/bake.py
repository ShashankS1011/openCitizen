"""Merge the measured retaining line per street corner. Interior stock and
customers stay at local coordinates so support, lighting and route verification
use exactly the same transform as the ground cut.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import hypot

from ...quarters.publish import packed
from ...urban_blocks import kit
from . import addresses, cabinets, operators, furnish, runs, shelving, stalls

PREFIX = "ub49_vault_"
STREET = "ub49_vault_run_"


@dataclass(frozen=True)
class Frontage:
    owner: int
    x: float
    y: float
    z: float
    key: str
    rows: tuple

    def model(self):
        m = kit.studio()
        for q, v in self.rows:
            a = q.axis
            if v is None:
                q.draw(m.moved(a.x - self.x, a.y - self.y, q.span.z - self.z, a.angle))
            else:
                furnish.build(
                    m.moved(a.x - self.x, a.y - self.y, q.z - self.z, a.angle), q, v
                )
        return m

    def placements(self):
        yield [self.key, [self.x, self.y, self.z, 0.0]]
        for q, v in self.rows:
            if v is None:
                continue
            for name, (x, y, z, yaw) in furnish.fixtures(q, v):
                yield [name, [*q.xy(x, y, z), q.axis.angle + yaw]]


def _partition(bid, rows):
    # Small enough to stream and relight a corner, large enough that the
    # bay dividers are not separate actors. Never make a whole borough one mesh.
    groups = []
    for q, v in sorted(rows, key=lambda r: (r[0].span.edge, r[0].a)):
        X, Y = q.axis.x, q.axis.y
        for x, y, units in groups:
            if len(units) < 22 and hypot(x - X, y - Y) < 37.0:
                units.append((q, v))
                break
        else:
            groups.append((X, Y, [(q, v)]))
    for i, (_, _, units) in enumerate(groups):

        def average(seq):
            return round(sum(seq) / len(units), 4)

        yield Frontage(
            bid,
            average(q.axis.x for q, v in units),
            average(q.axis.y for q, v in units),
            average(q.span.z for q, v in units),
            f"{STREET}{bid}_{i}",
            tuple(units),
        )


def designs():
    fronts, houses = addresses.site_plan()
    offers = tuple(operators.lets(houses))
    assembled = defaultdict(list)
    for h, v in offers:
        assembled[h.span.bid].append((h, v))
    for p in runs.remnants(fronts, houses):
        assembled[p.span.bid].append((p, None))
    return tuple(
        street
        for bid, rows in sorted(assembled.items())
        for street in _partition(bid, rows)
    )


def stock(name):
    m = kit.studio()
    if (
        name.startswith(cabinets.PREFIX)
        and name.removeprefix(cabinets.PREFIX) in stalls.DESKS
    ):
        cabinets.casework(m, name.removeprefix(cabinets.PREFIX))
    elif name.startswith(shelving.PREFIX):
        shelving.casework(m, name.removeprefix(shelving.PREFIX))
    elif (
        name.startswith(stalls.PREFIX)
        and name.removeprefix(stalls.PREFIX) in stalls.DESKS
    ):
        stalls.draw(m, name.removeprefix(stalls.PREFIX))
    else:
        raise ValueError(("Unknown fixture", name))
    return m


def assemble(folder, streets=None):
    if streets is None:
        streets = designs()
    records = []
    poses = []
    entries = []
    offices = Counter()
    panels = Counter()
    for run in streets:
        assets = list(run.placements())
        records.append(kit.export(run.model(), run.key, folder))
        poses.extend(assets)
        for h, v in run.rows:
            if v is None:
                panels[h.style] += 1
                continue
            offices[v.trade] += 1
            entries.append(
                dict(
                    bid=run.owner,
                    edge=h.span.edge,
                    x=h.centre,
                    width=h.width,
                    id=run.key,
                    location=h.xy(0.0, 0.0),
                    use=v.trade,
                    depth=h.depth,
                    top=h.head,
                    loft=h.loft,
                    yaw=h.axis.angle,
                )
            )
    for name in sorted({k for k, _ in poses if not k.startswith(STREET)}):
        records.append(kit.export(stock(name), name, folder))
    assert all(r["collision_triangles"] > 0 for r in records)
    doors = sum(offices.values())
    summary = dict(
        houses=doors,
        lofts=sum(h["loft"] for h in entries),
        worktops=dict(offices),
        panels=dict(panels),
        fronts=sum(panels.values()),
        area=round(sum(p["width"] * p["depth"] for p in entries), 1),
        lots=len({r.owner for r in streets}),
        counts=len(records),
        pieces=len(poses),
        triangles=sum(r["triangles"] for r in records),
        physics=sum(r["collision_triangles"] for r in records),
        lights=sum(len(r["lights"]) for r in records),
    )
    return records, poses, dict(summary=summary, units=entries)


def extend(district, parts, poses):
    fresh, assets, report = assemble(district.work / "meridian_works")
    parts.extend(fresh)
    poses.extend(assets)
    (district.work / "lower_streets.json").write_bytes(packed(report))
    print("Lower streets", report["summary"], flush=True)
