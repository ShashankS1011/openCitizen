"""Validate or import the opt-in Meridian olive crown and linden.

The original two _c packages remain the collision providers. This installer
writes only the dedicated MeridianCanopy folder, never the host tree kit or
the materials shared with other city blocks and ships.
"""

from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import validate_kit, assign  # noqa: E402

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_canopy"
FOLDER = "/Game/Art/Modular/MeridianCanopy"
HOST = "/Game/Art/Modular/meridian_next_ground_kit"
LEAF = "MI_MeridianLeaf"
WOOD = "MI_PBR_WarmWood"
PAIR = {"cy01_olive": "meridian_next_olive_crown", "cy01_linden": "meridian_next_linden"}
VERSION = "meridian-canopy-1"

# One opaque material on the actual, folded two-sided blades. Charts are
# inset by >0.07 from tile boundaries and have a constant tile ID per blade.
# There is no emissive, opacity mask, depth offset, wind or camera override.
PIGMENT = """
float2 tile = floor(LeafChart);
float2 p = frac(LeafChart);
float along = saturate((p.x - .114) / .764);
float crossVein = (p.y - .5) / .421;
float side = abs(crossVein);
float linden = step(7.5, tile.x);
float age = saturate((tile.x - 8. * linden) * (1./7.) + (TreeSeed - .5)*.26);
float outer = saturate(tile.y * (1./3.));
float young = saturate(.86*age + .14*outer + .094*(along-.5));
// Leaf values as in the country outside (hue about .77 : 1 : .35); the olive is greyer.
float3 oldLeaf = lerp(float3(.056,.064,.036),float3(.050,.064,.023),linden);
float3 newLeaf = lerp(float3(.098,.110,.060),float3(.088,.113,.036),linden);
float3 base = lerp(oldLeaf,newLeaf,young) * (.83 + .20*outer + .063*along);
// Every tree is a little lighter or darker than its neighbour, some lean to yellow.
float lean = frac(TreeSeed*7.31);
base *= lerp(.86,1.12,TreeSeed) * lerp(float3(1.,1.,1.),float3(1.16,1.03,.74),lean*lean*.7);
float back = saturate(-LeafFace);
base += back * lerp(float3(.026,.027,.026),float3(.014,.016,.011),linden);
float rib = 0.;
#if PIXELSHADER
// A soft midrib with staggered lateral veins, only while actually resolved.
float2 footprint = fwidth(p);
float clear = saturate(1. - 15.*max(footprint.x,footprint.y));
float mainVein = 1. - smoothstep(.013,.072 + .036*footprint.y,side);
float ribs = abs(frac(6.3*along - side*.754 + .24*crossVein + .15) - .5);
float branches = 1. - smoothstep(.019,.106,ribs);
rib = clear * (mainVein*(1.-.68*along) + .18*branches*(1.-saturate(side)));
#endif
base *= 1. - .083*saturate(side*side);
base += float3(.030,.034,.012) * rib;
Transmitted = base * float3(1.18,1.25,.69) * (.40 + .12*young) * (1. - .29*rib);
Gloss = lerp(.46,.62,back);
return base;
"""


def validate(directory, hosts=None):
    parts = validate_kit(
        directory, "meridian_canopy_manifest.json", "meridian_canopy_v1", FOLDER, r"cy01_[a-z]+", set(PAIR)
    )
    if {p["id"] for p in parts} != set(PAIR):
        raise ValueError("Expected exactly the two Meridian canopy visuals")
    for part in parts:
        name = part["id"]
        if (
            PAIR[name] != part["host"]
            or part["materials"] != [LEAF, WOOD]
            or part["glass"]
            or part["moving"]
            or part.get("collision_triangles")
            or (directory / (name + "_c.glb")).exists()
        ):
            raise ValueError("Unexpected canopy asset " + name)
        if hosts:
            data = (hosts / (part["host"] + "_c.glb")).read_bytes()
            if sha256(data).hexdigest() != part["collision_sha256"]:
                raise ValueError("Host collision changed for " + name)
    return parts


