"""Install only the new Mos Karris meshes. Outside Unreal, check the GLBs.

A visual carries the actual finishes and collision from its installed host.
The three carts receive separate wordmarks on the existing canopy sockets.
No shared shader, original mesh, collision provider or plan is modified.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import check_glb  # noqa: E402

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/kharis_type"
FOLDER = "/Game/Art/Modular/KharisType"
DOC = "kharis_type_manifest.json"
SCHEMA = "mos_karran_type_v1"
VERSION = "kharis-type-v1"
ROOT = "/Game/Art/Modular/"
MI = "/Game/Materials/PBR/Instances/"
GLASS = "MI_PBR_ArchGlass_WarmDesert"
CART = "mkst_street_food_synth_cart_3m"

# key, source library, source id, collision source, sections, removed triangles
HOSTS = (
    ("cart", "MicroKitUrbanStreetscape", "mkst_street_food_synth_cart_3m", "native", 16, 446),
    ("tea", None, None, "decor", 6, 0),
    ("oven", None, None, "decor", 6, 0),
    ("oasis", None, None, "decor", 7, 0),
    ("crossing", "shanty_v2", "sh2_multilayer_catenary_canopy_8m", "paired", 16, 1136),
    ("stand", "FrontierShanty", "fs_market_stall_4m", "paired", 10, 120),
    ("dates", "KharisCraft", "kh01_scales", "decor", 18, 594),
    ("salvage", "shanty_v2", "sh2_bazaar_salvage_stall_4m", "paired", 25, 568),
    ("pylon", "shanty_v2", "sh2_holo_banner_pylon", "paired", 17, 568),
    ("kiosk", "MicroKitFrontier", "mkf_street_kiosk_counter_4m", "native", 29, 224),
    ("rates", "MicroKitUnderworldGrunge", "mku_worn_holo_menu_board_2m", "native", 24, 1552),
    ("clay", "RainHouse", "rh01_clay", "paired", 29, 1248),
    ("clock", "RainHouse", "rh01_clock", "paired", 15, 2328),
    ("crown", "RainHouse", "rh01_crown", "paired", 27, 2465),
    ("desk", "RainHouse", "rh01_desk", "paired", 29, 2571),
    ("diverter", "RainHouse", "rh01_diverter", "paired", 25, 7933),
    ("ink", "RainHouse", "rh01_ink", "paired", 15, 2339),
    ("loom", "RainHouse", "rh01_loom", "paired", 23, 990),
    ("press", "RainHouse", "rh01_press", "paired", 28, 6123),
    ("register", "RainHouse", "rh01_register", "paired", 23, 5591),
    ("sherbet", "RainHouse", "rh01_sherbet", "paired", 20, 1284),
    ("shop", "RainHouse", "rh01_shop", "paired", 18, 2296),
    ("stair", "RainHouse", "rh01_stair", "paired", 17, 4191),
    ("taps", "RainHouse", "rh01_taps", "paired", 27, 3136),
    ("wash", "RainHouse", "rh01_wash", "paired", 18, 2424),
)


def validate(directory, inventory=None):
    directory = Path(directory)
    doc = json.loads((directory / DOC).read_text())
    records = doc["parts"]
    if doc["schema"] != SCHEMA or doc["folder"] != FOLDER or len(records) != len(HOSTS):
        raise ValueError("Incomplete Mos Karris type catalogue")
    for entry, (key, folder, host, policy, sections, lost) in zip(records, HOSTS):
        name = "ky01_" + key
        expected = entry.get("expected", [])
        removed = entry.get("removed", [])
        slots = entry["slots"]
        path = directory / (name + ".glb")
        package = ROOT + folder + "/SM_" + host if folder else None
        if (
            entry["id"] != name
            or entry.get("host") != host
            or entry.get("package") != package
            or entry["collision"] != policy
            or len(slots) != sections
            or sum(removed) != lost
            or len(expected) != len(removed)
            or len(expected) != len(set(expected))
            or bool(expected) != bool(host)
            or any(x < 0 for x in removed)
            or path.with_name(path.stem + "_c.glb").exists()
        ):
            raise ValueError("Incorrect donor or topology for " + name)
        labels = [s["label"] for s in slots]
        new = 0
        for group in slots:
            label = group["label"]
            if group["triangles"] <= 0 or ("donor" in group) == ("paint" in group):
                raise ValueError("Invalid section on " + name)
            if "donor" in group:
                i = group["donor"]
                if not 0 <= i < len(expected) or label != f"Host_{i:02}_" + expected[i]:
                    raise ValueError("Invalid source slot on " + name)
                if "signage" in label.lower():
                    raise ValueError("An old sign face survived on " + name)
            elif (
                label != group["paint"]
                or not re.fullmatch(r"MI_(?:PBR_\w+|Emissive_WarmWindow)", label)
                or (inventory is not None and label not in inventory)
            ):
                raise ValueError("Missing or unexpected material " + label)
            else:
                new += group["triangles"]
        if new != entry["art"] or sum(s["triangles"] for s in slots) != entry["triangles"]:
            raise ValueError("Incorrect face counts for " + name)
        raw = check_glb(path, labels, entry["triangles"])
        if sha256(raw).hexdigest() != entry["signature"]:
            raise ValueError("Source mismatch for " + name)
    return records


def canonical(slot):
    return re.sub("_+", "_", slot).casefold()


def match(slot, catalogue):
    """Accommodate only Interchange's staging suffix or doubled underscore."""
    target = canonical(slot)
    direct = [p for p in catalogue if canonical(p) == target]
    if len(direct) == 1:
        return direct[0]
    found = [p for p in catalogue if re.fullmatch(re.escape(canonical(p)) + r"_\d+", target)]
    return found[0] if len(found) == 1 else None


