"""Builds what the wind lays behind the placed rocks: SM_Country_Drift (one low back, a metre long, wide and high) and its material
M_Country_Drift (Tools/planet/country_drift.hlsl). The game lays one behind each larger rock (planet::driftBehind). Import job `drifts`.

The form lies wholly under the ground while there is no snow and is lifted out of it as snow gathers; sand is always there.
"""
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MESH, MATERIAL = "SM_Country_Drift", "M_Country_Drift"
ALONG, ACROSS, UNDER = 34, 18, .7


def form():
    """Rows of (x, y, z) in units: x down the wind from the rock's foot, z up. Below 0 is the skirt that the ground hides."""
    rows = []
    for i in range(ALONG + 1):
        x = -.12 + 1.18 * (i / ALONG) ** 1.15
        inside = min(max(x, 0.), 1.)
        rise = min(max((x + .12) / .2, 0.), 1.)
        crest = rise * rise * (3. - 2. * rise) * (1. - inside) ** 1.15
        wide = .5 * (1. - .9 * inside) ** .8
        bend = .045 * math.sin(5.2 * inside + .6) * inside
        row = []
        for j in range(ACROSS + 1):
            t = -1.25 + 2.5 * j / ACROSS
            flank = min(abs(t - .10 * (1. - abs(min(max(t, -1.), 1.)))), 1.)  # (one flank a little steeper)
            z = crest * (1. - flank ** 1.8) ** 1.2 if abs(t) < 1. else -UNDER * (abs(t) - 1.) / .25
            row.append((x, wide * t + bend, max(z - max(x - 1., 0.) * UNDER / .06, -UNDER)))
        rows.append(row)
    return rows


def triangles():
    for i in range(ALONG):
        for j in range(ACROSS):
            a, b, c, d = (i, j), (i, j + 1), (i + 1, j), (i + 1, j + 1)
            yield a, b, c
            yield b, d, c


def mesh(unreal, content, material):
    path = f"{content.ROOT}/{MESH}"
    if content.ASSETS.does_asset_exist(path):
        content.ASSETS.delete_asset(path)
        unreal.SystemLibrary.collect_garbage()
    made = content.TOOLS.create_asset(MESH, content.ROOT, unreal.StaticMesh, None)
    if not made:
        raise RuntimeError("[drifts] cannot make " + path)
    rows, shape = form(), unreal.StaticMesh.create_static_mesh_description()
    group = shape.create_polygon_group()
    shape.set_polygon_group_material_slot_name(group, "Drift")
    corners = []
    for row in rows:
        corners.append([])
        for x, y, z in row:
            vertex = shape.create_vertex()
            shape.set_vertex_position(vertex, unreal.Vector(100. * x, 100. * y, 100. * z))
            corner = shape.create_vertex_instance(vertex)
            shape.set_vertex_instance_uv(corner, unreal.Vector2D(x, y), 0)
            corners[-1].append(corner)
    for face in triangles():
        shape.create_triangle(group, [corners[i][j] for i, j in face])
    made.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=material, material_slot_name="Drift")])
    made.build_from_static_mesh_descriptions([shape], False, True)
    # The quick build knows no normals: once more from the same form, now with them.
    tools = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    how = tools.get_lod_build_settings(made, 0)
    for key, value in dict(recompute_normals=True, recompute_tangents=True, use_full_precision_u_vs=True, generate_lightmap_u_vs=False, remove_degenerates=False).items():
        how.set_editor_property(key, value)
    tools.set_lod_build_settings(made, 0, how)
    made.set_material(0, material)
    if not content.ASSETS.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("[drifts] cannot save " + path)
    box, count = made.get_bounding_box(), made.get_num_triangles(0)
    if count != 2 * ALONG * ACROSS or abs(box.max.x - 106.) > 1. or box.max.z < 60.:
        raise RuntimeError(f"[drifts] {path} came out wrong: {count} triangles, {box}")
    unreal.log(f"[drifts] built {path}: {count} triangles, {box.min.x:.0f}..{box.max.x:.0f} {box.min.y:.0f}..{box.max.y:.0f} {box.min.z:.0f}..{box.max.z:.0f}")


