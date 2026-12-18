"""Grows a tree species from code, with headless Blender and the Sapling Tree Gen add-on.

    BLENDER_USER_RESOURCES=Intermediate/blender_user \\
    blender -b --python-exit-code 1 -P Tools/blender/make_tree.py -- species.json species_id out_dir

Scans give only a handful of tree species, so the rest are grown: Sapling builds the trunk and
branch structure of a species from its preset, and this script dresses it the way game trees
are dressed, using scanned parts:

  - bark from a scanned bark texture, wrapped onto the trunk and branches;
  - foliage as a few thousand cards, each showing a whole twig. The twig pictures are made
    here from scans of single leaves (ambientCG leaf sets): a stem is laid out with leaves
    along it and photographed flat, four different twigs to a sheet.

The result is written the way a scanned tree comes: <id>_1k.gltf with materials <id>_trunk,
<id>_branches and <id>_leaves, and textures/<id>_leaves_diff_1k.png, _leaves_alpha_1k.png,
_bark_diff_1k.png, _bark_nor_gl_1k.png. Tools/blender/prepare_tree.py then makes its levels
of detail exactly as it does for a scan. Each variant in the file is a different seed.

Sapling is not shipped with Blender; Tools/assets/build_generated_trees.py installs it into a
Blender profile kept inside the project, which is what BLENDER_USER_RESOURCES points at.
"""

import ast
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SHEET_PX = 1024      # the twig sheet: 2 x 2 twigs
TWIG_PX = SHEET_PX // 2


def load_pixels(path):
    image = bpy.data.images.load(path)
    width, height = image.size
    data = np.array(image.pixels[:], dtype=np.float32).reshape(height, width, 4)
    bpy.data.images.remove(image)
    return data


def save_pixels(pixels, path, colorspace="sRGB"):
    height, width = pixels.shape[:2]
    image = bpy.data.images.new("out", width, height, alpha=True)
    image.colorspace_settings.name = colorspace
    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[:, :, :pixels.shape[2]] = pixels
    image.pixels.foreach_set(rgba.reshape(-1))
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


# --- twig pictures ---------------------------------------------------------------------------

