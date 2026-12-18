"""Validate or import only Meridian's three exhibition towers.

In the editor, run this file with -ExecutePythonScript after the existing
Meridian canopy materials. Outside UE, --source, --materials and --inventory
can check an isolated export, the deployed PBR list and a placement draft.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import MI_ROOT, assign, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import MI_ROOT, assign, validate_kit


FOLDER = "/Game/Art/Modular/MeridianBeacons"
SCHEMA = "meridian_beacons_v1"
MANIFEST = "meridian_beacons.json"
KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_beacons"
STAMP = "mn-beacons-v1"
PRECISION = 5
LEAF = "MI_MeridianLeaf"
CANOPY = "/Game/Art/Modular/MeridianCanopy"
BAY = "MI_PBR_ArchGlass_CurtainWall"
HEIGHTS = {"mb43_sound": 62.0, "mb43_crucible": 88.0, "mb43_orchard": 74.0}
NAMES = set(HEIGHTS)


def _window_section(path, expected):
    with path.open("rb") as fp:
        head = fp.read(20)
        doc = json.loads(fp.read(int.from_bytes(head[12:16], "little")))
    section = doc["meshes"][0]["primitives"][-1]
    material = doc["materials"][section["material"]]["name"]
    count = doc["accessors"][section["indices"]]["count"]
    if material != BAY or count != 6 * expected or not expected:
        raise ValueError(f"Invalid Windward section in {path}")
    for key in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"):
        accessor = doc["accessors"][section["attributes"][key]]
        if accessor["count"] != 4 * expected:
            raise ValueError(f"Unsplit room chart {key} in {path}")


def validate(source, inventory=None, placement=None):
    parts = validate_kit(
        source,
        MANIFEST,
        SCHEMA,
        FOLDER,
        r"mb43_[a-z]+",
        NAMES,
        None if inventory is None else set(inventory) | {LEAF},
    )
    for part in parts:
        name = part["id"]
        obj = f"SM_{name}"
        if (
            name not in NAMES
            or part["glass"]
            or part["moving"]
            or not part["through"]
            or part["bounds_min"] != [-11.0, -7.0, -0.76]
            or part["bounds_max"] != [11.0, 7.0, HEIGHTS[name]]
            or part["height_m"] != HEIGHTS[name]
            or len(part["doors"]) != 2
            or len(part["exits"]) != 6
            or len(part["routes"]) != 4
            or len(part["seats"]) != 6
            or [x["id"] for x in part["lights"]] != ["task", "rack", "cross"]
            or [x["priority"] for x in part["lights"]] != [4, 4, 3]
            or any(x["kind"] != "rect" for x in part["lights"])
            or not 0 < part.get("collision_triangles", 0) < part["triangles"]
            or part["path"] != f"{FOLDER}/{obj}.{obj}"
            or part["collision_bounds_min"] != part["bounds_min"]
            or part["collision_bounds_max"] != part["bounds_max"]
            or part["materials"].count(LEAF) != int(name == "mb43_orchard")
            or part["materials"].count(BAY) != 1
        ):
            raise ValueError(f"Invalid exhibition tower {name}")
        _window_section(source / (name + ".glb"), part["bays"])
    if placement is not None:
        if (
            placement.get("schema") != SCHEMA
            or placement.get("folder") != FOLDER
            or len(placement["parts"]) != len(parts)
        ):
            raise ValueError("Invalid tower placement contract")
        for old, new in zip(placement["parts"], parts, strict=True):
            for key in old:
                if new.get(key) != old[key]:
                    raise ValueError(f"Placement changed for {old['id']} at {key}")
    return parts


def verify(ue, mesh, proxy, item):
    name = item["id"]
    if not mesh or not proxy or mesh.get_editor_property("complex_collision_mesh") != proxy:
        raise RuntimeError("Wrong walkable companion on " + name)
    body = mesh.get_editor_property("body_setup")
    if (
        not body
        or body.get_editor_property("collision_trace_flag") != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    ):
        raise RuntimeError("Unexpected collision policy on " + name)
    settings = mesh.get_editor_property("nanite_settings")
    if (
        not settings.get_editor_property("enabled")
        or settings.get_editor_property("position_precision") != PRECISION
    ):
        raise RuntimeError("Unexpected Nanite settings on " + name)
    actual = sorted(
        str(s.get_editor_property("material_interface").get_name())
        for s in mesh.get_editor_property("static_materials")
    )
    if actual != sorted(item["materials"]):
        raise RuntimeError("Incorrect tower materials on " + name)


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    parts = validate(KIT)
    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    palette = {}
    for material in sorted({key for part in parts for key in part["materials"]}):
        path = f"{CANOPY if material == LEAF else MI_ROOT}/{material}"
        if not assets.does_asset_exist(path) or not (instance := assets.load_asset(path)):
            raise RuntimeError("MeridianBeacons requires " + path)
        palette[material] = instance
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)

    def save(obj, key, stamp):
        assets.set_metadata_tag(obj, "SourceStamp", stamp)
        if not assets.save_asset(key, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + key)

    for item in parts:
        name = item["id"]
        final = f"{FOLDER}/SM_{name}"
        stamp = STAMP + "-" + item["signature"]
        if mk._is_up_to_date([final, final + "_c"], stamp):
            verify(ue, assets.load_asset(final), assets.load_asset(final + "_c"), item)
            ue.log("[MeridianBeacons] current " + name)
            continue
        ue.log("[MeridianBeacons] importing " + name)
        proxy = mk._import_glb_static_mesh(KIT / (name + "_c.glb"), FOLDER + "/_StagingCol", final + "_c")
        mk._configure_collision_only_mesh(proxy)
        save(proxy, final + "_c", stamp)
        visual = mk._import_glb_static_mesh(KIT / (name + ".glb"), FOLDER + "/_StagingVis", final)
        mk._attach_walkable_collision(visual, proxy, force_complex=True)
        count = assign(visual, item, palette)
        # The same scale as the court furniture holds both the lobby's
        # small cast edges and the fixed Windward room-chart boundaries.
        settings = visual.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        settings.set_editor_property("position_precision", PRECISION)
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", 0.85)
        editor.set_nanite_settings(visual, settings, True)
        verify(ue, visual, proxy, item)
        save(visual, final, stamp)
        ue.log(f"[MeridianBeacons] saved {name} slots={count} bays={item['bays']} collision=1")
    for name in sorted(NAMES):
        for suffix in ("", "_c"):
            path = f"{FOLDER}/SM_{name}{suffix}"
            if not assets.does_asset_exist(path):
                raise RuntimeError("Missing beacon package " + path)
    ue.log(f"[MeridianBeacons] verified {len(parts)} exhibition towers and walkable companions")


def main():
    try:
        import unreal
    except ImportError:
        ap = argparse.ArgumentParser(description=__doc__)
        ap.add_argument("--source", type=Path, default=KIT)
        ap.add_argument("--materials", type=Path)
        ap.add_argument("--inventory", type=Path)
        args = ap.parse_args()
        inventory = (
            {Path(s.strip()).stem for s in args.materials.read_text().splitlines()} if args.materials else None
        )
        placement = json.loads(args.inventory.read_text()) if args.inventory else None
        parts = validate(args.source, inventory, placement)
        print(
            f"MeridianBeacons checked {len(parts)} pairs, "
            f"{sum(p['triangles'] for p in parts):,} visual triangles, "
            f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
            f"{sum(p['bays'] for p in parts)} room charts. Requires {CANOPY}/{LEAF}"
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
