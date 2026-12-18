"""Fit the planetary surface and exact building openings to Meridian NEXT."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from .city_profile import meridian_shore_y, river_signed_dist
from .geom2d import OBB2D


def _clearings(filled, origin, step):
    # Merge runs of occupied cells into tight rectangles. A single large
    # clearing across both riverbanks would sterilize the outside hills.
    x0, y0 = origin
    boxes, active = [], {}
    for j, row in enumerate(filled):
        current = {}
        edges = np.flatnonzero(np.diff(np.r_[False, row, False].astype(np.int8)))
        for a, b in edges.reshape((-1, 2)):
            key = int(a), int(b)
            top = y0 + (j + .5)*step
            if key in active:
                box = active[key]
                box["max"][1] = top
            else:
                box = {"min": [x0 + (int(a)-.5)*step, top-step, -35.],
                       "max": [x0 + (int(b)-.5)*step, top, 110.], "yaw_deg": 0.}
                boxes.append(box)
            current[key] = box
        active = current
    return boxes


def fit_terrain(site, geometry, profile):
    step = 16.
    xmin, ymin, xmax, ymax = -3968., -1056., 3968., 3040.
    width = round((xmax-xmin)/step)+1
    height = round((ymax-ymin)/step)+1
    image = Image.new("F", (width, height), 1e4)
    draw = ImageDraw.Draw(image)

    def pixel(p):
        return round((p[0] - xmin)/step), round((p[1] - ymin)/step)

    # Rasterize the lowest surface that can obscure a terrain cell. Expand
    # one grid sample so bilinear interpolation never lifts a hill through
    # the low side of the corresponding road or a flat building floor.
    surfaces = []
    for chunk in geometry["chunks"]:
        for ter in chunk["terraces"]:
            surfaces.append((ter["poly"], ter["z"] - .58))
        for road in chunk["streets"]:
            a, b = road["p0"], road["p1"]
            yaw = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
            deck = OBB2D.create((a[0]+b[0])*.5, (a[1]+b[1])*.5, math.dist(a[:2], b[:2])*.5,
                                road["width_m"]*.5 + road["sidewalk_m"], yaw)
            surfaces.append((deck.corners(), min(a[2], b[2]) - .55))
        for quay in chunk["quay_walls"]:
            surfaces.append(([quay["p0"], quay["p1"]], min(quay["p0"][2], quay["p1"][2]) - .40))
    pits = []
    for chunk in geometry["chunks"]:
        for plaza in chunk.get("station_aprons", []):
            surface = (plaza["ring"], plaza["origin"][2] - (7.4 if plaza["underground"] else .55))
            (pits if plaza["underground"] else surfaces).append(surface)
            if "stair_cut" in plaza:
                surfaces.append((plaza["stair_cut"], min(plaza["origin"][2], plaza["link"]["p1"][2]) - .55))
    for poly, z in sorted(surfaces + pits, key=lambda p: -p[1]):
        draw.polygon([pixel(p) for p in poly], fill=z)
    ceiling = ndimage.minimum_filter(np.asarray(image), size=3)
    footprint = ceiling < 1e3
    distance = ndimage.distance_transform_edt(~footprint)*step
    natural = np.empty_like(ceiling, dtype="f8")
    for j in range(height):
        y = ymin + step*j
        for i in range(width):
            x = xmin + step*i
            coast = min(y - meridian_shore_y(x), river_signed_dist(x, y))
            if coast < 0:
                natural[j, i] = max(-20., coast*.38 - 2.)
            else:
                natural[j, i] = profile.elevation_fn(x, y) - .62
    # Blend over an irregular buffer around the developed parcels. Let
    # the simulation handle additional falloff outside the grid itself.
    t = np.clip((distance - 90.) / 480., 0., 1.)
    weights = np.rint(255 * (1. - t*t*(3. - 2.*t))).astype("u1")
    field = np.minimum(natural, ceiling)
    # Retaining walls are seaward of the boulevard centre line. The
    # analytic coastline lay up to 18 m *outside* their faces, leaving
    # muddy shelves in the tide channel. Cut behind the actual coast and
    # allow for the full bilinear sample kernel and the runtime land mesh.
    front = [p for chunk in geometry["chunks"] for wall in chunk["quay_walls"]
             for p in (wall["p0"],wall["p1"]) if -140.<p[0]<500. and 120.<p[1]<410.]
    if front:
        sx,sy = np.array(sorted(front)).T[:2]
        xx,yy = np.meshgrid(xmin+step*np.arange(width),ymin+step*np.arange(height))
        yy_front = np.interp(xx,sx,sy)
        under = np.maximum(0., yy-yy_front-20.)
        edge = np.maximum(0.,np.maximum(-61.-xx,xx-433.))
        bed = -8.2+.52*under+.19*edge
        field = np.minimum(field,bed)
    site["terrace_field"] = {
        "schema": "spacegame_terrace_field_v1", "city_id": site["name"], "datum_z_m": 0.,
        "origin_x_m": xmin, "origin_y_m": ymin, "grid_res_m": step, "grid_w": width, "grid_h": height,
        "inner_radius_m": 4450., "blend_m": 620., "heights_m": field.round(2).ravel().tolist(),
        "weights": weights.ravel().tolist(),
    }
    site["clear_boxes"] = _clearings(footprint, (xmin, ymin), step)
    site["bounds"]["z"] = [-48., 600.]
    site["flat_radius_m"] = 4450.
    site["blend_radius_m"] = 620.
    return len(pits)
