"""Validate or import only Meridian's six open solar gardens.

In the editor, run this file with -ExecutePythonScript after the existing
Meridian canopy materials. Outside UE, --source, --materials and --inventory
can check an isolated export, the deployed PBR list and a placement draft.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import assign, MI_ROOT, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import assign, MI_ROOT, validate_kit


FOLDER = "/Game/Art/Modular/Conservatory"
SCHEMA = "meridian_conservatory_v1"
MANIFEST = "meridian_conservatory.json"
KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_conservatory"
STAMP = "mn-conservatory-v1"
PRECISION = 5
LEAF = "MI_MeridianLeaf"
CANOPY = "/Game/Art/Modular/MeridianCanopy"
NAMES = {"pc42_manta_08", "pc42_tide_08", "pc42_iris_14", "pc42_gyre_14", "pc42_regatta_22", "pc42_aurora_22"}


def validate(source, inventory=None, placement=None):
    parts = validate_kit(
        source,
        MANIFEST,
        SCHEMA,
        FOLDER,
        r"pc42_[a-z]+_[0-9]{2}",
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
            or len(part["exits"]) != 4
            or len(part["routes"]) != 2
            or not part["seats"]
            or [x["id"] for x in part["lights"]] != ["lamp", "cross"]
            or any(x["kind"] != "rect" or x["priority"] != 3 for x in part["lights"])
            or not 0 < part.get("collision_triangles", 0) < part["triangles"]
            or part["path"] != f"{FOLDER}/{obj}.{obj}"
            or part["collision_bounds_min"] != part["bounds_min"]
            or part["collision_bounds_max"] != part["bounds_max"]
            or part["materials"].count(LEAF) != 1
            or "MI_PBR_SolarCell" not in part["materials"]
        ):
            raise ValueError(f"Invalid civic garden {name}")
    if placement is not None:
        if (
            placement.get("schema") != SCHEMA
            or placement.get("folder") != FOLDER
            or len(placement["parts"]) != len(parts)
        ):
            raise ValueError("Invalid garden placement contract")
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
        raise RuntimeError("Incorrect garden materials on " + name)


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
            raise RuntimeError("Conservatory requires " + path)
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
            ue.log("[Conservatory] current " + name)
            continue
        ue.log("[Conservatory] importing " + name)
        proxy = mk._import_glb_static_mesh(KIT / (name + "_c.glb"), FOLDER + "/_StagingCol", final + "_c")
        mk._configure_collision_only_mesh(proxy)
        save(proxy, final + "_c", stamp)
        visual = mk._import_glb_static_mesh(KIT / (name + ".glb"), FOLDER + "/_StagingVis", final)
        mk._attach_walkable_collision(visual, proxy, force_complex=True)
        count = assign(visual, item, palette)
        # A mixed architectural and botanical shell must hold the 3 mm
        # stone reveals without area expansion on the collector panels.
        settings = visual.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        settings.set_editor_property("position_precision", PRECISION)
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", 0.85)
        editor.set_nanite_settings(visual, settings, True)
        verify(ue, visual, proxy, item)
        save(visual, final, stamp)
        ue.log(f"[Conservatory] saved {name} slots={count} seats={len(item['seats'])} collision=1")
    for name in sorted(NAMES):
        for suffix in ("", "_c"):
            path = f"{FOLDER}/SM_{name}{suffix}"
            if not assets.does_asset_exist(path):
                raise RuntimeError("Missing conservatory package " + path)
    ue.log(f"[Conservatory] verified {len(parts)} opaque gardens and walkable companions")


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
            f"Conservatory checked {len(parts)} pairs, "
            f"{sum(p['triangles'] for p in parts):,} visual triangles, "
            f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
            f"{sum(len(p['seats']) for p in parts)} seat poses. Requires {CANOPY}/{LEAF}"
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