def twig_scene(leaf_color_path, leaf_alpha_path):
    """An empty scene with a flat, unlit, cut-out material showing the leaf sheet."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.film_transparent = True
    scene.render.resolution_x = TWIG_PX
    scene.render.resolution_y = TWIG_PX
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"  # colours as painted, no film look

    material = bpy.data.materials.new("leaf")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    color = tree.nodes.new("ShaderNodeTexImage")
    color.image = bpy.data.images.load(leaf_color_path)
    alpha = tree.nodes.new("ShaderNodeTexImage")
    alpha.image = bpy.data.images.load(leaf_alpha_path)
    alpha.image.colorspace_settings.name = "Non-Color"
    shade = tree.nodes.new("ShaderNodeVertexColor")
    shade.layer_name = "Shade"
    tint = tree.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    emission = tree.nodes.new("ShaderNodeEmission")
    cut = tree.nodes.new("ShaderNodeMath")
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5
    transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
    mix = tree.nodes.new("ShaderNodeMixShader")
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(color.outputs["Color"], tint.inputs[1])
    tree.links.new(shade.outputs["Color"], tint.inputs[2])
    tree.links.new(tint.outputs[0], emission.inputs["Color"])
    tree.links.new(alpha.outputs["Color"], cut.inputs[0])
    tree.links.new(cut.outputs[0], mix.inputs[0])
    tree.links.new(transparent.outputs[0], mix.inputs[1])
    tree.links.new(emission.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], output.inputs["Surface"])
    for attribute, value in (("blend_method", "CLIP"), ("surface_render_method", "DITHERED")):
        if hasattr(material, attribute):
            try:
                setattr(material, attribute, value)
            except (TypeError, AttributeError):
                pass

    stem = bpy.data.materials.new("stem")
    stem.use_nodes = True
    stem_tree = stem.node_tree
    stem_tree.nodes.clear()
    glow = stem_tree.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.10, 0.065, 0.035, 1.0)
    out = stem_tree.nodes.new("ShaderNodeOutputMaterial")
    stem_tree.links.new(glow.outputs[0], out.inputs["Surface"])

    camera_data = bpy.data.cameras.new("Camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1.0
    camera = bpy.data.objects.new("Camera", camera_data)
    camera.location = (0.0, 0.5, 10.0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene, material, stem


def build_twig(leaf, rng, material, stem_material):
    """One twig in the unit square (base at the bottom middle, tip toward the top), flat on XY."""
    columns, rows = leaf["grid"]
    count = leaf["leaves_per_twig"]
    length = leaf["leaf_length"]      # as a share of the card's height
    aspect = leaf["leaf_aspect"]      # width / length of one leaf picture
    sideways = leaf.get("points", "up") == "right"

    vertices, faces, uvs, shades = [], [], [], []

    def quad(base, along, across, uv_rect, shade, z):
        first = len(vertices)
        corners = [base - across * 0.5, base + across * 0.5, base + across * 0.5 + along, base - across * 0.5 + along]
        for corner in corners:
            vertices.append((corner.x, corner.y, z))
            shades.append(shade)
        u0, v0, u1, v1 = uv_rect
        # The leaf picture's stalk end goes at the base of the quad.
        uvs.extend([(u0, v0), (u0, v1), (u1, v1), (u1, v0)] if sideways else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        faces.append((first, first + 1, first + 2, first + 3))

    def cell():
        column = rng.randrange(columns)
        row = rng.randrange(rows)
        pad = 0.012
        return (column / columns + pad, row / rows + pad, (column + 1) / columns - pad, (row + 1) / rows - pad)

    # The main stem bends a little; side shoots leave it at an angle.
    stems = []
    bend = rng.uniform(-0.25, 0.25)
    main = [Vector((bend * t * t * 0.5, 0.02 + 0.80 * t)) for t in (i / 12 for i in range(13))]
    stems.append(main)
    for _ in range(leaf.get("side_shoots", 2)):
        at = rng.uniform(0.2, 0.6)
        start = main[int(at * 12)]
        side = rng.choice((-1.0, 1.0))
        angle = math.radians(rng.uniform(28.0, 50.0)) * side
        reach = rng.uniform(0.28, 0.44)
        direction = Vector((math.sin(angle), math.cos(angle)))
        stems.append([start + direction * (reach * t) for t in (i / 6 for i in range(7))])

    stem_faces_from = None
    stem_vertices, stem_faces = [], []
    for points in stems:
        for a, b in zip(points, points[1:]):
            along = b - a
            across = Vector((-along.y, along.x)).normalized() * 0.0045
            first = len(stem_vertices)
            for corner in (a - across, a + across, b + across, b - across):
                stem_vertices.append((corner.x, corner.y, 0.0))
            stem_faces.append((first, first + 1, first + 2, first + 3))

    z = 0.001
    for index in range(count):
        points = stems[0] if index % 3 else rng.choice(stems)
        t = (index + rng.uniform(0.2, 0.8)) / count
        position = t * (len(points) - 1)
        i = min(int(position), len(points) - 2)
        base = points[i].lerp(points[i + 1], position - i)
        heading = (points[i + 1] - points[i]).normalized()
        side = -1.0 if index % 2 else 1.0
        # Leaves stand out from the stem more at the bottom than at the tip.
        spread = math.radians(rng.uniform(40.0, 72.0) * (1.0 - 0.45 * t)) * side
        direction = Vector((heading.x * math.cos(spread) - heading.y * math.sin(spread),
                            heading.x * math.sin(spread) + heading.y * math.cos(spread)))
        size = length * rng.uniform(0.75, 1.1) * (1.0 - 0.25 * t)
        # A leaf turned partly edge-on looks narrower.
        width = size * aspect * rng.uniform(0.55, 1.0)
        shade = rng.uniform(0.72, 1.05)
        quad(base, direction * size, Vector((-direction.y, direction.x)) * width, cell(), (shade, shade, shade, 1.0), z)
        z += 0.001
    # A leaf at the tip of each stem.
    for points in stems:
        heading = (points[-1] - points[-2]).normalized()
        size = length * rng.uniform(0.8, 1.05)
        quad(points[-1], heading * size, Vector((-heading.y, heading.x)) * size * aspect, cell(), (1.0, 1.0, 1.0, 1.0), z)
        z += 0.001

    objects = []
    for name, vs, fs, mat in (("stems", stem_vertices, stem_faces, stem_material), ("leaves", vertices, faces, material)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vs, [], fs)
        if name == "leaves":
            layer = mesh.uv_layers.new(name="UVMap")
            for loop in mesh.loops:
                layer.data[loop.index].uv = uvs[loop.vertex_index]
            colors = mesh.color_attributes.new("Shade", "FLOAT_COLOR", "POINT")
            for index, shade in enumerate(shades):
                colors.data[index].color = shade
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        objects.append(obj)
    return objects


def make_twig_sheet(leaf, textures_dir, tree_id, seed):
    scene, material, stem = twig_scene(leaf["color"], leaf["alpha"])
    rng = random.Random(seed)
    sheet = np.zeros((SHEET_PX, SHEET_PX, 4), dtype=np.float32)
    scratch = os.path.join(textures_dir, "_twig.png")
    for index in range(4):
        objects = build_twig(leaf, rng, material, stem)
        scene.render.filepath = scratch
        bpy.ops.render.render(write_still=True)
        for obj in objects:
            bpy.data.objects.remove(obj)
        twig = load_pixels(scratch)
        row, column = divmod(index, 2)
        sheet[row * TWIG_PX:(row + 1) * TWIG_PX, column * TWIG_PX:(column + 1) * TWIG_PX] = twig
    os.remove(scratch)

    solid = sheet[:, :, 3] > 0.5
    if not solid.any():
        raise SystemExit("the twig pictures came out empty")
    colour = sheet[:, :, :3].copy()
    # The background takes the average leaf colour, so the sheet's smaller copies do not darken.
    colour[~solid] = colour[solid].mean(axis=0)
    brightness = leaf.get("brightness", 1.0)
    save_pixels(np.clip(colour * brightness, 0.0, 1.0), os.path.join(textures_dir, f"{tree_id}_leaves_diff_1k.png"))
    mask = np.repeat(solid[:, :, None].astype(np.float32), 3, axis=2)
    save_pixels(mask, os.path.join(textures_dir, f"{tree_id}_leaves_alpha_1k.png"), "Non-Color")


def prepare_bark(bark, textures_dir, tree_id):
    """Copies the bark's colour (tinted) and its normal map, turned to the convention the tree materials expect."""
    colour = load_pixels(bark["color"])[:, :, :3]
    tint = np.array(bark.get("tint", [1.0, 1.0, 1.0]), dtype=np.float32)
    save_pixels(np.clip(colour * tint, 0.0, 1.0), os.path.join(textures_dir, f"{tree_id}_bark_diff_1k.png"))
    normal = load_pixels(bark["normal_dx"])[:, :, :3]
    normal[:, :, 1] = 1.0 - normal[:, :, 1]  # DirectX to OpenGL: green points the other way
    save_pixels(normal, os.path.join(textures_dir, f"{tree_id}_bark_nor_gl_1k.png"), "Non-Color")


