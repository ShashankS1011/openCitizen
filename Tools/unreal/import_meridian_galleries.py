"""Validate and import the optional embossed galleries and west stair planting."""

from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import assign, import_kit, validate_kit, MI_ROOT
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import assign, import_kit, validate_kit, MI_ROOT

KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_galleries"
FOLDER = "/Game/Art/Modular/MeridianGalleries"
SOLIDS = {"mg39_" + n for n in ("sun", "lee", "south", "north", "tray", "rill", "run", "tide")}
LEAVES = {"mg39_v_" + n for n in ("strand", "maiden", "mallow", "mat", "clover", "quince", "broom")}
FACES = {
    "mg39_v_" + n
    for n in (
        "helix",
        "oriel",
        "watch",
        "loft",
        "folio",
        "basin",
        "rain",
        "root",
        "dial",
        "post",
    )
}
NAMES = SOLIDS | LEAVES | FACES
LEAF = "MI_MeridianLeaf"
LEAF_ROOT = "/Game/Art/Modular/MeridianCanopy"
STAMP = "mn-galleries-v1"


def validate(source, inventory=None):
    parts = validate_kit(
        source,
        "meridian_galleries.json",
        "meridian_galleries_v1",
        FOLDER,
        r"mg39_(?:v_)?[a-z]+",
        NAMES,
        None if inventory is None else set(inventory) | {LEAF},
    )
    for p in parts:
        name = p["id"]
        paired = name in SOLIDS
        if (
            name not in NAMES
            or p["glass"]
            or p["moving"]
            or bool(p.get("collision_triangles")) != paired
            or (source / (name + "_c.glb")).exists() != paired
            or (LEAF in p["materials"]) != (name in LEAVES)
        ):
            raise ValueError("Unexpected gallery asset " + name)
    return parts


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    parts = validate(KIT)
    assets = ue.EditorAssetLibrary
    palette = {}
    for key in sorted({n for p in parts for n in p["materials"]}):
        path = f"{LEAF_ROOT if key == LEAF else MI_ROOT}/{key}"
        if not assets.does_asset_exist(path) or not (item := assets.load_asset(path)):
            raise RuntimeError("Meridian Galleries requires " + path)
        palette[key] = item

    import_kit(ue, [p for p in parts if p["id"] in SOLIDS], KIT, FOLDER, STAMP, "MeridianGalleries")
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for p in parts:
        name = p["id"]
        if name in SOLIDS:
            continue
        final = f"{FOLDER}/SM_{name}"
        stamp = STAMP + "-" + p["signature"]
        if mk._is_up_to_date([final], stamp):
            ue.log(f"[MeridianGalleries] current {final}")
            continue
        mesh = mk._import_glb_static_mesh(KIT / (name + ".glb"), FOLDER + "/_StagingVis", final)
        # The backing walls, host pergolas and olive pots already have their
        # proper solids. Keep the relief and foliage as opaque shadow casters.
        subsystem.remove_collisions(mesh)
        count = assign(mesh, p, palette)
        mk._configure_nanite_mesh(mesh, fallback_pct=0.85)
        assets.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not assets.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log(f"[MeridianGalleries] saved {name} slots={count}")
    for name in NAMES | {s + "_c" for s in SOLIDS}:
        if not assets.does_asset_exist(f"{FOLDER}/SM_{name}"):
            raise RuntimeError("Missing gallery mesh " + name)
    ue.log(f"[MeridianGalleries] verified {len(parts)} visuals, {len(SOLIDS)} collision meshes")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        names = None
        if args.materials:
            names = {Path(v.strip()).stem for v in args.materials.read_text().splitlines()}
        parts = validate(args.source, names)
        print(f"Validated {len(parts)} visuals, {len(SOLIDS)} collision meshes. Requires {LEAF_ROOT}/{LEAF}")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
