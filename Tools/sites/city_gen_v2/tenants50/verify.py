"""Check the exported shops, never construction helper placeholders.

Route tests are local in metres and run over visual and collision geometry.
Street and building placement checks still belong to the city planner.
"""

from __future__ import annotations

import argparse
from collections import Counter
import gc
import json
from pathlib import Path

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.unreal import import_meridian_night_lane as original, import_meridian_tenants as editor
from Tools.world.orbital_decks.clearance import intersects
from ..nightlane import catalogue as nl
from ..nightlane import verify as survey
from . import catalogue as cat


STOCK = original.SOURCE
# Aisle Y, usable width looking across the room, and inside X of the
# inspection stop. X is mirrored with the actual entrance hand.
BROWSE = {
    "oven": (1.576, 0.936, -0.219),
    "cast": (1.61, 0.968, -0.171),
    "dive": (2.04, 1.618, 2.671),
    "chandler": (2.313, 2.064, 2.548),
}


def visit(t, spec, units=cat.UNITS):
    """Prove the prescribed door reaches a real counter and a staff stance."""
    key = spec["id"]
    name = key.removeprefix(cat.PREFIX)
    w, d, x, width, reach = units[name]
    body = survey.near(t, [-w * 0.5, -0.2, 0.0], [w * 0.5, d + 0.02, 2.529])
    a, b = np.array([x - width * 0.396, -0.188, 0.065]), np.array([x + width * 0.396, 0.044, 2.171])
    survey.require(not intersects(body, a, b), "sill obstructed", key)
    # Directly test the visitor stop against the physical till and the wall
    # behind the clerk. A sold-out kiosk or sealed facade cannot pass.
    start = reach + 0.043 + {4: 0.264, 6: 0.302, 8: 0.421}[w]
    survey.require(
        not intersects(body, np.array([x - 0.296, start, 0.061]), np.array([x + 0.296, start + 0.6, 2.014])),
        "staff envelope obstructed",
        key,
    )
    for offset in (-0.21, 0.0, 0.21):
        x1 = x + offset
        for shelf in (0.372, 0.824, 0.966):
            survey.require(
                survey.ray_hit(body, np.array([x1, reach - 0.026, shelf]), [0.0, 0.149, 0.0]),
                "counter missing at approach",
                key,
            )
        survey.require(
            survey.ray_hit(body, np.array([x1, start + 0.29, 0.067]), [0.0, 0.0, -0.054]),
            "staff floor missing",
            key,
        )
        pos = np.array([x1, reach - 0.483, 1.658])
        aim = np.array([x, start + 0.316, 1.62]) - pos
        survey.require(not survey.ray_hit(body, pos, aim), "staff eye line blocked", key)
    # Survey an actual solid wall behind the service pocket, never a second
    # portal closed only by an adjacent building.
    for x1 in np.linspace(-w * 0.443, w * 0.443, 9):
        for z in (0.213, 1.239, 2.267):
            survey.require(
                survey.ray_hit(body, np.array([x1, d + 0.024, z]), [0.0, -0.193, 0.0]),
                "open service spine",
                key,
            )
    if name not in BROWSE:
        return 0.0
    y, breadth, last = BROWSE[name]
    end = last if x < 0 else -last
    lo = np.array([min(x, end), y - 0.5 * breadth, 0.062])
    hi = np.array([max(x, end), y + 0.5 * breadth, 2.031])
    survey.require(not intersects(body, lo, hi), "side aisle obstructed", key)
    for x1 in np.linspace(x, end, 9):
        for dy in (-0.397, 0.0, 0.397):
            survey.require(
                survey.ray_hit(body, np.array([x1, y + breadth * dy, 0.069]), [0.0, 0.0, -0.055]),
                "side aisle floor missing",
                key,
            )
    return abs(end - x)


def stack(t, spec, folder, solid):
    """Verify every fitted upper family at this exact floor-to-floor height."""
    count = 0
    seat = t[t[:, :, 2].max(axis=1) > cat.ROOF - 0.031] - [0.0, 0.0, cat.ROOF]
    for entry in nl.stories():
        if (
            entry["family"] not in {"upper", "roof"}
            or entry["width_m"] != spec["width_m"]
            or entry["depth_m"] > spec["depth_m"]
        ):
            continue
        q = survey.faces(folder, entry["id"], solid)
        feet = q[q[:, :, 2].min(axis=1) < 0.002]
        survey.require(survey.meets(feet, seat), "unsupported " + entry["id"], spec["id"])
        count += 1
    return count


def check(directory, record, stock, *, full=True, inventory=editor.ENTRIES, units=cat.UNITS):
    k = record["id"]
    spec = inventory[k]
    results = Counter()
    for solid in (False, True):
        t = survey.faces(directory, k, solid)
        survey.geometry(t, spec, k, solid)
        survey.support(t, spec, k)
        prefix = "body" if solid else "visual"
        results[prefix + "_triangles"] += len(t)
        results[prefix + "_routes"] += survey.access(t, spec, k)
        if spec["doors"]:
            extra = visit(t, spec, units)
            results[prefix + "_side_aisles"] += int(extra > 0.0)
            results[prefix + "_counters"] += 1
        if full:
            results[prefix + "_stacks"] += stack(t, spec, stock, solid)
        if not solid:
            for field, exact in (("bounds_min", t.min((0, 1))), ("bounds_max", t.max((0, 1)))):
                survey.require(np.allclose(exact, record[field], atol=9.0e-7), "invalid " + field, k)
            results["lamps"] += survey.lights(t, record)
            if full:
                survey.require(survey.connected(t), "loose or buried geometry", k)
                results["connected_shops"] += 1
                results["awnings"] += survey.fittings(stock, spec, t)
    for report in measure(directory / (k + ".glb")).values():
        bad = {a: n for a, n in report.items() if a not in ("area_m2", "triangles") and n}
        survey.require(not bad, "texture projection regression " + str(bad), k)
        results.update(report)
    return results


def audit(directory=editor.SOURCE, stock=STOCK, *, full=True):
    total = Counter()
    for record in editor.validate(directory):
        total.update(check(directory, record, stock, full=full))
        gc.collect()
    return dict(total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=editor.SOURCE)
    parser.add_argument("--stock", type=Path, default=STOCK)
    parser.add_argument("--quick", action="store_true", help="Skip mesh contact and original fitting checks")
    args = parser.parse_args()
    print(json.dumps(audit(args.source, args.stock, full=not args.quick), indent=2))
