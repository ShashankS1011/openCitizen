"""Import the standalone Wyvern refit. All generated assets stay in Wyvern/Refit.

Run with --dry-run outside the editor to exercise GLB flattening, bounds, material
resolution and topology checks. The normal Unreal Python commandlet needs the
existing V7 Wyvern walkable collision mesh and the shared PBR material library.

For --precision-only, regenerate build_wyvern_{faceplate,attitude,aero,shade}.py
and wyvern_ink.py in Tools/blender/ships_v7 on the asset host. Only the small
instrument meshes, ink sheet and their manifests are needed in the editor.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_v7_articulated_ships as v7
import wyvern_saddle_material

imk = v7.imk
unreal = v7.unreal
SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_refit"
CABIN_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_cabin"
HAB_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_hab"
LIFT_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_lift"
LANDING_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_landing"
COURIER_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_courier"
ATTITUDE_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_attitude"
GRIPS_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_grips"
AERO_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_aero"
TRANSFER_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_transfer"
FACEPLATE_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_faceplate"
INDUCTION_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_induction"
SHADE_SOURCE = v7.SHIPS_V7_SRC_ROOT / "wyvern_shade"
HULL = "/Game/Art/Ships/V7/Wyvern"
FOLDER = HULL + "/Refit"
COLLISION = HULL + "/SM_wyvern_v7_c"
SOLID = FOLDER + "/SM_wyvern_refit_c"
PAINT_PARENT = imk.MI_ROOT + "/MI_PBR_SCHull_ChalkLight"
LIGHT_PARENT = imk.MI_ROOT + "/MI_Emissive_Cyan"
MESHES = {
    # Import and check the moving seat before replacing the combined hull.
    "chair": "wyvern_chair.glb",
    "nav_mount": "wyvern_nav_mount.glb",
    "nav_screen": "wyvern_nav_screen.glb",
    "hull_static": "wyvern_refit.glb",
    "stick": "wyvern_stick.glb",
    "throttle": "wyvern_throttle.glb",
    "bank": "wyvern_bank.glb",
    "knob": "wyvern_knob.glb",
    "key": "wyvern_key.glb",
    "ramp": "wyvern_ramp.glb",
    "spoiler_port": "wyvern_spoiler_port.glb",
    "spoiler_stbd": "wyvern_spoiler_stbd.glb",
    "service_face": "wyvern_service_face.glb",
    "service_cover": "wyvern_service_cover.glb",
}
CABIN_MESHES = {key: f"wyvern_{key}.glb"
                for key in ("cabin", "case", "cell", "satchel", "desk", "shade")}
HAB_MESHES = {key: f"wyvern_{key}.glb" for key in ("hab", "kit_drawer", "stores_drawer")}
LIFT_MESHES = {key: f"wyvern_{key}.glb"
               for key in ("lift", "lift_bell", "lift_fore", "lift_aft")}
LANDING_MESHES = {f"landing_{key}": f"wyvern_landing_{key}.glb"
                  for key in ("yoke", "piston", "shoe", "seal", "link", "door")}
COURIER_MESHES = {key: f"wyvern_{key}.glb" for key in ("courier", "saddle", "carriage")}
ATTITUDE_MESHES = {key: f"wyvern_{key}.glb" for key in ("horizon", "index", "drift", "attitude", "brow")}
GRIPS_MESHES = {key: f"wyvern_{key}.glb" for key in ("column", "quadrant", "grip_stops", "burn_gate", "hold_key")}
AERO_MESHES = {key: f"wyvern_{key}.glb" for key in ("petal", "cursor", "bridge", "aero")}
TRANSFER_MESHES = {key: f"wyvern_{key}.glb" for key in ("braces", "paddle", "footwell", "pedal")}
FACEPLATE_MESHES = {key: f"wyvern_{key}.glb" for key in ("faceplate", "tactile", "selector")}
INDUCTION_MESHES = {key: f"wyvern_{key}.glb" for key in ("radiator", "shutter", "induction", "impeller")}
SHADE_MESHES = {key: f"wyvern_{key}.glb" for key in ("eyebrow", "tint", "demist", "witness")}
# Linear multipliers over the existing local-space, 4K triplanar panel scans.
PAINT = {
    "Keel": (.067, .105, .152),
    "Slate": (.23, .32, .395),
    "Wave": (.035, .254, .33),
    "Ceramic": (.885, .845, .738),
    "Copper": (1.29, .218, .053),
    "Seal": (.024, .038, .054),
    "Carbon": (.018, .033, .045),
    "Steel": (.546, .615, .684),
    "Bronze": (.721, .422, .204),
}
# Dynamic drive, light, and cargo-door signals use one shared emissive master.
LIGHT = {
    "Drive": ((.043, .62, 1.), 6.),
    "Lamp": ((1., .783, .495), 11.),
    "Cool": ((.275, .821, 1.), 3.),
    "Port": ((1., .059, .012), 18.),
    "Stbd": ((.023, 1., .492), 17.),
    "Amber": ((1., .236, .074), 11.),
    "Lock": ((.063, 1., .526), .14),
}
OVERRIDE = {
    "wyv7_sc_ext_ty_hull_gunmetal": "Keel",
    "wyv7_sc_ext_ty_hull_slate": "Slate",
    "wyv7_sc_ext_ty_hull_ceramic_white": "Ceramic",
    "wyv7_sc_ext_ty_hull_accent_amber": "Keel",
    "wyv7_ty_titanium_heatblued": "Steel",
    "wyv7_ty_emi_ion_blue": "Drive",
    "wyv7_ty_hose_rubber": "Seal",
    "tyv7_sc_ext_armor_dark": "Keel",
    "tyv7_sc_ext_armor_slate": "Slate",
    "tyv7_sc_ext_armor_light": "Ceramic",
    "tyv7_sc_ext_armor_stripe_blue": "Wave",
    "tyv7_sc_ext_emi_ion_blue": "Drive",
}
# The fitted cabin uses the neutral internal wall scan and the 2K woven
# canvas already in the hull. Keep their instances separate from V7 armour.
HAB_PAINT = {"Hab" + k: v for k, v in PAINT.items() if k != "Carbon"}
HAB_LIGHTS = {"Lamp", "Cool", "Drive", "Lock", "Amber"}
TEXTILES = {
    "Canvas": (.382, .601, .925), "Flax": (1., 1.134, 1.35),
    "Clay": (.701, .125, .073), "Oilskin": (.026, .227, .526), "Web": (.019, .049, .135),
}
# Finishes on the cockpit latches and selectors have their own texel
# scale and metal response. The five light IDs use existing runtime slots.
INSTRUMENT_PAINT = {
    "Gunblue": (.064, .095, .117), "Graphite": (.181, .253, .284),
    "Nitrile": (.022, .031, .039), "Nickel": (.557, .644, .681),
    "Burnish": (.746, .431, .202), "Cinnabar": (1.26, .214, .042),
    "Bone": (.921, .901, .79),
}
INSTRUMENT_LIGHTS = {"Cool", "Drive", "Lock", "Stbd", "Amber"}
OVERRIDE.update({"tyr_" + name.lower(): name for name in (*PAINT, *LIGHT, *HAB_PAINT, *TEXTILES, *INSTRUMENT_PAINT)})


def _log(message):
    emit = unreal.log if unreal is not None else print
    emit(f"[Wyvern Refit] {message}")


def material_path(slot):
    name = OVERRIDE.get(slot.lower())
    if slot.lower() == wyvern_saddle_material.SLOT:
        return f"{FOLDER}/{wyvern_saddle_material.NAME}"
    if name:
        return f"{FOLDER}/MI_Wyv_{name}"
    if slot.lower().startswith("tyr_"):
        raise ValueError(f"Unknown refit material {slot}")
    path = imk.resolve_material_instance_path(slot, culture="wyvern_v7")
    if imk.classify_material_family(path) == "M_SpaceGame_Glass" or "glass" in slot.lower():
        raise ValueError(f"Transparent glass leaked into the opaque hull: {slot}")
    return path


def slots_with_faces(flat):
    """The material slots that arrive in the editor: a material without a single triangle is dropped on the way."""
    raw = flat.read_bytes()
    doc = json.loads(raw[20:20+int.from_bytes(raw[12:16], "little")])
    faces = {part["material"] for mesh in doc["meshes"] for part in mesh["primitives"] if doc["accessors"][part["indices"]]["count"]}
    return [slot for i, slot in enumerate(imk.read_glb_material_slots(flat)) if i in faces]


def _chair_check(manifest, bounds, count):
    placement = manifest["chair"]
    for key, expected in (("manned_m", (6.72, 0., 0.)), ("approach_m", (6.187, -.424, 0.))):
        if len(placement[key]) != 3 or any(abs(a-b) > .001 for a,b in zip(placement[key], expected)):
            raise ValueError(f"Incorrect Wyvern traveller {key}: {placement[key]}")
    if abs(placement["turn_deg"] + 169.) > .01 or not 75_000 < count < 102_000:
        raise ValueError("Missing or incomplete pilot chair")
    for key, expected in (("min_m", (-.3515, -.4035, .059)), ("max_m", (.3642, .4035, 1.4043))):
        if any(abs(a-b) > .009 for a,b in zip(bounds[key], expected)):
            raise ValueError(f"Check chair orientation and deck spindle: {bounds}")


def prepare(source=None, service_only=False, helm_only=False, cabin_only=False, lift_only=False, landing_only=False,
            chair_only=False, courier_only=False, attitude_only=False, grips_only=False, aero_only=False,
            hab_only=False, navigator_only=False, shade_only=False, reader_only=False, induction_only=False,
            transfer_only=False, faceplate_only=False, selected=None):
    folder, parts = SOURCE, MESHES
    if faceplate_only:
        folder, parts = FACEPLATE_SOURCE, FACEPLATE_MESHES
    elif transfer_only:
        folder, parts = TRANSFER_SOURCE, TRANSFER_MESHES
    elif shade_only:
        folder, parts = SHADE_SOURCE, SHADE_MESHES
    elif induction_only:
        folder, parts = INDUCTION_SOURCE, INDUCTION_MESHES
    elif reader_only:
        parts = {key:MESHES[key] for key in ("nav_mount", "nav_screen")}
    elif hab_only:
        folder, parts = HAB_SOURCE, HAB_MESHES
    elif aero_only:
        folder, parts = AERO_SOURCE, AERO_MESHES
    elif grips_only:
        folder, parts = GRIPS_SOURCE, GRIPS_MESHES
    elif attitude_only:
        folder, parts = ATTITUDE_SOURCE, ATTITUDE_MESHES
    elif courier_only:
        folder, parts = COURIER_SOURCE, COURIER_MESHES
    elif landing_only:
        folder, parts = LANDING_SOURCE, LANDING_MESHES
    elif lift_only:
        folder, parts = LIFT_SOURCE, LIFT_MESHES
    elif cabin_only:
        folder, parts = CABIN_SOURCE, CABIN_MESHES
    if source is None:
        source = folder
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    expected = (set(HAB_PAINT) | set(TEXTILES) | HAB_LIGHTS) if hab_only else (set(PAINT) | set(LIGHT))
    if faceplate_only:
        expected = set(INSTRUMENT_PAINT) | INSTRUMENT_LIGHTS
    if set(manifest["palette"]) != expected:
        raise ValueError("Wyvern builder and importer palettes differ")
    items = []
    for suffix, filename in parts.items():
        if selected is not None and suffix not in selected:
            continue
        if service_only and not suffix.startswith("service_"):
            continue
        if helm_only and suffix not in {"hull_static", "chair", "nav_mount", "nav_screen", "stick", "throttle", "bank", "knob", "key"}:
            continue
        if (chair_only or navigator_only) and suffix not in {"hull_static", "chair", "nav_mount", "nav_screen"}:
            continue
        rec = manifest["meshes"][suffix]
        glb = source / filename
        if rec["filename"] != filename or not glb.is_file():
            raise FileNotFoundError(f"Rebuild or resync {glb} and its manifest")
        if suffix == "hull_static":
            split = sum(manifest["meshes"][part]["triangles"] - manifest["meshes"][part]["added_triangles"]
                        for part in ("chair", "stick", "throttle"))
            navigator = manifest["navigator"]
            if (navigator["reused_triangles"] != manifest["meshes"]["chair"]["triangles"] - manifest["meshes"]["chair"]["added_triangles"]
                    or navigator["floor_m"] != [5.55,.76,0.] or navigator["hinge_m"] != [6.116,.895,1.122]
                    or navigator["screen_centre_m"] != [-.0242,0.,.168] or navigator["size_m"] != [.418,.236]
                    or navigator["open_deg"] != 8. or navigator["park_deg"] != 90.):
                raise ValueError("Check mirrored station, shared chair and tablet hinge")
            split += navigator["reused_triangles"]
            # The blunt nose takes the old needle off and closes the end with its own face.
            nose = manifest["prow"]["added"]["added_triangles"] - manifest["prow"]["trimmed_triangles"]
            if rec["triangles"] + split != manifest["source_triangles"] - manifest["blank_plates"] + rec["added_triangles"] + nose:
                raise ValueError("Original topology was lost while splitting controls and applying trim")
            if manifest["airframe"]["materials"] < 20:
                raise ValueError("Collapsed V7 airframe material indices")
        name = "wyvern_v7_refit_" + suffix
        flat = imk.prepare_multimat_glb(glb, name, None)
        slots = imk.read_glb_material_slots(flat)
        count = v7._count_glb_triangles(flat)
        bounds = v7.inspect_glb_zup_bounds(flat)
        if (not bounds or bounds["node_count"] != 1 or bounds["mesh_count"] != 1
                or count != rec["triangles"] or count <= 0):
            raise ValueError(f"{filename} flattening lost a mesh, transform or triangle")
        if (len(slots) != rec["slots"] or len(slots) > 64 or len(set(slots)) != len(slots)
                or not set("TYR_" + key for key in rec["materials"]).issubset(slots)):
            raise ValueError(f"{filename} invalid material budget or missing slots")
        slots = slots_with_faces(flat)
        if suffix == "hull_static":
            length, width, height = bounds["size_m"]
            if not (21. < length < 22. and 21. < width < 22. and 4.8 < height < 5.3):
                raise ValueError(f"Check hull scale and orientation: {bounds}")
        elif suffix == "chair":
            _chair_check(manifest, bounds, count)
        elif suffix == "eyebrow":
            if (manifest["index_origin_m"] != [.012,.015,.124] or manifest["index_travel_m"] != .139
                    or manifest["port_mount_m"] != [.027,.243,.067] or manifest["contact_m"] != [.022,.016]
                    or "TYR_Lamp" not in slots or not 1600 < count < 2600
                    or not (1.021 < bounds["size_m"][1] < 1.027 and 1.176 < bounds["max_m"][2] < 1.18)):
                raise ValueError(f"Check the outboard window controls and panel-local pointers: {bounds}")
        elif suffix in ("tint","demist","witness"):
            reach = {"tint":.0224,"demist":.0163,"witness":.00251}[suffix]
            if "TYR_Cool" not in slots or abs(bounds["max_m"][0]-reach)>.0007:
                raise ValueError(f"Check the illuminated switch or gauge contact point: {bounds}")
        elif suffix == "nav_mount":
            if not (6100 < count < 9600 and 5.3 < bounds["min_m"][0] < 5.4
                    and .45 < bounds["min_m"][1] < .52 and 1.621 < bounds["max_m"][2] < 1.641
                    and {"TYR_Lamp","TYR_Lock"}.issubset(slots)):
                raise ValueError(f"Check the port-side supports against the knee clearance: {bounds}")
        elif suffix == "nav_screen":
            if not (2600 < count < 5300 and -.031 < bounds["min_m"][0] < -.018
                    and .507 < bounds["size_m"][1] < .524 and .318 < bounds["max_m"][2] < .337):
                raise ValueError(f"Check the navigator display hinge: {bounds}")
        elif suffix == "hab":
            if (set(rec["materials"]) != expected or not 85000 < count < 103000
                    or len(slots) > 18 or not 10.5 < bounds["size_m"][0] < 10.8
                    or manifest["drawer_x"] != [2.03,3.07] or manifest["drawer_face"] != -.95
                    or manifest["drawer_z"] != .183 or manifest["drawer_stroke"] != .194):
                raise ValueError("Check cabin envelope, moving locker mounts and lamp circuits")
        elif suffix in ("kit_drawer","stores_drawer"):
            if (len(slots) > 8 or count > 4200
                    or any(abs(a-b) > .001 for a,b in zip(bounds["size_m"],[.737,.3689,.147]))
                    or abs(bounds["min_m"][1]+.3025) > .001):
                raise ValueError(f"Check the slide direction and tray size: {bounds}")
        elif suffix == "horizon":
            if (manifest["pivot_local_m"] != [7.653, 0., 1.034]
                    or abs(manifest["tilt_deg"] - 23.65) > .001
                    or any(abs(a - .156) > .002 for a in bounds["size_m"])
                    or any(abs(a + b) > .002 for a, b in zip(bounds["min_m"], bounds["max_m"]))):
                raise ValueError(f"Gauge centre or globe changed: {bounds}")
        elif suffix == "brow":
            if not {"Cool", "Lamp", "Port", "Lock", "Stbd", "Amber"}.issubset(rec["materials"]):
                raise ValueError("Fixed switch lighting or a moving indicator window is missing")
        elif suffix == "petal":
            if (manifest["pivot_bl_m"] != [-9.977,4.05,1.513] or manifest["bearing_m"] != .658
                    or manifest["angle_deg"] != 13. or abs(bounds["min_m"][0]+1.084) > .003
                    or abs(bounds["max_m"][2]-.1635) > .003 or abs(bounds["size_m"][1]-1.654) > .003):
                raise ValueError(f"Vane axis or reference pose changed: {bounds}")
        elif suffix == "cursor":
            if (manifest["flow_origin_bl_m"] != [7.611944,0.,1.1574873]
                    or manifest["flow_inner_m"] != .0205 or manifest["flow_stroke_m"] != .048
                    or any(abs(a-b) > .0003 for a,b in zip(bounds["size_m"], [.0073,.0074,.0206]))
                    or not {"Cool","Amber"}.issubset(rec["materials"])):
                raise ValueError(f"Wyvern cursor travel, scale or lights changed: {bounds}")
        elif suffix in ("bridge","aero"):
            required = {"Cool","Amber","Lock"} if suffix=="bridge" else {"Port","Stbd"}
            if not required.issubset(rec["materials"]) or len(slots)>12:
                raise ValueError(f"{suffix} missing circuit or exceeds slot budget")
            if suffix=="aero" and not (22.2 < bounds["size_m"][1] < 22.4 and bounds["min_m"][0] > -11.2):
                raise ValueError(f"Foils exceed the paint mask: {bounds}")
        elif suffix in INDUCTION_MESHES:
            extent, minimum, limit = {
                "induction": ((18.482,14.326,3.611),(-9.167,-7.163,-.718),11),
                "shutter": ((.098,9.108,.471),(-.043,-4.554,-.428),5),
                "radiator": ((4.391,2.829,.392),(-3.519,-2.633,-.196),6),
                "impeller": ((.068,.5913,.5886),(0.,-.2954,-.2959),3),
            }[suffix]
            if (manifest["gate_axis_bl_m"] != [4.487,0.,1.316] or manifest["bearing_m"] != .432
                    or manifest["open_deg"] != 66. or manifest["radiator_bl_m"] != [-7.168,5.169,2.272]
                    or manifest["travel_deg"] != [51.7,19.8] or manifest["span_m"] != 2.633
                    or manifest["rotor_bl_m"] != [3.979,3.786,1.316] or manifest["rotor_pitch_m"] != .708
                    or len(slots)>limit or (suffix=="radiator" and "Amber" not in rec["materials"])
                    or (suffix=="induction" and not {"Lamp","Drive"}.issubset(rec["materials"]))
                    or any(abs(a-b)>.004 for a,b in zip(bounds["size_m"],extent))
                    or any(abs(a-b)>.004 for a,b in zip(bounds["min_m"],minimum))):
                raise ValueError(f"Check {suffix} hinge, sweep and electrical circuits: {bounds}")
        elif suffix in FACEPLATE_MESHES:
            low, high, lights = {
                "faceplate": ((7191.4,-430.2,866.1), (7413.8,430.2,1194.), {"Drive","Lock","Stbd","Amber"}),
                "tactile": ((0.,-33.,-14.5), (15.,33.,14.5), {"Cool"}),
                "selector": ((1.,-25.,-25.), (24.7,25.,25.3), {"Cool"}),
            }[suffix]
            if (manifest["contact_mm"] != [15.,24.5] or manifest["throw_mm"] != 4.2
                    or manifest["sockets_mm"] != [[-116.,-174.],[-8.,-174.],[100.,-174.]]
                    or manifest["glass_mm"] != [340.,220.] or len(slots)>11
                    or {s for s in rec["materials"] if s in INSTRUMENT_LIGHTS}!=lights
                    or not all("TYR_"+s in slots for s in lights)
                    or any(abs(a*1000.-b)>.18 for a,b in zip(bounds["min_m"],low))
                    or any(abs(a*1000.-b)>.18 for a,b in zip(bounds["max_m"],high))):
                raise ValueError(f"Inspect {suffix} contact, pivot, lighting and dial range: {bounds}")
        elif suffix in TRANSFER_MESHES:
            low, high = {
                "braces": ((14.,-396.8,646.), (143.9,396.8,700.)),
                "paddle": ((-24.6,-43.4,-17.6), (24.6,43.4,0.)),
                "footwell": ((7198.5,-262.5,0.), (7555.5,262.5,88.)),
                "pedal": ((-68.,-103.3,-126.), (211.,103.3,-80.6)),
            }[suffix]
            if (manifest["switch_mm"] != [107.4,341.5,707.8] or manifest["switch_stroke_mm"] != 7.8
                    or manifest["ankle_mm"] != [7301.,160.,140.] or manifest["pitch_deg"] != 13.86
                    or manifest["travel_mm"] != 47. or manifest["rise_mm"] != -8.1
                    or manifest["tilt_deg"] != -3.62 or manifest["bearing_mm"] != [60.,0.,-114.]
                    or (suffix == "paddle" and "TYR_Lock" not in slots) or len(slots) > 7
                    or any(abs(a*1000.-b)>.22 for a,b in zip(bounds["min_m"],low))
                    or any(abs(a*1000.-b)>.22 for a,b in zip(bounds["max_m"],high))):
                raise ValueError(f"Recheck {suffix} carrier, glove contact and rudder travel: {bounds}")
        elif suffix in ("burn_gate", "hold_key"):
            key = "boost_mm" if suffix == "burn_gate" else "hold_mm"
            x, y, z = [7073., 284., 803.7] if suffix == "burn_gate" else [7028., -326., 892.4]
            if (manifest[key] != [x, y, z] or manifest["stroke_mm"] != 140.
                    or manifest["gimbal_mm"] != [7040., -340., 698.]
                    or any(abs(a-b) > .0005 for a, b in zip(bounds["size_m"], [.0154, .0154, .00827]))
                    or any(abs(a*1000.-b) > .16 for a, b in zip(bounds["min_m"], [x-7.7, y-7.7, z-8.]))):
                raise ValueError(f"Thumb key seat or control travel changed: {bounds}")
        elif suffix == "courier":
            if (manifest["grip_local_m"] != [0., .26, .08]
                    or any(abs(a-b) > .001 for a,b in zip(bounds["size_m"], [.424,.574,.384]))
                    or any(abs(a+b) > .001 for a,b in zip(bounds["min_m"],bounds["max_m"]))):
                raise ValueError(f"Crate pivot, grips or collision solid changed: {bounds}")
        targets = {s.lower(): material_path(s) for s in slots}
        _log(f"{name}  {count:,} triangles, {len(targets)} opaque slots, dimensions {bounds['size_m']} m")
        items.append({"suffix": suffix, "glb": glb, "flat": flat, "name": name, "count": count, "bounds": bounds,
                      "slots": slots, "materials": targets, "asset": f"{FOLDER}/SM_{name}"})
    return manifest["palette"], items


def _load(path):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Missing required asset {path}")
    return asset


def _hab_materials(palette):
    loaded = {material_path("TYR_" + name): _load(material_path("TYR_" + name)) for name in HAB_LIGHTS}
    wall = _load(imk.MI_ROOT + "/MI_PBR_SCInt_WallMatteLight")
    canvas = _load(imk.MI_ROOT + "/MI_PBR_CanvasTarp")
    for name, rgb in {**HAB_PAINT, **TEXTILES}.items():
        _, rough, metal = palette[name]
        soft = name in TEXTILES
        scalars = {
            "UseTriplanar": 1., "PhysicalSizeM": .62 if soft else 2.4,
            "AlbedoCalibration": .92 if soft else .755, "RoughMin": max(.212,rough-.082),
            "RoughMax": rough+.084, "RoughBias": .065 if soft else -.03,
            "MetallicOverride": metal, "Wear": .045 if soft else .098, "Wealth": .73,
            "NormalStrength": .58 if soft else .39, "DisplacementStrength": 0.,
        }
        path = material_path("TYR_" + name)
        loaded[path] = v7.sc_mats._create_mi(FOLDER, "MI_Wyv_" + name, canvas if soft else wall,
                                             scalars, {"PrimaryTint": (*rgb,1.)}, {})
    return loaded


def _instrument_materials(palette):
    loaded = {material_path("TYR_" + name): _load(material_path("TYR_" + name))
              for name in INSTRUMENT_LIGHTS}
    wall = _load(imk.MI_ROOT + "/MI_PBR_SCInt_WallMatteLight")
    metal_path = imk.MI_ROOT + "/MI_PBR_BrushedTitanium"
    brushed = _load(metal_path) if unreal.EditorAssetLibrary.does_asset_exist(metal_path) else wall
    for name, rgb in INSTRUMENT_PAINT.items():
        _, rough, metal = palette[name]
        machined = name in {"Nickel","Burnish","Graphite"}
        rubber = name == "Nitrile"
        scalars = {
            "UseTriplanar": 1., "PhysicalSizeM": .324 if machined else .178 if rubber else .546,
            "AlbedoCalibration": .983 if machined else .76, "RoughMin": max(.19,rough-.071),
            "RoughMax": rough+.066, "RoughBias": -.021, "MetallicOverride": metal, "Wealth": .86,
            "Wear": .035 if rubber else .107, "NormalStrength": .26 if machined else .44,
            "DisplacementStrength": 0.,
        }
        path = material_path("TYR_"+name)
        loaded[path] = v7.sc_mats._create_mi(FOLDER, "MI_Wyv_"+name, brushed if machined else wall,
                                              scalars, {"PrimaryTint": (*rgb,1.)}, {})
    return loaded


def instrument_set():
    """The removable P01 instrument assembly, without the 75 MiB airframe."""
    import struct
    sheet=FACEPLATE_SOURCE/"T_WyvernInk.png"
    header=sheet.read_bytes()[:26]
    if (len(header)!=26 or header[:8]!=b"\x89PNG\r\n\x1a\n"
            or struct.unpack(">IIBB",header[16:])!=(512,512,8,6)):
        raise ValueError("Rebuild the 512 by 512 RGBA instrument alpha with wyvern_ink.py")
    palette,items=prepare(faceplate_only=True,selected={"faceplate","selector"})
    # Keep the same surface scales on the removable parts as on the
    # breaker frame. Existing exterior hull and cabin instances remain
    # unmodified. Light names are used as sockets by the C++ controls.
    finishes={"Keel":"Gunblue","Seal":"Nitrile","Steel":"Nickel","Slate":"Graphite",
              "Bronze":"Burnish","Copper":"Cinnabar","Ceramic":"Bone"}
    for group,selection in (("attitude",None),("aero",{"bridge"}),("shade",{"eyebrow"})):
        _,pieces=prepare(selected=selection,**{group+"_only":True})
        for part in pieces:
            for source,target in finishes.items():
                slot="tyr_"+source.lower()
                if slot in part["materials"]:
                    part["materials"][slot]=material_path("TYR_"+target)
        items.extend(pieces)
    count=sum(rec["count"] for rec in items)
    if len(items)!=9 or count>=98000:
        raise ValueError(f"Check instrument set: {len(items)} meshes with {count:,} triangles")
    _log(f"Verified {sheet.name}, {len(items)} instrument meshes and {count:,} triangles")
    return palette,items,sheet


def _instrument_ink(source):
    # Straight alpha over white. Preserve fractional coverage on curved
    # digits and let small labels sample the supersampled mask's mip chain.
    task=unreal.AssetImportTask()
    for key,value in (("filename",str(source)),("destination_path",FOLDER),("destination_name",source.stem),
                      ("automated",True),("replace_existing",True),("save",True)):
        task.set_editor_property(key,value)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    path=FOLDER+"/"+source.stem
    tex=_load(path)
    tex.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("srgb",False)
    tex.set_editor_property("compression_no_alpha",False)
    tex.set_editor_property("mip_gen_settings",unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    tex.set_editor_property("lod_bias",0)
    tex.set_editor_property("max_texture_size",0)
    tex.set_editor_property("filter",unreal.TextureFilter.TF_TRILINEAR)
    tex.set_editor_property("never_stream",True)
    tex.set_editor_property("virtual_texture_streaming",False)
    if not unreal.EditorAssetLibrary.save_loaded_asset(tex,only_if_is_dirty=False):
        raise RuntimeError(f"Unable to save {path}")
    _log(f"Saved {path} | 512 x 512 RGBA8 + mips")


def _materials(palette, items):
    loaded = {path: _load(path) for path in sorted({p for rec in items for p in rec["materials"].values()
                                                   if not p.startswith(FOLDER + "/")})}
    chalk = _load(PAINT_PARENT)
    light = _load(LIGHT_PARENT)
    unreal.EditorAssetLibrary.make_directory(FOLDER)
    for name, (_, rough, metal) in palette.items():
        if name in PAINT:
            parent = chalk
            rgb = PAINT[name]
            trim = name in {"Carbon", "Seal", "Steel", "Bronze"}
            scalars = {"UseTriplanar": 1., "PhysicalSizeM": .84 if trim else 4., "AlbedoCalibration": .695,
                       "RoughMin": max(.205, rough-.09), "RoughMax": rough+.112, "RoughBias": -.058,
                       "MetallicOverride": metal, "Wear": .21 if trim else .38, "Wealth": .776,
                       "NormalStrength": .23 if trim else 1.06, "DisplacementStrength": 0.}
            vectors = {"PrimaryTint": (*rgb, 1.)}
        else:
            parent = light
            rgb, strength = LIGHT[name]
            scalars = {"Roughness": rough, "Metallic": metal, "BaseColorScale": .25,
                       "EmissiveStrength": strength}
            vectors = {"EmissiveColor": (*rgb, 1.)}
        path = material_path("TYR_" + name)
        loaded[path] = v7.sc_mats._create_mi(FOLDER, "MI_Wyv_" + name, parent, scalars, vectors, {})
    # The seat's leather and the paints of the other sets live in this folder too, but are not made here.
    for path in {p for rec in items for p in rec["materials"].values()} - set(loaded):
        loaded[path] = _load(path)
    return loaded


def _import_solid():
    """The walkable shell with the refit's nose. It is never drawn, so it keeps the material of the old one."""
    glb = SOURCE / "wyvern_refit_c.glb"
    old = _load(COLLISION)
    mesh = imk._import_glb_static_mesh(imk.prepare_multimat_glb(glb, "wyvern_refit_c", None), FOLDER + "/_Staging", _staged({"asset": SOLID}))
    for i in range(len(mesh.get_editor_property("static_materials"))):
        mesh.set_material(i, old.get_material(0))
    body, model = mesh.get_editor_property("body_setup"), old.get_editor_property("body_setup")
    body.set_editor_property("collision_trace_flag", model.get_editor_property("collision_trace_flag"))
    new, was = mesh.get_bounding_box(), old.get_bounding_box()
    if abs(new.min.x-was.min.x) > 1. or abs(new.max.z-was.max.z) > 1. or not 1050. < new.max.x < was.max.x:
        raise ValueError(f"Reshaped collision does not fit the hull: {new}")
    del mesh, body
    return put_in_place(_staged({"asset": SOLID}), SOLID)


