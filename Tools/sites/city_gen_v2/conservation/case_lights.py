"""Generate an A/B fixture survey from the shipping streets + finishes manifests.

  python3 Tools/sites/city_gen_v2/conservation/case_lights.py --output-dir <review> --expanded

This never edits the input manifests. Package just the small meridian_next_case_lights_v1.json
alongside them for the -CityCaseLights trial. The expanded A/B copies are for comparison only.
"""
from __future__ import annotations
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path

HOSTS = ("meridian_next_streets_v1.json", "meridian_next_finishes_v1.json")
TRIAL = "meridian_next_case_lights_v1.json"
SITE = "meridian_next_v2"


def frame(host, part):
    ident = host["block_part_ids"].index(part)
    rows = [r for r in host["instances"] if r[0] == ident]
    if len(rows) != 1 or len(rows[0]) != 6:
        raise ValueError(f"{part} must be unique")
    x, y, z, yaw = rows[0][2:]
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def transform(q, direction=False):
        pos = (c*q[0]-s*q[1], s*q[0]+c*q[1], q[2])
        return [round(a if direction else a+b, 7) for a, b in zip(pos, (x, y, z))]
    return transform


def design(streets):
    """(host, fixture frame, old source, old width, new source, target, lm, size, range).
    Use measured offsets on three existing modules, including the rotated mail hall.
    """
    cart = frame(streets, "sl01_barrow")
    hall = frame(streets, "sl01_library")
    post = frame(streets, "sl01_letter")
    # An emitter under the front valance shines onto the book spines.
    # The original bulb was almost in the same plane as the lower shelf.
    yield 0, cart, (.221, -.422, 2.056), 0., (0., -.916, 2.309), (0., -.262, 1.263), 3480, (3.045, .057), 2.51

    # Named stacks. Keep the drop within 4 cm of the fitted head strip.
    for y in (-1.741, 1.653, 8.067):
        yield 0, hall, (-13.188, y, 3.694), 2.912, (-13.154, y, 3.662), (-13.33, y, 2.41), 2070, None, 3.187
    for x in (-6.311, -2.873, 1.796):
        yield 0, hall, (x, 11.287, 3.694), 2.912, (x, 11.253, 3.662), (x, 11.429, 2.41), 2070, None, 3.187
    # Three case hoods over the upper aisle. Incline the diffuser toward
    # the books while keeping the elevated edge clear of the hood itself.
    for x in (-8.712, -1.1, 8.66):
        yield 0, hall, (x, 8.626, 7.176), 1.075, (x, 8.626, 7.102), (x, 9.44, 5.77), 3550, None, 4.843

    # Numbered brass sorting drawers. Leave the clerk pool untouched.
    for x in (-5.856, -1.093, 4.093):
        yield 1, post, (x, 10.522, 3.614), 3.713, (x, 10.567, 3.588), (x, 11.02, 1.601), 4815, None, 3.67

    # Gilded door lintel and three existing soffit strips. Wash the
    # sheltered pilasters and the compass inlay instead of the open road.
    yield 1, hall, (0., -10.026, 5.289), 4.172, (0., -10.117, 5.351), (0., -9.944, 5.824), 1630, (4.172, .091), 2.67
    yield 1, hall, (0., -12.771, 8.911), 3.932, (0., -13.189, 8.747), (0., -9.95, 5.82), 16550, (3.932, .203), 9.294
    for x in (-10.996, 10.996):
        yield 1, hall, (x, -12.074, 8.848), 2.462, (math.copysign(10.777, x), -13.125, 8.782), (math.copysign(9.606, x), -9.844, 5.613), 10490, (1.874, .212), 9.23


def blend(old, transform, at, target, lm, size, reach):
    new = deepcopy(old)
    new["point"] = p = transform(at)
    new["radius_m"] = reach
    if size is None:
        panel = new["panels"][0]
    else:
        panel = {"width_m": size[0], "height_m": size[1], "axis": transform((1, 0, 0), True)}
        new["panels"] = [panel]
    if "panels" not in old:
        new["colour"] = [1., .803, .556]
    scale = .47 if new["kind"] == "meridian_fixture" else .42
    new["lumens_suggested"] = round(lm*scale, 2)
    aim = [b-a for a, b in zip(p, transform(target))]
    panel.update(point=p, aim=[round(a/math.hypot(*aim), 7) for a in aim], lumens=lm, reach_m=reach)
    return new


def trial(hosts):
    if any(h["site"] != SITE for h in hosts):
        raise ValueError("Expected Meridian NEXT")
    rows = []
    expanded = deepcopy(hosts)
    touched = set()
    for ix, transform, source, width, *changes in design(hosts[0]):
        old = transform(source)
        matches = [(i, lamp) for i, lamp in enumerate(hosts[ix]["lights"]) if math.dist(lamp["point"], old) < .0006]
        if len(matches) != 1:
            raise ValueError(f"Stale fixture source {old}")
        i, lamp = matches[0]
        before = lamp.get("panels", [])
        if (ix, i) in touched or (width and (len(before) != 1 or before[0]["width_m"] != width)) or (not width and before):
            raise ValueError(f"Stale housing {old}")
        touched.add((ix, i))
        new = blend(lamp, transform, *changes)
        rows.append([lamp, new])
        expanded[ix]["lights"][i] = new
    if Counter(ix for ix, _ in touched) != {0: 10, 1: 7}:
        raise ValueError("A fixture is missing")
    return dict(schema="case_lights_v1", site=SITE, pairs=rows), expanded


def read(directory):
    return [json.loads((directory/name).read_bytes()) for name in HOSTS]


def publish(where, data):
    payload = (json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False)+"\n").encode()
    where.write_bytes(payload)
    print(sha256(payload).hexdigest(), where)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--places", type=Path, default=Path("Content/Places"))
    cli.add_argument("--output-dir", type=Path, required=True)
    cli.add_argument("--expanded", action="store_true")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.expanded and args.output_dir.resolve() == args.places.resolve():
        cli.error("Expanded copies require a separate output directory")
    data, hosts = trial(read(args.places))
    out = [(TRIAL, data)]
    if args.expanded:
        out.extend(zip(HOSTS, hosts))
    for name, doc in out:
        path = args.output_dir/name
        if args.check:
            if json.loads(path.read_bytes()) != doc:
                raise SystemExit(f"Stale {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            publish(path, doc)


if __name__ == "__main__":
    main()

