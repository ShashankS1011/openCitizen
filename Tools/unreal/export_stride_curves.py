"""Sample root-relative foot tracks from the installed retargeted gait library.

Run via -ExecutePythonScript on the authoritative editor machine. The transient
joint data under Saved is for tuning. It is not runtime content.
"""
import json
from pathlib import Path
import re
import unreal


FOLDER = "/Game/Animation/MetaHuman"
GAIT = re.compile(
    r"MH_M_(Neutral|Relaxed)_(Walk|Run|Crouch|Sprint)_Loop_[FBLR]{1,2}(_offset)?|"
    r"MH_M_(Neutral|Relaxed)_(Stand|Crouch)_Idle_Loop|"
    r"MH_M[FM]_(Unarmed|Pistol|Rifle)_(Crouch_)?((Walk|Jog)_(Fwd|Bwd|Right|Left)|Idle|Entry|Exit)|"
    r"MH_M[FM]_(Pistol|Rifle)_Idle_(ADS|Hipfire)|"
    r"MH_M_(Neutral|Relaxed)_Sprint_Loop")
BONES = ("root", "pelvis", "ball_l", "foot_l", "ball_r", "foot_r")
SAMPLES = 60


def sample(sequence, options):
    ext = unreal.AnimPoseExtensions
    duration = sequence.get_play_length()
    track = []
    for i in range(SAMPLES + 1):
        pose = ext.get_anim_pose_at_time(sequence, duration * i / SAMPLES, options)
        row = []
        for bone in BONES:
            t = ext.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD)
            v = t.translation
            row.extend(round(x, 3) for x in (v.x, v.y, v.z))
        track.append(row)
    return {"duration": duration, "bones": BONES, "track": track}


def main():
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("extract_root_motion", True)
    options.set_editor_property("incorporate_root_motion_into_pose", False)
    options.set_editor_property("evaluate_curves", False)
    data = {}
    for path in sorted(unreal.EditorAssetLibrary.list_assets(FOLDER, recursive=True)):
        name = str(path).rsplit(".", 1)[-1]
        if not GAIT.fullmatch(name):
            continue
        seq = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(seq, unreal.AnimSequence):
            continue
        data[name] = sample(seq, options)
        if len(data) % 16 == 1:
            unreal.log(f"[Stride] {len(data)} {name}")
    if not data:
        raise RuntimeError("No locomotion clips in " + FOLDER)
    out = Path(unreal.Paths.project_saved_dir()) / "Review" / "stride_curves.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":")))
    unreal.log(f"[Stride] Sampled {len(data)} retargeted clips at {out}")


if __name__ == "__main__":
    main()
