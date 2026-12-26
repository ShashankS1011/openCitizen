"""Import the third Wyvern (Tools/blender/ships_v7/build_wyvern3.py) beside the first two.

Her armour gets the paint that reads the vertex colours (ship_armour_material.py); the rooms keep the second ship's materials, and
the lamps the game switches by name stay the first ship's. SpaceWyvernSecond.h finds the meshes by name.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import import_shrike_refit as yard
import import_wyvern2 as second
import import_wyvern_refit as first
import ship_armour_material as armour
import ship_core_material as core

unreal = yard.unreal
SOURCE = yard.v7.SHIPS_V7_SRC_ROOT/"wyvern_mk3"
SECOND, FOLDER = "/Game/Art/Ships/V7/Wyvern/Second", "/Game/Art/Ships/V7/Wyvern/Third"
PARTS = ("faceplate", "brow", "bridge", "eyebrow", "landing_yoke", "landing_piston", "landing_shoe", "landing_shoe_main", "landing_seal", "landing_link", "landing_door", "ramp_strut", "service_cover", "spoiler_port", "spoiler_stbd", "turret_base", "turret_guns", "stow_case", "stow_roll", "stow_cans", "ramp_main", "hull_static")
CALM = ("Graphite", "Slate", "Dusk", "Fastener", "Gun", "Guard")
OLD_RAMP = "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_ramp_main"
METALS = {"Steel", "Worn", "Gun", "Fastener", "Straw", "Blued", "Scorched"}
# What each moving piece must fit into, in metres (forward, port, up): the game's joints are cut for the old ones.
ROOM = {"landing_yoke": ((-.34, -.28, .64), (.27, .28, 1.39)), "landing_piston": ((-.13, -.13, .14), (.20, .13, 1.)), "landing_shoe": ((-.49, -.39, -.01), (.49, .39, .30)), "landing_shoe_main": ((-.64, -.51, -.01), (.64, .51, .30)), "landing_seal": ((-.12, -.12, .07), (.12, .12, .33)),
        "landing_link": ((-.06, -.09, -.06), (.41, .09, .06)), "landing_door": ((-.61, -.55, -.12), (.61, .02, .04)), "ramp_strut": ((-.09, -.13, -.13), (3.07, .13, .13)), "ramp_main": ((-11.45, -1.21, -1.59), (-6.69, 1.21, .11)),
        "service_cover": ((2.43, 2.75, -.26), (4.07, 3.01, .56))}


def material_path(slot):
    low = slot.lower()
    if not low.startswith("tya_"):
        # (The second ship's rooms: her own paints, by her own names.)
        was, yard.FOLDER = yard.FOLDER, SECOND
        try:
            return second.material_path(slot)
        finally:
            yard.FOLDER = was
    name = next((k for k in yard.PALETTE if k.lower() == low[4:]), None)
    if name is None:
        raise ValueError(f"Unknown paint {slot}")
    return f"{first.FOLDER}/{second.SWITCHED[name]}" if name in second.SWITCHED else f"{FOLDER}/MI_Wy3_{name}"


def prepare():
    manifest = json.loads((SOURCE/"manifest.json").read_text(encoding="utf-8"))
    items = []
    # First the names of the second ship's paints, which her rooms still use, then our own.
    yard.PALETTE = manifest["palette"]
    for suffix in PARTS:
        glb = SOURCE/f"{suffix}.glb"
        flat = yard.imk.prepare_multimat_glb(glb, f"wyvern3_{suffix}", None)
        slots, count, bounds = yard.slots_with_faces(flat), yard.v7._count_glb_triangles(flat), yard.v7.inspect_glb_zup_bounds(flat)
        if count < manifest["meshes"][suffix]["triangles"] or not bounds or bounds["mesh_count"] != 1 or len(slots) > 64 or len(set(slots)) != len(slots):
            raise ValueError(f"{suffix}: flattening lost something: {len(slots)} slots, {count} triangles, {bounds}")
        low, high = bounds["min_m"], bounds["max_m"]
        shared = [p for p in {*map(material_path, slots)} if sum(material_path(s) == p for s in slots) > 1]
        if shared:
            yard._log(f"{suffix}: more than one slot wears {shared} (SAME in build_wyvern3.py)")
        if suffix == "hull_static":
            fits = all(a < x < b for corner, limits in zip((low, high), BOX) for x, a, b in zip(corner, *limits))
        else:
            fits = suffix not in ROOM or all(a <= x and y <= b for a, x, y, b in zip(ROOM[suffix][0], low, high, ROOM[suffix][1]))
        if not fits:
            raise ValueError(f"{suffix} does not fit where the game puts it: {low} to {high}")
        materials = {slot.lower(): material_path(slot) for slot in slots}
        if any("glass" in p.lower() for p in materials.values()):
            raise ValueError(f"Glass in an opaque mesh: {suffix}")
        items.append({"suffix": suffix, "glb": glb, "flat": flat, "slots": slots, "materials": materials, "count": count, "asset": f"{FOLDER}/SM_wyvern3_{suffix}"})
        yard._log(f"{suffix}: {count:,} triangles, {len(slots)} materials")
    for suffix, slot in (("landing_shoe", "TYA_Lock"), ("landing_shoe_main", "TYA_Lock"), ("landing_yoke", "TYA_Lamp")):
        if slot not in next(rec for rec in items if rec["suffix"] == suffix)["slots"]:
            raise ValueError(f"{suffix} has lost the lamp the game switches ({slot})")
    return items


BEDDING = {"Wool": (.056, .093, .190), "Fold": (.033, .053, .106), "Linen": (.50, .57, .71), "Sheet": (.345, .41, .55)}
BOX = ((-9.85, -11.3, -.75), (-9.5, -10.9, -.3)), ((9.95, 10.9, 4.4), (10.6, 11.3, 5.6))

# The cores of the machines in her cabin (wyvern3_machines.py). In flight SpaceWyvernCores.h sets how strongly they glow.
CORES = {"Power": ((.62, .82, 1.), 270.), "Shield": ((1., .87, .70), 220.), "Coolant": ((.62, .86, .94), 80.), "Burn": ((.10, .52, 1.), 0.)}     # cd/m2; SpaceWyvernCores.h has them in flight


def paints(items):
    yard.unreal.EditorAssetLibrary.make_directory(FOLDER)
    armour.build()
    parent, light, made = yard._load(f"{armour.FOLDER}/{armour.NAME}"), yard._load(yard.LIGHT_PARENT), {}
    for path in sorted({p for rec in items for p in rec["materials"].values()}):
        name = path.rsplit("/MI_Wy3_", 1)
        if len(name) == 1:
            made[path] = yard._load(path)
            continue
        text, rough, metal = yard.PALETTE[name[1]]
        if name[1] in yard.LIGHTS or name[1] in CORES:
            # (Her light lines are a warm white: the others' are nearly orange.)
            rgb, strength = ((1., .87, .70), 170.) if name[1] == "Faint" else CORES.get(name[1]) or yard.LIGHTS[name[1]]
            if name[1] in ("Power", "Burn"):
                fire = core.build() if name[1] == "Power" else core.build_drive()
                made[path] = yard.v7.sc_mats._create_mi(FOLDER, "MI_Wy3_"+name[1], fire, {"EmissiveStrength": strength}, {"EmissiveColor": (*rgb, 1.)}, {})
                continue
            made[path] = yard.v7.sc_mats._create_mi(FOLDER, "MI_Wy3_"+name[1], light, {"Roughness": rough, "Metallic": metal, "BaseColorScale": .25, "EmissiveStrength": strength}, {"EmissiveColor": (*rgb, 1.)}, {})
            continue
        scalars = {"Rough": rough, "Metal": metal, "Polished": 1. if name[1] in METALS else 0.}
        made[path] = yard.v7.sc_mats._create_mi(FOLDER, "MI_Wy3_"+name[1], parent, scalars, {"Tint": (*yard._linear(text), 1.)}, {})
    # (Once the fire's material was handed on to every paint after it in the alphabet, and the whole dash glowed white at night.)
    for path, look in made.items():
        name = path.rsplit("/MI_Wy3_", 1)
        base = look.get_base_material().get_name()
        if len(name) == 2 and name[1] not in yard.LIGHTS and name[1] not in CORES and base != armour.NAME:
            raise RuntimeError(f"{path} hangs on {base} and not on {armour.NAME}")
    # For what the first ship left in the rooms (wyvern2::Inside): the same greys for meshes that carry no wear, and her seats in dark leather.
    for tone in CALM:
        text, rough, metal = yard.PALETTE[tone]
        text = {"Graphite": "363b40", "Slate": "474c51", "Dusk": "6d7073"}.get(tone, text)       # (Large racks and cases: a tone above the small parts, or they read as holes.)
        yard.v7.sc_mats._create_mi(FOLDER, "MI_Wy3_Calm"+tone, parent, {"Rough": rough, "Metal": metal, "Polished": 1. if tone in METALS else 0., "Worn": 0., "Dirt": 0., "Plates": 0.}, {"Tint": (*yard._linear(text), 1.)}, {})
    # What lies in the berth: the first ship's weave in quiet wool and linen. (The tints work on a brown canvas, so they are bluer than what one sees.)
    weave = yard._load(first.imk.MI_ROOT+"/MI_PBR_CanvasTarp")
    for name, tint in BEDDING.items():
        yard.v7.sc_mats._create_mi(FOLDER, "MI_Wy3_Calm"+name, weave, {"UseTriplanar": 1., "PhysicalSizeM": .62, "AlbedoCalibration": .92, "RoughMin": .76, "RoughMax": .92, "RoughBias": .065, "MetallicOverride": 0., "Wear": .045,
                                                                      "Wealth": .73, "NormalStrength": .58, "DisplacementStrength": 0.}, {"PrimaryTint": (*tint, 1.)}, {})
    saddle = yard._load(f"{first.FOLDER}/M_WyvernSaddle")
    yard.v7.sc_mats._create_mi(FOLDER, "MI_Wy3_Leather", saddle, {}, {"Hide": (.030, .029, .028, 1.), "Thread": (.20, .19, .17, 1.)}, {})
    return made


def ramp_floor():
    """People walk the ramp on the first one's plain leaf: the new one brings its own look and borrows that floor."""
    floor = yard._load(OLD_RAMP).get_editor_property("complex_collision_mesh")
    mesh = yard._load(f"{FOLDER}/SM_wyvern3_ramp_main")
    yard.imk._attach_walkable_collision(mesh, floor, force_complex=True)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    yard._log(f"The ramp is walked on {floor.get_name() if floor else 'its own faces'}")