# --- the tree --------------------------------------------------------------------------------

def image_material(name, color_path, normal_path=None):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    color = tree.nodes.new("ShaderNodeTexImage")
    color.image = bpy.data.images.load(color_path)
    tree.links.new(color.outputs["Color"], shader.inputs["Base Color"])
    if normal_path:
        normal = tree.nodes.new("ShaderNodeTexImage")
        normal.image = bpy.data.images.load(normal_path)
        normal.image.colorspace_settings.name = "Non-Color"
        bump = tree.nodes.new("ShaderNodeNormalMap")
        tree.links.new(normal.outputs["Color"], bump.inputs["Color"])
        tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def build_wood(skeleton, name, materials, thinnest_m):
    """The trunk and branches as closed tubes, from the stems Sapling describes.

    Sapling gives every stem as a line of points with a thickness at each. Its own mesh of them
    is thousands of loose open segments, which cannot be simplified later, so the tubes are
    made here: one closed tube per stem, more sides the thicker it is, and stems thinner than
    thinnest_m left out altogether (the foliage cards carry their own twigs). The thick stems
    are the "trunk" material, which the level-of-detail step keeps at every distance; the rest
    are "branches", which it thins out.
    """
    curves = skeleton.data
    point_count = len(curves.points)
    positions = np.zeros(point_count * 3, dtype=np.float32)
    curves.attributes["position"].data.foreach_get("vector", positions)
    positions = positions.reshape(-1, 3)
    radii = np.zeros(point_count, dtype=np.float32)
    curves.attributes["radius"].data.foreach_get("value", radii)
    world = np.array(skeleton.matrix_world, dtype=np.float32)
    positions = positions @ world[:3, :3].T + world[:3, 3]

    stems = [(curve.first_point_index, curve.points_length) for curve in curves.curves]
    thickest = max(float(radii[first:first + count].max()) for first, count in stems)
    vertices, faces, face_material = [], [], []
    for first, count in stems:
        if count < 2:
            continue
        points = positions[first:first + count]
        radius = radii[first:first + count]
        widest = float(radius.max())
        if widest < thinnest_m:
            continue
        sides = 10 if widest > 0.2 else 7 if widest > 0.07 else 5 if widest > 0.035 else 4
        slot = 0 if widest >= 0.3 * thickest else 1
        # A frame carried along the stem, so the tube does not twist.
        tangent = points[1] - points[0]
        tangent /= max(np.linalg.norm(tangent), 1e-9)
        helper = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(tangent[2]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        across = np.cross(tangent, helper)
        across /= np.linalg.norm(across)
        rings = []
        for index in range(count):
            if index > 0:
                ahead = points[min(index + 1, count - 1)] - points[index - 1]
                length = np.linalg.norm(ahead)
                if length > 1e-9:
                    tangent = ahead / length
                across = across - tangent * float(np.dot(across, tangent))
                across /= max(np.linalg.norm(across), 1e-9)
            up = np.cross(tangent, across)
            ring = len(vertices)
            for side in range(sides):
                angle = 2.0 * math.pi * side / sides
                offset = (across * math.cos(angle) + up * math.sin(angle)) * max(float(radius[index]), 0.004)
                vertices.append(tuple(points[index] + offset))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for side in range(sides):
                following = (side + 1) % sides
                faces.append((a + side, a + following, b + following, b + side))
                face_material.append(slot)
        faces.append(tuple(rings[0] + side for side in reversed(range(sides))))
        face_material.append(slot)
        faces.append(tuple(rings[-1] + side for side in range(sides)))
        face_material.append(slot)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.polygons.foreach_set("material_index", np.array(face_material, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.materials.append(materials["trunk"])
    mesh.materials.append(materials["branches"])
    mesh.update()
    wood = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(wood)
    return wood


def grow(species, preset, seed, tree_id, variant, materials, bark_repeat_m):
    before = set(bpy.context.scene.objects)
    settings = dict(preset)
    settings.update(species.get("sapling", {}))
    settings.update(seed=seed, makeMesh=False, showLeaves=True, leafShape="rect", do_update=True)
    bpy.ops.curve.tree_add(**settings)
    made = [obj for obj in bpy.context.scene.objects if obj not in before]
    skeleton = next(obj for obj in made if obj.type == "CURVES")
    leaves = next(obj for obj in made if obj.type == "MESH" and obj.name.startswith("leaves"))
    wood = build_wood(skeleton, f"{tree_id}_{variant}_wood", materials, species.get("thinnest_branch_m", 0.02))
    for obj in made:
        if obj is not leaves:
            bpy.data.objects.remove(obj)

    # Bark coordinates: projected from the six sides, one texture repeat every bark_repeat_m.
    bpy.ops.object.select_all(action="DESELECT")
    wood.select_set(True)
    bpy.context.view_layer.objects.active = wood
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=bark_repeat_m, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    wood.data.uv_layers[0].name = "UVMap"
    mesh = wood.data

    # Leaves: every card shows one of the four twigs on the sheet.
    leaf_mesh = leaves.data
    rng = random.Random(seed * 7919 + 13)
    layer = leaf_mesh.uv_layers[0]
    layer.name = "UVMap"
    for polygon in leaf_mesh.polygons:
        column = rng.randrange(2)
        row = rng.randrange(2)
        for loop in polygon.loop_indices:
            u, v = layer.data[loop].uv
            layer.data[loop].uv = ((min(max(u, 0.0), 1.0) + column) * 0.5, (min(max(v, 0.0), 1.0) + row) * 0.5)
    leaf_mesh.materials.clear()
    leaf_mesh.materials.append(materials["leaves"])

    bpy.ops.object.select_all(action="DESELECT")
    wood.select_set(True)
    leaves.select_set(True)
    bpy.context.view_layer.objects.active = wood
    bpy.ops.object.join()
    tree = bpy.context.view_layer.objects.active
    tree.name = f"{tree_id}_{variant}"
    tree.data.name = tree.name
    return tree


def main():
    config_path, tree_id, out_dir = sys.argv[sys.argv.index("--") + 1:][:3]
    with open(config_path) as handle:
        config = json.load(handle)
    species = next(entry for entry in config["species"] if entry["id"] == tree_id)
    project = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    resolve = lambda path: os.path.join(project, path)
    textures_dir = os.path.join(out_dir, "textures")
    os.makedirs(textures_dir, exist_ok=True)

    leaf = dict(species["leaf"], color=resolve(species["leaf"]["color"]), alpha=resolve(species["leaf"]["alpha"]))
    make_twig_sheet(leaf, textures_dir, tree_id, seed=species.get("seed", 1))
    bark = dict(species["bark"], color=resolve(species["bark"]["color"]), normal_dx=resolve(species["bark"]["normal_dx"]))
    prepare_bark(bark, textures_dir, tree_id)

    presets = os.path.join(os.environ["BLENDER_USER_RESOURCES"], "extensions", "user_default", "sapling_tree_gen", "presets")
    with open(os.path.join(presets, species["preset"] + ".py")) as handle:
        preset = ast.literal_eval(handle.read())

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.sapling_tree_gen")
    bark_color = os.path.join(textures_dir, f"{tree_id}_bark_diff_1k.png")
    bark_normal = os.path.join(textures_dir, f"{tree_id}_bark_nor_gl_1k.png")
    materials = {
        "trunk": image_material(f"{tree_id}_trunk", bark_color, bark_normal),
        "branches": image_material(f"{tree_id}_branches", bark_color, bark_normal),
        "leaves": image_material(f"{tree_id}_leaves", os.path.join(textures_dir, f"{tree_id}_leaves_diff_1k.png")),
    }

    trees = []
    for index in range(species.get("variants", 2)):
        tree = grow(species, preset, species.get("seed", 1) + index * 17, tree_id, "abcdef"[index], materials,
                    species["bark"].get("repeat_m", 1.2))
        tree.location.x = index * 60.0
        trees.append(tree)
        tree.data.calc_loop_triangles()
        print(f"GROWN {tree.name}: {len(tree.data.loop_triangles)} triangles, "
              f"{tree.dimensions.x:.1f} x {tree.dimensions.y:.1f} x {tree.dimensions.z:.1f} m")

    bpy.ops.object.select_all(action="DESELECT")
    for tree in trees:
        tree.select_set(True)
    bpy.context.view_layer.objects.active = trees[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, f"{tree_id}_1k.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, export_apply=True, export_texture_dir="textures",
                              export_image_format="AUTO")
    print("DONE " + out_dir)


main()
