"""Furnish the rooms behind Kharis adobe arches.

Physical shells are already present in the city. The streaming layer adds
a level flagstone floor, shaded soffit, internal partitions and furniture.
Keep a continuous walking island from the arch to every advertised activity.
"""
from __future__ import annotations

import math
from random import Random

import numpy as np
from scipy import ndimage

from .baked_furniture import stand_points
from .geom2d import OBB2D, obb_intersects
from .medina_routes import ARCH, detail
from .next_routes import transform, turn

# Functions of the rooms determine what a player can actually do there.
# The first entries are preferred workstations, counters and seating. Later
# entries are wall furniture and the room-specific small props.
SPICE = "arch_kharis_spice_rack"
JARS = "arch_kharis_amphora_cluster"
TEA = "arch_kharis_low_table_cushions"
TILL = "arch_checkout_pos_counter"
STOOL = "mku_metal_milk_crate_stack_1m"
LOCKER = "arch_locker_rusted"
CARGO = "mkf_strapped_cargo_cluster"
DESK = "arch_cluttered_desk_gritty"
TERMINAL = "arch_wall_terminal_screen"
TABLE = "arch_cafe_bistro_table"
LAMP = "arch_nightstand_lamp"
BOOKS = "arch_bookshelf_tall"
TOOLS = "mkf_tool_workbench_4m"
PARTS = "arch_industrial_parts_rack"
MEAL = "arch_dining_table_set"
GALLEY = "arch_kitchen_counter_compact"
BEDS = "arch_bunk_metal_tenement"
CARPETS = ("terracotta_kilim_rug", "woven_wool_rug", "terracotta_kilim_rug")
STOCK = {
    "spice_shop": (TILL, SPICE, TEA, SPICE, JARS, "arch_window_display_plinth", JARS),
    "tea_room": (TEA, TABLE, SPICE, JARS, "arch_credenza_low", LAMP),
    "water_trade": (TILL, "mkf_water_cistern_pod", TEA, JARS, "mkf_aeroponic_foliage_cluster", JARS),
    "repair_workshop": (TOOLS, PARTS, STOOL, "mkf_cable_reel_and_hoses", LOCKER, CARGO),
    "book_shop": (DESK, BOOKS, TEA, BOOKS, LAMP, "arch_filing_cabinet"),
    "dispatch": (DESK, TERMINAL, "arch_filing_cabinet", LOCKER, "arch_server_rack_bay", LAMP),
    "hostel_lobby": (TILL, DESK, TEA, BOOKS, "arch_credenza_low", JARS),
    "noodle_bar": ("mku_noodle_bar_counter_4m", TEA, TABLE, SPICE, "mku_worn_holo_menu_board_2m", JARS),
    "dry_goods_market": ("mkf_street_kiosk_counter_4m", "arch_retail_shelf_aisle", STOOL, SPICE, CARGO),
    "diner": ("mkf_padded_booth_table_4m", TABLE, GALLEY, "mkf_holo_bounty_jukebox", JARS, LAMP),
    "signal_shop": (TERMINAL, DESK, "arch_server_rack_bay", "mku_grimy_vending_kiosk_2m", LOCKER, STOOL),
    "home": (TEA, GALLEY, "arch_wardrobe_closet", JARS, "arch_credenza_low", LAMP),
    "kitchen": (GALLEY, MEAL, SPICE, JARS, "arch_credenza_low"),
    "bunk_room": (BEDS, BEDS, LOCKER, LAMP, STOOL),
    "bedroom": ("arch_bed_double", LAMP, "arch_wardrobe_closet", "arch_credenza_low", JARS),
    "store": (STOOL, "arch_stockroom_pallet_rack", CARGO, JARS, LOCKER),
    "study": (DESK, BOOKS, "arch_filing_cabinet", LAMP, JARS),
    "salvage_shop": (TILL, TOOLS, PARTS, STOOL, "arch_industrial_gantry_workbench", CARGO),
    "courier_office": (TERMINAL, DESK, CARGO, "arch_filing_cabinet", STOOL, LOCKER),
    "clinic": ("mkl_medbay_scanner_bed", DESK, "mkl_surgical_instrument_trolley", TERMINAL, LOCKER),
}
PROGRAMS = {
    "spice_shop": ("store", "tea_room"), "tea_room": ("kitchen", "study"),
    "water_trade": ("store", "dispatch"), "repair_workshop": ("store", "bunk_room"),
    "book_shop": ("study", "tea_room"), "dispatch": ("study", "store"),
    "hostel_lobby": ("bedroom", "bunk_room"), "noodle_bar": ("kitchen", "store"),
    "dry_goods_market": ("store", "courier_office"), "diner": ("kitchen", "tea_room"),
    "signal_shop": ("repair_workshop", "study"), "home": ("bedroom", "kitchen"),
    "salvage_shop": ("repair_workshop", "store"), "courier_office": ("store", "bunk_room"),
    "clinic": ("study", "bedroom"),
}
INDUSTRY = ("salvage_shop", "repair_workshop", "signal_shop", "dispatch", "courier_office")
MARKET = ("spice_shop", "book_shop", "hostel_lobby", "tea_room", "water_trade", "dry_goods_market")
HOSPITALITY = ("tea_room", "noodle_bar", "diner", "kitchen", "hostel_lobby")
ONE_ROOM = ("dispatch", "signal_shop", "repair_workshop", "tea_room", "spice_shop", "courier_office")