def main():
    second.take()
    yard.SHIP, yard.STAMP, yard.FOLDER, yard.SOURCE = "wyvern3", "wyvern-third-v1", FOLDER, SOURCE
    yard.SOLID, yard.SOLID_FILE = FOLDER+"/SM_wyvern3_c", "wyvern3_c.glb"
    yard.SOLID_BOW = (996., 1040.)
    items = prepare()
    new, was = (yard.v7.inspect_glb_zup_bounds(yard.imk.prepare_multimat_glb(k, k.stem, None)) for k in (SOURCE/yard.SOLID_FILE, yard.v7.SHIPS_V7_SRC_ROOT/"wyvern_v7/wyvern_v7_c.glb"))
    if abs(new["min_m"][0]-was["min_m"][0])*100. > yard.SOLID_STERN or not yard.SOLID_BOW[0] < new["max_m"][0]*100. < yard.SOLID_BOW[1]:
        raise ValueError(f"The solid does not fit the hull: {new}, before: {was}")
    if "--dry-run" in sys.argv:
        yard._log("Dry run passed")
        return
    yard.v7._require_unreal()
    if "--paints" in sys.argv:      # (only her paints, the pieces stay as they are)
        yard._log(f"{len(paints(items))} paints made")
        return
    made, solid = paints(items), yard._import_solid()
    for rec in items:
        yard._import_mesh(rec, made, solid)
    ramp_floor()
    yard._log("Import complete")


if __name__ == "__main__":
    main()