def _staged(rec):
    """The mesh under a name of its own. It is counted and dressed there; put_in_place() swaps it in when all is right."""
    return FOLDER+"/_Staging/Ready/"+rec["asset"].rsplit("/", 1)[-1]


def put_in_place(staged, asset):
    """Swap the finished mesh in. The old file is kept aside until the new one is saved, and comes back if anything fails."""
    import gc
    import shutil
    assets, disk = unreal.EditorAssetLibrary, unreal.Paths
    file = Path(disk.convert_relative_path_to_full(disk.project_content_dir())) / (asset.removeprefix("/Game/") + ".uasset")
    aside = Path(disk.convert_relative_path_to_full(disk.project_saved_dir())) / "Replaced" / file.name
    had = file.is_file()
    if had:
        aside.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, aside)
    try:
        for attempt in (1, 2):
            gc.collect()
            unreal.SystemLibrary.collect_garbage()
            if assets.does_asset_exist(asset):
                assets.delete_asset(asset)
            if assets.rename_asset(staged, asset):
                break
        else:
            if not (assets.duplicate_asset(staged, asset) and assets.delete_asset(staged)):
                raise RuntimeError(f"{staged} could not take the place of {asset}")
        if not assets.save_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Unable to save {asset}")
    except BaseException:
        if had:
            shutil.copy2(aside, file)
        raise
    return _load(asset)


