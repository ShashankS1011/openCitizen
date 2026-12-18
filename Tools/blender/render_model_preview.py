"""Renders one or more .glb models side by side to a PNG, to eyeball prepared assets.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/render_model_preview.py -- \
        out.png a.glb b.glb ...
"""

import math
import sys

import bpy
from mathutils import Vector


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out_path, models = args[0], args[1:]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    cursor = 0.0
    tallest = 0.0
    for path in models:
        before = set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        added = [obj for obj in scene.objects if obj not in before and obj.type == "MESH"]
        width = max(max(obj.dimensions.x, obj.dimensions.y) for obj in added)
        for obj in added:
            obj.location.x += cursor + width * 0.5
            tallest = max(tallest, obj.dimensions.z)
        cursor += width * 1.15

    bpy.ops.mesh.primitive_plane_add(size=max(cursor, tallest) * 6.0, location=(cursor * 0.5, 0.0, 0.0))
    ground = bpy.context.active_object
    material = bpy.data.materials.new("Ground")
    material.diffuse_color = (0.18, 0.22, 0.12, 1.0)
    ground.data.materials.append(material)

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 4.0
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(50.0), 0.0, math.radians(35.0))
    scene.collection.objects.link(sun)

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1.0)
    scene.world = world

    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    span = max(cursor, tallest)
    target = Vector((cursor * 0.5, 0.0, tallest * 0.45))
    camera.location = target + Vector((0.0, -span * 1.5, tallest * 0.15))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.clip_end = span * 20.0
    scene.camera = camera

    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("rendered", out_path)


main()
