"""Low Meridian housing with an open common room below private apartments.

Local metres, street to the south (-Y). PATHS run from outer to inner
knots. Reverse each for a group-15 visit. Each slot's standing approach
is exactly the last point of its matching branch, in SLOTS order. Project
both the path and the facing with the same unscaled building rotation.
"""
from pathlib import Path

from ...urban_blocks import kit
from . import garden, hillside, port, repair
from .foyer import FLOOR, SEAT, room

_BUILD = {
    "garden": garden.house,
    "repair": repair.house,
    "hillside": hillside.house,
    "port": port.house,
}
STYLES = tuple(_BUILD)
LOWER = (-3.69, -.80, -.048)
UPPER = (3.69, 5.39, 12.20)
TURN = (0., 2.08, FLOOR)
PATHS = (
    ((0., -.78, .004), (0., -.38, FLOOR), (0., .16, FLOOR), TURN, (0., 4.04, FLOOR)),
    (TURN, (-1.76, 2.08, FLOOR)),
    (TURN, (1.59, 2.08, FLOOR)),
)
SLOTS = (
    dict(use="seat", point=(-2.60, 2.08, FLOOR), approach=PATHS[1][-1],
         facing=(1., 0., 0.), seat_height=SEAT),
    dict(use="stand", point=(2.20, 2.08, FLOOR), approach=PATHS[2][-1],
         facing=(1., 0., 0.), seat_height=0.),
)


def name(style):
    if style not in _BUILD:
        raise ValueError("Unknown maisonette style " + str(style))
    return "ub49_maison_" + style


def build(m, style):
    """Emit a complete static shell, paired solids and window charts."""
    name(style)
    if not hasattr(m.mesh, "bays"):
        m.mesh.bays = []
    room(m, style)
    _BUILD[style](m)


def export(folder, style):
    """Export one shared Works part with its own signature and collision mesh."""
    target = Path(folder)
    target.mkdir(exist_ok=True, parents=True)
    m = kit.studio()
    build(m, style)
    return kit.export(m, name(style), target, window_bays=m.mesh.bays)
