"""A smooth sphere of radius 1 m with latitude/longitude UVs, for the sun and the dome of stars.
(The engine's own sphere shows its facets when it fills the view.)

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_sphere.py -- SourceAssets/generated/space/sphere.glb
"""
import os
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=1.0)
sphere = bpy.context.active_object
bpy.ops.object.shade_smooth()
sphere.name = "sphere"
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_apply=True)
print("SPHERE", len(sphere.data.polygons), "faces")
