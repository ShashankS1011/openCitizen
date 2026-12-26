"""Plan around folded pavement on steep blocks before the exact floor replay."""

import numpy as np
from scipy import ndimage
import shapely as s

from .. import crossings_graph as cg, crossings_levels as levels


def folded(strips, chain):
    """At an inverted outer miter, use only the supported inner fan.

    The outer corners of some very short arms cross, causing an ordinary
    coverage polygon to discard the entire sidewalk. The inside still
    has its actual triangles. Require the two control points on that
    strip and replay both capsule directions on the intact pavement.
    """
    visited = set(chain)
    for arm, _ in strips:
        if arm.chainage(arm.start[1]) <= arm.chainage(arm.end[1]):
            continue
        ends = [cg.Graph.node(cg._lane(arm, t, .49)) for t in (0., 1.)]
        if all(p in visited for p in ends):
            fan = s.Polygon([cg._lane(arm, t, width)[:2] for t, width in (
                (0., .035), (1., .035), (1., .47), (0., .47))])
            if fan.is_valid and fan.area > .2:
                yield fan, [cg._lane(arm, t, .11)[:2] for t in (.83, .12)]


def _ridges(scene, line, local, step=.139):
    lo, hi = np.asarray(local.bounds).reshape(2, 2)
    ix, iy = (np.arange(np.floor(a/step)-3, np.ceil(b/step)+4, dtype=int) for a, b in zip(lo, hi))
    i, j = np.nonzero(s.contains_xy(local.buffer(.55), ix[:, None]*step, iy[None, :]*step))
    if not len(i):
        return s.Polygon()
    xy = np.column_stack((ix[i], iy[j])) * step
    z = s.get_z(s.line_interpolate_point(line, s.line_locate_point(line, s.points(xy))))
    points = np.column_stack((xy, z))
    height = levels.floor_level(scene, points)
    for dz in (.48, -.48):
        height = np.maximum(height, levels.floor_level(scene, points+[0., 0., dz]))
    grid = np.full((len(ix), len(iy)), -np.inf)
    grid[i, j] = height
    high = ndimage.maximum_filter(grid, 3)[i, j]
    low = ndimage.minimum_filter(grid, 3)[i, j]
    peak = ndimage.maximum_filter(grid, 5)[i, j]
    with np.errstate(invalid='ignore'):
        bad = ~np.isfinite(height) | (high-low > .265) | (peak-height > .239)
    pts = xy[bad & s.contains_xy(local.buffer(.06), *xy.T)]
    pad = step * .535
    return s.union_all(s.box(*(pts-pad).T, *(pts+pad).T), grid_size=.0001)


def slopes(district, route, area):
    # Work in bounded pieces, even when the walk rounds an entire block.
    scene = levels.terrain(district, route)
    xy = s.get_coordinates(route.line.segmentize(9.))
    high = []
    for i in range(0, len(xy)-1, 8):
        local = area.intersection(s.LineString(xy[i:i+9]).buffer(5.45))
        if not local.is_empty:
            high.append(_ridges(scene, route.line, local))
    return area.difference(s.union_all(high, grid_size=.0001).simplify(.083)), scene
