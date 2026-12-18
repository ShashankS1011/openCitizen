"""Import Meridian's shrouded lift vehicles into a separate switchable kit."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import MI_ROOT, import_kit, validate_kit  # noqa: E402

KIT = HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_lift"
FOLDER = "/Game/Art/Modular/MeridianLift"
BODIES = {"lf01_"+s for s in ("press","civic","freight","fresh","pearl","amber","lagoon")}
PARTS = BODIES | {"lf01_fan"}


def validate(directory, inventory=None):
    parts = validate_kit(directory,"meridian_lift_manifest.json","meridian_lift_v1",FOLDER,
                         r"lf01_[a-z]+",PARTS,inventory)
    for p in parts:
        key = p["id"]
        if (key not in PARTS or p["glass"] or not p["moving"] or
                bool(p.get("collision_triangles")) != (key in BODIES)):
            raise ValueError(f"Unexpected part or collision in Meridian lift fleet {key}")
    return parts


def make_canopy(ue):
    """Opaque solar film. Real specular response, compatible with Nanite and Lumen."""
    from build_content import EDIT, TOOLS, color_node, constant, connect_property, finish, material_asset

    parent, path = material_asset(FOLDER,"M_LiftCanopy")
    parent.set_editor_property("used_with_nanite",True)
    parent.set_editor_property("blend_mode",ue.BlendMode.BLEND_OPAQUE)
    props = ue.MaterialProperty
    connect_property(color_node(parent,(.012,.036,.055),-180),"",props.MP_BASE_COLOR)
    connect_property(constant(parent,.142,60),"",props.MP_ROUGHNESS)
    connect_property(constant(parent,.69,210),"",props.MP_SPECULAR)
    connect_property(constant(parent,.31,370),"",props.MP_METALLIC)
    finish(parent,path)
    assets = ue.EditorAssetLibrary
    key = "MI_MeridianLiftCanopy"
    path = MI_ROOT+"/"+key
    instance = (assets.load_asset(path) if assets.does_asset_exist(path) else
                TOOLS.create_asset(key,MI_ROOT,ue.MaterialInstanceConstant,ue.MaterialInstanceConstantFactoryNew()))
    if not instance:
        raise RuntimeError("Cannot create "+path)
    EDIT.set_material_instance_parent(instance,parent)
    EDIT.update_material_instance(instance)
    if instance.get_editor_property("parent") != parent or not assets.save_asset(path,only_if_is_dirty=False):
        raise RuntimeError("Cannot save "+path)


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=KIT)
        parser.add_argument("--materials",type=Path)
        args = parser.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(line.strip()).stem for line in args.materials.read_text().splitlines()}
        print(f"Validated {len(validate(args.source,inventory))} parts")
        return
    parts = validate(KIT)
    make_canopy(unreal)
    import_kit(unreal,parts,KIT,FOLDER,"meridian-lift-1","MeridianLift")


if __name__=="__main__":
    main()
