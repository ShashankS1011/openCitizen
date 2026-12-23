"""A clean base for the shared paints and industrial steels that used the scan with black drips.

The scan put the same hard streaks on every red door. The plaster maps give a plain, fine-grained base and
the titanium roughness a slight change of shine. The average colour stays; the master still adds the dirt.
The same numbers as SpaceMeridianWear.cpp, which leaves a material alone once it no longer uses the old scan.

    plain_painted_steel.py             apply (a second run changes nothing)
    plain_painted_steel.py --iron      the same for the cast iron, which used a mossy tread plate
    plain_painted_steel.py --restore   put all the old materials back: import, then cook
The old assets and their numbers are kept in Saved/PriorMaterials/painted_steel.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

import unreal

ROOT = Path(__file__).resolve().parents[2]
KEEP = ROOT/"Saved/PriorMaterials/painted_steel"
FOLDER, TEXTURES = "/Game/Materials/PBR/Instances/", "/Game/Materials/PBR/Textures/"
PAINTS = ("MI_PBR_PaintedSteel", "MI_PBR_AccentRed", "MI_PBR_AccentTeal", "MI_PBR_OliveArmor", "MI_PBR_HazardYellow",
          "MI_Weathering_MeridianIndustrial",
          *(f"MI_IndustrialSteel_{climate}_{state}" for climate in ("Arctic", "Arid", "Temperate", "Volcanic")
            for state in ("Pristine", "Frontier", "Derelict")))
OLD = "T_PBR_PaintedSteel_Col"
IRON, TREAD = ("MI_PBR_CastIronDark",), "T_PBR_DarkMetal_Col"
MAPS = {"ColTex": "T_PBR_InteriorPlaster_Col", "NorTex": "T_PBR_InteriorPlaster_Nor", "RoughTex": "T_PBR_BrushedTitanium_Rough",
        "AOTex": "T_PBR_InteriorPlaster_AO", "DispTex": "T_PBR_InteriorPlaster_Disp", "MetalTex": "T_PBR_InteriorPlaster_AO"}
SCALARS = ("RoughBias", "RoughMin", "RoughMax", "NormalStrength", "MetallicOverride", "MetallicScale")
WAS, BASE, ROUGH = (.181, .049, .027), (.407, .366, .350), .82      # mean colours of both scans, mean roughness of the old one
edit, lib = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary


def read(mi):
    tint = edit.get_material_instance_vector_parameter_value(mi, "PrimaryTint")
    return {"tint": [tint.r, tint.g, tint.b, tint.a],
            "scalars": {k: edit.get_material_instance_scalar_parameter_value(mi, k) for k in SCALARS},
            "maps": {k: edit.get_material_instance_texture_parameter_value(mi, k).get_path_name() for k in MAPS}}


def keep(name, note, now):
    KEEP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT/"Content/Materials/PBR/Instances"/(name+".uasset"), KEEP/(name+".uasset"))
    note.write_text(json.dumps(now, indent=1))


def write(mi, new):
    for key, path in new["maps"].items():
        texture = unreal.load_asset(path)
        if not texture:
            raise FileNotFoundError(path)
        edit.set_material_instance_texture_parameter_value(mi, key, texture)
    for key, value in new["scalars"].items():
        edit.set_material_instance_scalar_parameter_value(mi, key, value)
    edit.set_material_instance_vector_parameter_value(mi, "PrimaryTint", unreal.LinearColor(*new["tint"]))
    edit.update_material_instance(mi)
    # Setters fail in silence on a wrong name: read everything back.
    now = read(mi)
    same = all(abs(a-b) < 1e-4 for a, b in zip(now["tint"], new["tint"])) and \
        all(abs(now["scalars"][k]-v) < 1e-4 for k, v in new["scalars"].items()) and \
        all(now["maps"][k].split(".")[0] == v.split(".")[0] for k, v in new["maps"].items())
    if not same:
        raise RuntimeError(f"{mi.get_name()} did not take the new values: {now}")


def plain(old):
    shine = min(max(ROUGH+old["scalars"]["RoughBias"], .3), .9)
    return {"tint": [t*w/b for t, w, b in zip(old["tint"], WAS, BASE)]+[old["tint"][3]],
            "scalars": {"RoughBias": shine-.66, "RoughMin": shine-.13, "RoughMax": shine+.1,
                        "NormalStrength": .6*old["scalars"]["NormalStrength"],
                        # The drips are in the metal map as well: an even map, and one value in both controls.
                        "MetallicOverride": old["scalars"]["MetallicOverride"], "MetallicScale": old["scalars"]["MetallicOverride"]},
            "maps": {k: TEXTURES+v for k, v in MAPS.items()}}


def plain_iron(old):
    """Neutral, a little cooler and brighter than the plate, with one even shine."""
    look = [t*w for t, w in zip(old["tint"], (.049, .034, .012))]
    light = 1.35*(.3*look[0]+.59*look[1]+.11*look[2])       # as FLinearColor::GetLuminance
    shine = min(max(.59+old["scalars"]["RoughBias"], .3), .9)
    return {"tint": [c*light/b for c, b in zip((.94, 1., 1.09), BASE)]+[old["tint"][3]],
            "scalars": {"RoughBias": shine-.921, "RoughMin": shine-.05, "RoughMax": shine+.04,
                        "NormalStrength": .6*old["scalars"]["NormalStrength"], "MetallicOverride": .35, "MetallicScale": .35},
            "maps": {k: TEXTURES+(v if k != "RoughTex" else "T_PBR_InteriorPlaster_Rough") for k, v in MAPS.items()}}


def main():
    iron = "--iron" in sys.argv
    back = "--restore" in sys.argv
    jobs = []
    # Look at everything before anything is changed.
    for name in PAINTS+IRON if back else IRON if iron else PAINTS:
        mi = unreal.load_asset(FOLDER+name)
        if not mi:
            raise FileNotFoundError(name)
        note, now = KEEP/(name+".json"), read(mi)
        if back and not note.exists():
            unreal.log(f"[painted steel] nothing kept for {name}")
        elif back:
            jobs.append((name, mi, json.loads(note.read_text())))
        elif iron and TREAD in now["maps"]["ColTex"]:
            keep(name, note, now)
            jobs.append((name, mi, plain_iron(now)))
        elif OLD in now["maps"]["ColTex"] and now["scalars"]["MetallicOverride"] < 0:
            unreal.log(f"[painted steel] {name} left as it is: it has no metal value of its own")
        elif OLD in now["maps"]["ColTex"]:
            keep(name, note, now)
            jobs.append((name, mi, plain(now)))
        else:
            unreal.log(f"[painted steel] {name} is plain already")
    for name, mi, new in jobs:
        write(mi, new)
        if not lib.save_asset(FOLDER+name, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {name}")
        unreal.log(f"[painted steel] {name} {'restored' if back else 'plain'}: tint {[round(t, 3) for t in new['tint']]} {json.dumps(new['scalars'])}")
    unreal.log(f"[painted steel] {len(jobs)} materials")


if __name__ == "__main__":
    main()
