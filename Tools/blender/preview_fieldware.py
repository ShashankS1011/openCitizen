"""Preview the actual glTF meshes and decoded UV palette with Cycles CPU."""
from pathlib import Path
from math import pi
import json
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
folder = root / "SourceAssets/generated/fieldware"
spec = json.loads((folder / "manifest.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 18
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1220
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Gallery")
scene.world.color = (.152,.163,.195)


def material(key, hex, rough, metal, light):
    m = bpy.data.materials.new(name=key)
    m.use_nodes = True
    rgba = tuple((x/255.)**2.2 for x in bytes.fromhex(hex)) + (1.,)
    shader = m.node_tree.nodes.get("Principled BSDF")
    for name,v in (("Base Color",rgba), ("Roughness",rough), ("Metallic",metal),
                   ("Emission Color",rgba), ("Emission Strength",light)):
        shader.inputs[name].default_value = v
    return m


def look_at(o, p):
    o.rotation_euler = (Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()


palette = [material(k,*v) for k,v in spec["surfaces"].items()]
# x, y and turn around vertical, in metres and degrees
layout = {
    "coffee_cup": (-.205,.17,-15), "tea_cup": (-.010,.182,10), "spice_tea_cup": (.133,.15,-12),
    "tin_mug": (.29,.162,4), "cocktail_glass": (.495,.14,-32), "noodle_bowl": (.087,-.035,-22),
    "serving_cloth": (-.185,.159,-5), "datapad": (-.445,.080,-11), "clipboard": (.382,-.071,2),
    "scanner": (-.204,-.080,9), "wrench_tool": (.02,-.244,1)
}
for rec in spec["items"]:
    tag = rec["item"][6:]
    bpy.ops.import_scene.gltf(filepath=str(folder / (rec["item"]+".glb")))
    obj = next(x for x in bpy.context.selected_objects if x.type=="MESH")
    mesh = obj.data
    mesh.materials.clear()
    for m in palette:
        mesh.materials.append(m)
    uv = mesh.uv_layers.active
    for poly in mesh.polygons:
        poly.material_index = int(uv.data[poly.loop_start].uv.x*32.)
        poly.use_smooth = True
    x,y,yaw = layout[tag]
    z = -rec["bottom_mm"]*.001
    if tag=="coffee_cup":
        z += .02936
    obj.rotation_mode="XYZ"
    if tag=="datapad":
        z = .013
        obj.rotation_euler.y = pi
    obj.rotation_euler.z = yaw*pi/180.
    obj.location = x,y,z

bpy.ops.mesh.primitive_cube_add(location=(0,0,-.025))
obj=bpy.context.active_object
obj.scale=(2.,2.,.025)
obj.data.materials.append(material("Counter","424749",.56,.07,0.))
for point,colour,power,size in [
    ((-.48,-.4,1.2),(1.,.92,.8),30,.83),
    ((.35,.6,.82),(.63,.81,1.),21,.52),
    ((.6,-.6,.45),(.95,.76,.55),8,.39)
]:
    bpy.ops.object.light_add(type="AREA",location=point)
    light=bpy.context.active_object
    light.data.energy=power
    light.data.color=colour
    light.data.size=size
    look_at(light,(0,0,0))
bpy.ops.object.camera_add(location=(.28,-1.43,1.30))
cam = scene.camera = bpy.context.active_object
look_at(cam,(.0,.0,.064))
cam.data.lens = 51
cam.data.clip_start=.01
scene.render.filepath = str(root / "Saved/Review/fieldware.png")
bpy.ops.render.render(write_still=True)
