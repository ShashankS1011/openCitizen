"""Use a narrow window on complex, repeatedly instanced lobby collision.

The exact Corridor transformer, material collision source, asset digest, scale and
authored row remain authoritative. Cache object-space triangles only when their
AABBs meet the conservative volume swept by at least one walk on this instance.
"""
from collections import defaultdict
from .pages import Pages
from copy import copy

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts._walk_scene import Corridor, rotation


class _Window:
    def __init__(self, assets, crops):
        self.assets = assets
        self.crops = crops

    def __getattr__(self, name):
        return getattr(self.assets, name)

    def proxy(self, path):
        if path in self.crops:
            return self.crops[path]
        return self.assets.proxy(path)


class Strips:
    def __init__(self, district):
        self.source = district
        self.pages = {}
        self.keys = {key for key, kind in district.kind.items() if kind == 'legacy_complex'}

    def _crop(self, path, windows):
        self.source.assets.watch(path)
        if path not in self.pages:
            self.pages[path] = Pages(path, self.source.assets.proxy(path))
        return self.pages[path].crop(windows)

    def scene(self, paths):
        chosen, windows = set(), defaultdict(set)
        source = self.source
        for pts in paths:
            near = source.tree.query(s.LineString(pts[:, :2]), predicate='dwithin', distance=.46)
            lo = pts.min(0) - [.46, .46, 1.02]
            hi = pts.max(0) + [.46, .46, 2.52]
            ids = near[(source.bottom[near] <= hi[2]) & (source.top[near] >= lo[2])]
            chosen.update(map(int, ids))
            for i in ids:
                key, row = source.rows[i]
                if key not in self.keys:
                    continue
                turn = rotation(row) * (row[8] if len(row) == 9 else 1.)
                if key in source.calibrated:
                    turn = source.calibrated[key][:, None] * turn
                inverse = np.linalg.inv(turn)
                # A long route can turn around three sides of a high rise.
                # A separate local box for each straight run avoids loading
                # the entire interior. Round outwards by a millimetre.
                local = (pts + [0.,0.,.75] - row[2:5]) @ inverse
                extent = np.array([.46,.46,1.77]) @ abs(inverse) + .001
                spans = np.c_[np.minimum(local[:-1],local[1:])-extent,
                              np.maximum(local[:-1],local[1:])+extent]
                windows[source.files[key]].update(map(tuple, spans))
        district = copy(source)
        crops = {path: self._crop(path, keys) for path, keys in windows.items()}
        district.assets = _Window(source.assets, crops)
        pts = np.vstack(paths)
        return Corridor(district, sorted(chosen), pts.min(0)-[.46,.46,1.02], pts.max(0)+[.46,.46,2.52])
