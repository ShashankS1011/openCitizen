"""Install Meridian's optional fitted exterior bays. Keep every original host and its contact."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit


ROOT = HERE.parents[1] / "SourceAssets/generated"
KIT = ROOT / "loc_kit/meridian_windward"
FOLDER = "/Game/Art/Modular/MeridianWindward"
MANIFEST = "meridian_windward.json"
MASTER = "/Game/Materials/PBR/MeridianBays/M_MeridianBay"
PANE = "MI_PBR_ArchGlass_CurtainWall"
CRESCENT = "cdi2_artdeco_residential_crescent_32m"
TARGETS = {
    "wing": "mc6_curved_louver_wing_92m",
    "cape": "mc6_bevel_hood_monolith_130m",
    "slate": "mc6_hooded_slate_slab_155m",
    "crown": "mc6_cornice_pilaster_tower_175m",
    "garden": "mc6_arcology_biodome_96m",
    "sister": "mc6_cornice_pilaster_slim_145m",
    "crescent": CRESCENT,
    "loggia": CRESCENT,
    "oriel": CRESCENT,
}
NAMES = {"mw37_" + name for name in TARGETS}


def validate(source=KIT, inventory=None, root=ROOT):
    parts = validate_kit(source, MANIFEST, "meridian_windward_v1", FOLDER, r"mw37_[a-z]+", NAMES, inventory)
    checks = json.loads((source/MANIFEST).read_bytes())["hosts"]
    if len(parts) != len(NAMES) or set(checks) != set(TARGETS):
        raise ValueError("Incomplete Windward kit")
    seen = {}
    for part in parts:
        name = part["id"][5:]
        host = TARGETS[name]
        if (host != part["host"] or part["moving"] or part["glass"] or part.get("collision_triangles")
                or part["bays"] < 1 or part["materials"].count(PANE) != 1):
            raise ValueError("Incorrect exterior or missing pane group on " + name)
        folders = (["loc_kit/city_diversity_interiors_kit_w2", "meridian_homes/hosts"]
                   if host == CRESCENT else ["loc_kit/megacity_v6"])
        for folder in folders:
            path = f"{folder}/{host}.glb"
            if path not in seen:
                seen[path] = sha256((root/path).read_bytes()).hexdigest()
            match = checks[name].get(path, {}).get(seen[path])
            if (not match or match["rays"] != part["bays"] * 9
                    or not 1 <= match["min_mm"] <= match["max_mm"] <= 1000):
                raise ValueError("Run the exterior sightline survey against this revision of " + path)
    return parts


def setup(u, mk, mesh):
    # Solid, shadow-casting eyebrows, piers and jambs. The existing building
    # owns all collision and its distance field. Preserve millimetre gaps in
    # the reveals on large shells. Pane IDs occupy separate non-wrapping charts.
    system = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    if system.get_simple_collision_count(mesh):
        system.remove_collisions(mesh)
    build = system.get_lod_build_settings(mesh, 0)
    build.set_editor_property("distance_field_resolution_scale", 0.)
    system.set_lod_build_settings(mesh, 0, build)
    mk._configure_nanite_mesh(mesh, fallback_pct=.85, apply_changes=False)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("position_precision", 3)
    system.set_nanite_settings(mesh, settings, True)


def run_editor(u):
    parts = validate()
    assets = u.EditorAssetLibrary
    if not assets.does_asset_exist(MASTER):
        raise RuntimeError("Install the bay material first")
    import_kit(u, parts, KIT, FOLDER, "mw37-1", "Windward", opaque_overlay=setup)
    system = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for part in parts:
        mesh = assets.load_asset(FOLDER+"/SM_"+part["id"])
        settings = mesh.get_editor_property("nanite_settings")
        slots = [s.get_editor_property("material_interface").get_name()
                 for s in mesh.get_editor_property("static_materials")]
        if (not settings.get_editor_property("enabled") or settings.get_editor_property("position_precision") != 3
                or system.get_simple_collision_count(mesh) or sorted(slots) != sorted(part["materials"])):
            raise RuntimeError("Lost Nanite, material or collision settings on " + part["id"])
    u.log(f"[Windward] verified {len(parts)} fitted exteriors with {sum(p['bays'] for p in parts)} panes")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--root", type=Path, default=ROOT)
        args = parser.parse_args()
        print(f"Validated {len(validate(args.source, root=args.root))} exteriors")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
