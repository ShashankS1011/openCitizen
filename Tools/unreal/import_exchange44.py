"""Preflight or install Meridian's two weather halls.

The installer only writes to /Game/Art/Modular/Exchange44. Run as a
standalone script with --materials and --inventory for an offline check
against the PBR list and the contract used to lay out the neighbourhood.
The leaf and bark instances are reused from the existing street trees.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import GLASS, MI_ROOT, assign, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import GLASS, MI_ROOT, assign, validate_kit


KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_exchange44"
FOLDER = "/Game/Art/Modular/Exchange44"
SCHEMA = "meridian_exchange44_v1"
MANIFEST = "exchange44.json"
STAMP = "mn-ex44-v1"
PRECISION = 5
BOTANY = {
    "MI_MeridianLeaf": "/Game/Art/Modular/MeridianCanopy",
    "MI_MeridianBark": "/Game/Art/Modular/MeridianBark",
}
SHELLS = {"ex44_ferment": (24.0, 14.0, 8.6), "ex44_aviary": (32.0, 18.0, 11.5)}
PANE = "ex44_aviary_glass"
ROLES = {"task": 4, "counter": 4, "bench": 4, "serving": 4, "lintel": 3, "gate": 3, "cross": 3, "plenum": 3}


def fixtures(item):
    lamps = item["lights"]
    if len(lamps) != len(ROLES) or {p["id"]: p["priority"] for p in lamps} != ROLES:
        raise ValueError("Unexpected lamp allocation on " + item["id"])
    for lamp in lamps:
        for field in ("axis", "aim", "point", "colour"):
            if len(lamp[field]) != 3 or not all(map(math.isfinite, lamp[field])):
                raise ValueError(f"Invalid {field} on {item['id']}")
        d, u = lamp["aim"], lamp["axis"]
        if (
            lamp["kind"] != "rect"
            or abs(math.hypot(*d) - 1.0) > 2.0e-6
            or abs(math.hypot(*u) - 1.0) > 2.0e-6
            or abs(sum(a * b for a, b in zip(d, u))) > 2.0e-6
            or d[2] > -0.9
            or not all(0.0 <= v <= 1.0 for v in lamp["colour"])
            or not all(
                lo <= p <= hi for lo, p, hi in zip(item["bounds_min"], lamp["point"], item["bounds_max"])
            )
            or not 0.0 < lamp["lumens"] <= 3500.0
            or not 0.0 < lamp["width_m"] <= 1.8
            or not 0.0 < lamp["height_m"] <= 0.35
            or not 0.0 < lamp["reach_m"] <= 6.0
        ):
            raise ValueError(f"Invalid lamp {lamp['id']} on {item['id']}")


def layout(parts, placement):
    """The solver places two halls. The glass follows the aviary transform."""
    old = placement["parts"]
    if placement.get("schema") != SCHEMA or placement.get("folder") != FOLDER or len(old) != len(SHELLS):
        raise ValueError("Invalid exchange layout")
    expected = {item["id"]: item for item in old}
    if expected.keys() != SHELLS.keys():
        raise ValueError("Missing exchange in layout")
    for item in parts:
        if item["glass"]:
            continue
        for field, value in expected[item["id"]].items():
            if field not in item or item[field] != value:
                raise ValueError(f"Placement changed for {item['id']} at {field}")


def validate(source, inventory=None, placement=None):
    parts = validate_kit(
        source,
        MANIFEST,
        SCHEMA,
        FOLDER,
        r"ex44_(?:ferment|aviary|aviary_glass)",
        set(SHELLS) | {PANE},
        None if inventory is None else set(inventory) | set(BOTANY),
    )
    for item in parts:
        key = item["id"]
        obj = "SM_" + key
        if item["path"] != f"{FOLDER}/{obj}.{obj}" or item["moving"]:
            raise ValueError("Invalid exchange instance " + key)
        if key == PANE:
            if item["materials"] != [GLASS] or (source / (PANE + "_c.glb")).exists():
                raise ValueError("Use only one non-colliding pressure pane")
            continue
        w, d, h = SHELLS[key]
        botany = set(BOTANY).intersection(item["materials"])
        if (
            item["glass"]
            or GLASS in item["materials"]
            or not 0 < item["collision_triangles"] < item["triangles"]
            or item["companions"] != ([PANE] if key == "ex44_aviary" else [])
            or botany != (set(BOTANY) if key == "ex44_aviary" else set())
            or (item["width_m"], item["depth_m"], item["height_m"]) != (w, d, h)
            or item["bounds_min"] != [-w / 2, -d / 2, -0.76]
            or item["bounds_max"] != [w / 2, d / 2, h]
            or item["collision_bounds_min"] != item["bounds_min"]
            or item["collision_bounds_max"] != item["bounds_max"]
            or item["pavement_z_m"] != 0.04
            or not item["through"]
            or len(item["doors"]) != 8
            or len(item["exits"]) != 4
            or len(item["routes"]) != 6
            or any(t["width_m"] != 3.6 for t in item["exits"])
        ):
            raise ValueError("Invalid walkable shell " + key)
        fixtures(item)
    if placement is not None:
        layout(parts, placement)
    return parts


def verify(ue, item, mesh, proxy):
    """Also check assets already marked current. Their source hash excludes editor settings."""
    key = item["id"]
    if not mesh or (not item["glass"] and not proxy):
        raise RuntimeError("Missing exchange asset " + key)
    settings = mesh.get_editor_property("nanite_settings")
    if settings.get_editor_property("enabled") == item["glass"] or (
        not item["glass"] and settings.get_editor_property("position_precision") != PRECISION
    ):
        raise RuntimeError("Unexpected Nanite settings on " + key)
    if mesh.get_editor_property("complex_collision_mesh") != proxy:
        raise RuntimeError("Wrong walkable companion on " + key)
    if proxy:
        body = mesh.get_editor_property("body_setup")
        if (
            not body
            or body.get_editor_property("collision_trace_flag")
            != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        ):
            raise RuntimeError("Unexpected collision policy on " + key)
    names = [
        str(s.get_editor_property("material_interface").get_name())
        for s in mesh.get_editor_property("static_materials")
    ]
    if sorted(names) != sorted(item["materials"]):
        raise RuntimeError("Incorrect exchange materials on " + key)


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    parts = validate(KIT)
    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    palette = {}
    for material in sorted({key for part in parts for key in part["materials"]}):
        path = f"{BOTANY.get(material, MI_ROOT)}/{material}"
        if not assets.does_asset_exist(path) or not (instance := assets.load_asset(path)):
            raise RuntimeError("Exchange44 requires " + path)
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
        paths = [final] if item["glass"] else [final, final + "_c"]
        if mk._is_up_to_date(paths, stamp):
            verify(
                ue, item, assets.load_asset(final), None if item["glass"] else assets.load_asset(final + "_c")
            )
            ue.log(f"[Exchange44] current {name}")
            continue
        visual = mk._import_glb_static_mesh(KIT / (name + ".glb"), FOLDER + "/_StagingVis", final)
        count = assign(visual, item, palette)
        proxy = None
        if item["glass"]:
            mk._configure_glass_overlay_mesh(visual)
        else:
            proxy = mk._import_glb_static_mesh(KIT / (name + "_c.glb"), FOLDER + "/_StagingCol", final + "_c")
            mk._configure_collision_only_mesh(proxy)
            save(proxy, final + "_c", stamp)
            mk._attach_walkable_collision(visual, proxy, force_complex=True)
            settings = visual.get_editor_property("nanite_settings")
            settings.set_editor_property("enabled", True)
            settings.set_editor_property("position_precision", PRECISION)
            settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
            settings.set_editor_property("fallback_percent_triangles", 0.85)
            editor.set_nanite_settings(visual, settings, True)
        verify(ue, item, visual, proxy)
        save(visual, final, stamp)
        ue.log(f"[Exchange44] saved {name} slots={count} collision={int(bool(proxy))}")
    ue.log("[Exchange44] verified two walkable halls, both colliders and the aviary pressure pane")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        parser.add_argument("--inventory", type=Path)
        args = parser.parse_args()
        inventory = (
            {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
            if args.materials
            else None
        )
        placement = json.loads(args.inventory.read_text()) if args.inventory else None
        parts = validate(args.source, inventory, placement)
        print(
            f"Exchange44 checked {len(parts)} visual meshes, {sum(p['triangles'] for p in parts):,} visual triangles, "
            f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
            f"{sum(len(p.get('lights', [])) for p in parts)} emitters."
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
