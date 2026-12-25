"""Regenerate only the optional Meridian NEXT harbour-edge kit."""

from __future__ import annotations
import argparse
from functools import partial
from pathlib import Path
from hashlib import sha256
import json
import math

from ..civic.finish import finish
from ..walkin_survey import ROOT
from . import (
    layout,
    landing,
    metal,
    wing,
    astrolabe,
    shallows,
    wall,
    davit,
    ladder,
    interlocks,
    gantry,
    canal,
    lamps,
    diaphragm,
)


KIT = ROOT / "SourceAssets/generated/loc_kit/meridian_harbour"
LAYER = ROOT / "Content/Places/meridian_next_harbour_v1.json"
SCHEMA = "meridian_harbour_v1"
MANIFEST = "meridian_harbour.json"
# Allowed drift of the sailing lanes, as in SpaceMeridianHarbour.h.
SIDE, HEIGHT = 0.05, 0.5
FOLDER = "/Game/Art/Modular/MeridianHarbour"
MODULES = {
    "steps": landing.build,
    "wing": wing.build,
    "tide": astrolabe.build,
    "davit": davit.build,
    "hoist": gantry.build,
    "canal": canal.build,
    "braces": diaphragm.build,
    "return": ladder.build,
    "keys": interlocks.build,
    "crest": partial(interlocks.build, turned=True),
    **{b.name: partial(wall.build, reach=b) for b in (wall.WEST, wall.EAST)},
    **{b.name: partial(shallows.build, reach=b) for b in (shallows.WEST, shallows.EAST)},
}


def positions():
    for name in ("steps", "wing"):
        yield name, layout.pier_pose()
    yield "tide", layout.jetty().pose(-8.58)
    yield "davit", layout.bank(*wall.DAVIT[:2]).pose(wall.DAVIT[-1])
    yield "hoist", layout.bank(*wall.FORK[:2]).pose(wall.FORK[-1])
    yield "braces", diaphragm.placement()
    yield "canal", (*canal.BANK.origin, 0.0)
    yield from ladder.positions()
    yield from interlocks.positions()
    yield from wall.reach_positions()
    for b in (shallows.WEST, shallows.EAST):
        yield b.name, (*b.origin, 0.0)


def model(name):
    structure = metal.start()
    MODULES[name](structure)
    return structure


def layer():
    ids = ["hp38_" + s for s in MODULES]
    data = dict(
        schema=SCHEMA,
        blocks=[f"{FOLDER}/SM_{k}.SM_{k}" for k in ids],
        required=[f"{FOLDER}/SM_{k}_c" for k in ids],
        block_part_ids=ids,
        lights=list(lamps.installed()),
        instances=[
            [ids.index("hp38_" + name), 0, *[round(float(v), 5) for v in pose]] for name, pose in positions()
        ],
    )
    for key in canal.GROW:
        pid = "cp36_plant_" + key
        ids.append(pid)
        data["blocks"].append(f"/Game/Art/Modular/MeridianCivic/SM_{pid}.SM_{pid}")
    for key, pose in canal.plants():
        data["instances"].append([ids.index(key), 0, *pose])
    if set(range(len(ids))) != {r[0] for r in data["instances"]}:
        raise ValueError("Unplaced component in harbour kit")
    data["lanes"] = surveyed(json.loads(layout.BASE.read_bytes())["high_line"])
    return data


def courses(high_line):
    """The six rounds of the boats, then the two of the ferry, as x, y, z."""
    rounds = [v["track"] for v in high_line["harbour_traffic"]] + high_line["scenic"]["departures"]
    return [[p[:3] for p in track] for track in rounds]


def surveyed(high_line):
    return [[[round(float(v), 2) for v in p] for p in track] for track in courses(high_line)]


def drift(high_line, lanes):
    """How far today's lanes lie from the surveyed ones: metres sideways and in height.

    The game allows SIDE and HEIGHT: a larger world has a flatter sea, which
    lifts the far ends of the lanes and changes nothing else.
    """
    now = courses(high_line)
    if [len(t) for t in now] != [len(t) for t in lanes]:
        raise ValueError("Other number of points in a sailing lane")
    pairs = [pair for a, b in zip(now, lanes) for pair in zip(a, b)]
    return (
        max(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in pairs),
        max(abs(p[2] - q[2]) for p, q in pairs),
    )


def fingerprint(rows, lights):
    """Runtime guard for the installed hardware and its lamps.

    Quantise before folding. The inputs have five decimal places or less.
    A mismatch leaves this layer out and is an error in the log.
    """
    value = 0xCBF29CE484222325

    def word(number):
        nonlocal value
        value = ((value ^ (round(number) & 0xFFFFFFFF)) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF

    def fold(points):
        word(len(points))
        for point in points:
            for component in point:
                word(component * 1e5)

    fold(rows)
    for lamp in lights:
        fold([lamp["point"], lamp["panels"][0]["point"]])
    return value


def compile_kit(directory=KIT):
    directory.mkdir(parents=True, exist_ok=True)
    parts = []
    for name in MODULES:
        pid = "hp38_" + name
        entry = finish(model(name), pid, directory)
        fingerprint = sha256((directory / (pid + ".glb")).read_bytes())
        fingerprint.update((directory / (pid + "_c.glb")).read_bytes())
        entry.update(signature=fingerprint.hexdigest(), moving=False)
        parts.append(entry)
    (directory / MANIFEST).write_text(
        json.dumps(dict(schema=SCHEMA, folder=FOLDER, parts=parts), indent=2, allow_nan=False) + "\n"
    )
    return parts


def publish(directory=KIT, target=LAYER):
    parts = compile_kit(directory)
    plan = layer()
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(json.dumps(plan, separators=(",", ":"), allow_nan=False) + "\n")
    print(
        "Harbour",
        len(parts),
        "visuals,",
        sum(p["triangles"] for p in parts),
        "triangles,",
        len(plan["instances"]),
        "instances",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    parser.add_argument("--layer", type=Path, default=LAYER)
    options = parser.parse_args()
    publish(options.out, options.layer)
