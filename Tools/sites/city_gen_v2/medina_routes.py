"""Join real Mos Karran archways to street-level pedestrian routes.

The frontier town is assembled from individual 4 m walls. Never infer a
room from a mesh name or the size of a tent. Recover complete wall runs,
honour the pierced collision kit and check both the approach and the site
terrain beneath the proposed floor. All coordinates are site-local metres.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

from .city_profile import REGISTRY_PATH
from .geom2d import OBB2D, OBBIndex
from .medina_survey import MEASUREMENTS
from .next_routes import blocked, transform, turn
from .sidewalk_walks import _footprint, _occlusion


ARCH = "fs_wall_arch_door_4m"
GROUND = {"fs_foundation_skirt_4m", "fs_int_floor_4m", "fs_bazaar_plaza_tile_8m", "sh2_starport_pad_24m"}
PITCH = .32
RADIUS = .46


@dataclass
class House:
    index: int
    width: float
    depth: float
    dx: float
    center: list
    yaw: float
    walls: tuple
    cantina: bool
    floor: float = 0.


def adobe_houses(site):
    rows = site["instances"]
    parts = site["block_part_ids"]
    taverns = cKDTree([unit["centre"] for unit in site["enterable"].values()
                       if unit["archetype"] == "fs_native_domed_cantina_16m"])
    # Each finished recipe writes a contiguous run of walls in the local
    # building frame. Match positions, elevations AND orientation, allowing
    # only the centimetre quantisation of the V4 source.
    recipes = []
    for w, d, dx in ((16, 8, -2), (12, 8, 0), (8, 8, -2), (8, 4, -2)):
        pts = [(x-dx, y, angle) for x in range(2-w//2, w//2, 4) for y, angle in ((0, 180), (d, 0))]
        pts += [(x-dx, y, angle) for x, angle in ((-w//2, 90), (w//2, 270)) for y in range(2, d, 4)]
        recipes.append((w, d, dx, set(pts)))
    for index, record in enumerate(rows):
        if parts[record[0]] != ARCH:
            continue
        yaw = round((180.+record[5]) % 360., 3)
        found = {}
        for i in range(max(index-6, 0), min(index+23, len(rows))):
            row = rows[i]
            pid = parts[row[0]]
            if not (pid.startswith("fs_wall_") or pid == "fs_curved_bay_4m") or abs(row[4]-record[4]) > .025:
                continue
            x, y = turn(row[2]-record[2], row[3]-record[3], -yaw)
            angle = (row[5]-yaw) % 360.
            if math.hypot(x-round(x), y-round(y)) < .058 and abs(angle-round(angle)) < .04:
                found[round(x), round(y), round(angle) % 360] = i
        for w, d, dx, pts in recipes:
            if not found.keys() >= pts:
                continue
            center = transform(record[2:5], yaw, (-dx, d*.5, 0.))
            ids = tuple(sorted(found[p] for p in pts))
            yield House(index, w, d, dx, center, yaw, ids, taverns.query(center)[0] < .056)
            break


def detail(kind, material, at, size, room_id=""):
    return {"kind": kind, "material": material, "room_id": room_id,
            "local_center": [round(v, 3) for v in at], "size_m": [round(v, 3) for v in size]}


def parts_and_bounds():
    measured = json.loads(MEASUREMENTS.read_text())
    table = json.loads(REGISTRY_PATH.read_text())
    pieces = {p["id"]: {"bounds": p["bounds_min"]+p["bounds_max"]}
              for kit in table["modular_kits"] for p in kit["parts"] if p.get("bounds_min")}
    pieces.update(measured)
    return pieces


def _footprints(site, parts):
    for i, row in enumerate(site["instances"]):
        pid = site["block_part_ids"][row[0]]
        x, y, z, yaw = row[2:6]
        scale = row[8] if len(row)>8 else 1.
        spec = parts[pid]
        for box in spec.get("collision", [spec["bounds"]]):
            a, b, low, c, d, high = [v*scale for v in box]
            dx, dy = turn((a+c)*.5, (b+d)*.5, yaw)
            yield OBB2D.create(x+dx, y+dy, .5*(c-a), .5*(d-b), yaw,
                               tag=pid, meta=(z+low, z+high, i))


class MedinaMap:
    """A multi-source distance field from the landed street network.

    Heights use the same bilinear terrain field as gameplay with the
    plaza tile tops folded in at street resolution. A source must itself
    have free shoulder clearance. Pitched roofs, stairs and bridges never
    seed a route just because their projection crosses an alley.
    """
    def __init__(self, site, parts, houses):
        self.site = site
        terrain = site["terrace_field"]
        self.step = terrain["grid_res_m"]
        self.origin = (terrain["origin_x_m"], terrain["origin_y_m"])
        self.terrain = np.asarray(terrain["heights_m"]).reshape((terrain["grid_h"], terrain["grid_w"]))
        self.stamps = [(pad["x"], pad["y"], pad["radius_m"]+1.5, pad["blend_m"],
                        math.cos(math.radians(pad["yaw_deg"])), math.sin(math.radians(pad["yaw_deg"])),
                        pad["z_m"]) for pad in terrain["pad_plateaus"]]
        self.lo = [site["bounds"][k][0]-5. for k in ("x", "y")]
        shape = tuple(math.ceil((site["bounds"][k][1]-self.lo[i]+5.)/PITCH)
                      for i, k in enumerate(("x", "y")))
        self.width, self.height = shape
        self.scene, self.tiles = OBBIndex(13), OBBIndex(13)
        paths = Image.new("L", shape, 255)
        route = ImageDraw.Draw(paths)
        step_z = Image.new("F", shape, -100.)
        plane = ImageDraw.Draw(step_z)
        for body in _footprints(site, parts):
            if body.tag in GROUND:
                # fs_int_floor is also the plank on a handful of bridges
                # and on some second storeys. It never replaces the street
                # 3.6 m below it. Keep those decks out of the ground mask.
                if body.tag!="fs_int_floor_4m" or body.meta[1]<self.terrain_z(body.cx,body.cy)+1.72:
                    self.tiles.add(body)
                continue
            self.scene.add(body)
            low, high, i = body.meta
            grade = self.terrain_z(body.cx, body.cy)
            if high < grade + .18 or low > grade+2.18:
                continue
            if body.tag in ("fs_wall_adobe_4m", "fs_wall_corrugated_4m", "fs_wall_window_shutter_4m"):
                pad = RADIUS
            else:
                pad = RADIUS + .06
            inflated = OBB2D.create(body.cx, body.cy, body.hx+pad, body.hy+pad, body.yaw_deg)
            route.polygon([self.cell(*p) for p in inflated.corners()], fill=254)
        # Keep each room out of the public routing mask, including the
        # accessible native homes whose individual wall arches are open.
        for h in houses:
            box = OBB2D.create(*h.center[:2], h.width*.5+.72, h.depth*.5+.72, h.yaw)
            route.polygon([self.cell(*p) for p in box.corners()], fill=254)
        for block in sorted(self.tiles.items, key=lambda b: b.meta[1]):
            plane.polygon([self.cell(*p) for p in block.corners()], fill=block.meta[1])

        # Rasterise in strips to avoid a second city-sized float64 buffer.
        grade = np.empty(shape[::-1], dtype="f")
        uv = (self.lo[0]+np.arange(shape[0])*PITCH-self.origin[0])/self.step
        ix, u = np.floor(uv).astype(int), uv % 1.
        sx = self.terrain[:, ix]*(1.-u)+self.terrain[:, ix+1]*u
        for j in range(shape[1]):
            k = (self.lo[1]+j*PITCH-self.origin[1])/self.step
            value = sx[int(k)]*(1.-k % 1.)+sx[int(k)+1]*(k % 1.)
            grade[j] = value
        from .medina_land import with_pad_guards
        for pad in terrain["pad_plateaus"]:
            ci, cj = self.cell(pad["x"], pad["y"])
            radius = math.ceil((1.45*(pad["radius_m"]+1.5)+pad["blend_m"]+1.)/PITCH)
            vals = np.arange(-radius, radius+1)
            x, y = np.meshgrid(self.lo[0]+(ci+vals)*PITCH, self.lo[1]+(cj+vals)*PITCH)
            crop = np.s_[cj-radius:cj+radius+1, ci-radius:ci+radius+1]
            grade[crop] = with_pad_guards({"pad_plateaus":[pad]}, x, y, grade[crop])
        np.maximum(grade, np.asarray(step_z), out=grade)
        grid = np.array(paths)
        for axis in range(2):
            cliff = np.abs(np.diff(grade, axis=axis)) > .255
            (grid[:, 1:] if axis else grid[1:])[cliff] = 254
        grid[[0,-1], :], grid[:, [0,-1]] = 254, 254
        for walk in site["walk_paths"]:
            if walk["name"].startswith("walk_rooftop"):
                continue
            for a, b in zip(walk["points"], walk["points"][1:]):
                q = np.linspace(a, b, max(2, math.ceil(math.dist(a, b)/.18)))
                i, j = np.rint((q[:, :2]-self.lo)/PITCH).astype(int).T
                ok = ((i>0) & (j>0) & (i<shape[0]-1) & (j<shape[1]-1))
                i, j = i[ok], j[ok]
                clear = (grid[j,i] == 255) & (np.abs(grade[j,i]-q[ok,2]) < .56)
                grid[j[clear], i[clear]] = 0

        # Safe landing pads are themselves valid public destinations. Use
        # the cooked square footprint, not the much larger clearance radius
        # kept free for approaching vehicles.
        for pad in site["pads"]:
            i, j = self.cell(*pad["centre"][:2])
            extent = round(7./PITCH)
            inner = grid[j-extent:j+extent+1, i-extent:i+extent+1]
            inner[inner==255] = 0
        flat = grid.ravel()
        front = np.flatnonzero(flat == 0).astype("i4")
        steps = np.array([1, -1, shape[0], -shape[0]], dtype="i4")
        for distance in range(1, 160):
            adj = (front[:, None]+steps).ravel()
            front = np.unique(adj[flat[adj] == 255])
            if not len(front):
                break
            flat[front] = distance
        self.distances, self.grade = grid, grade

    def terrain_z(self, x, y):
        u, v = (x-self.origin[0])/self.step, (y-self.origin[1])/self.step
        i, j = int(u), int(v)
        u, v = u-i, v-j
        h = self.terrain
        z = float((h[j,i]*(1.-u)+h[j,i+1]*u)*(1.-v)+(h[j+1,i]*(1.-u)+h[j+1,i+1]*u)*v)
        for cx, cy, half, blend, c, s, target in self.stamps:
            dx, dy = x-cx, y-cy
            if max(abs(dx), abs(dy)) > 1.42*half+blend:
                continue
            a, b = abs(dx*c+dy*s)-half, abs(dy*c-dx*s)-half
            sd = math.hypot(max(a,0.), max(b,0.))+min(max(a,b),0.)
            if sd >= blend:
                continue
            t = max(0.,sd/blend)
            z = target+(z-target)*(t*t*(3.-2.*t))
            if sd < 3.7 and z > target-.18:
                t = max(0., (sd-1.2)/2.5)
                z = target-.18+(z-target+.18)*(t*t*(3.-2.*t))
        return z

    def cell(self, x, y):
        return round((x-self.lo[0])/PITCH), round((y-self.lo[1])/PITCH)

    def floor_z(self, x, y):
        z = self.terrain_z(x, y)
        for i in self.tiles.query_indices(x, y, x, y):
            o = self.tiles.items[i]
            if o.contains_point(x, y):
                z = max(z, o.meta[1])
        return z

    def route(self, landing):
        """Return waypoints from the outer stair tread to a street line."""
        i, j = self.cell(*landing[:2])
        distance = int(self.distances[j,i])
        if distance >= 160:
            return []
        turns = [landing]
        last = (0, 0)
        for n in range(distance, 0, -1):
            for di, dj in (last, (1,0), (-1,0), (0,1), (0,-1)):
                if self.distances[j+dj, i+di] == n-1:
                    break
            else:
                return []
            if last != (di, dj):
                turns.append(self.position(i, j))
            last = di, dj
            i, j = i+di, j+dj
        turns.append(self.position(i, j))
        return self.check_path(turns)

    def position(self, i, j):
        x = round(self.lo[0]+PITCH*i, 3)
        y = round(self.lo[1]+PITCH*j, 3)
        return [x, y, round(self.floor_z(x,y), 3)]

    def check_path(self, points, radius=.355):
        """Resolve exact heights *after* grid routing, including tile seams.

        The masks are a fast rejection test. Raster cell rounding can paint
        an apron up to a cell too far, so check continuous clearance on
        each leg and resample against the measured collision outlines.
        """
        route = [points[0]]
        for a,b in zip(points, points[1:]):
            d = math.dist(a[:2], b[:2])
            if d < .001:
                continue
            count = math.ceil(d/.14)
            lane = _footprint(a,b,radius)
            probes = {k/count for k in range(1,count+1)}
            for tile in self.tiles.intersecting_items(lane):
                interval = _occlusion(a,b,tile,0.)
                if interval:
                    for t in interval:
                        if .0001<t<.9999:
                            probes.update((max(0.,t-.002/d),min(1.,t+.002/d)))
            px, py, previous = a
            low = high = previous
            for t in sorted(probes):
                x,y = (round(p+(q-p)*t,3) for p,q in zip(a[:2],b[:2]))
                h = round(self.floor_z(x,y),3)
                if abs(h-previous)>.269:
                    return []
                if abs(h-route[-1][2])>.269:
                    route.append([px,py,previous])
                low, high = min(low,h), max(high,h)
                previous, px, py = h, x, y
            if blocked(self.scene, lane, low+.18, high+2.05):
                return []
            route.append([b[0],b[1],previous])
        return route

    def approach(self, origin, yaw, dx, offset, z, owner=None, *, compact=False):
        # Place narrow sandstone treads only where the natural apron falls
        # away. An approach corridor is an actual clearance volume and
        # needs to fit beside market booths, awning uprights and walls.
        def at(x, y, h):
            return transform(origin, yaw, (dx+x, offset-y, h-origin[2]))
        door = at(0., .34, z)
        lengths = ((1.12,1.28,1.43,1.56,1.72,1.91,2.13,2.34,2.65,3.1,3.45,3.89)
                   if compact else (1.55, 1.16, 2.05, 2.6, 3.2, 3.9))
        straight = ((v, 0.) for v in lengths)
        shoulder_turn = ((length, side) for length in (1.48, 1.96) for side in (-.46, .46))
        for length, side in (*straight, *shoulder_turn):
            end = at(side, length, z)
            end[2] = round(self.floor_z(*end[:2]), 3)
            route = self.route(end)
            if not route or end[2]-z > .22 or z-end[2] > length*(.57 if compact else .42):
                continue
            shoulder = _footprint(door, end, .475)
            if blocked(self.scene, shoulder, min(z,end[2])+.17, max(z,end[2])+2.16, owner):
                continue
            n = max(1, math.ceil((z-end[2])/(.214 if compact else .18)))
            run = (length-.235)/n
            if run < (.305 if compact else .33) or (side and n>1):
                continue
            steps = []
            valid = True
            for j in range(n):
                h = z+(end[2]-z)*j/n
                y = .19+run*(j+.5)
                heights = [self.floor_z(*at(x, y+dy, h)[:2]) for x in (-.61, 0., .61)
                           for dy in (-.49*run, 0., .49*run)]
                if max(heights) > h+.155:
                    valid = False
                    break
                if n > 1 or min(heights) < z-.075:
                    depth = max(.28, h-min(heights)+.16)
                    steps.append(detail("medina_step", "sandstone",
                                        (dx, offset-y, h-origin[2]-depth*.5),
                                        (1.64, run+.018, depth)))
            if valid:
                if owner is None or steps:
                    # Carry the higher finished floor through both jambs.
                    # A tiny recess avoids coplanar faces on the first tread.
                    depth = max(.23, z-self.floor_z(*at(0.,0.,z)[:2])+.14)
                    steps.append(detail("medina_step", "sandstone", (dx, offset, z-origin[2]-depth*.5-.006),
                                        (1.79, .462, depth)))
                # A shortest path can double back across its own landing.
                # Reject cuts across the high side of a staircase.
                crossing = False
                for step in steps:
                    u,v,w = step["size_m"]
                    x,y,zs = transform(origin,yaw,step["local_center"])
                    tread = OBB2D.create(x,y,.5*u,.5*v,yaw)
                    if any(zs+.5*w>min(a[2],b[2])+.22 and _occlusion(a,b,tread,.19)
                           for a,b in zip(route,route[1:])):
                        crossing = True
                        break
                if crossing:
                    continue
                # Check the whole transition as a character actually meets
                # it, including the last exposed sand at the bottom riser.
                old = z
                for k in range(1, math.ceil(length/.117)+1):
                    t = min(length, k*.117)
                    point = at(side*t/length, t, z)
                    support = self.floor_z(*point[:2])
                    for step in steps:
                        center, size = step["local_center"], step["size_m"]
                        if abs(center[1]-offset+t) < size[1]*.5:
                            support = max(support, origin[2]+center[2]+size[2]*.5)
                    if abs(support-old)>.267:
                        break
                    old = support
                else:
                    return route, steps
        return None

    def floor(self, house):
        hw, hd = house.width*.5, house.depth*.5
        center, yaw = house.center, house.yaw
        # Include interior samples on small adobe homes. A terrace edge
        # can crest inside the roof span even if all its corners are low.
        points = [transform(center, yaw, (x,y,0.))
                  for x in np.linspace(-hw+.22,hw-.22,round(hw)+1)
                  for y in np.linspace(-hd+.22,hd-.22,round(hd)+1)]
        top = max(self.terrain_z(*p[:2]) for p in points)
        inside = OBB2D.create(*center[:2], hw-.13, hd-.13, yaw)
        for tile in self.tiles.intersecting_items(inside):
            if tile.meta[1] < center[2]+1.65:
                top = max(top, tile.meta[1])
        threshold = center[2]+.035
        # Even on the highest accepted sill the wrought-iron arch leaves
        # at least 2.05 m over the shoulders of a 0.68 m-wide character.
        if top-threshold > .362:
            return False
        house.floor = round(max(.045, top-center[2]+.025), 3)
        return True


def reorient_entrance(site, grid, house):
    """Open a back lane when the original arch faces a neighbouring wall.

    Simple dwellings have a symmetric ring of 4 m bays. Exchange the
    *positions* of the arched bay and a flat wall of the same dimensions.
    Never rotate a house, shift a post or touch a named public building.
    """
    if house.cantina:
        return None
    rows,parts = site["instances"],site["block_part_ids"]
    angles = (180.,90.,270.) if house.width==house.depth else (180.,)
    best = None
    for rotation in angles:
        yaw = (house.yaw+rotation)%360.
        point = transform(house.center,yaw,(house.dx,-house.depth*.5,0.))
        row = min(house.walls,key=lambda i:math.dist(rows[i][2:5],point))
        panel = rows[row]
        if math.dist(panel[2:5],point)>.045 or parts[panel[0]] not in (
                "fs_wall_adobe_4m","fs_wall_corrugated_4m","fs_wall_window_shutter_4m"):
            continue
        entry = rows[house.index]
        if entry[6:]!=panel[6:] or abs((panel[5]-yaw)%360.-180.)>.015:
            continue
        adjusted = transform(panel[2:5],yaw,(-house.dx,house.depth*.5,0.))
        candidate = House(house.index,house.width,house.depth,house.dx,adjusted,yaw,
                          house.walls,False,house.floor)
        if not grid.floor(candidate):
            continue
        # The old panel is the only ignored object. It will move to the
        # former doorway. The whole interior stays masked to public routes.
        access = grid.approach(adjusted,yaw,house.dx,-house.depth*.5,
                               adjusted[2]+candidate.floor,row)
        if not access:
            continue
        if not access[1]:
            access[1].append(detail("medina_step","sandstone",
                                    (house.dx,-house.depth*.5,candidate.floor-.147),
                                    (1.79,.462,.282)))
        points,treads = access
        score = sum(math.dist(a,b) for a,b in zip(points,points[1:]))+1.5*len(treads)
        if not best or score<best[0]:
            best = score,candidate,access,row
    return best[1:] if best else None
