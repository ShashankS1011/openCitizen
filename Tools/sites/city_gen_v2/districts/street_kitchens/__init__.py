"""Shared walk-up stalls for Meridian's actual public street edges.

Local metres. The front faces -Y. Fit level, unscaled, against an apron
supporting at least the approach capsules in PATHS. Each lane goes from
LANDING to its slot's own approach. Reverse for publication as group 15,
with a customer walk first and the other three branches in SLOTS order.
Only the approaches join the public graph. The vendor walks around the
right-hand end of the counter. The diner sits side-on at the left return.
"""
from pathlib import Path

from ...urban_blocks import kit

STYLES = ("noodle", "pastry", "garden", "quay", "night", "salvage")
LOWER = (-2.25, 0., -.04)
UPPER = (2.25, 2.28, 4.55)
FLOOR = .02
SEAT = .46
LANDING = (0., -1.70, 0.)
PATHS = (
    (LANDING, (-.17, -1.27, 0.)),
    (LANDING, (-1.59, -1.70, 0.), (-1.59, -.08, 0.)),
    (LANDING, (1.52, -1.70, 0.), (1.52, .02, .004), (1.52, .28, FLOOR),
     (1.52, 1.30, FLOOR), (.74, 1.30, FLOOR)),
    (LANDING, (.66, -1.39, 0.)),
)
SLOTS = (
    dict(use="customer", point=(-.17, -.58, 0.), approach=PATHS[0][-1],
         facing=(0., 1., 0.), seat_height=0.),
    dict(use="seat", point=(-1.59, .94, FLOOR), approach=PATHS[1][-1],
         facing=(1., 0., 0.), seat_height=SEAT),
    dict(use="staff", point=(-.17, 1.30, FLOOR), approach=PATHS[2][-1],
         facing=(0., -1., 0.), seat_height=0.),
    dict(use="queue", point=(.66, -.71, 0.), approach=PATHS[3][-1],
         facing=(0., 1., 0.), seat_height=0.),
)


def name(style):
    if style not in STYLES:
        raise ValueError("Unknown street kitchen " + str(style))
    return "ub49_kitchen_" + style


WORKTOPS = {name(style): style for style in STYLES}


def build(m, style):
    """Build one complete occupied stall, including its physical floor."""
    name(style)
    from . import common, garden, night, noodle, pastry, quay, salvage
    styles = {mod.STYLE: mod for mod in (noodle, pastry, garden, quay, night, salvage)}
    design = styles[style]
    common.fit(m, design)
    design.build(m)


def export(folder, style):
    """Write one signed visual/collision pair, shared by all occurrences."""
    target = Path(folder)
    target.mkdir(exist_ok=True, parents=True)
    m = kit.studio()
    build(m, style)
    return kit.export(m, name(style), target)