def skin(unreal, content):
    from build_precipitation import water_node
    kinds, out, mp = unreal.MaterialSamplerType, unreal.CustomMaterialOutputType, unreal.MaterialProperty
    m, path = content.material_asset(content.ROOT, MATERIAL)
    m.set_editor_property("tangent_space_normal", False)
    y = [0]

    def node(kind, **values):
        y[0] += 130
        item = content.expr(m, kind, -1100, y[0])
        for prop, value in values.items():
            item.set_editor_property(prop, value)
        return item

    # (The axes of the instance are known to the vertices; the pixels get them handed over.)
    def handed(source):
        over = node(unreal.MaterialExpressionVertexInterpolator)
        content.connect(source, "", over, "")
        return over

    def axis(x, y_, z):
        vector = node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(x, y_, z, 0.))
        turned = node(unreal.MaterialExpressionTransform, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
                      transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        content.connect(vector, "", turned, "")
        return turned

    sources = [("Unit", node(unreal.MaterialExpressionTextureCoordinate), ""), ("AxisX", handed(axis(1., 0., 0.)), ""), ("AxisY", handed(axis(0., 1., 0.)), ""), ("AxisZ", handed(axis(0., 0., 1.)), "")]
    for layer in ("Snow", "Sand"):
        for tag, kind in (("D", kinds.SAMPLERTYPE_COLOR), ("N", kinds.SAMPLERTYPE_NORMAL)):
            texture = content.ASSETS.load_asset(f"/Game/Planet/Ground/T_{layer}_{tag}")
            if not texture:
                raise RuntimeError(f"[drifts] missing T_{layer}_{tag}")
            sources.append((f"T{layer}{tag}", node(unreal.MaterialExpressionTextureObject, texture=texture, sampler_type=kind), ""))
    sources += [("Geo", node(unreal.MaterialExpressionVertexNormalWS), ""), ("Lot", node(unreal.MaterialExpressionPerInstanceRandom), "")]
    world, camera, away = node(unreal.MaterialExpressionWorldPosition), node(unreal.MaterialExpressionCameraPositionWS), node(unreal.MaterialExpressionDistance)
    content.connect(world, "", away, "A")
    content.connect(camera, "", away, "B")
    sources.append(("Dist", away, ""))
    sand = node(unreal.MaterialExpressionScalarParameter, parameter_name="Sand", default_value=0.)
    here = node(unreal.MaterialExpressionScalarParameter, parameter_name="SnowHere", default_value=0.)
    up = node(unreal.MaterialExpressionVectorParameter, parameter_name="Up", default_value=unreal.LinearColor(0., 0., 1., 0.))
    ground = node(unreal.MaterialExpressionVectorParameter, parameter_name="Ground", default_value=unreal.LinearColor(.4, .25, .15, 0.))
    water = water_node(m, y[0] + 130)
    grown = content.custom_node(m, "return Sand>.5 ? 1. : smoothstep(.10,.85,saturate(max(SnowHere,SurfaceWater.y)));", out.CMOT_FLOAT1,
                                [("Sand", sand, ""), ("SnowHere", here, ""), ("SurfaceWater", water, "")], -700, 900)
    sources += [("Sand", sand, ""), ("Up", up, "RGBA"), ("Ground", ground, "RGBA"), ("SurfaceWater", water, ""), ("Grown", grown, "")]
    shader = content.custom_node(m, (HERE.parent / "planet/country_drift.hlsl").read_text(), out.CMOT_FLOAT3, sources, -300, 0,
                                 extra_outputs=(("Normal", out.CMOT_FLOAT3), ("Rough", out.CMOT_FLOAT1)))
    for pin, channel in (("", mp.MP_BASE_COLOR), ("Normal", mp.MP_NORMAL), ("Rough", mp.MP_ROUGHNESS)):
        content.connect_property(shader, pin, channel)
    content.connect_property(content.constant(m, .28, 1200), "", mp.MP_SPECULAR)
    # Sinks by its whole height and a little more while nothing lies there.
    sink = content.custom_node(m, "return -Rise*(105.*(1.-saturate(Grown)));", out.CMOT_FLOAT3, [("Rise", axis(0., 0., 1.), ""), ("Grown", grown, "")], -300, 900)
    content.connect_property(sink, "", mp.MP_WORLD_POSITION_OFFSET)
    unreal.MaterialEditingLibrary.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    content.finish(m, path)
    count = unreal.MaterialEditingLibrary.get_statistics(m).num_pixel_shader_instructions
    if count <= 0 and "-nullrhi" not in unreal.SystemLibrary.get_command_line().lower():
        raise RuntimeError(f"[drifts] {path} does not compile")
    unreal.log(f"[drifts] built {path}: {count} pixel instructions")
    return content.ASSETS.load_asset(path)


def build():
    import unreal
    import build_content as content
    mesh(unreal, content, skin(unreal, content))


if __name__ == "__main__":
    build()
