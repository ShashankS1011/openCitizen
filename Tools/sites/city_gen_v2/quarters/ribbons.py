"""Search a yard as continuous strips of frontage.

Raster runs are proposals only. All accepted plots must still clear the full
oriented polygons, in metres. No raster object is part of the game.
"""
from dataclasses import dataclass
import math
import numpy as np
import shapely as s

from .plan import Axis


@dataclass(frozen=True)
class Run:
    frame: Axis
    width: float
    depth: float
    weight: float

    def seat(self, w, d, edge=0, reverse=False):
        """Centre, align left, or align right. Keep the front building line fixed."""
        x = (self.width - w) * edge * .5
        y = (.5 if reverse else -.5)*(self.depth-d)
        return self.frame.subframe(x, y, 180. if reverse else 0.)


def scan(local, axis, depths, min_width, step=.5, limit=4):
    x0, y0, x1, y1 = local.bounds
    w, d = x1-x0, y1-y0
    if w < min_width or d < min(depths):
        return
    # Fit the entire domain even with non-grid-aligned curbs.
    nx, ny = max(1, math.ceil(w/step)), max(1, math.ceil(d/step))
    dx, dy = (w-.035)/nx, (d-.035)/ny
    xx, yy = np.arange(nx + 1)*dx+x0+.0175, np.arange(ny + 1)*dy+y0+.0175
    s.prepare(local)
    inside = s.contains_xy(local, xx[None, :], yy[:, None])
    col = np.cumsum(~inside, axis=0, dtype=np.int32)
    # Integral columns. A horizontal run of ones is a frontage available at this depth.
    col = np.pad(col, ((1, 0), (0, 0)))
    for depth in depths:
        if d < depth:
            continue
        size = int(math.ceil(depth/dy))
        spans = col[size+1:] == col[:-size-1]
        if not spans.size:
            continue
        edges = np.diff(spans, axis=1, prepend=False, append=False)
        yyid, xxid = np.nonzero(edges)
        left, right = xxid[::2], xxid[1::2]-1
        rows = yyid[::2]
        lengths = (right-left)*dx
        valid = np.flatnonzero(lengths >= min_width)
        if not valid.size:
            continue
        # Local plateaus: retain both edges of a long cut. Optimising only the
        # largest rectangle in a courtyard would delete the two flanking rows.
        marks = []
        take = np.argsort(-lengths[valid], kind='stable')
        for i in valid[take]:
            centre = (xx[left[i]] + xx[right[i]])*.5
            y = yy[rows[i]] + size*dy*.5
            if any(abs(v-y) < depth*.35 and abs(u-centre) < min(lengths[i], length)*.48
                   for u, v, length in marks):
                continue
            marks.append((centre, y, lengths[i]))
            # Leave 2cm for envelope rounding, even when the dimension is exact.
            yield Run(axis.subframe(centre, y), float(lengths[i]-.02), size*dy-.01, lengths[i]*depth)
            if len(marks) >= limit:
                break


def strips(block, depths, min_width, step=.55, limit=4, two_axes=True):
    result = []
    for part in s.get_parts(block.free):
        if part.area < min(depths)*min_width:
            continue
        for j, basis in enumerate(block.frames[:2 if two_axes else 1]):
            for k in (0., 90.):
                axis = basis.subframe(0, 0, k)
                local = axis.local_geometry(part)
                for run in scan(local, axis, depths, min_width, step, limit):
                    result.append(run)
    return result