def donor_looks(old, part):
    # Some installed microkits have more sections than the archive. Never
    # assume ordinal correspondence. Even their UI and LEDs move between slots.
    looks = {}
    if old:
        for source in old.get_editor_property("static_materials"):
            label = str(source.get_editor_property("material_slot_name"))
            target = match(label, part["expected"])
            if target is None:
                continue
            mi = source.get_editor_property("material_interface")
            if mi and target in looks and looks[target] != mi:
                raise RuntimeError("Ambiguous donor finish " + target)
            if mi:
                looks[target] = mi
    return looks


def _missing(mk, part, key):
    if key.startswith("MI_"):
        return key
    # The 48 menu-case faces are the one finish the old installed cart lacks.
    if part["host"] == CART and key == "MKST_arden_civic_90_clear_glass":
        return GLASS
    # The earliest shanty GLBs only had primitive indices. Some of those
    # packages never had their Interchange slot names restored. Use the
    # manifest's existing kit logic in this case, never a default material.
    library = {"sh2_": "shanty_v2", "kharis_mos_karran__fs_": "shanty_modular"}
    for prefix, culture in library.items():
        if key.startswith(prefix):
            resolved = mk.resolve_material_instance_path(key, culture=culture, default_mi="")
            if resolved.startswith(MI):
                return resolved.rsplit("/", 1)[-1]
    raise RuntimeError("Unknown donor finish " + key + " for " + part["id"])


def materials(mk, part, old, load):
    looks = donor_looks(old, part)
    chosen = {}
    for row in part["slots"]:
        name = row["label"]
        if "donor" in row:
            key = part["expected"][row["donor"]]
            mi = looks.get(key)
            if mi is None:
                mi = load(_missing(mk, part, key))
        else:
            mi = load(row["paint"])
        if mi.get_name() in ("MI_Glass_Clear", "MI_PBR_Glass_Tinted"):
            mi = load(GLASS)
        if not mi or not mi.get_name().startswith("MI_"):
            raise RuntimeError("Missing finish for " + name)
        chosen[name] = mi
    return chosen


def provider(ue, old, part):
    if part["collision"] == "decor":
        return None
    body = old.get_editor_property("body_setup")
    if (
        not body
        or body.get_editor_property("collision_trace_flag") != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    ):
        raise RuntimeError("Unexpected host collision policy for " + part["id"])
    proxy = old.get_editor_property("complex_collision_mesh")
    if proxy:
        if proxy.get_path_name().split(".", 1)[0].casefold() != (part["package"] + "_c").casefold():
            raise RuntimeError("Unexpected collision partner for " + part["id"])
        return proxy
    # The native microkits collide against their own triangles. Retain that
    # exact cooked hull. UE 5.8 follows just one ComplexCollisionMesh link.
    return old


