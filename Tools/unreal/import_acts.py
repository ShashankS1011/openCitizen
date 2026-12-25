"""Makes the everyday acts of Tools/qa/body/captured into clips: /Game/Animation/MetaHuman/Retargeted/Acts/MH_*.

Each one starts as a copy of the relaxed walk, which keeps every setting of a clip of ours (skeleton, root motion, compression); then all its joints
are written anew. Motion: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF
EIA-0196217." Free for all uses, changed: cleaned, cut, fitted to our skeleton. The clips go into the asset package, never into the repository.
The waits (MH_Wait_*) mostly from the 100STYLE dataset, Ian Mason, Sebastian Starke, Taku Komura, CC BY 4.0 (zenodo.org/records/8127870), changed likewise.

    import_acts.py                 everything in SourceAssets/captured/cmu/acts.json
    import_acts.py MH_Cup MH_Mop   only these
"""
import json
import os
import sys

import unreal

FROM = "/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk/MH_M_Relaxed_Walk_Loop_F"
INTO = "/Game/Animation/MetaHuman/Retargeted/Acts"
HAUL = (INTO + "/MH_Haul_Lift", INTO + "/MH_Haul_Walk")  # what SpaceFightFall.cpp asks for by name, out of haul.json
THROW = (INTO + "/MH_Throw_Over",)  # the same, out of throw.json
DATA = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceAssets/captured/cmu/acts.json")
LOCAL, WORLD = unreal.AnimPoseSpaces.LOCAL, unreal.AnimPoseSpaces.WORLD
LIB = unreal.AnimationLibrary


def pose(clip, time):
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.SOURCE)
    options.set_editor_property("should_retarget", False)
    return unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, time, options)


def bone(p, name, space=LOCAL):
    return unreal.AnimPoseExtensions.get_bone_pose(p, name, space)


def make(name, act):
    """act: fps, travel, pelvis (a place for every key), turns (bone: a turn for every key, or only one if it never moves)."""
    path = f"{INTO}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    clip = unreal.EditorAssetLibrary.duplicate_asset(FROM, path)
    if not clip:
        raise RuntimeError(f"no copy of {FROM}")
    start = pose(clip, 0.0)
    tracks = [str(t) for t in LIB.get_animation_track_names(clip)]
    kept = {t: bone(start, t) for t in tracks}
    missing = [b for b in act["turns"] if b not in kept]
    if missing:
        raise RuntimeError(f"{name}: no track for {missing}")
    keys = len(act["pelvis"])
    LIB.remove_all_animation_notify_tracks(clip)
    LIB.remove_all_animation_sync_markers(clip)
    LIB.remove_all_curve_data(clip)
    hand = clip.get_editor_property("controller")
    hand.open_bracket("An act somebody did", False)
    hand.set_frame_rate(unreal.FrameRate(act["fps"], 1), False)
    hand.set_number_of_frames(unreal.FrameNumber(keys - 1), False)
    one = unreal.Vector(1.0, 1.0, 1.0)
    for t in tracks:
        at, turn = kept[t].translation, kept[t].rotation
        places, turns = [at] * keys, [turn] * keys
        if t == "root":
            places = [unreal.Vector(at.x, act["travel"] * k / (keys - 1), at.z) for k in range(keys)]
            if act.get("root"):  # (not at one pace: a step within a throw)
                places = [unreal.Vector(at.x + x, y, at.z) for x, y in act["root"]]
        elif t == "pelvis":
            places = [unreal.Vector(*p) for p in act["pelvis"]]
        if t in act["turns"]:
            turns = [unreal.Quat(*q) for q in act["turns"][t]]
            if len(turns) == 1:
                turns *= keys
        if not hand.set_bone_track_keys(t, places, turns, [one] * keys, False):
            raise RuntimeError(f"{name}: {t} was not taken")
    hand.close_bracket(False)
    # What the clip shows now against what was meant.
    worst = 0.0
    for k in (0, keys // 3, keys - 1):
        p = pose(clip, k / act["fps"])
        for b, q in act["turns"].items():
            r = bone(p, b).rotation
            worst = max(worst, 1.0 - abs(sum(x * y for x, y in zip((r.x, r.y, r.z, r.w), q[k if len(q) > 1 else 0]))))
    length = clip.get_play_length()
    if worst > 1e-3 or abs(length - (keys - 1) / act["fps"]) > 0.02:
        raise RuntimeError(f"{name}: off by {worst:.5f}, {length:.3f} s long")
    unreal.EditorAssetLibrary.save_loaded_asset(clip)
    foot = bone(pose(clip, 0.0), "foot_l", WORLD).translation
    unreal.log(f"[acts] {name}: {keys} keys, {length:.2f} s, {act['travel']:.0f} cm, {len(tracks)} tracks, off by {worst:.6f}, left ankle {foot.x:.1f} {foot.y:.1f} {foot.z:.1f}")
    return clip


if __name__ == "__main__":
    only = sys.argv[1:]
    made = 0
    acts = json.load(open(DATA)) if os.path.exists(DATA) else {}
    # up and down a flight, and hauling somebody (Tools/qa/body/captured/stairs.py, haul.py)
    for more in (os.path.join(os.path.dirname(DATA), name) for name in ("stairs.json", "haul.json", "throw.json", "steps.json")):
        if os.path.exists(more):
            acts.update(json.load(open(more)))
    for title, data in acts.items():
        if not only or title in only:
            make(title, data)
            made += 1
            if made % 20 == 0:
                unreal.SystemLibrary.collect_garbage()  # (many at once have taken the editor down)
    # (Without them the game falls back to a computed haul and a shorter throw, and says so only in its log.)
    lost = [path for path in HAUL + THROW if (not only or path.rsplit("/", 1)[1] in only) and not unreal.EditorAssetLibrary.does_asset_exist(path)]
    if lost:
        raise RuntimeError(f"haul.json or throw.json did not bring {lost}")
    unreal.log("[acts] all made")
