"""The shade painted into the scanned grasses, ferns and dry shrubs ends where a blade ends: between the blades their pictures are black.
In the small versions of a picture that black ran into the leaves, and from some dozen metres on such a plant got no light from the sky.
Sets a floor under it: in the grass (LEAF_CODE of build_groundcover.py) and in the shared material of the other scans. Close by nothing changes.
Import job `plantshade`; it may run again at any time."""
from pathlib import Path
import runpy
import sys

import unreal as ue

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PLANTS, FLOOR = "/Game/Materials/Megascans/M_MS_FoliageOpaque", .80
EDIT, ASSETS = ue.MaterialEditingLibrary, ue.EditorAssetLibrary


def main():
    runpy.run_path(str(HERE / "refresh_grass_colour.py"), run_name="__main__")
    material, slot = ASSETS.load_asset(PLANTS), ue.MaterialProperty.MP_AMBIENT_OCCLUSION
    if not isinstance(material, ue.Material):
        raise RuntimeError("There is no " + PLANTS)
    source = EDIT.get_material_property_input_node(material, slot)
    if source is None:
        raise RuntimeError("Nothing shades " + PLANTS)
    if isinstance(source, ue.MaterialExpressionMax):
        ue.log("[plantshade] the scans have their floor already")
        return
    pin = EDIT.get_material_property_input_node_output_name(material, slot)
    floor = EDIT.create_material_expression(material, ue.MaterialExpressionMax, -120, 100)
    floor.set_editor_property("const_b", FLOOR)
    if not EDIT.connect_material_expressions(source, pin, floor, "A") or not EDIT.connect_material_property(floor, "", slot):
        raise RuntimeError("Could not set the floor")
    EDIT.recompile_material(material)
    if not ASSETS.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + PLANTS)
    ue.log(f"[plantshade] floor {FLOOR} under {source.get_name()}.{pin}")


if __name__ == "__main__":
    main()
