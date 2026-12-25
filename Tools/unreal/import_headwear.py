"""Import the hats of build_headwear.py: Nanite, no collision, one cloth material per style.

SPACEGAME_HATS can restrict it to a comma separated list ("wrap_averagemale,cap_guard").
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

import unreal

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import import_modular_kits as modular  # noqa: E402
import import_orbital_workwear as tailor  # noqa: E402
import orbital_fabrics as fabrics  # noqa: E402

SRC = HERE.parents[1] / "SourceAssets/generated/headwear"
TARGET = "/Game/Characters/People/Headwear"
# (as STYLES in build_headwear.py: main, lining, trim, second, lamp; trouser, woven straw or leather)
STYLES = {
    "wrap": ("8d8068", "6d6251", "b5622f", "a2937a", "ffcf8f", "4a4a41", "4b3a2c"),
    "cap": ("5b6353", "434a40", "b5622f", "7c8272", "ffcf8f", "4a4a41", "4b3a2c"),
    "knit": ("4f5f66", "3b484e", "c08a3e", "6c7b80", "ffcf8f", "4a4a41", "4b3a2c"),
    "brim": ("7d8a80", "6d6251", "a5502f", "5f7d80", "ffcf8f", "4a4a41", "b39a6b"),
}


def materials():
    assets, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    tailor.ASSETS, tailor.EDIT, tailor.TOOLS, tailor.unreal = assets, edit, tools, unreal
    parent = assets.load_asset(tailor.TARGET + "/M_Orbital_Workwear")
    if not parent:
        raise RuntimeError("the clothing material is missing")
    edit.set_base_material_usage(parent, unreal.MaterialUsage.MATUSAGE_NANITE, True)
    edit.recompile_material(parent)
    assets.save_loaded_asset(parent, only_if_is_dirty=False)
    made = {}
    for style, (*dyes, trouser, hide) in STYLES.items():
        name = f"MI_Head_{style}"
        path = f"{TARGET}/{name}"
        mi = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
            name, TARGET, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi, parent)
        colours = dict(zip(("Drill", "Shell", "Accent", "Second", "Signal", "Trouser", "Hide"), (*dyes, trouser, hide)))
        colours["Piping"] = colours["Shell"]          # (the clothing material asks for it; no hat has any)
        for key in tailor.PARAMETERS:
            edit.set_material_instance_vector_parameter_value(mi, tailor.colour_name(key), unreal.LinearColor(*fabrics.linear(colours[key]), 1.))
        edit.set_material_instance_vector_parameter_value(mi, "YarnFinish", unreal.LinearColor(2. if style == "wrap" else 3., 1., .24, 1.))
        edit.set_material_instance_scalar_parameter_value(mi, "WearAmount", .52)
        edit.update_material_instance(mi)
        assets.save_loaded_asset(mi, only_if_is_dirty=False)
        made[style] = mi
    return made


def main():
    wanted = [r for r in os.environ.get("SPACEGAME_HATS", "").split(",") if r]
    plan = [p for p in sorted(SRC.glob("*.json")) if not wanted or p.stem in wanted]
    if not plan:
        raise RuntimeError(f"no hats in {SRC}")
    unreal.EditorAssetLibrary.make_directory(TARGET)
    cloth = materials()
    for spec in plan:
        role = spec.stem
        want = json.loads(spec.read_text(encoding="utf-8"))["box"]       # cm, in the game's axes: low corner, high corner
        final = f"{TARGET}/SM_Head_{role}"
        mesh = modular._import_glb_static_mesh(SRC / f"SM_Head_{role}.glb", f"{TARGET}/_Staging", final)
        box = mesh.get_bounding_box()
        got = [box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z]
        if max(abs(a-b) for a, b in zip(got, want)) > .15:
            raise ValueError(f"{role} came in at {[round(v, 2) for v in got]}, not {want}")
        modular._configure_nanite_mesh(mesh, fallback_pct=.12)
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        slots = mesh.get_editor_property("static_materials")
        if len(slots) != 1:
            raise ValueError(f"{role} has {len(slots)} surfaces")
        mesh.set_material(0, cloth[role.partition("_")[0]])
        unreal.EditorAssetLibrary.save_asset(final, only_if_is_dirty=False)
        unreal.log(f"[headwear] {role}")
    modular._cleanup_staging_folder(f"{TARGET}/_Staging")
    unreal.log(f"[headwear] {len(plan)} hats")


if __name__ == "__main__":
    main()
