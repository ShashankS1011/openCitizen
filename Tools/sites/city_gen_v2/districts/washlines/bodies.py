"""Build and export the boom hardware and the six families of overhead line."""

from __future__ import annotations

from ...urban_blocks import kit
from . import cloth, hardware, lanterns, sail, works
from .frame import BOOMS, LENGTHS, PLUMBED, PREFIX, SPACE

BUILDERS = {
    "hem": cloth.hem,
    "sail": sail.sail,
    "loom": lanterns.loom,
    "duct": works.duct,
    "brise": works.brise,
    "pearl": lanterns.pearl,
}


def names():
    for key in ("foot", *BOOMS, *PLUMBED.values()):
        yield PREFIX + key
    for style, sizes in LENGTHS.items():
        for n in sizes:
            yield PREFIX + f"{style}_{n:02d}"


def model(name):
    m = kit.studio()
    key = name.removeprefix(PREFIX)
    if key == "foot":
        hardware.foot(m)
    elif key in BOOMS:
        hardware.boom(m, key)
    elif key == "port":
        hardware.port(m)
    elif key in PLUMBED.values():
        hardware.socket(m, {v: k for k, v in PLUMBED.items()}[key])
    else:
        style, length = key.split("_")
        if int(length) not in LENGTHS[style]:
            raise ValueError(("Unknown overhead line", name))
        BUILDERS[style](m, int(length))
    return m


def export(folder, parts):
    """Write the occupied meshes only. Every one must stay in its own air."""
    for name in sorted(parts):
        m = model(name)
        record = kit.export(m, name, folder)
        style, _, length = name.removeprefix(PREFIX).partition("_")
        if style in SPACE:
            wide, drop, rise = SPACE[style]
            half = 0.5 * int(length) + 0.001
            limit = (-half, -wide, -drop), (half, wide, rise)
        elif style in ("foot", "port"):
            limit = (-0.018, -0.135, -0.116), (0.33, 0.135, 0.116)
        else:
            limit = (-0.055, -0.103, -0.118), (1.156, 0.103, 0.118)
        for prefix in ("", "collision_"):
            lo, hi = record[prefix + "bounds_min"], record[prefix + "bounds_max"]
            if any(a < b for a, b in zip(lo, limit[0])) or any(a > b for a, b in zip(hi, limit[1])):
                raise ValueError(("Overhead line outside its proven air", name, lo, hi))
        if m.lights or not record["collision_triangles"] or len(record["materials"]) > 7:
            raise ValueError(("Invalid overhead line", name))
        yield record
