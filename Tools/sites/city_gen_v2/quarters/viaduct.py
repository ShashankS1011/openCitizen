"""Exact low-height clearance along the elevated line.

Most rail housings are grouped into meshes a kilometre across. The full-height
planner reserves their complete projection. For sheltered spaces separate the
actual plates and columns into elevation bands. Neither approximation is allowed
to shorten the safety sweep of the trains, or eliminate a station transition.
"""
import numpy as np
import shapely as s

from .survey import chunks
from .measure import is_viaduct


# Outer half-width swept by the body and guide, including side clearance.
GUIDE_M = 7.9


class Overhead:
    def __init__(self, site, catalogue):
        self.grouped = np.zeros(len(site.rows), bool)
        boxes = []
        low = []
        for i, (k, r) in enumerate(site.rows):
            if is_viaduct(k):
                self.grouped[i] = True
                if 'bands' not in catalogue[k]:
                    raise ValueError('Recompute viaduct height bands for '+k)
                for height, cuts in catalogue[k]['bands'].items():
                    bounds = np.asarray(cuts) + np.tile(r[2:4], 2)
                    boxes.extend(s.box(*bounds.T))
                    low.extend([float(height)+r[4]]*len(bounds))
        self.lengths = []
        for line in chunks(site.world, 'rail_splines'):
            stations = line['points']
            assert not line['is_closed'] and line['deck_width_m'] == 10.6
            # The entire main span sits within 5.55 m of centre. Conservatively
            # keep an extra 2.25 m horizontal and 1.15 m vertical beyond that.
            for a, b in zip(stations, stations[1:]):
                path = s.LineString([a[:2], b[:2]])
                if path.length < .01:
                    continue
                self.lengths.append(path)
                boxes.append(path.buffer(GUIDE_M, quad_segs=7))
                low.append(min(a[2], b[2]) - 3.2)
                if a[7] and not a[4]:
                    # Shaft radius 1.65, yoke 3.4 wide at top. Upper collar
                    # stops 5.2 m below the track. Never pass through the fork.
                    boxes.extend([s.Point(*a[:2]).buffer(1.81), s.Point(*a[:2]).buffer(3.61)])
                    low.extend([-100., a[2]-5.55])
        self.low = np.asarray(low)
        self.parts = np.asarray(boxes)
        self.near = s.STRtree(self.parts)
        self.lines = s.STRtree(self.lengths)

    def at(self, area, ceiling):
        ids = self.near.query(area, predicate='intersects')
        return self.parts[ids[self.low[ids] <= ceiling]]

    def shapes(self, site, i, height, min_z=-.2):
        z = site.blocks[i]['z']
        idx = site.obstacles(i, height, min_z=min_z)
        hard = idx[(~self.grouped[idx]) & (site.hi[idx] > z+min_z)]
        area = site.poly[i].buffer(3.5)
        return np.concatenate([site.assets.shapes[hard], self.at(area, z+height)])

    def closest(self, point):
        idx = self.lines.nearest(point)
        return self.lengths[idx]

