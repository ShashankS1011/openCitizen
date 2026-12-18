"""Inspect the actual eye shaders on local assemblies. Never reparent or save a material."""
import json
from pathlib import Path

import unreal


def read(mat):
    shader = unreal.MaterialEditingLibrary
    values = {"path":mat.get_path_name()}
    if not isinstance(mat,unreal.MaterialInstanceConstant):
        return values
    for kind in ("scalar", "vector", "texture", "static_switch"):
        names = getattr(shader, "get_"+kind+"_parameter_names")(mat)
        getter = getattr(shader, "get_material_instance_"+kind+"_parameter_value",None)
        if not getter:
            continue
        result = {}
        for key in names:
            value = getter(mat,key)
            if kind == "texture":
                value = value.get_path_name() if value else ""
            if kind == "vector":
                value = [value.r,value.g,value.b,value.a]
            result[str(key)]=value
        values[kind]=result
    return values


def main():
    root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()))/"PortraitTests"
    root.mkdir(exist_ok=True,parents=True)
    assets=unreal.EditorAssetLibrary
    report={}
    for role in ("pilot","mechanic","dock_master","bartender","merchant","guard"):
        for tier in ("MetaHumans","Portraits/High"):
            name=f"/Game/{tier}/MHC_{role}/Face/Materials/MI_EyeL_Baked"
            if not assets.does_asset_exist(name):
                continue
            mat=assets.load_asset(name)
            data=read(mat)
            report[name]=data
            unreal.log(f"[eye-audit] {name} {len(data.get('scalar',{}))} scalar parameters")
    (root/"eyes.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    if len(report)<3:
        raise RuntimeError("Expected multiple assembled faces")


if __name__=="__main__":
    main()