def leaf_material(ue):
    from build_content import (
        EDIT,
        TOOLS,
        expr,
        custom_node,
        constant,
        connect_property,
        finish,
        material_asset,
    )

    mat, path = material_asset(FOLDER, "M_MeridianLeaf")
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    EDIT.set_base_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    color = ue.CustomMaterialOutputType.CMOT_FLOAT3
    inputs = [
        ("LeafChart", expr(mat, ue.MaterialExpressionTextureCoordinate, -880, -220), ""),
        ("TreeSeed", expr(mat, ue.MaterialExpressionPerInstanceRandom, -880, -30), ""),
        ("LeafFace", expr(mat, ue.MaterialExpressionTwoSidedSign, -880, 150), ""),
    ]
    leaf = custom_node(mat, PIGMENT, color, inputs, -520, -200, extra_outputs=(("Transmitted", color), ("Gloss", ue.CustomMaterialOutputType.CMOT_FLOAT1)))
    props = ue.MaterialProperty
    connect_property(leaf, "", props.MP_BASE_COLOR)
    connect_property(leaf, "Transmitted", props.MP_SUBSURFACE_COLOR)
    connect_property(leaf, "Gloss", props.MP_ROUGHNESS)
    connect_property(constant(mat, 0.25, 440), "", props.MP_SPECULAR)
    connect_property(constant(mat, 0.0, 610), "", props.MP_METALLIC)
    finish(mat, path)

    library = ue.EditorAssetLibrary
    path = FOLDER + "/" + LEAF
    instance = (
        library.load_asset(path)
        if library.does_asset_exist(path)
        else TOOLS.create_asset(
            LEAF, FOLDER, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
        )
    )
    if not instance:
        raise RuntimeError("Cannot create " + path)
    EDIT.set_material_instance_parent(instance, mat)
    EDIT.update_material_instance(instance)
    if instance.get_editor_property("parent") != mat or not library.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Cannot save " + path)
    return instance


def existing_proxy(ue, part):
    base = HOST + "/SM_" + part["host"]
    old = ue.EditorAssetLibrary.load_asset(base)
    proxy = old.get_editor_property("complex_collision_mesh") if old else None
    if not proxy or proxy.get_path_name().split(".", 1)[0].casefold() != (base + "_c").casefold():
        raise RuntimeError("Original mesh has no matching collision provider " + base)
    return proxy


def verify(ue, mesh, proxy, part):
    if mesh.get_editor_property("complex_collision_mesh") != proxy:
        raise RuntimeError("Incorrect host collision reference " + part["id"])
    body = mesh.get_editor_property("body_setup")
    if (
        not body
        or body.get_editor_property("collision_trace_flag") != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    ):
        raise RuntimeError("Unexpected collision policy " + part["id"])
    read = mesh.get_editor_property("nanite_settings").get_editor_property
    if (
        not read("enabled")
        or read("shape_preservation") != ue.NaniteShapePreservation.PRESERVE_AREA
        or read("position_precision") != 5
    ):
        raise RuntimeError("Unexpected Nanite shape settings " + part["id"])
    actual = sorted(
        m.get_editor_property("material_interface").get_name()
        for m in mesh.get_editor_property("static_materials")
    )
    if actual != sorted(part["materials"]):
        raise RuntimeError("Unexpected materials " + part["id"])


def run_editor(ue):
    import import_modular_kits as mk

    parts = validate(SOURCE)
    # Validate both original mesh/collision pairs before starting any import.
    proxies = {p["id"]: existing_proxy(ue, p) for p in parts}
    library = ue.EditorAssetLibrary
    wood = library.load_asset("/Game/Materials/PBR/Instances/" + WOOD)
    if not wood:
        raise RuntimeError("Missing bark material " + WOOD)
    if not library.does_directory_exist(FOLDER):
        library.make_directory(FOLDER)
    instances = {LEAF: leaf_material(ue), WOOD: wood}
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for part in parts:
        name = part["id"]
        proxy = proxies[name]
        final = FOLDER + "/SM_" + name
        stamp = VERSION + "-" + part["signature"] + "-" + part["collision_sha256"]
        if mk._is_up_to_date([final], stamp):
            verify(ue, library.load_asset(final), proxy, part)
            ue.log("[MeridianCanopy] current " + name)
            continue
        mesh = mk._import_glb_static_mesh(SOURCE / (name + ".glb"), FOLDER + "/_Import", final)
        assign(mesh, part, instances)
        mk._attach_walkable_collision(mesh, proxy, force_complex=True)
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        ns.set_editor_property("position_precision", 5)
        ns.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        ns.set_editor_property("fallback_percent_triangles", 0.85)
        subsystem.set_nanite_settings(mesh, ns, True)
        verify(ue, mesh, proxy, part)
        library.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not library.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log(f"[MeridianCanopy] saved {name} materials=2 collision={proxy.get_name()}")
    ue.log("[MeridianCanopy] verified 2/2")


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--hosts", type=Path)
        args = cli.parse_args()
        parts = validate(args.source, args.hosts)
        print(f"OK {len(parts)} canopies, {sum(p['triangles'] for p in parts)} triangles")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