def choose_program(house, cell, rng):
    if house.depth == 4:
        return rng.choice(ONE_ROOM)
    x = rng.random()
    if x < .13:
        return "home"
    if x < .17:
        return "clinic"
    if x < .31:
        return rng.choice(HOSPITALITY[:-2])
    if x > .81:
        return rng.choice(tuple(PROGRAMS))
    if cell["industrial_density"] > .51:
        return rng.choice(INDUSTRY)
    if cell["wealth"] > .46 or cell["foot_traffic"] > .69:
        return rng.choice(MARKET)
    if cell["seediness"] > .61:
        return rng.choice(("salvage_shop", "signal_shop", "noodle_bar", "courier_office", "home"))
    return rng.choice(("spice_shop", "water_trade", "home", "diner", "dispatch", "hostel_lobby"))


def direction(yaw):
    return [round(v, 5) for v in (*turn(0., -1., yaw), 0.)]


def _round(values):
    return [round(float(v), 3) for v in values]


class Occupancy:
    """Quantised capsule centres with exact clearances around the activities."""
    def __init__(self, w, d, entry):
        self.hx, self.hy = w*.5, d*.5
        self.grid = np.ones((int(d*10)+1, int(w*10)+1), dtype=bool)
        self.grid[:7] = self.grid[-7:] = False
        self.grid[:, :7] = self.grid[:, -7:] = False
        self.grid[:9, int((entry+self.hx)*10)-4:int((entry+self.hx)*10)+5] = True
        self.goals = [(entry, -self.hy+.65)]
        self.stands = []
        self.boxes = []

    def cell(self, x, y):
        return round((self.hx+x)*10.), round((self.hy+y)*10.)

    def reserve(self, a, b, c, d, r=.38):
        i, j = self.cell(a-r, b-r)
        u, v = self.cell(c+r, d+r)
        self.grid[max(0,j):max(0,v+1), max(0,i):max(0,u+1)] = False

    def connected(self, additional=()):
        labels, _ = ndimage.label(self.grid)
        i, j = self.cell(*self.goals[0])
        start = labels[j, i]
        if not start:
            return False
        for x, y in (*self.goals[1:], *self.stands, *additional):
            i, j = self.cell(x, y)
            # Some counters place the user exactly 40 cm from their front
            # face. Allow for raster rounding while checking physical boxes
            # and other stands directly in continuous coordinates too.
            if not (labels[j, i] == start or (labels[j-1:j+2, i-1:i+2] == start).any()):
                return False
        return True

    def add_object(self, bounds, stands):
        # Keep an unobstructed vestibule beyond the arch when seats fill up.
        # A chair can clear the doorway while its occupant or the point
        # where they stand to get in and out of it can block the entrance.
        entry, _ = self.goals[0]
        if any(abs(x-entry) < .96 and y < 1.89-self.hy for x,y in stands):
            return False
        a, b, c, d = bounds
        body = OBB2D.create((a+c)*.5, (b+d)*.5, (c-a)*.5, (d-b)*.5, 0.)
        if any(obb_intersects(body, other, margin=.078) for other in self.boxes):
            return False
        if any(body.contains_point(*p, pad=.49) for p in self.stands+self.goals):
            return False
        for p in stands:
            if any(other.contains_point(*p, pad=.49) for other in self.boxes):
                return False
            if any(math.dist(p,q)<.82 for q in self.stands):
                return False
        saved = self.grid.copy()
        self.reserve(a, b, c, d)
        if not self.connected(stands):
            self.grid = saved
            return False
        self.stands.extend(stands)
        self.boxes.append(body)
        return True


