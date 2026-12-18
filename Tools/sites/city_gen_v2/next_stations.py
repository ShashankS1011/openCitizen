"""Keep transit entrances walkable where different street grades meet."""

from __future__ import annotations

import json
import math
from types import SimpleNamespace

from .next_routes import SURVEY, blocked, transform
from .geom2d import OBB2D
from .surface_validation import surface_delta, tiles


def dry_platforms(site, geometry):
    """Keep excavated platforms above the continuous Arden ocean mesh.

    The underground train floor is six metres below the pavilion entrance.
    At the four lowest stops use an elevated concourse and a stair down to
    street level. Preserve the actual quay elevation at the water's edge.
    """
    old_grade = {}
    for index, row in enumerate(site["instances"]):
        if site["block_part_ids"][row[0]] != "cdi2_interior_underground_tram_station_24m" or row[4] >= 7.5:
            continue
        old_grade[index] = row[4]
        row[4] = 7.5
        for chunk in geometry["chunks"]:
            for span in chunk["interchange_links"]:
                raised = False
                for point in (span["p0"], span["p1"]):
                    if math.dist(point[:2], row[2:4]) < 14.8 and abs(point[2]-old_grade[index]) < .55:
                        point[2] = row[4]
                        raised = True
                if raised and abs(span["p1"][2]-span["p0"][2]) > .8:
                    span["kind"] = "elevated_stair_bridge"
    return old_grade


def ground_stations(site, geometry, scene, roads, old_grade):
    parts = json.loads(SURVEY.read_text())
    start = len(geometry["chunks"]) + site["counts"]["total_buildings"]
    proposals = []
    samples = []
    for row_no, row in enumerate(site["instances"][start:], start):
        part = site["block_part_ids"][row[0]]
        if part not in parts:
            continue
        survey = parts[part]
        origin, yaw = row[2:5], row[5]
        lo, hi = survey["bounds_min"], survey["bounds_max"]
        w, front, back = max(abs(lo[0]), hi[0]) + .60, -lo[1]+.55, hi[1]+.60
        ring = [transform(origin, yaw, (x, y, 0.))[:2]
                for x, y in ((-w, -front), (w, -front), (w, back), (-w, back))]
        apron = dict(origin=origin, yaw_deg=yaw, ring=ring, half_width=w, front=front, back=back,
                     underground="underground" in part)
        entry = survey["entries"][0]
        ax = entry["approach_x"]
        options = []
        offsets = (0., -3., 3., -5., 5.) if apron["underground"] else (0.,)
        approach_z = old_grade.get(row_no, origin[2])
        apron["podium_m"] = round(origin[2] - approach_z, 3)
        for dx in offsets:
            for run in (2.8, 4., 5.5, 7., 9., 11., 13.5, 16.):
                endpoint = transform(origin, yaw, (ax+dx, -front-run, 0.))
                center = transform(origin, yaw, (ax+dx, -front-.5*run, 0.))
                corridor = OBB2D.create(*center[:2], 1.45, run*.5+.6, yaw)
                if not blocked(scene, corridor, approach_z + .18, origin[2] + 2.25, row_no):
                    options.append((len(samples), run, dx))
                    samples.append(endpoint)
        proposals.append((row_no, row, part, entry, apron, options))

    floor = surface_delta(samples, tiles(geometry, roads), below=6., above=5.)
    entries = []
    for row_no, row, part, entry, apron, options in proposals:
        origin, yaw = apron["origin"], apron["yaw_deg"]
        chunk = min(geometry["chunks"], key=lambda c: math.dist(c["origin"][:2], origin[:2]))
        chunk.setdefault("station_aprons", []).append(apron)
        for c in geometry["chunks"]:
            if max(abs(origin[i]-c["origin"][i]) for i in (0, 1)) < geometry["chunk_size_m"] * 1.05:
                c.setdefault("station_cuts", []).append({"ring": apron["ring"], "origin": origin})
        for i, run, shift in options:
            if abs(floor[i]) > run * .42:
                continue
            x = entry["approach_x"] + shift
            p = transform(origin, yaw, (x, -apron["front"], -.024))
            q = samples[i].copy()
            q[2] = round(float(q[2] + floor[i]), 3)
            d = transform(origin, yaw, (entry["approach_x"], entry["pos"][1], 0.))
            # Carve a channel beneath uphill stairs. Otherwise the cliff at
            # the bottom still blocks the entrance even after the deck cut.
            ramp = [transform(origin, yaw, (x+dx, -apron["front"]-dy, 0.))[:2]
                    for dx, dy in ((-1.45, run), (1.45, run), (1.45, 0.), (-1.45, 0.))]
            apron["stair_cut"] = ramp
            for c in geometry["chunks"]:
                if max(abs(origin[k]-c["origin"][k]) for k in (0, 1)) < geometry["chunk_size_m"] * 1.05:
                    c.setdefault("station_cuts", []).append({"ring": ramp, "origin": origin})
            apron["link"] = {"p0": p, "p1": q, "width_m": 2.85}
            bldg = SimpleNamespace(part_id=part, district_id="transit", building_id=row_no-len(geometry["chunks"]))
            entries.append((bldg, row, parts[part], entry, [d, p, q], round(math.dist(d, p) + math.dist(p, q), 2)))
            break
    return entries
