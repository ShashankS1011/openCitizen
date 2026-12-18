"""Fit the Mos Karran terraces to actual shop floors and the perimeter wall."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from .geom2d import OBB2D, OBBIndex
from .medina_routes import _footprints, adobe_houses
from .next_routes import transform


def _smooth(u):
    q = np.clip(u, 0., 1.)
    return q*q*(3.-2.*q)


def with_pad_guards(terrain, x, y, grade):
    """Offline equivalent of the six non-overlapping landing pad stamps.

    TerrainModel::applyPadPatches forces a flat apron and a cut guard
    18 cm below each deck, transitioning back over the outer 2.5 m.
    """
    for pad in terrain["pad_plateaus"]:
        dx, dy = x-pad["x"], y-pad["y"]
        a = math.radians(pad["yaw_deg"])
        c, s = math.cos(a), math.sin(a)
        half = pad["radius_m"]+1.5
        qx = abs(dx*c+dy*s)-half
        qy = abs(dy*c-dx*s)-half
        sd = np.hypot(np.maximum(qx, 0.), np.maximum(qy, 0.))+np.minimum(np.maximum(qx,qy), 0.)
        z = pad["z_m"]
        grade = z+(grade-z)*_smooth(sd/pad["blend_m"])
        cap = z-.18
        grade = np.minimum(grade, cap)+(np.maximum(grade-cap,0.)*_smooth((sd-1.2)/2.5))
    return grade


def _dunes(site, pieces, x, y, step):
    """Bank windblown sand on the exposed faces of the fortifications."""
    rows, parts = site["instances"], site["block_part_ids"]
    ring = [r[2:4] for r in rows if parts[r[0]]=="kwg_wall_corner_bastion_16m"]
    ring.sort(key=lambda p: math.atan2(p[1], p[0]))
    left, bottom = x[0,0], y[0,0]
    def cell(px, py):
        return round((px-left)/step), round((py-bottom)/step)

    # A lee slope wraps around the *scalloped* wall. Newly imported
    # buildings, market dwellings, gate paths and road widths pin the old
    # grade so dune tongues cannot cover a caravan or a walkable crossing.
    protected = Image.new("L", x.shape[::-1], 0)
    ink = ImageDraw.Draw(protected)
    ink.polygon([cell(*p) for p in ring], fill=1)
    city = np.array(protected)
    for path in site["walk_paths"]:
        width = 1+math.ceil((path.get("width_m",3.)+4.)/step)
        ink.line([cell(*p[:2]) for p in path["points"]], fill=1, width=width)
    for r in rows:
        pid = parts[r[0]]
        if pid.startswith(("kwg_curtain_", "kwg_outer_dune", "kwg_wall_corner")):
            continue
        i, j = cell(*r[2:4])
        if city[j,i]:
            continue
        a, b, _, c, d, _ = pieces[pid]["bounds"]
        sc = r[8] if len(r)>8 else 1.
        p = transform(r[2:5], r[5], (.5*(a+c)*sc, .5*(b+d)*sc, 0.))
        area = OBB2D.create(*p[:2], (c-a)*.5*sc+1., (d-b)*.5*sc+1., r[5])
        ink.polygon([cell(*p) for p in area.corners()], fill=1)
    dist = ndimage.distance_transform_edt(city==0)*step
    clearance = ndimage.distance_transform_edt(np.asarray(protected)==0)*step
    weight = _smooth(clearance/19.)*_smooth((246.-dist)/93.)
    # Long asymmetric crests, occasional deep washes and a low ridge
    # collecting at the toe of the original glacis. No radial height ring.
    ridge = .5+.5*np.cos(.074*x-.038*y+.88*np.sin(.047*y)+.39*np.sin(.034*x+.086*y))
    lee = .5+.5*np.cos(.115*x-.067*y+2.2*np.sin(.013*x+.03*y))
    channel = np.exp(-np.square(np.sin(.035*y+.49*np.sin(.029*x))/.24))
    drift = (.46+.42*lee)*np.exp(-np.square((dist-13.-7.*ridge)/11.5))
    sand = (1.82*ridge**2+.42*lee-.38-.66*channel)*_smooth(dist/41.)
    return weight*(drift+sand)


def _grid(site, pieces, houses):
    field = site["terrace_field"]
    old_h, old_w = field["grid_h"], field["grid_w"]
    # Keep each control point of the old field. Four metre samples add
    # local resolution near storefronts and narrow passages.
    factor = 5
    step = field["grid_res_m"]/factor
    shape = ((old_h-1)*factor+1, (old_w-1)*factor+1)
    j, i = np.indices(shape)
    x, y = i*step+field["origin_x_m"], j*step+field["origin_y_m"]
    def refine(values):
        old = np.asarray(values, dtype=float).reshape(old_h,old_w)
        return ndimage.map_coordinates(old, [j/factor, i/factor], order=1)
    h = refine(field["heights_m"])
    old = h.copy()
    sand = _dunes(site, pieces, x, y, step)
    h += sand

    # Fine sand collects in the joints of the bazaar paving. The 8 m
    # collision tiles are shorter than some lanes' 8.13 m centre spacing
    # and real gaps between their edges can be 68 cm deep. Build a bed
    # below the walking surface, gently returning to the old grade. Cap it
    # against the lower of two neighbouring tiles so both tops stay clear.
    beds = np.full(h.shape, -100.)
    caps = np.full(h.shape, 100.)
    for tile in _footprints(site,pieces):
        if tile.tag != "fs_bazaar_plaza_tile_8m":
            continue
        u,v = round((tile.cx-x[0,0])/step),round((tile.cy-y[0,0])/step)
        crop = np.s_[v-6:v+7,u-6:u+7]
        dx,dy = x[crop]-tile.cx,y[crop]-tile.cy
        edge = np.maximum(abs(dx*tile.ux+dy*tile.uy)-tile.hx,abs(dx*tile.vx+dy*tile.vy)-tile.hy)
        rise = np.maximum(0.,edge-step*.67)*.094
        np.maximum(beds[crop], tile.meta[1]-.12-rise, out=beds[crop])
        np.minimum(caps[crop], tile.meta[1]-.07+rise, out=caps[crop])
    h = np.maximum(h,np.minimum(beds,caps))

    def protect_floor(origin, yaw, hx, hy, target):
        a = math.radians(yaw)
        c, s = math.cos(a), math.sin(a)
        r = math.ceil((math.hypot(hx,hy)+24.)/step)
        u = round((origin[0]-x[0,0])/step)
        v = round((origin[1]-y[0,0])/step)
        section = np.s_[v-r:v+r+1, u-r:u+r+1]
        dx, dy = x[section]-origin[0], y[section]-origin[1]
        edge = np.maximum(np.abs(dx*c+dy*s)-hx, np.abs(dy*c-dx*s)-hy)
        limit = origin[2]+target+.072*np.maximum(0., edge-step*math.sqrt(2.))
        np.minimum(h[section], limit, out=h[section])

    for r in site["instances"]:
        pid = site["block_part_ids"][r[0]]
        if not pid.startswith("cdi"):
            continue
        b = pieces[pid]["bounds"]
        scale = r[8] if len(r)>8 else 1.
        protect_floor(r[2:5], r[5], b[3]*scale, max(-b[1],b[4])*scale, -.085)
    for house in houses:
        if house.cantina:
            protect_floor(house.center, house.yaw, house.width*.5, house.depth*.5, -.085)
    weights = np.rint(refine(field["weights"])).astype("uint8")
    # The rematched units already use the final site Z. The old delta was
    # for pre-terrace prototypes, so it has no meaning on the new grid.
    field.pop("interior_delta_z_m", None)
    field.update(heights_m=h.round(3).ravel().tolist(), weights=weights.ravel().tolist(),
                 grid_h=shape[0], grid_w=shape[1], grid_res_m=step)
    for p in field["pad_plateaus"]:
        p["blend_m"] = 8.
    return {"dune_range_m": [round(float(sand.min()),3),round(float(sand.max()),3)],
            "lowered_control_points": int(np.sum(h < old+np.minimum(sand,0.)-.01))}


def _raise_groups(site, parts, houses):
    """Move a whole furnished unit when a solid plaza tile crosses its floor.

    CDI foundations extend 4 m down. Never separate a canopy or a domed
    rooftop from its shop or displace the tile used by pedestrians outside.
    """
    rows = site["instances"]
    pids = site["block_part_ids"]
    venues = {(u["archetype"], *u["centre"][:2]):u for u in site["enterable"].values()}
    tiles = OBBIndex(18.)
    for body in _footprints(site, parts):
        if body.tag == "fs_bazaar_plaza_tile_8m":
            tiles.add(body)
    taverns = {h.index:h for h in houses if h.cantina}
    changed = set()
    raises = []
    for i, r in enumerate(rows):
        pid = pids[r[0]]
        if pid.startswith("cdi"):
            anchor = r[2:5]
            unit = venues[pid, *r[2:4]]
            a, b = [n*.5+.19 for n in unit["bounds_m"][:2]]
            box = OBB2D.create(*anchor[:2], a, b, r[5])
            first, end = i, i+1+unit["interior_overlays_count"]
            while end < len(rows) and pids[rows[end][0]].startswith("fs_roof_"):
                end += 1
        elif i in taverns:
            h = taverns[i]
            anchor = h.center
            box = OBB2D.create(*anchor[:2], 8., 4., h.yaw)
            unit = next(q for q in site["enterable"].values() if math.dist(q["centre"],anchor)<.06)
            first, end = i-11, i+35
            assert pids[rows[first][0]] == "fs_foundation_skirt_4m"
            assert pids[rows[end-1][0]] == "fs_comms_dish_scrap"
        else:
            continue
        high = max((q.meta[1] for q in tiles.intersecting_items(box)), default=-999.)
        dz = round(high + .074 - anchor[2], 3)
        if dz <= .0:
            continue
        if dz > .85:
            raise ValueError(f"Excessive plaza intrusion at {i}: {dz}")
        raises.append(dz)
        for k in range(first, end):
            rows[k][4] = round(rows[k][4]+dz,3)
            changed.add(k)
        for key in ("centre", "portal", "rear_portal"):
            if unit.get(key):
                unit[key][2] = round(unit[key][2]+dz,3)
    return changed, raises


def town_grade(site, pieces):
    moved, lifts = _raise_groups(site, pieces, list(adobe_houses(site)))
    homes = list(adobe_houses(site))
    stats = _grid(site, pieces, homes)
    stats.update(lifted_groups=len(lifts), max_lift_m=max(lifts,default=0.), lifted_instances=len(moved))
    return homes, moved, stats
