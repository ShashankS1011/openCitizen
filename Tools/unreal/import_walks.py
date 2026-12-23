"""Makes the walks of Tools/qa/body/walks.py into clips: /Game/Animation/MetaHuman/Retargeted/Locomotion/Manners/MH_Walk_*_Loop_F.

Each one starts as a copy of the relaxed loop, which keeps every setting of a walk of ours (skeleton, root motion, compression); then all its joints are
written anew. Motion: The 100STYLE Dataset - Ian Mason (Ian Mason, Sebastian Starke, Taku Komura), CC BY 4.0, changed: fitted to our skeleton.
"""
import json
import os

import unreal

FROM = "/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk/MH_M_Relaxed_Walk_Loop_F"
INTO = "/Game/Animation/MetaHuman/Retargeted/Locomotion/Manners"
DATA = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceAssets/captured/100style/walks.json")
LOCAL, WORLD = unreal.AnimPoseSpaces.LOCAL, unreal.AnimPoseSpaces.WORLD
LIB = unreal.AnimationLibrary


def pose(clip, time):
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.SOURCE)
    options.set_editor_property("should_retarget", False)
    return unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, time, options)


def bone(p, name, space=LOCAL):
    return unreal.AnimPoseExtensions.get_bone_pose(p, name, space)


def make(name, walk):
    path = f"{INTO}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    clip = unreal.EditorAssetLibrary.duplicate_asset(FROM, path)
    if not clip:
        raise RuntimeError(f"no copy of {FROM}")
    start = pose(clip, 0.0)
    tracks = [str(t) for t in LIB.get_animation_track_names(clip)]
    kept = {t: bone(start, t) for t in tracks}
    missing = [b for b in walk["turns"] if b not in kept]
    if missing:
        raise RuntimeError(f"{name}: no track for {missing}")
    keys = len(walk["pelvis"])
    LIB.remove_all_animation_notify_tracks(clip)
    LIB.remove_all_animation_sync_markers(clip)
    LIB.remove_all_curve_data(clip)
    hand = clip.get_editor_property("controller")
    hand.open_bracket("A walk of their own", False)
    hand.set_frame_rate(unreal.FrameRate(walk["fps"], 1), False)
    hand.set_number_of_frames(unreal.FrameNumber(keys - 1), False)
    one = unreal.Vector(1.0, 1.0, 1.0)
    for t in tracks:
        at, turn = kept[t].translation, kept[t].rotation
        places, turns = [at] * keys, [turn] * keys
        if t == "root":
            places = [unreal.Vector(at.x, walk["travel"] * k / (keys - 1), at.z) for k in range(keys)]
        elif t == "pelvis":
            places = [unreal.Vector(*p) for p in walk["pelvis"]]
        if t in walk["turns"]:
            turns = [unreal.Quat(*q) for q in walk["turns"][t]]
        if not hand.set_bone_track_keys(t, places, turns, [one] * keys, False):
            raise RuntimeError(f"{name}: {t} was not taken")
    hand.close_bracket(False)
    # What the clip shows now against what was meant.
    worst = 0.0
    for k in (0, keys // 3, keys - 1):
        p = pose(clip, k / walk["fps"])
        for b, q in walk["turns"].items():
            r = bone(p, b).rotation
            worst = max(worst, 1.0 - abs(sum(x * y for x, y in zip((r.x, r.y, r.z, r.w), q[k]))))
    length = clip.get_play_length()
    if worst > 1e-3 or abs(length - (keys - 1) / walk["fps"]) > 0.02:
        raise RuntimeError(f"{name}: off by {worst:.5f}, {length:.3f} s long")
    unreal.EditorAssetLibrary.save_loaded_asset(clip)
    foot = bone(pose(clip, 0.0), "foot_l", WORLD).translation
    unreal.log(f"[walks] {name}: {keys} keys, {length:.2f} s, {walk['travel']:.0f} cm, {len(tracks)} tracks, off by {worst:.6f}, left ankle {foot.x:.1f} {foot.y:.1f} {foot.z:.1f}")


for title, data in json.load(open(DATA)).items():
    make(title, data)
unreal.log("[walks] all made")