def resolved(mesh, chosen):
    slots = list(mesh.get_editor_property("static_materials"))
    names = [match(str(s.get_editor_property("material_slot_name")), chosen) for s in slots]
    if len(names) != len(chosen) or set(names) != set(chosen):
        raise RuntimeError(f"Could not resolve {mesh.get_name()} sections {names!r}")
    return [(slot, chosen[key]) for slot, key in zip(slots, names)]


def verify(ue, mesh, chosen, proxy):
    if not mesh or mesh.get_editor_property("complex_collision_mesh") != proxy:
        raise RuntimeError("Missing mesh or wrong collision reference")
    if proxy:
        body = mesh.get_editor_property("body_setup")
        if (
            not body
            or body.get_editor_property("collision_trace_flag") != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        ):
            raise RuntimeError("Unexpected collision policy " + mesh.get_name())
    for slot, mi in resolved(mesh, chosen):
        if slot.get_editor_property("material_interface") != mi:
            raise RuntimeError("Unexpected material on " + mesh.get_name())
    settings = mesh.get_editor_property("nanite_settings")
    if not settings.get_editor_property("enabled") or settings.get_editor_property("position_precision") != 5:
        raise RuntimeError("Unexpected Nanite build settings on " + mesh.get_name())


def run_editor(ue):
    import import_modular_kits as mk

    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    materials_by_name = {}

    def load(key):
        if key not in materials_by_name:
            obj = assets.load_asset(MI + key)
            if not obj:
                raise RuntimeError("Missing material " + key)
            materials_by_name[key] = obj
        return materials_by_name[key]

    # Resolve all existing providers, materials and source hashes before the
    # first install. There are no duplicate collision packages in this kit.
    jobs = []
    for part in validate(SOURCE):
        old = None
        if "package" in part:
            old = assets.load_asset(part["package"])
            if not old:
                raise RuntimeError("Missing host " + part["package"])
        chosen = materials(mk, part, old, load)
        proxy = provider(ue, old, part)
        contact = proxy.get_path_name() if proxy else "none"
        fingerprint = [part["signature"], contact, [(key, v.get_path_name()) for key, v in chosen.items()]]
        stamp = VERSION + "-" + sha256(json.dumps(fingerprint).encode()).hexdigest()
        jobs.append((part, chosen, proxy, stamp))
        ue.log(f"[KharisType] checked {part['id']} sections={len(chosen)} collision={contact}")

    total = 0
    for part, chosen, proxy, stamp in jobs:
        name = part["id"]
        final = FOLDER + "/SM_" + name
        if mk._is_up_to_date([final], stamp):
            verify(ue, assets.load_asset(final), chosen, proxy)
            continue
        mesh = mk._import_glb_static_mesh(SOURCE / (name + ".glb"), FOLDER + "/_Staging", final)
        for j, (_, mi) in enumerate(resolved(mesh, chosen)):
            mesh.set_material(j, mi)
        if proxy:
            mk._attach_walkable_collision(mesh, proxy, force_complex=True)
        else:
            # The new suspended words cast their own shadows. Keep section
            # shadows enabled even on bodies which have no collision.
            editor.remove_collisions(mesh)
            build = editor.get_lod_build_settings(mesh, 0)
            build.set_editor_property("distance_field_resolution_scale", 0.0)
            editor.set_lod_build_settings(mesh, 0, build)
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        settings.set_editor_property("position_precision", 5)
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", 1.0)
        editor.set_nanite_settings(mesh, settings, True)
        verify(ue, mesh, chosen, proxy)
        assets.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not assets.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        total += 1
        ue.log(f"[KharisType] saved {name} triangles={part['triangles']} sections={len(chosen)}")
    ue.log(f"[KharisType] verified {len(jobs)} visuals imported={total}")


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--materials", type=Path)
        args = cli.parse_args()
        inventory = (
            None
            if not args.materials
            else {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        )
        parts = validate(args.source, inventory)
        print(f"Verified {len(parts)} visual meshes and {sum(s['triangles'] for s in parts):,} triangles")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