def _import_mesh(rec, materials, collision):
    mesh = imk._import_glb_static_mesh(rec["flat"], FOLDER + "/_Staging", _staged(rec))
    if rec["suffix"] == "hull_static":
        mode = "walkable_complex"
        imk._attach_walkable_collision(mesh, collision, force_complex=True)
    else:
        mode = "none"
        v7._strip_all_mesh_collision(mesh)
    # Interchange may reorder slots. Resolve by name before falling back to
    # its source GLB order. The static_materials setter loses the Nanite fallback.
    static = list(mesh.get_editor_property("static_materials"))
    if len(static) != len(rec["slots"]):
        raise ValueError(f"{rec['name']} imported {len(static)} of {len(rec['slots'])} slots")
    used = set()
    for i, slot in enumerate(static):
        key = str(slot.get_editor_property("material_slot_name")).lower()
        if key not in rec["materials"]:
            key = rec["slots"][i].lower()
        if key in used:
            raise ValueError(f"Ambiguous material order at {key}")
        used.add(key)
        mesh.set_material(i, materials[rec["materials"][key]])
    v7._configure_opaque_nanite_mesh_fast(mesh, fallback_pct=.15 if mode == "walkable_complex" else .90,
                                          opaque_tris=rec["count"], label=rec["name"])
    stamp = imk._compute_stamp([rec["glb"], Path(__file__)], "wyvern-refit-v1")
    v7._tag_imported_mesh(mesh, stamp=stamp, collision_mode=mode)
    if (rec["suffix"] in ("chair", "nav_screen", "nav_mount") or rec["suffix"] in INDUCTION_MESHES
            or rec["suffix"] in FACEPLATE_MESHES):
        box = mesh.get_bounding_box()
        for edge, key in ((box.min, "min_m"), (box.max, "max_m")):
            # Model +Y is port. Unreal +Y is starboard, so the
            # minimum Y in one frame is minus the maximum in the other.
            opposite = "max_m" if key == "min_m" else "min_m"
            targets = list(rec["bounds"][key])
            targets[1] = -rec["bounds"][opposite][1]
            tolerance = .089 if rec["suffix"] in FACEPLATE_MESHES else 1.5
            if any(abs(getattr(edge, axis) - target*100.) > tolerance
                   for axis, target in zip("xyz", targets)):
                raise ValueError(f"{rec['suffix']} origin moved during UE import: {box}")
        _log(f"Verified {rec['suffix']} origin, dimensions and forward axis in Unreal")
    del mesh, static
    put_in_place(_staged(rec), rec["asset"])
    _log(f"Saved {rec['asset']} | {len(used)} materials | {mode}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--service-only", action="store_true",
                       help="Add the service hatch to an existing refit with its materials already present")
    scope.add_argument("--helm-only", action="store_true",
                       help="Upgrade an existing refit with new flight deck, moving controls, and surface finish")
    scope.add_argument("--navigator-only", action="store_true",
                       help="Import matched hull, articulated seat, port support and folding screen")
    scope.add_argument("--shade-only", action="store_true",
                       help="Import windscreen pressure frame, switches, gauges, matching coating and P02 chart hardware")
    scope.add_argument("--chair-only", action="store_true",
                       help="Upgrade the hull and articulated flight chair of an existing refit")
    scope.add_argument("--saddle-only", action="store_true",
                       help="Build the seat leather and put it on the chair already imported")
    scope.add_argument("--cabin-only", action="store_true",
                       help="Add cabin furniture and freight cases using an existing refit's materials")
    scope.add_argument("--hab-only", action="store_true",
                       help="Upgrade the existing cabin with fitted fabrics, reading nook and under-berth lockers")
    scope.add_argument("--courier-only", action="store_true",
                       help="Add the hand-carried field kit, fixed rails and moving carriage")
    scope.add_argument("--attitude-only", action="store_true",
                       help="Add the instrument gyro, slip indicator, annunciators and cockpit trim")
    scope.add_argument("--grips-only", action="store_true",
                       help="Add the articulated hand controls and thumb buttons")
    scope.add_argument("--cockpit-only", action="store_true",
                       help="Add both the flight instruments and matched grips without replacing the hull")
    scope.add_argument("--aero-only", action="store_true",
                       help="Add the wing fairings, exhaust shutters, console and needles")
    scope.add_argument("--aero-finish", action="store_true",
                       help="Include the matching projected wear when installing the four aero meshes")
    scope.add_argument("--faceplate-only", action="store_true",
                       help="Refresh sealed display frames, instrument keys and speed and cabin selectors")
    scope.add_argument("--panorama-only", action="store_true",
                       help="Install panoramic canopy, matching low instruments, window controls and sealed displays")
    scope.add_argument("--precision-only", action="store_true",
                       help="Refresh the removable cockpit gauges, lettering and demister fairings without the hull")
    scope.add_argument("--transfer-only", action="store_true",
                       help="Import P01 release paddles, guide housings, foot rails and rudder boards")
    scope.add_argument("--induction-only", action="store_true",
                       help="Install only the pressure skin, intake gates, impellers and radiator wings")
    scope.add_argument("--propulsion-only", action="store_true",
                       help="Install induction hardware with matching projected wear and flight effects")
    scope.add_argument("--projection-only", action="store_true",
                       help="Only build the optional flight course projection material")
    parser.add_argument("--course", action="store_true",
                        help="Also build the flight course material during the selected import")
    parser.add_argument("--glazing", action="store_true",
                        help="Also build the cockpit glazing during the selected import")
    scope.add_argument("--lift-only", action="store_true",
                       help="Add the four swivel drives, belly and downwash to an existing refit")
    scope.add_argument("--mist-only", action="store_true",
                       help="Refresh the mist material only")
    scope.add_argument("--exhaust-only", action="store_true",
                       help="Build just the volumetric exhaust material")
    scope.add_argument("--canopy-only", action="store_true",
                       help="Refresh the weather-reactive Wyvern canopy")
    scope.add_argument("--entry-only", action="store_true",
                       help="Build the Wyvern atmospheric entry material")
    scope.add_argument("--departure-only", action="store_true",
                       help="Refresh lift interlocks, courier kit and atmosphere materials together")
    scope.add_argument("--landing-only", action="store_true",
                       help="Add the Wyvern's articulated shocks, feet and gear doors")
    args, _ = parser.parse_known_args(argv)
    if args.projection_only or args.course:
        import wyvern_course_material
        if not args.dry_run:
            v7._require_unreal()
            wyvern_course_material.build(FOLDER)
        if args.projection_only:
            _log("Dry run passed" if args.dry_run else "Import complete")
            return
    if args.saddle_only:
        if not args.dry_run:
            v7._require_unreal()
            wyvern_saddle_material.fit(FOLDER, f"{FOLDER}/SM_wyvern_v7_refit_chair")
        _log("Dry run passed" if args.dry_run else "Import complete")
        return
    if args.entry_only or args.departure_only:
        import wyvern_entry_material
        if not args.dry_run:
            v7._require_unreal()
            wyvern_entry_material.build(FOLDER)
        if args.entry_only:
            _log("Dry run passed" if args.dry_run else "Import complete")
            return
    if args.canopy_only or args.glazing or args.shade_only:
        import wyvern_canopy_material
        if not args.dry_run:
            v7._require_unreal()
            wyvern_canopy_material.build(FOLDER)
        if args.canopy_only:
            _log("Dry run passed" if args.dry_run else "Import complete")
            return
    if args.exhaust_only:
        import wyvern_drive_material
        if not args.dry_run:
            v7._require_unreal()
            wyvern_drive_material.build(FOLDER)
        _log("Dry run passed" if args.dry_run else "Import complete")
        return
    if args.lift_only or args.mist_only or args.departure_only:
        import wyvern_lift_material
        if not args.dry_run:
            v7._require_unreal()
            wyvern_lift_material.build(FOLDER)
        if args.mist_only:
            _log("Dry run passed" if args.dry_run else "Import complete")
            return
    if args.precision_only:
        palette,items,ink=instrument_set()
        if not args.dry_run:
            v7._require_unreal()
            _instrument_ink(ink)
            materials=_instrument_materials(palette)
            for path in sorted({path for rec in items for path in rec["materials"].values()}):
                if path not in materials:
                    materials[path]=_load(path)
            for rec in items:
                _import_mesh(rec,materials,None)
        _log("Dry run passed" if args.dry_run else "Import complete")
        return
    palette, items = prepare(service_only=args.service_only, helm_only=args.helm_only,
                             cabin_only=args.cabin_only, lift_only=args.lift_only or args.departure_only,
                             landing_only=args.landing_only,
                             chair_only=args.chair_only, courier_only=args.courier_only,
                             attitude_only=args.attitude_only or args.cockpit_only, grips_only=args.grips_only,
                             aero_only=args.aero_only or args.aero_finish, hab_only=args.hab_only,
                             navigator_only=args.navigator_only, shade_only=args.shade_only,
                             induction_only=args.induction_only or args.propulsion_only, transfer_only=args.transfer_only,
                             faceplate_only=args.faceplate_only, selected={"hull_static"} if args.panorama_only else None)
    if args.panorama_only:
        _, bridge = prepare(aero_only=True, selected={"bridge"})
        _, indicators = prepare(attitude_only=True, selected={"attitude", "brow"})
        _, outboard = prepare(shade_only=True, selected={"eyebrow", "witness"})
        plate_palette, plate = prepare(faceplate_only=True)
        items.extend(bridge + indicators + outboard + plate)
        if len(items) != 9:
            raise ValueError("Panoramic flight deck needs the complete set of nine matching parts")
    if args.aero_finish or args.propulsion_only:
        import hashlib
        import wyvern_finish_material as coat
        mask = json.loads((coat.SOURCE / "manifest.json").read_text(encoding="utf-8"))
        aero = AERO_SOURCE / AERO_MESHES["aero"]
        if mask.get("aero_sha256") != hashlib.sha256(aero.read_bytes()).hexdigest():
            raise ValueError("Rebake build_wyvern_finish.py --aero after updating the wing fairings")
        if args.propulsion_only:
            part = INDUCTION_SOURCE / INDUCTION_MESHES["induction"]
            if mask.get("induction_sha256") != hashlib.sha256(part.read_bytes()).hexdigest():
                raise ValueError("Rebake build_wyvern_finish.py --induction after changing the pressure skin")
        paint, maps = coat.validate()
        if not args.dry_run:
            v7._require_unreal()
            coat.build(paint,maps)
    if args.propulsion_only:
        import wyvern_drive_material
        import wyvern_pressure_material
        if not args.dry_run:
            wyvern_drive_material.build(FOLDER)
            wyvern_pressure_material.build(FOLDER)
    if args.cockpit_only:
        _, controls = prepare(grips_only=True)
        items.extend(controls)
    if args.shade_only:
        _, reader = prepare(reader_only=True)
        items.extend(reader)
    if args.departure_only:
        _, cargo = prepare(courier_only=True)
        items.extend(cargo)
    if not args.dry_run:
        v7._require_unreal()
        if any(rec["suffix"] == "chair" for rec in items):
            wyvern_saddle_material.build(FOLDER)
        if args.panorama_only:
            collision = _load(COLLISION)
            materials = _instrument_materials(plate_palette)
            for path in sorted({path for rec in items for path in rec["materials"].values()}):
                if path not in materials:
                    materials[path] = _load(path)
        elif args.faceplate_only:
            collision = None
            materials = _instrument_materials(palette)
        elif args.hab_only:
            collision = None
            materials = _hab_materials(palette)
        elif (args.service_only or args.cabin_only or args.lift_only or args.landing_only
                or args.chair_only or args.courier_only or args.departure_only or args.attitude_only
                or args.grips_only or args.cockpit_only or args.aero_only or args.aero_finish
                or args.navigator_only or args.shade_only or args.induction_only or args.propulsion_only
                or args.transfer_only):
            collision = _import_solid() if args.chair_only or args.navigator_only else None
            materials = {p: _load(p) for p in sorted({p for rec in items for p in rec["materials"].values()})}
        else:
            collision = _import_solid()
            materials = _materials(palette, items)
        for rec in items:
            _import_mesh(rec, materials, collision)
    _log("Dry run passed" if args.dry_run else "Import complete")


if __name__ == "__main__":
    main()

