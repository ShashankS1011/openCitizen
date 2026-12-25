"""Measure walk-in paths and furniture interaction points from the CDI source GLBs.

Re-run if a city_diversity_interiors_kit mesh changes. The small JSON survey
travels with the generator so rebuilding the city doesn't require the source
art. --maps writes diagnostic cross-sections to an optional output directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

if __package__:
    from .baked_furniture import source_placements, stand_points
else:
    from baked_furniture import source_placements, stand_points

ROOT = Path(__file__).resolve().parents[3]
SURVEY = Path(__file__).with_suffix(".json")
RES = 10  # samples / m
RADIUS = .42  # 34 cm player capsule, plus registration tolerance
INTERACTIONS = ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"



# Survey points face actual counters, panels and benches in the source art.
# Angles are from local +X. Entries are approximate standing positions. The
# solver below only accepts points on clear, connected, floor-supported cells.
OPERATOR = "arch_kitchen_counter_compact"
READER = "arch_wall_terminal_screen"
MECHANIC = "mkh_armor_workbench_station"
WORK = {
    "city_cantina_bar": [(OPERATOR, 5.4, .9, 180), (READER, 1.7, -2.8, 0)],
    "tech_market_shop": [(READER, 4.6, -.2, 90), (READER, -2.0, .1, 180)],
    "medbay_clinic": [(OPERATOR, -5.9, -2.1, -90), (READER, 5.1, 2.1, 90)],
    "apartment_lobby_stairs": [(OPERATOR, -.75, 2.35, -90), (READER, -5.7, -2.8, 180)],
    "industrial_dive_diner": [(OPERATOR, 5.5, 1.5, 180), (READER, .53, 2.2, 0)],
    "transit_skybridge_hall": [(OPERATOR, 7.1, -3, -90), (READER, -8.5, 1.6, -90)],
    "bounty_armory_guild": [(READER, -4.9, 3.1, 180), (READER, 5.4, -2.7, 0)],
    "covered_market_bazaar": [(READER, -7.3, .6, 180), (READER, 7.1, -4.2, 0)],
    "luxury_hotel_lobby": [(OPERATOR, 6.8, 3.3, -90), (READER, -5.2, 1, 180)],
    "ship_parts_garage": [(MECHANIC, -4.8, 5.1, 90), (MECHANIC, 7, 2, 0)],
    "starport_customs_lounge": [(OPERATOR, -9.8, .1, 0), (READER, 3.7, -1.9, 180)],
    "underground_tram_station": [(READER, -7.8, -4.8, -90), (READER, 7.5, -4.8, -90)],
    "concord_security_precinct": [(OPERATOR, -5.6, -4.2, -115), (READER, 5.2, -5.3, 0)],
    "blackmarket_smuggler_den": [(OPERATOR, -.8, .8, -90), (READER, 6.2, -.1, 0)],
    "starport_observation_lounge": [(OPERATOR, -5.6, -2.7, 180), (READER, -.4, 2, 90)],
    "civic_data_archive_library": [(READER, -6, -1, -90), (READER, 5.4, 4.4, -90)],
    "corner_cafe_bakery": [(OPERATOR, -3.7, 4.3, -90), (READER, -1, .25, 90)],
    "walkin_apartment_block": [(OPERATOR, -5.9, 3.9, -90), (READER, 6, -2.4, 0)],
    "stepped_terrace_apartments": [(READER, -.15, -8.1, 90)],
    "cylindrical_atrium_tower": [(OPERATOR, 0, 5.8, -90), (READER, 6.8, -.5, 0)],
    "civic_courthouse_hall": [(READER, -.6, -.4, 90)],
    "weathered_foundry_brewery": [(OPERATOR, -5.6, -4.2, -90), (READER, 4.3, -7.5, 90)],
    "underworld_noodle_alley_block": [(READER, -1, -3.7, 180), (READER, 1.1, 1.4, 0)],
    "cantilever_research_lab": [(READER, 8.4, -2.9, 90)],
    "high_society_embassy_pavilion": [(READER, 0, 7.8, 90)],
    "artdeco_residential_crescent": [(READER, 0, -6.4, 90)],
}

# Actual streamed furniture for the larger halls. The solver checks the
# whole footprint AND the interaction stand, then reserves a clear corridor.
TILL = "arch_checkout_pos_counter"
LOUNGE = "mkhs_designer_accent_armchair_1m"
DESK = "mkl_personal_workstation_desk"
DIRECTORY = "mkl_holo_directory_kiosk"
DISPENSER = "mkl_vending_dispenser_unit"
EXTRAS = {
    "sawtooth_workshop_lofts": [(TILL, -5.5, -4, 0), (DESK, 9.8, 9, 0), (DISPENSER, 14.5, -5, 270)],
    "modular_container_flats": [(DISPENSER, -13.8, -4., 90), (DIRECTORY, 6.2, .3, 90)],
    "covered_market_bazaar": [(TILL, -3, 5.8, 0), (TILL, 3.5, -5.8, 180)],
    "luxury_hotel_lobby": [(LOUNGE, -6, 6.4, 0), (LOUNGE, 6, 6.4, 0)],
    "harbor_maritime_guildhouse": [(TILL, -8., .4, 0), (DESK, -11.5, 7, 0), (DESK, 3.1, 6.5, 0)],
    "skybridge_arcade_galleria": [(TILL, -9.7, -6.2, 180), (DIRECTORY, 2.4, 5.5, 90)],
    "elevated_tram_maglev_transfer_hub": [(DISPENSER, 13.6, -7.4, 270)],
    "cylindrical_atrium_tower": [(LOUNGE, -7.4, -7.5, 135), (DIRECTORY, -8., -1., 90)],
    "starport_observation_lounge": [(LOUNGE, 8.4, 4.7, -30), (LOUNGE, -8.4, 4.7, 30)],
    "concord_security_precinct": [(DESK, -3.4, 6.7, 0)],
    "starport_customs_lounge": [(DIRECTORY, 6., 4.5, 90)],
    "underground_tram_station": [(DISPENSER, 9.8, -4., 270)],
    "civic_data_archive_library": [(DESK, -8.0, 6, 0), (DESK, 8., 6., 0)],
    "cantilever_research_lab": [(DESK, 3, -2.1, 0), (DESK, 13, -2.1, 0)],
    "walkin_apartment_block": [(DISPENSER, 1.9, 6., 0)],
    "high_society_embassy_pavilion": [(LOUNGE, 3, 6, 0), (LOUNGE, -3, 6, 0)],
    "civic_courthouse_hall": [(DIRECTORY, 2.7, -4.6, 90)],
}


def read_triangles(data: bytes) -> np.ndarray:
    """Read the single-transform Blender export. Return XYZ triangles in metres."""
    if data[:4] != b"glTF" or data[16:20] != b"JSON":
        raise ValueError("Expected glTF binary source mesh")
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:end])
    base = end + 8

    def unpack(index, columns):
        accessor = doc["accessors"][index]
        view = doc["bufferViews"][accessor["bufferView"]]
        typ = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[accessor["componentType"]]
        offset = base + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        return np.ndarray((accessor["count"], columns), dtype=typ, buffer=data, offset=offset,
                          strides=(view.get("byteStride", columns * np.dtype(typ).itemsize),
                                   np.dtype(typ).itemsize))

    if len(doc["nodes"]) != 1 or set(doc["nodes"][0]) - {"mesh", "name", "extras"}:
        raise ValueError("Bake object transforms before surveying a CDI mesh")
    groups = []
    for prim in doc["meshes"][0]["primitives"]:
        data_points = unpack(prim["attributes"]["POSITION"], 3)
        points = data_points[:, (0, 2, 1)].copy()
        points[:, 1] *= -1
        groups.append(points[unpack(prim["indices"], 1).reshape((-1, 3))])
    return np.concatenate(groups)


def catalogue():
    base = ROOT / "SourceAssets" / "generated" / "loc_kit"
    for manifest in sorted(base.glob("city_diversity_interiors_kit*/*_manifest.json")):
        yield from json.loads(manifest.read_text())["parts"]


class Survey:
    def __init__(self, part, tris):
        self.part = part
        self.id = part["id"]
        self.center = math.ceil(max(abs(x) for k in ("bounds_min", "bounds_max")
                                   for x in part[k][:2]) + 3) * RES
        self.size = self.center * 2 + 1
        z = tris[:, :, 2]
        bottom, top = z.min(axis=1), z.max(axis=1)
        face_normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        footprint = tris[:, :, :2] * (RES, -RES) + self.center

        def rasterize(which):
            image = Image.new("1", (self.size, self.size), 0)
            draw = ImageDraw.Draw(image)
            for t in np.rint(footprint[which]).astype("i4").reshape((-1, 6)).tolist():
                draw.polygon(t, fill=1)
            return np.asarray(image)

        # Conservative projection. A triangle spanning the walking height
        # excludes its entire footprint. Inclined handrails are never seats.
        def survey_floor(z0):
            solid = rasterize((top > z0+.22) & (bottom < z0+1.98))
            floor = rasterize((bottom > z0-.16) & (top < z0+.2) & (face_normal[:, 2] > .0001))
            clearance = ndimage.distance_transform_edt(~solid) / RES
            free = (clearance >= RADIUS) & floor
            islands, _ = ndimage.label(free)
            return solid, floor, clearance, free, islands

        self.solid, self.floor, self.clearance, self.free, self.islands = survey_floor(0.)
        self.portals = [p for p in part["portals"] if p["pos"][2] == 0 and p["normal"][1] == -1]
        self.entries = []
        for portal in self.portals:
            entry = self.approach(portal)
            if entry:
                self.entries.append(entry)
        self.active = np.isin(self.islands, [v["island"] for v in self.entries])
        self.stations = []
        self.connected = {0.: self.active.copy()}
        # An upper-floor chair is only a candidate if its side of the room
        # shares a walkable floor island with the landing of an authored
        # stair. A desk visible through a sealed window does not qualify.
        if self.entries:
            for z0 in sorted(part["floor_z_levels"], key=abs):
                if z0 == 0.:
                    continue
                landings = [link["to"] for link in part.get("stair_links", [])
                            if link["to"][2] == z0 and link["from"][2] in self.connected]
                if not landings:
                    continue
                islands = survey_floor(z0)[-1]
                reachable = np.zeros(self.active.shape, dtype=bool)
                for x, y, _ in landings:
                    i, j = self.grid(x, y)
                    ids = np.unique(islands[i-18:i+19, j-18:j+19])
                    reachable |= np.isin(islands, ids[ids != 0])
                self.connected[z0] = reachable

    def grid(self, x, y):
        return self.center - round(y * RES), self.center + round(x * RES)

    def local(self, ij):
        i, j = ij
        return [round(float((j - self.center) / RES), 2), round(float((self.center - i) / RES), 2), 0.]

    def approach(self, portal):
        px, py, _ = portal["pos"]
        hh = portal["width_m"] * .5 - RADIUS
        i, _ = self.grid(px, py)
        j0, j1 = self.grid(px - hh, py)[1], self.grid(px + hh, py)[1]
        street = self.part["bounds_min"][1] - .25
        outside = self.grid(0, street)[0]
        candidates = []
        for j in range(j0, j1 + 1):
            aisle = self.clearance[i - 10:outside + 1, j]
            if np.min(aisle) < RADIUS or not self.free[i - 10, j]:
                continue
            candidates.append((min(1.0, float(np.min(aisle))) - .25 * abs((j - self.center) / RES - px), j))
        if not candidates:
            return None
        j = max(candidates)[1]
        island = int(self.islands[i - 10, j])
        rows, cols = np.where(self.islands == island)
        depth = float((i - rows.min()) / RES)
        if depth < 2.4:
            return None
        return dict(portal, island=island, approach_x=round((j - self.center) / RES, 2),
                    interior_depth_m=depth, reachable_area_m2=round(len(rows) / (RES * RES), 2))

    def furnish(self, definitions, baked=()):
        if not self.entries:
            return
        name = self.id.split("_", 1)[1].removeprefix("interior_").rsplit("_", 1)[0]
        rr, cc = np.indices(self.solid.shape)
        xx, yy = (cc - self.center) / RES, (self.center - rr) / RES
        available = self.connected[0.]
        for entry in self.entries:
            available &= (abs(xx - entry["approach_x"]) > 1.2) | (yy > entry["pos"][1] + 3.)
        for kind, loc, yaw, scale in baked:
            if kind not in definitions or "crate" in kind:
                continue
            z0 = min(self.connected, key=lambda z: abs(z-loc[2]))
            if abs(z0-loc[2]) > .12:
                continue
            free = self.connected[z0]
            stands = list(stand_points(definitions[kind], loc, yaw, scale))
            if not stands or not all(free[self.grid(x, y)] for x, y, _ in stands):
                continue
            self.stations.append(dict(part_id=kind, category="embedded", local_pos=list(loc),
                                      yaw_deg=yaw, scale=scale, stands=stands, baked=True))
            for x, y, _ in stands:
                free &= (xx-x)**2 + (yy-y)**2 > 1.05**2

        available &= self.clearance >= .52
        has_directory = any(p["part_id"] in (DIRECTORY, DISPENSER) and p["local_pos"][2] < .1
                            for p in self.stations)
        for kind, x, y, facing in WORK.get(name, []):
            if has_directory and kind == READER:
                continue
            dist = np.hypot(xx - x, yy - y)
            candidates = available & (dist < .85)
            if not candidates.any():
                continue
            ij = np.unravel_index(np.argmin(np.where(candidates, dist, np.inf)), dist.shape)
            slot = definitions[kind]["slots"][0]
            yaw = math.radians(facing) - math.atan2(slot["facing_local"][1], slot["facing_local"][0])
            sx, sy, _ = slot["entry_stand_local_m"]
            ax, ay, _ = stand = self.local(ij)
            loc = [round(ax - sx * math.cos(yaw) + sy * math.sin(yaw), 3),
                   round(ay - sx * math.sin(yaw) - sy * math.cos(yaw), 3), 0.]
            self.stations.insert(0 if kind != READER else len(self.stations),
                                 dict(part_id=kind, category="embedded", local_pos=loc,
                                      yaw_deg=round(math.degrees(yaw), 3), stands=[stand]))
            available &= (xx - ax)**2 + (yy - ay)**2 > 1.5**2
        for kind, x, y, yaw in EXTRAS.get(name, []):
            desc = definitions[kind]
            lo, hi = (desc["mesh_bounds_local_m"][k] for k in ("min", "max"))
            r = math.radians(yaw)
            c, s = math.cos(r), math.sin(r)
            u, v = (xx-x)*c + (yy-y)*s, (yy-y)*c - (xx-x)*s
            footprint = (u > lo[0] - .12) & (u < hi[0] + .12) & (v > lo[1] - .12) & (v < hi[1] + .12)
            if not np.all(available[footprint]):
                continue
            stands = []
            for slot in desc["slots"]:
                dx, dy, _ = slot["entry_stand_local_m"]
                stands.append([round(x + dx*c - dy*s, 3), round(y + dx*s + dy*c, 3), 0.])
            if not all(available[self.grid(a, b)] for a, b, _ in stands):
                continue
            self.stations.append(dict(part_id=kind, category="furniture", local_pos=[x, y, 0.],
                                      yaw_deg=yaw, stands=stands))
            available &= ndimage.distance_transform_edt(~footprint) > RES
            for a, b, _ in stands:
                available &= (xx - a)**2 + (yy - b)**2 > 1.5**2

    def map(self, target):
        rgb = np.empty((self.size, self.size, 3), dtype="u1")
        rgb[:] = [30, 36, 45]
        rgb[self.floor] = [54, 66, 80]
        rgb[self.solid] = [216, 204, 184]
        rgb[self.free] = [63, 94, 138]
        rgb[self.active] = [35, 126, 112]
        image = Image.fromarray(rgb).resize((self.size * 2, self.size * 2), Image.Resampling.NEAREST)
        draw = ImageDraw.Draw(image)
        for xy in range(-20, 21, 2):
            i, j = self.grid(xy, xy)
            x, y, zero = 2*j, 2*i, self.center*2
            if x < 0 or y < 0:
                continue
            draw.text((x - 7, 2), str(xy), "white")
            draw.text((0, y - 5), str(xy), "white")
            for k in range(-20, 21):
                u, v = self.grid(k, k)
                draw.point((2*v, y), "white")
                draw.point((x, 2*u), "white")
            if not xy:
                draw.line((0, zero, self.size*2, zero), "#86b5bb")
                draw.line((zero, 0, zero, self.size*2), "#86b5bb")
        for entry in self.entries:
            i, j = self.grid(entry["approach_x"], entry["pos"][1])
            draw.line((j*2, self.size*2, j*2, i*2 - 26), "#ead745", 4)
        for station in self.stations:
            for x, y, z in station["stands"]:
                i, j = self.grid(x, y)
                draw.ellipse((j*2-7, i*2-7, j*2+7, i*2+7), fill="#ed5c3e")
        image.save(target / (self.id + ".png"))

    def record(self, data):
        return {"source_sha256": hashlib.sha256(data).hexdigest(),
                "bounds_min": self.part["bounds_min"], "bounds_max": self.part["bounds_max"],
                "levels": self.part["floor_z_levels"], "tier": self.part["culture_tier"],
                "entries": self.entries, "stations": self.stations}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", type=Path)
    ap.add_argument("--out", type=Path, default=SURVEY)
    args = ap.parse_args()
    records = {}
    defs = {p["part_id"]: p for p in json.loads(INTERACTIONS.read_text())["props"]}
    baked = source_placements(ROOT, defs)
    if args.maps:
        args.maps.mkdir(parents=True, exist_ok=True)
    for part in catalogue():
        data = (ROOT / part["visual_glb"]).read_bytes()
        survey = Survey(part, read_triangles(data))
        survey.furnish(defs, baked.get(part["id"], ()))
        if args.maps:
            survey.map(args.maps)
        if survey.entries:
            records[survey.id] = survey.record(data)
        print(f"{survey.id}: {len(survey.entries)} openings, {survey.active.sum()/100:.1f} m², {len(survey.stations)} stations")
    if not records:
        raise ValueError("No CDI source art was found")
    args.out.write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
