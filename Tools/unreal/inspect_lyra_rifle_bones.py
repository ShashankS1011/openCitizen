#!/usr/bin/env python3
"""Inspect exact Lyra & retargeted MetaHuman rifle/pistol bone transforms in UE 5.8."""
import json
import unreal

def vec3(v):
    return [round(float(v.x), 3), round(float(v.y), 3), round(float(v.z), 3)]

def rot3(r):
    return [round(float(r.pitch), 2), round(float(r.yaw), 2), round(float(r.roll), 2)]

def main():
    body_path = "/Game/MetaHumans/MHC_guard/Body/SKM_MHC_guard_BodyMesh"
    manny_path = "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny"

    # Print sockets on SKM_Manny and MetaHuman body
    for p in [manny_path, body_path]:
        sm = unreal.load_asset(p)
        if not sm:
            print("MISSING:", p)
            continue
        for s_name in ["weapon_r", "weapon_l", "HandGrip_R", "HandGrip_L", "hand_r", "hand_l"]:
            sock = sm.find_socket(s_name)
            if sock:
                print(f"SOCKET[{p}] {s_name}: bone={sock.bone_name} loc={vec3(sock.relative_location)} rot={rot3(sock.relative_rotation)}")

    # Compute exact component-space bone transforms via AnimationLibrary.get_bone_pose_for_frame + parent chain!
    def eval_clip(mesh_path, clip_path, frame=0):
        sm = unreal.load_asset(mesh_path)
        seq = unreal.load_asset(clip_path)
        if not sm or not seq:
            print("SKIP:", mesh_path, clip_path, bool(sm), bool(seq))
            return None

        # Spawn temp SkeletalMeshComponent just to read exact bone names & parent indices cleanly
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, 0))
        comp = actor.skeletal_mesh_component
        comp.set_skeletal_mesh_asset(sm)

        num_bones = comp.get_num_bones()
        bone_names = [str(comp.get_bone_name(i)) for i in range(num_bones)]
        parent_map = {}
        for b in bone_names:
            p_name = str(comp.get_parent_bone(b))
            parent_map[b] = None if (p_name == "None" or p_name == "" or p_name == b) else p_name

        # Get local bone pose at `frame` from AnimSequence (or reference pose if not animated)
        local_xf = {}
        try:
            xfs = unreal.AnimationLibrary.get_bone_poses_for_frame(seq, bone_names, frame, False)
            for b, xf in zip(bone_names, xfs):
                local_xf[b] = xf
        except Exception as e:
            print("WARN get_bone_poses_for_frame:", e)
            for b in bone_names:
                try:
                    local_xf[b] = unreal.AnimationLibrary.get_bone_pose_for_frame(seq, b, frame, False)
                except Exception:
                    local_xf[b] = unreal.Transform()

        # Forward kinematics: comp_xf[b] = local_xf[b] * comp_xf[parent[b]]
        comp_xf = {}
        def get_comp(b):
            if b in comp_xf:
                return comp_xf[b]
            p = parent_map.get(b)
            if p is None or p not in local_xf:
                comp_xf[b] = local_xf[b]
            else:
                comp_xf[b] = local_xf[b] * get_comp(p)
            return comp_xf[b]

        for b in bone_names:
            get_comp(b)

        actor.destroy_actor()

        target_bones = [
            "pelvis", "spine_03", "spine_05", "head",
            "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
            "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
            "ik_hand_root", "ik_hand_gun", "ik_hand_r", "ik_hand_l", "weapon_r",
        ]
        res = {"mesh": mesh_path, "clip": clip_path, "bones": {}}
        for b in target_bones:
            if b in comp_xf:
                xf = comp_xf[b]
                res["bones"][b] = {"loc": vec3(xf.translation), "rot": rot3(xf.rotation.rotator())}

        if "hand_r" in comp_xf and "hand_l" in comp_xf:
            hr = comp_xf["hand_r"]
            hl = comp_xf["hand_l"]
            hl_in_hr = hl.make_relative(hr)
            res["hand_l_in_hand_r"] = {"loc": vec3(hl_in_hr.translation), "rot": rot3(hl_in_hr.rotation.rotator())}

            grip_r_local = unreal.Transform(unreal.Vector(-7.012, 2.049, 0.0), unreal.Rotator(0.0, 90.0, 0.0))
            grip_l_local = unreal.Transform(unreal.Vector(7.521, -2.529, 0.0), unreal.Rotator(0.0, 90.0, 180.0))
            grip_r_comp = grip_r_local * hr
            grip_l_comp = grip_l_local * hl
            res["palm_r_comp"] = {"loc": vec3(grip_r_comp.translation), "rot": rot3(grip_r_comp.rotation.rotator())}
            res["palm_l_comp"] = {"loc": vec3(grip_l_comp.translation), "rot": rot3(grip_l_comp.rotation.rotator())}
            gl_in_gr = grip_l_comp.make_relative(grip_r_comp)
            res["palm_l_in_palm_r"] = {"loc": vec3(gl_in_gr.translation), "rot": rot3(gl_in_gr.rotation.rotator())}

            rifle_in_grip_r = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(0.0, 90.0, 0.0))
            rifle_comp = rifle_in_grip_r * grip_r_comp
            res["cur_rifle_comp"] = {"loc": vec3(rifle_comp.translation), "rot": rot3(rifle_comp.rotation.rotator())}
            pl_in_r = grip_l_comp.make_relative(rifle_comp)
            hl_in_r = hl.make_relative(rifle_comp)
            res["palm_l_in_cur_rifle"] = {"loc": vec3(pl_in_r.translation), "rot": rot3(pl_in_r.rotation.rotator())}
            res["hand_l_in_cur_rifle"] = {"loc": vec3(hl_in_r.translation), "rot": rot3(hl_in_r.rotation.rotator())}

            if "upperarm_r" in comp_xf:
                res["upperarm_r_in_cur_rifle"] = {"loc": vec3(comp_xf["upperarm_r"].make_relative(rifle_comp).translation)}
            if "clavicle_r" in comp_xf:
                res["clavicle_r_in_cur_rifle"] = {"loc": vec3(comp_xf["clavicle_r"].make_relative(rifle_comp).translation)}
            if "head" in comp_xf:
                res["head_in_cur_rifle"] = {"loc": vec3(comp_xf["head"].make_relative(rifle_comp).translation)}
            if "weapon_r" in comp_xf:
                wr = comp_xf["weapon_r"]
                wr_in_hr = wr.make_relative(hr)
                wr_in_gr = wr.make_relative(grip_r_comp)
                hl_in_wr = hl.make_relative(wr)
                pl_in_wr = grip_l_comp.make_relative(wr)
                res["weapon_r_in_hand_r"] = {"loc": vec3(wr_in_hr.translation), "rot": rot3(wr_in_hr.rotation.rotator())}
                res["weapon_r_in_palm_r"] = {"loc": vec3(wr_in_gr.translation), "rot": rot3(wr_in_gr.rotation.rotator())}
                res["hand_l_in_weapon_r"] = {"loc": vec3(hl_in_wr.translation), "rot": rot3(hl_in_wr.rotation.rotator())}
                res["palm_l_in_weapon_r"] = {"loc": vec3(pl_in_wr.translation), "rot": rot3(pl_in_wr.rotation.rotator())}
        return res

    pairs = [
        (body_path, "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Idle_ADS"),
        (body_path, "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Idle_Hipfire"),
        (body_path, "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jog_Fwd"),
        (body_path, "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Idle_ADS"),
        (body_path, "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Pistol_Idle_Hipfire"),
        (manny_path, "/Game/Animation/GASP/RawClips/Combat/Rifle/MM_Rifle_Idle_ADS"),
        (manny_path, "/Game/Animation/GASP/RawClips/Combat/Rifle/MM_Rifle_Idle_Hipfire"),
    ]
    print("EVAL_RESULTS_BEGIN")
    for mp, cp in pairs:
        r = eval_clip(mp, cp, frame=0)
        if not r:
            continue
        print("CLIP:", r["clip"])
        for k, v in r.items():
            if k not in ("mesh", "clip", "bones"):
                print(f"  {k}: {json.dumps(v)}")
        for bk in ("pelvis", "spine_03", "clavicle_r", "upperarm_r", "hand_r", "hand_l", "ik_hand_gun", "ik_hand_l", "weapon_r"):
            if bk in r["bones"]:
                print(f"  bone[{bk}]: {json.dumps(r['bones'][bk])}")
    print("EVAL_RESULTS_END")

if __name__ == "__main__":
    main()
