"""Preflight or load the ten narrow shops in Meridian NEXT.

Run in UE with -ExecutePythonScript, after the canopy and Windward materials.
The standard library preflight accepts --source, --inventory and --materials.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_meridian_beacons import (
        BAY,
        CANOPY,
        LEAF,
        PRECISION,
        _window_section,
        verify,
    )
    from .import_orbital_decks import MI_ROOT, assign, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_meridian_beacons import (
        BAY,
        CANOPY,
        LEAF,
        PRECISION,
        _window_section,
        verify,
    )
    from import_orbital_decks import MI_ROOT, assign, validate_kit

FOLDER = "/Game/Art/Modular/MeridianFrontage"
MANIFEST = "meridian_frontage.json"
SCHEMA = "meridian_frontage_v1"
KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_frontage"
STAMP = "mn-frontage-v1"
SIZES = {
    "fr46_tideglaze": (6, 3.2, 8.6),
    "fr46_saltstill": (6, 3.2, 9.35),
    "fr46_leaftea": (8, 3.2, 10.8),
    "fr46_rainfruit": (8, 3.2, 11.6),
    "fr46_chartroom": (12, 4.4, 13.55),
    "fr46_loftworks": (12, 4.4, 14.7),
    "fr46_clockwork": (6, 3.2, 8.97),
    "fr46_ropeyard": (6, 3.2, 9.22),
    "fr46_seedbank": (8, 3.2, 10.93),
    "fr46_soundings": (8, 3.2, 11.28),
}


def validate_shop(source, parts, placement, *, sizes, schema, folder, corner):
    for p in parts:
        name = p["id"]
        if name not in sizes:
            raise ValueError(f"Unknown shop {name}")
        w, d, h = sizes[name]
        a, b = w * 0.5, d * 0.5
        if (
            p["path"] != f"{folder}/SM_{name}.SM_{name}"
            or p["family"] != name.partition("_")[2]
            or (p["width_m"], p["depth_m"], p["height_m"]) != (w, d, h)
            or p["bounds_min"] != [-a, -b, -0.76]
            or p["bounds_max"] != [a, b, h]
            or p["collision_bounds_min"] != p["bounds_min"]
            or p["collision_bounds_max"] != p["bounds_max"]
            or p["pavement_z_m"] != 0.04
            or p["foundation_z_m"] != -0.76
            or p["moving"]
            or p["glass"]
            or p["through"] != corner
            or not 0 < p.get("collision_triangles", 0) < p["triangles"]
            or p["materials"].count(BAY) != 1
            or not p["districts"]
            or not p["lights"]
        ):
            raise ValueError(f"Invalid shop shell {name}")
        entrances = [([0.0, -b, 0.04], [0.0, -1.0, 0.0])]
        if corner:
            entrances.append(([a, 0.0, 0.04], [1.0, 0.0, 0.0]))
        if len(p["doors"]) != len(entrances) or len(p["exits"]) != len(entrances):
            raise ValueError(f"Wrong number of doors on {name}")
        for (point, facing), door, exit in zip(entrances, p["doors"], p["exits"], strict=True):
            if (
                exit["point"] != point
                or exit["facing"] != facing
                or door["facing"] != facing
                or door["point"][2] != 0.04
                or not 1.7 <= door["width_m"] <= 2.5
            ):
                raise ValueError(f"Door detached from the pavement on {name}")
        for route in p["routes"]:
            if (
                len(route["points"]) < 2
                or route["width_m"] < 0.79
                or route["height_m"] < 1.81
                or any(not (-a <= x <= a and -b <= y <= b and z == 0.04) for x, y, z in route["points"])
            ):
                raise ValueError(f"Broken route on {name}")
        if len(p["routes"]) != 1 + int(corner):
            raise ValueError(f"Missing approach on {name}")
        ids = set()
        for v in p["lights"]:
            if (
                v["id"] in ids
                or v["kind"] != "rect"
                or v["priority"] not in (3, 4)
                or v["aim"] != [0.0, 0.0, -1.0]
                or len(v["axis"]) != 3
                or v["axis"][2] != 0.0
                or abs(math.hypot(*v["axis"]) - 1.0) > 1.0e-6
                or not 0.02 <= min(v["width_m"], v["height_m"])
                or not 0 < v["lumens"] <= 6800
                or not 0 < v["reach_m"] <= 7.0
                or not all(0.0 <= x <= 1.0 for x in v["colour"])
                or not all(
                    lo <= x <= hi
                    for x, lo, hi in zip(v["point"], p["bounds_min"], p["bounds_max"], strict=True)
                )
            ):
                raise ValueError(f"Invalid task light on {name}")
            ids.add(v["id"])
        _window_section(source / (name + ".glb"), p["bays"])
    if placement is not None:
        if (
            placement["schema"] != schema
            or placement["folder"] != folder
            or len(placement["parts"]) != len(parts)
        ):
            raise ValueError("Invalid placement inventory")
        for planned, actual in zip(placement["parts"], parts, strict=True):
            for field, value in planned.items():
                if value != actual.get(field):
                    raise ValueError(f"Placement changed for {actual['id']} at {field}")
    return parts


def validate(source=KIT, inventory=None, placement=None):
    parts = validate_kit(
        source,
        MANIFEST,
        SCHEMA,
        FOLDER,
        r"fr46_[a-z]+",
        set(SIZES),
        None if inventory is None else set(inventory) | {LEAF},
    )
    return validate_shop(source, parts, placement, sizes=SIZES, schema=SCHEMA, folder=FOLDER, corner=False)


def import_shops(ue, parts, source, folder, version, label):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    palette = {}
    for material in sorted({key for part in parts for key in part["materials"]}):
        path = f"{CANOPY if material == LEAF else MI_ROOT}/{material}"
        if not assets.does_asset_exist(path) or not (instance := assets.load_asset(path)):
            raise RuntimeError("Shop requires " + path)
        palette[material] = instance
    if not assets.does_directory_exist(folder):
        assets.make_directory(folder)

    def save(obj, key, stamp):
        assets.set_metadata_tag(obj, "SourceStamp", stamp)
        if not assets.save_asset(key, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + key)

    for item in parts:
        name = item["id"]
        final = f"{folder}/SM_{name}"
        stamp = version + "-" + item["signature"]
        if mk._is_up_to_date([final, final + "_c"], stamp):
            verify(ue, assets.load_asset(final), assets.load_asset(final + "_c"), item)
            ue.log(f"[{label}] current " + name)
            continue
        ue.log(f"[{label}] importing " + name)
        proxy = mk._import_glb_static_mesh(source / (name + "_c.glb"), folder + "/_StagingCol", final + "_c")
        mk._configure_collision_only_mesh(proxy)
        save(proxy, final + "_c", stamp)
        visual = mk._import_glb_static_mesh(source / (name + ".glb"), folder + "/_StagingVis", final)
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
        ue.log(f"[{label}] saved {name} slots={count} bays={item['bays']} collision=1")
    ue.log(f"[{label}] verified {len(parts)} pairs")


def run_editor(ue):
    import_shops(ue, validate(), KIT, FOLDER, STAMP, "MeridianFrontage")


def preflight(check, directory, description):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--source", type=Path, default=directory)
    ap.add_argument("--materials", type=Path)
    ap.add_argument("--inventory", type=Path)
    args = ap.parse_args()
    inventory = (
        {Path(s.strip()).stem for s in args.materials.read_text().splitlines()} if args.materials else None
    )
    plan = json.loads(args.inventory.read_text()) if args.inventory else None
    parts = check(args.source, inventory, plan)
    print(
        f"{len(parts)} pairs, {sum(p['triangles'] for p in parts):,} visual triangles, "
        f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
        f"{sum(p['bays'] for p in parts)} room charts"
    )


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        preflight(validate, KIT, __doc__)
    else:
        run_editor(unreal)
