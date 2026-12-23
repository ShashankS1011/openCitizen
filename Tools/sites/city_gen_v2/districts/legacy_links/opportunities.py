"""Plan-only reservation hints along accepted lanes. They do not authorize construction."""

from math import dist

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.quarters.envelopes import _polygon


def _box(centre, x, y):
    return s.Polygon([centre+x+y, centre+x-y, centre-x-y, centre-x+y])


def _canopy(site, bases, runs):
    axis = site['axis']
    for length, a, b in sorted(runs, key=lambda row: -row[0]):
        direction = (b-a) / length
        side = np.array([-direction[1], direction[0]])
        for shift in np.linspace(3.6, length-3.6, min(15, max(1, int(length-6)))):
            centre = a + shift*direction
            roof = _box(centre, 3.60*direction, 1.36*side)
            lane = _box(centre, 3.35*direction, .45*side)
            if not site['reach'].covers(lane) or not site['above'].covers(roof):
                continue
            for sign in (-1., 1.):
                feet = [centre + sign*side*1.12 + direction*d for d in (-3., 3.)]
                if all(bases.covers(_box(p, .24*direction, .24*side)) for p in feet):
                    return dict(centre=[*axis.xy(*centre), site['z']],
                                feet=[list(axis.xy(*p)) for p in feet])


def detect(site, routes):
    """Require room for the new walks as well as the pre-existing ones."""
    if not routes or 'bases' not in site:
        return
    shops = [r.source for r in routes if r.kind in ('room', 'through', 'counter')]
    offer = dict(destinations=shops)
    axis = site['axis']
    lanes, runs = [], []
    for item in routes:
        line = axis.local_geometry(s.LineString(item.points[:, :2]))
        lanes.append(line)
        xy = np.asarray(line.coords)
        if item.kind == 'lane':
            for a,b in zip(xy, xy[1:]):
                if dist(a,b) >= 7.2:
                    runs.append((dist(a,b),a,b))
    clear = s.MultiLineString(lanes).buffer(.68, quad_segs=4)
    opening = _polygon(site['bare'].difference(clear))
    if not opening.is_empty and opening.area >= 12.:
        circle = s.maximum_inscribed_circle(opening, tolerance=.08)
        offer['open'] = dict(centre=[*axis.xy(*circle.coords[0]), site['z']],
                             diameter=round(2*circle.length, 2))
    if runs and not site['bases'].is_empty:
        case = _canopy(site, site['bases'].difference(clear), runs)
        if case:
            offer['shelter'] = case
    return offer
