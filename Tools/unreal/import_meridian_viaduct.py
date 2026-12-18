"""Install the optional Meridian NEXT maglev cladding or validate its source locally."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import MI_ROOT, assign, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import MI_ROOT, assign, validate_kit

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_viaduct"
FOLDER = "/Game/Art/Modular/MeridianViaduct"
SKINS = {f"hv37_skin{key:02d}" for key in (7, 11, 12, 14, 15, 17, 18, 21, 22, 25, 26)}
LOCAL = {"hv37_" + n for n in ("band", "breather", "court", "seat", "crown", "return")}
SPANS = {"hv37_corridor", "hv37_foundry", "hv37_estuary"}
NAMES = SKINS | LOCAL | SPANS


def validate(source, inventory=None):
    parts = validate_kit(
        source, "meridian_viaduct.json", "meridian_viaduct_v1", FOLDER, r"hv37_[a-z0-9]+", NAMES, inventory
    )
    if len(parts) != len(NAMES) or any(
        p["moving"] or p["glass"] or p.get("collision_triangles") or (source / (p["id"] + "_c.glb")).exists()
        for p in parts
    ):
        raise ValueError("Expected only fixed, opaque cladding over existing collision")
    return parts


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    parts = validate(KIT)
    assets = ue.EditorAssetLibrary
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    palette = {}
    for name in sorted({slot for p in parts for slot in p["materials"]}):
        path = f"{MI_ROOT}/{name}"
        if not assets.does_asset_exist(path) or not (instance := assets.load_asset(path)):
            raise RuntimeError(f"Missing viaduct material {path}")
        palette[name] = instance
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    for p in parts:
        name = p["id"]
        final = f"{FOLDER}/SM_{name}"
        stamp = "mn-viaduct-v1-" + p["signature"]
        if mk._is_up_to_date([final], stamp):
            ue.log("[MeridianViaduct] current " + name)
            continue
        mesh = mk._import_glb_static_mesh(KIT / (name + ".glb"), FOLDER + "/_StagingVis", final)
        subsystem.remove_collisions(mesh)
        # The kilometre-scale pressed skins would voxelise as large, porous
        # boxes. Leave the structural distance field to the solid rail and
        # keep the small reusable modules and direct shadows intact.
        if name in SKINS | SPANS:
            build = subsystem.get_lod_build_settings(mesh, 0)
            build.set_editor_property("distance_field_resolution_scale", 0.0)
            subsystem.set_lod_build_settings(mesh, 0, build)
        count = assign(mesh, p, palette)
        mk._configure_nanite_mesh(mesh, fallback_pct=0.85)
        assets.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not assets.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log(f"[MeridianViaduct] saved {name} slots={count}")
    if not all(assets.does_asset_exist(f"{FOLDER}/SM_{name}") for name in NAMES):
        raise RuntimeError("Incomplete viaduct kit")
    ue.log(f"[MeridianViaduct] verified {len(parts)} opaque visuals, no collision meshes")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        palette = (
            None if not args.materials else {Path(v.strip()).stem for v in args.materials.read_text().splitlines()}
        )
        parts = validate(args.source, palette)
        print(f"Validated {len(parts)} viaduct visuals, {sum(p['triangles'] for p in parts)} triangles")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