class FitOut:
    def __init__(self, parts, definitions, house, cell):
        self.parts, self.defs, self.house = parts, definitions, house
        self.rng = Random(house.index+2917)
        self.program = choose_program(house, cell, self.rng)
        self.layout = Occupancy(house.width, house.depth, house.dx)
        self.z = house.floor
        self.head = 3.26
        self.rooms, self.walls, self.doors = [], [], []
        self.props, self.details = [], []
        self.uid = f"medina_house_{house.index:05d}"

    def world(self, p):
        return transform(self.house.center, self.house.yaw, p)

    def room(self, role, a, b, c, d):
        room_id = f"{self.uid}_{len(self.rooms)}"
        hue = [1., .68, .41] if role in HOSPITALITY else [.82, .88, 1.] if role in INDUSTRY else [1., .84, .64]
        self.rooms.append({"room_id": room_id, "role": role, "floor_idx": 0,
                           "local_aabb": _round((a, b, self.z, c, d, self.head)),
                           "lighting": {"color_rgb": hue, "lumens": min(5300, round((c-a)*(d-b)*149.))}})
        return room_id

    def divide(self, axis, fixed, lo, hi, opening=None, private=False):
        name = f"{self.uid}_wall{len(self.walls)}"
        lateral = axis == "X"
        def at(position):
            return [position, fixed, self.z] if lateral else [fixed, position, self.z]
        wall = {"wall_id": name, "axis": axis, "fixed_coord": fixed,
                "span_min": lo, "span_max": hi, "z0": self.z, "z1": self.head,
                "thickness_m": .21, "wall_type": "arched_adobe", "world_start": self.world(at(lo)),
                "world_end": self.world(at(hi)), "doorways": []}
        runs = [(lo, hi)]
        if opening is not None:
            width = 1.46 if private else 1.74
            point = at(opening)
            door = {"door_id": name+"_door", "width_m": width, "height_m": 2.32,
                    "frame_style": "timber_slider" if private else "adobe_arch",
                    "leaf_state": "closed" if private else "arch_open"}
            wall["doorways"].append(dict(door, center=opening))
            normal = direction(self.house.yaw + (0. if lateral else 90.))
            self.doors.append(dict(door, wall_id=name, world_pos=self.world(point), local_pos=point,
                                   world_normal=normal, is_open_arch=not private))
            runs = [(lo, opening-.5*width), (opening+.5*width, hi)]
            self.layout.goals.append(tuple(point[:2]))
        for a, b in runs:
            x0, y0, _ = at(a)
            x1, y1, _ = at(b)
            self.layout.reserve(x0-.105, y0-.105, x1+.105, y1+.105)
        self.walls.append(wall)

    def partition(self):
        h = self.house
        w, d = h.width*.5-.24, h.depth*.5-.24
        program = self.program
        first, second = PROGRAMS[program]
        private = {"bedroom", "bunk_room", "store", "study"}
        if h.depth < 7.:
            self.room(program, -w, -d, w, d)
        elif h.width == 8:
            if self.rng.random() < .53:
                self.room(program, -w, -d, w, .33)
                self.room(first, -w, .54, w, d)
                self.divide("X", .435, -w, w, self.rng.choice((-1.77, .17, 1.77)), first in private)
            else:
                self.room(program, -w, -d, .41, d)
                self.room(first, .62, -d, w, d)
                self.divide("Y", .515, -d, d, self.rng.choice((-1.56, .15, 1.56)), first in private)
        elif self.rng.random() < .46:
            left, right = (-2.89, 2.89) if h.width == 12 else (-3.95, 3.32)
            self.room(program, left+.105, -d, right-.105, d)
            self.room(first, -w, -d, left-.105, d)
            self.room(second, right+.105, -d, w, d)
            self.divide("Y", left, -d, d, self.rng.choice((-1.45, 1.78)), first in private)
            self.divide("Y", right, -d, d, self.rng.choice((-.56, 1.78)), second in private)
        else:
            x = self.rng.choice((0., 1., -1.))
            self.room(program, -w, -d, w, .22)
            self.room(first, -w, .43, x-.105, d)
            self.room(second, x+.105, .43, w, d)
            self.divide("X", .325, -w, x, round((x-w)*.5, 3), first in private)
            self.divide("X", .325, x, w, round((x+w)*.5, 3), second in private)
            self.divide("Y", x, .43, d)
        for r in self.rooms:
            a, b, _, c, d, _ = r["local_aabb"]
            self.layout.goals.append(((a+c)*.5, (b+d)*.5))

    def external_clutter(self, scene):
        # Existing awning legs or an adjacent market stall can protrude into
        # the wall. A whole arched colonnade inside a home is a failed site.
        h = self.house
        body = OBB2D.create(*h.center[:2], h.width*.5-.43, h.depth*.5-.43, h.yaw)
        for q in scene.intersecting_items(body):
            low, high, row = q.meta
            if row in h.walls or low > h.center[2]+3.25 or high < h.center[2]+self.z+.06:
                continue
            pts = [turn(x-h.center[0], y-h.center[1], -h.yaw) for x, y in q.corners()]
            a, b = map(min, zip(*pts))
            c, d = map(max, zip(*pts))
            left, right = max(-body.hx, a), min(body.hx, c)
            near, far = max(-body.hy, b), min(body.hy, d)
            if (right-left)*(far-near)>1.26 or q.tag in ("fs_courtyard_arch_8m", "fs_int_stair_flight_4m"):
                return False
            self.layout.boxes.append(OBB2D.create((a+c)*.5, (b+d)*.5, (c-a)*.5, (d-b)*.5, 0.))
            if low < h.center[2]+2.12+self.z:
                self.layout.reserve(a,b,c,d)
        return self.layout.connected()

    def _piece(self, room, pid, yaw, along):
        # Origins are not necessarily the centre of the mesh. Anchor a
        # real broad face to the wall, including its service side if needed.
        box = self.parts[pid]["bounds"]
        x0, y0, z0, x1, y1, z1 = box
        if z1-z0 > self.head-self.z-.16:
            return False
        x, y, _, u, v, _ = room["local_aabb"]
        if pid == "mku_grimy_vending_kiosk_2m":
            yaw = (yaw+180) % 360
        corners = [turn(dx, dy, yaw) for dx in (x0, x1) for dy in (y0, y1)]
        a, b = map(min, zip(*corners))
        c, d = map(max, zip(*corners))
        stations = []
        if pid in self.defs:
            stations = [p[:2] for p in stand_points(self.defs[pid], (0., 0., 0.), yaw, 1.)]
        clear = .26
        left, right = x-a+clear, u-c-clear
        front, back = y-b+clear, v-d-clear
        for px, py in stations:
            left, right = max(left, x-px+.55), min(right, u-px-.55)
            front, back = max(front, y-py+.55), min(back, v-py-.55)
        if left>right or front>back:
            return False

        outward = (yaw+180) % 360 if pid == "mku_grimy_vending_kiosk_2m" else yaw
        rx, ry = {0: (along, 1.), 90: (0., along), 180: (along, 0.), 270: (1., along)}[outward]
        px, py = round(left+rx*(right-left), 3), round(front+ry*(back-front), 3)
        contacts = [(px+sx, py+sy) for sx, sy in stations]
        rect = _round((a+px, b+py, c+px, d+py))
        if not self.layout.add_object(rect, contacts):
            return False
        p = [px, py, self.z]
        prop = {"prop_id": f"{self.uid}_p{len(self.props)}", "room_id": room["room_id"],
                "part_id": pid, "category": "furniture", "scale": 1.,
                "local_pos": p, "world_pos": self.world(p),
                "local_aabb": _round([*rect[:2], self.z, *rect[2:], self.z+z1-z0]),
                "yaw_deg": round((self.house.yaw+yaw) % 360., 3)}
        self.props.append(prop)
        return True

    def furnish(self):
        for room in self.rooms:
            role = room["role"]
            a, b, _, c, d, _ = room["local_aabb"]
            area = (c-a)*(d-b)
            target = max(2, min(7, round(area/5.5)))
            added = 0
            pieces = STOCK[role]
            for pid in (*pieces, JARS, LAMP, STOOL):
                if added >= target:
                    break
                # A counter presents its front toward the shop entrance.
                # Vary the wall, direction and lopsided composition of its
                # supporting shelves, tea tables and storage.
                rear = [0, 90, 270, 180]
                self.rng.shuffle(rear)
                if pid in (TILL, TOOLS, "mku_noodle_bar_counter_4m"):
                    rear = [0, 90, 270]
                sides = self.rng.choice(((.07, .92, .5), (.93, .1, .5), (.5, .0, 1.)))
                if any(self._piece(room, pid, yaw, t) for t in sides for yaw in rear):
                    added += 1
                elif pid == TILL and self.house.depth < 5:
                    # A shallow shop can trade at a writing desk if both
                    # positions in front of a till would block the arch.
                    if any(self._piece(room, DESK, yaw, t) for t in sides for yaw in rear):
                        added += 1
            self.decorate(room)

    def decorate(self, room):
        a, b, _, c, d, _ = room["local_aabb"]
        name, role = room["room_id"], room["role"]
        w, h = c-a, d-b
        x, y = (a+c)*.5, (b+d)*.5
        if role not in ("store", "clinic", "repair_workshop"):
            self.details.append(detail("floor_rug", self.rng.choice(CARPETS),
                                       (x, y, self.z+.006), (min(3.4,w*.71), min(2.4,h*.74), .012), name))
        self.details.append(detail("hanging_lantern", "hanging_brass_lantern_2400k",
                                   (x, y, self.head-.49), (.31, .31, .39), name))
        if role in (*INDUSTRY,"clinic","store"):
            self.details.append(detail("ceiling_conduit_pipe","conduit_pipe_copper",
                                       (x,d-.28,self.head-.31),(w-.15,.11,.11),name))
        elif role in ("tea_room", "home", "study", "bedroom", "hostel_lobby", "spice_shop"):
            # A woven strip over the internal doorway. The two wall
            # faces are known, so no cloth ever hangs across a shutter.
            for wall in self.walls:
                if not wall["doorways"]:
                    continue
                opening = wall["doorways"][0]["center"]
                fixed = wall["fixed_coord"]
                high = self.z+2.42
                mid = (high+self.head-.085)*.5
                reach = self.head-.085-high
                if wall["axis"]=="X" and a<opening<c and abs(b-.105-fixed)<.01:
                    at,shape = (opening,b+.02,mid),(1.81,.042,reach)
                elif wall["axis"]=="Y" and b<opening<d and abs(a-.105-fixed)<.01:
                    at,shape = (a+.02,opening,mid),(.042,1.81,reach)
                else:
                    continue
                self.details.append(detail("wall_tapestry","wall_tapestry_kilim",at,shape,name))
                break
        # Parallel weathered-wood vigas touch both walls and the soffit.
        if w <= h:
            size = (w+.06, .16, .17)
            runs = ((x, y+sign*h*.32, self.head-.082) for sign in (-1., 1.))
        else:
            size = (.16, h+.06, .17)
            runs = ((x+sign*w*.32, y, self.head-.082) for sign in (-1., 1.))
        self.details.extend(detail("ceiling_vault_beam", "desert_cedar_beam", p, size, name) for p in runs)

    def finish(self, district, cell, scene, steps):
        self.partition()
        if not self.external_clutter(scene):
            return None
        self.furnish()
        if len(self.props)<2 or not self.layout.stands:
            return None
        h = self.house
        # Meet the inner face of the existing adobe shell. It includes the
        # curved lintel so this manifest never needs a second outer wall.
        floor_size = (h.width-.24, h.depth-.24, .32)
        self.details += [detail("medina_floor", "sandstone", (0., 0., self.z-.16), floor_size),
                         detail("medina_soffit", "adobe", (0., 0., self.head+.104), (*floor_size[:2], .212)),
                         *steps]
        door = [h.dx, -h.depth*.5, self.z]
        return {"unit_id": self.uid, "parent_shell_id": self.uid, "parent_part_id": ARCH,
                "district": district, "neighborhood_name": cell["name"], "wealth": cell["wealth"],
                "seediness": cell["seediness"], "planet_theme": "arid_frontier",
                "archetype": "kharis_"+self.program, "theme": "desert_bazaar", "origin": h.center,
                "yaw_deg": h.yaw, "floor_count": 1, "footprint_m": [h.width, h.depth, 3.6],
                "rooms": self.rooms, "interior_walls": self.walls, "interior_doors": self.doors,
                "structural_details": self.details, "props": self.props,
                "flush_street_doorway": {"local_pos": door, "world_pos": self.world(door),
                                          "world_normal": direction(h.yaw), "width_m": 1.9, "height_m": min(2.5, round(2.68-self.z, 3))}}
