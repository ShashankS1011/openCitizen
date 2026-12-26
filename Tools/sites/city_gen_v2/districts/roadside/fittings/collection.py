"""Tune maintenance and the type of equipment along each signed ward."""

from __future__ import annotations

from math import dist

from ....quarters.wards import field, unit
from ....urban_blocks import kit

from . import beds, shelters
from .hardware import finish
from .beacons import beacon
from .guards import guard
from .perches import perch
from .planters import planter
from .utilities import utility


BUILDERS = {"perch": perch, "guard": guard, "planter": planter, "beacon": beacon, "utility": utility}
COVERED = {"shelter": shelters.shelter}
PREFIX = "ub49_streetlife_roadside_"


def choose(row, climate):
    x, y, _, _ = row["pose"]
    zone = row["zone"]
    wealth, wear, industry, rain = climate
    upkeep = 0.74 * wear + 0.26 * field(x, y, 57.0, "street maintenance")
    lights = zone == "neon_underworld"
    # Dominant families at ports, civic sites, homes and late-night trades.
    weights = {
        "pearl": 0.06 + 2.65 * wealth**2 * (1.0 - upkeep) + 0.54 * (zone == "capitol_civic"),
        "wharf": 0.05 + 2.1 * industry**2 + upkeep * (0.95 if not lights else 0.13),
        "garden": 0.12
        + 0.58 * rain * (1.0 - industry)
        + 1.23 * (zone in ("midtown_residential", "hillside_oldtown")),
        "dusk": 0.05 + 0.32 * upkeep + 3.24 * lights + 0.31 * (zone == "grand_starport"),
    }
    a = unit(row["bid"], row["road"], row["half"], round(x, 2), round(y, 2), "pattern") * sum(
        weights.values()
    )
    for kind, w in weights.items():
        a -= w
        if a <= 0.0:
            return kind
    raise ValueError("Invalid street finish distribution")


def compose(layout, rows, nursery):
    wards = {r[0]: r[1:5] for r in layout["wards"]}
    bounds = beds.measured(nursery) if any(r["role"] == "planter" for r in rows) else {}
    parts = {}
    placements = []
    report = []
    for r in rows:
        role = r["role"]
        if role not in BUILDERS and role not in COVERED:
            raise ValueError(("Unknown street fitting", role))
        kind = choose(r, wards[r["bid"]])
        # Match the finish across both pieces of a split guard.
        if (
            report
            and role == report[-1]["role"] == "guard"
            and dist(r["pose"][:2], report[-1]["pose"][:2]) < 1.60
        ):
            kind = report[-1]["finish"]
        name = PREFIX + role + "_" + kind
        parts[name] = (role, kind)
        report.append(dict(r, finish=kind, first=len(placements)))
        placements.append([name, r["pose"]])
        if role == "planter":
            placements.extend(beds.pair(r, kind, bounds))
    return parts, placements, report


def export(folder, parts):
    for name, (role, kind) in sorted(parts.items()):
        m = kit.studio()
        builder = COVERED[role] if role in COVERED else BUILDERS[role]
        builder(m, finish(m, kind))
        record = kit.export(m, name, folder)
        for key in ("", "collision_"):
            lo, hi = record[key + "bounds_min"], record[key + "bounds_max"]
            if role in COVERED:
                # The entire underside must stay above the walk. Its triangles
                # were checked against both surveyed prisms by the builder.
                if not (-0.14 <= lo[2] < -0.131 and 3.2 < hi[2] <= shelters.WING[5]):
                    raise ValueError(("Incomplete roadside shelter", name, lo, hi))
                continue
            if not (
                -0.70 <= lo[0] <= hi[0] <= 0.70
                and -0.275 <= lo[1] <= hi[1] <= 0.275
                and -0.14 <= lo[2] < -0.131
                and 0.4 < hi[2] <= 2.10
            ):
                raise ValueError(("Fixture outside verified envelope", name, lo, hi))
        if m.lights or not record["collision_triangles"]:
            raise ValueError(("Unexpected roadside trigger", name))
        yield record
