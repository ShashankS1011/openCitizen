"""Build Meridian's shallow water material for the garden inlays."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FOLDER = "/Game/Art/Modular/MeridianNursery"
NAME = "M_MeridianBasin"


def run_editor(ue):
    from build_content import (
        EDIT,
        connect,
        connect_property,
        constant,
        custom_node,
        expr,
        finish,
        material_asset,
    )
    from build_precipitation import water_node

    mat, path = material_asset(FOLDER, NAME)
    mat.set_editor_property("two_sided", False)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    mat.set_editor_property("tangent_space_normal", True)
    EDIT.set_base_material_usage(
        mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True
    )

    world = expr(mat, ue.MaterialExpressionCameraVectorWS, -1340, -561)
    local = expr(mat, ue.MaterialExpressionTransform, -907, -561)
    local.set_editor_property(
        "transform_source_type",
        ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
    )
    local.set_editor_property(
        "transform_type", ue.MaterialVectorCoordTransform.TRANSFORM_TANGENT
    )
    connect(world, "", local, "")
    inputs = [
        ("Key", expr(mat, ue.MaterialExpressionTextureCoordinate, -914, -765), ""),
        ("EyeTangent", local, ""),
        ("DepthCm", expr(mat, ue.MaterialExpressionPixelDepth, -911, -313), ""),
        ("Variant", expr(mat, ue.MaterialExpressionPerInstanceRandom, -911, -122), ""),
        ("SurfaceWater", water_node(mat, 57), ""),
        ("Seconds", expr(mat, ue.MaterialExpressionTime, -911, 286), ""),
    ]
    kind = ue.CustomMaterialOutputType
    code = (HERE / "meridian_basin.hlsl").read_text()
    shader = custom_node(
        mat,
        code,
        kind.CMOT_FLOAT3,
        inputs,
        -427,
        -472,
        extra_outputs=[("WaterNormal", kind.CMOT_FLOAT3), ("Rough", kind.CMOT_FLOAT1)],
    )
    prop = ue.MaterialProperty
    connect_property(shader, "", prop.MP_BASE_COLOR)
    connect_property(shader, "WaterNormal", prop.MP_NORMAL)
    connect_property(shader, "Rough", prop.MP_ROUGHNESS)
    # F0 for a dielectric index of 1.333 is .0204, UE specular uses .08 per unit.
    connect_property(constant(mat, 0.255, 167), "", prop.MP_SPECULAR)
    finish(mat, path)
    ue.log(
        "[MeridianBasin] Installed shallow water with weather and reflection normals"
    )


if __name__ == "__main__":
    import unreal

    sys.path.insert(0, str(HERE))
    run_editor(unreal)
