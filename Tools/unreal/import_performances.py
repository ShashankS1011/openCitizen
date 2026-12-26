"""Takes the performances that come with the engine's MetaHuman plugin (MetaHumanCharacter/Content/Optional/Animation/TemplateAnimations): a stand of
45 seconds, filmed with body and face together, and ten emotions.

Epic Games content, under the Unreal Engine End User Licence Agreement: it may be used in our game and is shipped in it, cooked. It must never be put
into the public repository, neither as an asset nor as numbers. Copies: /Game/Animation/MetaHuman/Retargeted/Acts/MH_Own_Idle (body, on our skeleton,
our leg length) and MH_Own_Idle_Face (the face as it is). What Tools/qa/body reads to look at them goes to Saved/captured/epic (never copied elsewhere).
"""
import json
import os

import unreal

from import_acts import INTO, LIB, LOCAL, bone, make, pose

HOME = "/MetaHumanCharacter/Optional/Animation/TemplateAnimations"
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved/captured/epic")
OURS = f"/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk/MH_M_Relaxed_Walk_Loop_F"


def found(part, folder):
    names = [str(n).split(".")[0] for n in unreal.EditorAssetLibrary.list_assets(f"{HOME}/{folder}", recursive=True)]
    hit = [n for n in names if part in n.rsplit("/", 1)[1]]
    if not hit:
        raise RuntimeError(f"nothing like {part} in {folder}: {names[:4]}")
    return unreal.load_asset(hit[0])


def body(clip, fps, bones):
    long, keys = clip.get_play_length(), 0
    keys = int(long * fps) + 1
    act = {"fps": fps, "travel": 0.0, "pelvis": [], "turns": {b: [] for b in bones}}
    for k in range(keys):
        p = pose(clip, min(k / fps, long))
        at = bone(p, "pelvis").translation
        act["pelvis"].append([round(at.x, 3), round(at.y, 3), round(at.z, 3)])
        for b in bones:
            r = bone(p, b).rotation
            act["turns"][b].append([round(r.x, 5), round(r.y, 5), round(r.z, 5), round(r.w, 5)])
    return act


def face(clip, fps):
    """Every curve that does anything, so many times a second."""
    long, o = clip.get_play_length(), {}
    for name in LIB.get_animation_curve_names(clip, unreal.RawCurveTrackTypes.RCT_FLOAT):
        times, values = LIB.get_float_keys(clip, name)
        if not values or max(values) - min(values) < 0.004:
            if values and abs(values[0]) > 0.004:
                o[str(name)] = [round(values[0], 4)]
            continue
        row, i = [], 0
        for k in range(int(long * fps) + 1):
            t = k / fps
            while i + 1 < len(times) and times[i + 1] <= t:
                i += 1
            if i + 1 < len(times):
                u = max(0.0, (t - times[i]) / max(times[i + 1] - times[i], 1e-6))
                row.append(round(values[i] * (1 - u) + values[i + 1] * u, 4))
            else:
                row.append(round(values[-1], 4))
        o[str(name)] = row
    return {"fps": fps, "sec": long, "curves": o}


ours = unreal.load_asset(OURS)
start = pose(ours, 0.0)
bones = [str(t) for t in LIB.get_animation_track_names(ours) if str(t) != "root"]
os.makedirs(OUT, exist_ok=True)
body_clip, face_clip = found("_b_idle", "Technical_Loops/Idle"), found("_f_idle", "Technical_Loops/Idle")
unreal.log(f"[performances] {body_clip.get_path_name()} {body_clip.get_play_length():.2f} s, {len(LIB.get_animation_track_names(body_clip))} tracks; {face_clip.get_path_name()} {face_clip.get_play_length():.2f} s")
theirs = {str(t) for t in LIB.get_animation_track_names(body_clip)}
shared = [b for b in bones if b in theirs]
act = body(body_clip, 30, shared)
json.dump({"body": act, "root": [getattr(bone(pose(body_clip, 0.0), "root").rotation, x) for x in "xyzw"]}, open(f"{OUT}/idle_body.json", "w"))
json.dump(face(face_clip, 30), open(f"{OUT}/idle_face.json", "w"))
# (The bones ours has and theirs does not keep the pose of the copy.)
make("MH_Own_Idle", act)
path = f"{INTO}/MH_Own_Idle_Face"
if unreal.EditorAssetLibrary.does_asset_exist(path):
    unreal.EditorAssetLibrary.delete_asset(path)
copy = unreal.EditorAssetLibrary.duplicate_asset(face_clip.get_path_name().split(".")[0], path)
if not copy:
    raise RuntimeError("the face was not copied")
unreal.EditorAssetLibrary.save_loaded_asset(copy)
# The ten emotions, only to look at for now: which seconds of them would do as short reactions.
for mood in ("AngerA", "AngerB", "FearA", "FearB", "HappyA", "HappyB", "SadA", "SadB", "SurpriseA", "SurpriseB"):
    try:
        b, f = found("_b_", f"Expression_Loops/{mood}"), found("_f_facial", f"Expression_Loops/{mood}")
        json.dump({"body": body(b, 15, shared), "face": face(f, 15)}, open(f"{OUT}/{mood}.json", "w"))
    except Exception as problem:  # (they are extra)
        unreal.log_warning(f"[performances] {mood}: {problem}")
unreal.log("[performances] all taken")
