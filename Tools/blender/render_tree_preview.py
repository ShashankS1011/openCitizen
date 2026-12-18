"""Renders a grown or scanned tree file as it will roughly look: lit by a sun, leaves cut out.

    blender -b --factory-startup -P Tools/blender/render_tree_preview.py -- tree_1k.gltf leaves_alpha.png out.png

Shows the first variant in the file, from eye height a little way off. For judging a species'
shape and foliage quickly, before the slower trip through level-of-detail building and Unreal.
"""

import math
import sys

import bpy
from mathutils import Vector


def main():
    source, alpha_path, out_path = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=source)
    trees = sorted((obj for obj in scene.objects if obj.type == "MESH"), key=lambda o: o.name)
    tree = trees[0]
    for other in trees[1:]:
        other.hide_render = True
    alpha = bpy.data.images.load(alpha_path)
    alpha.colorspace_settings.name = "Non-Color"
    for material in bpy.data.materials:
        if "leaves" not in material.name and "twig" not in material.name:
            continue
        nodes = material.node_tree
        shader = next(node for node in nodes.nodes if node.type == "BSDF_PRINCIPLED")
        mask = nodes.nodes.new("ShaderNodeTexImage")
        mask.image = alpha
        nodes.links.new(mask.outputs["Color"], shader.inputs["Alpha"])
        material.use_backface_culling = False
        for attribute, value in (("blend_method", "CLIP"), ("surface_render_method", "DITHERED")):
            if hasattr(material, attribute):
                try:
                    setattr(material, attribute, value)
                except (TypeError, AttributeError):
                    pass

    corners = [tree.matrix_world @ Vector(corner) for corner in tree.bound_box]
    low = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    high = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    centre = (low + high) * 0.5
    height = high.z - low.z
    span = max(high.x - low.x, high.y - low.y, height)

    bpy.ops.mesh.primitive_plane_add(size=span * 8.0, location=(centre.x, centre.y, low.z))
    ground = bpy.context.active_object
    earth = bpy.data.materials.new("Ground")
    earth.diffuse_color = (0.10, 0.16, 0.06, 1.0)
    ground.data.materials.append(earth)

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 4.5
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), 0.0, math.radians(35.0))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    next(node for node in world.node_tree.nodes if node.type == "BACKGROUND").inputs["Color"].default_value = (0.5, 0.65, 0.9, 1.0)
    scene.world = world

    camera_data = bpy.data.cameras.new("Camera")
    camera_data.lens = 35.0
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = Vector((centre.x + span * 0.55, centre.y - span * 1.25, low.z + 1.7 + height * 0.12))
    target = Vector((centre.x, centre.y, low.z + height * 0.5))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.clip_end = span * 30.0
    scene.camera = camera

    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("rendered", out_path)


main()
