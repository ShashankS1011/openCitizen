"""One look at a spruce and an oak of the coming tree import, before hours go into all of them: builds the two in the folder that
is never cooked, stands them in daylight and writes pictures near, middle and far to Saved/treelook.

Runs in an editor that draws (no -NullRHI), with r.Nanite.AllowAssemblies and AllowVoxels. Pictures need frames, so the work is
done from the editor's tick. The caller removes /Game/Megaplant_Library/Trial from disk afterwards."""
from pathlib import Path
import runpy
import sys
import traceback

import unreal

HERE = str(Path(__file__).resolve().parent)
OUT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "treelook"
OUT.mkdir(parents=True, exist_ok=True)
TREES = ("SM_Tree_Norway_Spruce_01_C", "SM_Tree_English_Oak_Forest_01_B", "SM_Tree_Norway_Spruce_01_C_thin")
lib = unreal.EditorAssetLibrary


def scene():
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    v, r = unreal.Vector, unreal.Rotator
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, v(0, 0, 5000), r(0, -42, 35))
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actors.spawn_actor_from_class(unreal.SkyAtmosphere, v(0, 0, 0))
    sky = actors.spawn_actor_from_class(unreal.SkyLight, v(0, 0, 3000))
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.light_component.set_editor_property("real_time_capture", True)
    floor = actors.spawn_actor_from_object(lib.load_asset("/Engine/BasicShapes/Cube"), v(0, 0, -50))
    floor.set_actor_scale3d(v(4000, 4000, 1))
    tall = {}
    for t, name in enumerate(TREES):
        mesh = lib.load_asset("/Game/Megaplant_Library/Trial/" + name)
        tall[name] = mesh.get_bounding_box().max.z
        for k, (x, y) in enumerate(((0, 0), (1300, 900), (1700, -1000), (2900, 200), (3300, 1700), (4200, -900))):
            one = actors.spawn_actor_from_object(mesh, v(x, y + t * 60000, 0), r(0, 0, 57 * k))
            one.set_actor_scale3d(v(1, 1, 1) * (1.0 - 0.06 * k))
    eye = actors.spawn_actor_from_class(unreal.SceneCapture2D, v(0, 0, 0))
    c = eye.capture_component2d
    target = unreal.RenderingLibrary.create_render_target2d(world, 1600, 1000, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    c.set_editor_property("texture_target", target)
    c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property("capture_every_frame", False)
    c.set_editor_property("capture_on_movement", False)
    c.set_editor_property("always_persist_rendering_state", True)
    c.set_editor_property("fov_angle", 55.0)
    return world, eye, c, target, tall


state = {"at": -1, "frame": 0, "busy": False}


def stay():
    """The editor closes when a script given on the command line returns; the pictures need it to go on, frame by frame.
    (That it does not doze in the background is set on its command line.)"""
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)


def shots(tall):
    for t, name in enumerate(TREES):
        y, h = t * 60000.0, tall[name]
        for view, back, up, look in (("near", 1.15 * h, 170.0, 0.45 * h), ("leaves", 520.0, 300.0, 380.0), ("100m", 10000.0, 170.0, 0.4 * h), ("600m", 60000.0, 900.0, 0.4 * h)):
            yield f"{name}_{view}", unreal.Vector(-back, y - 0.25 * back, up), unreal.Vector(0, y, look)


def tick(_):
    if state["busy"]:  # (waiting for things to load runs the editor's tick again from inside)
        return
    state["busy"] = True
    try:
        if state["at"] < 0:
            state["set"] = scene()
            state["list"] = list(shots(state["set"][4]))
            state["at"] = 0
            unreal.log("[look] the scene stands")
            return
        world, eye, c, target, _tall = state["set"]
        if state["at"] >= len(state["list"]):
            unreal.unregister_slate_post_tick_callback(handle)
            unreal.log("[look] finished clean")
            unreal.SystemLibrary.quit_editor()
            return
        name, at, look = state["list"][state["at"]]
        if state["frame"] == 0:
            c.set_editor_property("fov_angle", 12.0 if name.endswith("600m") else 30.0 if name.endswith("100m") else 55.0)
            eye.set_actor_location_and_rotation(at, unreal.MathLibrary.find_look_at_rotation(at, look), False, True)
        if state["frame"] % 40 == 0:
            unreal.AutomationLibrary.finish_loading_before_screenshot()
        c.capture_scene()
        state["frame"] += 1
        if state["frame"] >= 160:  # (light, exposure and Nanite's pages have settled by then)
            unreal.RenderingLibrary.export_render_target(world, target, str(OUT), name + ".png")
            unreal.log("[look] " + name)
            state["at"] += 1
            state["frame"] = 0
    except BaseException:
        unreal.unregister_slate_post_tick_callback(handle)
        unreal.log_error("[look] FAILED " + traceback.format_exc())
        unreal.SystemLibrary.quit_editor()
    finally:
        state["busy"] = False


sys.path.insert(0, HERE)
sys.argv = [HERE + "/import_country_trees.py", "--proof", "--keep"]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
    stay()
    handle = unreal.register_slate_post_tick_callback(tick)
except BaseException:
    unreal.log_error("[look] FAILED " + traceback.format_exc())
    unreal.SystemLibrary.quit_editor()
