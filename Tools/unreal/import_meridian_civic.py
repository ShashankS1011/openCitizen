"""Validate or install only the opt-in Meridian NEXT civic court."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import assign, import_kit, validate_kit, MI_ROOT
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import assign, import_kit, validate_kit, MI_ROOT

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_civic"
FOLDER = "/Game/Art/Modular/MeridianCivic"
STRUCTURE = {"cp36_" + n for n in ("flight", "tide", "eaves", "portal", "dome", "sails", "grove", "room", "return")}
PLANTS = {"cp36_plant_" + n for n in ("iris", "bay", "rush", "cascade")}
LEAF = "MI_MeridianLeaf"
LEAF_ROOT = "/Game/Art/Modular/MeridianCanopy"
STAMP = "mn-civic-v1"


def validate(source, inventory=None):
    parts = validate_kit(
        source,
        "meridian_civic.json",
        "meridian_civic_v1",
        FOLDER,
        r"cp36_(?:plant_)?[a-z]+",
        STRUCTURE | PLANTS,
        None if inventory is None else set(inventory) | {LEAF},
    )
    for p in parts:
        plant = p["id"] in PLANTS
        if (
            p["id"] not in STRUCTURE | PLANTS
            or p["glass"]
            or p["moving"]
            or (bool(p.get("collision_triangles")) == plant or (LEAF in p["materials"]) != plant)
        ):
            raise ValueError("Unexpected civic material or collision policy " + p["id"])
    return parts


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    parts = validate(KIT)
    assets = ue.EditorAssetLibrary
    plants = [p for p in parts if p["id"] in PLANTS]
    palette = {}
    for name in {n for p in plants for n in p["materials"]}:
        path = f"{LEAF_ROOT if name == LEAF else MI_ROOT}/{name}"
        if not assets.does_asset_exist(path) or not (instance := assets.load_asset(path)):
            raise RuntimeError("Meridian Civic requires " + path + " (import the canopy before the court)")
        palette[name] = instance
    import_kit(ue, [p for p in parts if p["id"] in STRUCTURE], KIT, FOLDER, STAMP, "MeridianCivic")
    for p in plants:
        name = p["id"]
        final = f"{FOLDER}/SM_{name}"
        stamp = STAMP + "-" + p["signature"]
        if mk._is_up_to_date([final], stamp):
            ue.log(f"[MeridianCivic] current {final}")
            continue
        mesh = mk._import_glb_static_mesh(KIT / (name + ".glb"), FOLDER + "/_StagingVis", final)
        # The small foliage uses its own two-sided leaf shader. Keep its
        # shadow sections. Only these plants have no player collision.
        ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).remove_collisions(mesh)
        assign(mesh, p, palette)
        mk._configure_nanite_mesh(mesh, fallback_pct=0.85)
        assets.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not assets.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log(f"[MeridianCivic] saved {final}")
    for name in STRUCTURE | PLANTS:
        if not assets.does_asset_exist(f"{FOLDER}/SM_{name}"):
            raise RuntimeError("Missing civic visual " + name)
        if name in STRUCTURE and not assets.does_asset_exist(f"{FOLDER}/SM_{name}_c"):
            raise RuntimeError("Missing civic companion " + name)
    ue.log(f"[MeridianCivic] verified {len(parts)} visuals, {len(STRUCTURE)} collision meshes")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(v.strip()).stem for v in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(f"Checked {len(parts)} visuals, {len(STRUCTURE)} collision meshes. Requires {LEAF_ROOT}/{LEAF}")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
