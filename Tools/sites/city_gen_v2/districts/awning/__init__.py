"""Public, free-standing rain shelter. Pivots and dimensions in site metres."""

from . import boughs, canopy


SIZES = {"arbour": (11.8, 5.96, 7.45)}
# Every surface below 2.90 m lies within 45 cm in X and Y of these anchors.
COLUMNS = tuple((x, y) for x in (-5.06, 5.06) for y in (-2.18, 2.18))
# Guaranteed open prism, centered on the pivot, including the canopy of a stall.
CLEAR = (7.0, 5.0, 5.55)


def arbour(m):
    boughs.build(m)
    canopy.build(m)


BUILDERS = {"arbour": arbour}
