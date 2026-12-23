"""Every plant, stone and tree of the planets, seen the way a player sees it: whole from eye height, and close, some 30 cm from its
surface. Writes <mesh>_whole.png and <mesh>_close.png to Saved/assetlook, and list.csv with size, triangles and materials.

Runs in an editor that draws (no -NullRHI). Changes and saves nothing. Skips what has been photographed already, so a run that was
cut short goes on where it stopped. -LookAt=<text>,<text> (optional): only assets whose path holds one of them."""
from pathlib import Path
import math
import re
import traceback

import unreal

OUT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "assetlook"
OUT.mkdir(parents=True, exist_ok=True)
HOMES = ("/Game/Planet/Bedrock", "/Game/Planet/Cliffs", "/Game/Planet/Cover", "/Game/Planet/Growth", "/Game/Planet/Trees",
         "/Game/Planet/Wild", "/Game/Planet/GrassPatches", "/Game/Art/Megascans", "/Game/Megascans", "/Game/BlackAlder")
OTHERS = ("Vesper", "Cinder", "Pelagos")  # (their turn comes later)
FRAMES, SETTLE = 36, 14
lib = unreal.EditorAssetLibrary
v, r = unreal.Vector, unreal.Rotator


def wanted():
    line = unreal.SystemLibrary.get_command_line()
    only = re.search(r"-LookAt=(\S+)", line)
    only = only.group(1).strip('"').split(",") if only else []
    found = []
    for home in HOMES:
        if not lib.does_directory_exist(home):
            continue
        patches = 0
        for path in sorted(lib.list_assets(home, True)):
            name = path.split("/")[-1].split(".")[0]
            if not name.startswith("SM_") or any(o in path for o in OTHERS) or (only and not any(o in path for o in only)):
                continue
            if home.endswith("GrassPatches"):
                patches += 1
                if patches % 6 != 1:  # (28 cuts of the same meadow)
                    continue
            if not (OUT / f"{name}_close.png").exists():
                found.append((name, path))
    return found


def scene():
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, v(0, 0, 5000), r(0, -40, 40))
    sun.light_component.set_editor_property("atmosphere_sun_light", True)
    sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actors.spawn_actor_from_class(unreal.SkyAtmosphere, v(0, 0, 0))
    sky = actors.spawn_actor_from_class(unreal.SkyLight, v(0, 0, 3000))
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky.light_component.set_editor_property("real_time_capture", True)
    floor = actors.spawn_actor_from_object(lib.load_asset("/Engine/BasicShapes/Cube"), v(0, 0, -50))
    floor.set_actor_scale3d(v(3000, 3000, 1))
    eye = actors.spawn_actor_from_class(unreal.SceneCapture2D, v(0, 0, 0))
    c = eye.capture_component2d
    target = unreal.RenderingLibrary.create_render_target2d(world, 960, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    for key, value in (("texture_target", target), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False),
                       ("capture_on_movement", False), ("always_persist_rendering_state", True), ("fov_angle", 50.0)):
        c.set_editor_property(key, value)
    return actors, world, eye, c, target


def shots(mesh):
    """Where to stand for the whole of it and for the close look: (name, eye, looked at)."""
    box = mesh.get_bounding_box()
    size = box.max - box.min
    tall, wide = max(1.0, size.z), max(1.0, size.x, size.y)
    back = 1.25 * max(tall * 1.35, wide) + 0.5 * wide
    eye = v(-0.8 * back, -0.6 * back, min(170.0, max(12.0, 1.6 * tall)))
    yield "whole", eye, v(0, 0, 0.45 * tall)
    # Close: 30 cm before the first thing met on the way to its middle; trees at the height of the eyes.
    aim = v(0, 0, min(150.0, 0.55 * tall))
    way = v(-0.8, -0.6, 0.28)
    start = aim + way * (0.75 * wide + 60.0)
    yield "close", start, aim


state = {"at": 0, "frame": 0, "one": None, "busy": False}


def stay():
    """The editor closes when a script given on the command line returns; the pictures need it to go on, frame by frame.
    (That it does not doze in the background is set on its command line.)"""
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)


def tick(_):
    if state["busy"]:  # (waiting for things to load runs the editor's tick again from inside)
        return
    state["busy"] = True
    try:
        actors, world, eye, c, target = state["set"]
        if state["at"] >= len(state["list"]):
            unreal.unregister_slate_post_tick_callback(handle)
            unreal.log("[assets] finished clean")
            unreal.SystemLibrary.quit_editor()
            return
        name, path = state["list"][state["at"]]
        if state["frame"] == 0:
            mesh = lib.load_asset(path)
            if not isinstance(mesh, unreal.StaticMesh):
                state["at"] += 1
                return
            box = mesh.get_bounding_box()
            state["one"] = actors.spawn_actor_from_object(mesh, v(0, 0, 0))
            state["one"].set_actor_location(v(-0.5 * (box.min.x + box.max.x), -0.5 * (box.min.y + box.max.y), -box.min.z), False, True)
            state["shots"] = list(shots(mesh))
            size = box.max - box.min
            looks = ";".join(m.material_interface.get_name() if m.material_interface else "none" for m in mesh.static_materials)
            with open(OUT / "list.csv", "a", encoding="utf-8") as f:
                f.write(f"{name},{path},{size.x / 100:.2f},{size.y / 100:.2f},{size.z / 100:.2f},{mesh.get_num_triangles(0)},{looks}\n")
        which, near = divmod(state["frame"], FRAMES)
        shot, at, look = state["shots"][which]
        if near == 0:
            if shot == "close":
                hit = unreal.SystemLibrary.line_trace_single(world, at, look, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
                if hit:
                    met = hit.to_tuple()[4]
                    way = at - look
                    long = math.sqrt(way.x ** 2 + way.y ** 2 + way.z ** 2)
                    at = met + way * (30.0 / max(1.0, long))
            eye.set_actor_location_and_rotation(at, unreal.MathLibrary.find_look_at_rotation(at, look), False, True)
        if near % SETTLE == 0:
            unreal.AutomationLibrary.finish_loading_before_screenshot()
        c.capture_scene()
        state["frame"] += 1
        if near == FRAMES - 1:
            unreal.RenderingLibrary.export_render_target(world, target, str(OUT), f"{name}_{shot}.png")
            if which + 1 == len(state["shots"]):
                state["one"].destroy_actor()
                state["at"] += 1
                state["frame"] = 0
                if state["at"] % 20 == 0:
                    unreal.log(f"[assets] {state['at']} of {len(state['list'])}")
                    unreal.SystemLibrary.collect_garbage()
    except BaseException:
        # One bad asset does not end the round.
        unreal.log_error(f"[assets] {state['list'][state['at']][0]} FAILED " + traceback.format_exc())
        if state["one"]:
            state["one"].destroy_actor()
        state["at"] += 1
        state["frame"] = 0
    finally:
        state["busy"] = False


try:
    state["list"] = wanted()
    state["set"] = scene()
    unreal.log(f"[assets] {len(state['list'])} to look at")
    stay()
    handle = unreal.register_slate_post_tick_callback(tick)
except BaseException:
    unreal.log_error("[assets] FAILED " + traceback.format_exc())
    unreal.SystemLibrary.quit_editor()
