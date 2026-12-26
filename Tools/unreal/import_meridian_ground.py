"""Install the fitted Meridian mesh pairs alongside the original site.

A grade change must replace the Nanite visual and its walkable collision
together. Source names are the exact material slots on the installed
ground, including Tern House's alternate surface for the same quay.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from . import quarter_ground_receipt as receipt
else:
    sys.path.insert(0, str(HERE))
    import quarter_ground_receipt as receipt

ROOT = HERE.parents[1]
SOURCE = ROOT / "SourceAssets/generated/districts/meridian_quarter_ground"
LAYOUT = ROOT / "Content/Places/meridian_next_quarters_v1.json"
FOLDER = "/Game/Art/Modular/MeridianGround"
VERSION = "mn-ground-1"


def packages(parts):
    return sorted(f"{FOLDER}/SM_{p['id']}{suffix}" for p in parts for suffix in ("", "_c"))


def layer(parts, digest):
    return dict(receipt=digest, parts=sorted(p["id"] for p in parts))


def attach(plan, source):
    digest, parts = receipt.verified(source)
    plan["ground_refits"] = layer(parts, digest)
    plan["required"] = sorted(set(plan["required"]) | set(packages(parts)))
    plan["package_count"] = len(plan["required"])


def validate(source=SOURCE, layout=LAYOUT):
    plan = json.loads(layout.read_bytes())
    if "ground_refits" not in plan:
        if plan.get("fixture_refits"):
            raise ValueError("Relocated fixtures require their matching ground")
        return []
    digest, parts = receipt.verified(source)
    if (plan["ground_refits"] != layer(parts, digest) or not plan.get("fixture_refits")
            or packages(parts) != sorted(k for k in plan["required"] if k.startswith(FOLDER + "/"))
            or plan["package_count"] != len(plan["required"])):
        raise ValueError("Incomplete street visual and collision pairs")
    return parts


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk
    from import_meridian_decks import mapping, original, verify
    from import_meridian_paving import precision

    assets = ue.EditorAssetLibrary
    rows = validate()
    if not rows:
        ue.log("[MeridianGround] Original site ground")
        return
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)

    def save(obj, path, stamp):
        assets.set_metadata_tag(obj, "SourceStamp", stamp)
        if not assets.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)

    for row in rows:
        name = row["id"]
        keys = row["materials"]
        _, materials, fallback = original(ue, dict(row, source_materials=keys))
        final = FOLDER + "/SM_" + name
        stamp = VERSION + "-" + sha256((row["signature"] + "|" +
                "|".join(materials[k].get_path_name() for k in keys)).encode()).hexdigest()
        if mk._is_up_to_date([final, final + "_c"], stamp):
            mesh = assets.load_asset(final)
            proxy = assets.load_asset(final + "_c")
        else:
            folder = SOURCE / row["kit"]
            proxy = mk._import_glb_static_mesh(folder / (name + "_c.glb"), FOLDER + "/_StagingCol", final + "_c")
            mk._configure_collision_only_mesh(proxy)
            save(proxy, final + "_c", stamp)
            mesh = mk._import_glb_static_mesh(folder / (name + ".glb"), FOLDER + "/_StagingVis", final)
            names, _ = mapping(mesh, keys)
            for i, key in enumerate(names):
                mesh.set_material(i, materials[key])
            mk._attach_walkable_collision(mesh, proxy, force_complex=True)
            precision(ue, mk, mesh, fallback, 3)
            save(mesh, final, stamp)
        if not proxy:
            raise RuntimeError("Missing walkable surface " + name)
        verify(ue, row, mesh, proxy, materials)
        ue.log(f"[MeridianGround] Verified {name}, {len(keys)} finishes, {row['collision_triangles']} collision faces")
        ue.SystemLibrary.collect_garbage()
    ue.log(f"[MeridianGround] Complete {len(rows)} pairs")


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        print("Meridian streets verified", len(validate()))
    else:
        run_editor(unreal)
