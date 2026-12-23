"""Exact curb-to-arcade joints over finished, physically present street meshes."""

from __future__ import annotations

import math

import numpy as np

from ...urban_blocks.verify.layout import Walk
from ...urban_blocks.verify.replay import measure
from .. import thresholds, walkways


def _both(scene, p):
    if p is None:
        return False
    lanes = [Walk(0, 15, v, None)for v in (p,p[::-1])]
    return not measure(scene, lanes)["failures"] and thresholds._continuous(scene, p)


def _fit(district, p):
    """A toe can project over a 19 cm step where the municipal walk begins."""
    scene = district.scene([Walk(0,15,p,None)])
    if _both(scene, p):
        return p
    shaped = thresholds._roll(scene, p)
    if shaped is not None and _both(scene, shaped.round(5)):
        return shaped.round(5)
    return None


def _endpoints(anchor, projected, targets, limit):
    def key(point):
        d = math.dist(anchor, point)
        along = (np.asarray(point[:2])-anchor[:2])@projected
        return d+max(0.,2.-along)*2., d, point
    ordered = sorted(key(p) for p in targets if .49 < math.dist(p,anchor) <= limit)
    taken = []
    for _, length, end in ordered:
        if all(math.dist(end,p) > .78 for p in taken):
            taken.append(end)
            yield end


def outlets(district, host, targets, *, count=5, limit=29., min_links=2):
    """One continuous joint for each portal which faces a reachable public street."""
    centre = host.xyz(0.,0.)
    joined = []
    for idx, loc in enumerate(host.portals()):
        p = host.xyz(*loc)
        delta = np.asarray(p[:2])-centre[:2]
        aim = delta/np.linalg.norm(delta)
        ends = _endpoints(p, aim, targets, limit)
        for j, end in enumerate(ends):
            if j >= count:
                break
            if (result := _fit(district, np.asarray([p, end]))) is not None:
                joined.append((idx, result))
                break
    from . import detour
    skipped = {i for i,q in joined}
    if len(skipped)<min_links:
        trials = []
        for idx, loc in enumerate(host.portals()):
            if idx in skipped:
                continue
            p = host.xyz(*loc)
            dim = np.asarray(p[:2])-centre[:2]
            aim = dim/np.linalg.norm(dim)
            options = [v for v in _endpoints(p, aim, targets, limit)
                       if (np.asarray(v[:2])-p[:2]) @ aim > -5.]
            if options:
                choices = [v for v in options if math.dist(p,v)<math.dist(p,options[0])+9.][:18]
                trials.append((math.dist(p,choices[0]), idx, p, choices))
        for _, idx, p, choices in sorted(trials):
            for curve in detour.routes(district,p,choices,host.pose[2]):
                if (result := _fit(district, curve)) is not None:
                    joined.append((idx, result))
                    break
            if len(joined)>=min_links:
                break
    return joined

