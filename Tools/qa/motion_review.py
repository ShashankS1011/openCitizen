#!/usr/bin/env python3
"""Summarise live player joint tracks and make an optional pose contact sheet.

Capture with auto_qa_runner.py --suite movement --extra-arg=-PoseFrames=10.
For launch, brake and stair tests use --suite pilot_stride,pilot_stairs
--extra-arg=-MeridianNext. Compare against --extra-arg=-LegacyPlayerMotion.
Use #86,87 for low swing interruptions and #232 for the walk-to-jog transition.
Compare -PriorSideCamera to test one-frame lag on the motion review rail.
For an independent stationary profile use -FixedSideCamera with #86,68,69,232,233.
Compare -PriorFootContact and -PriorGaitBlend separately.
Use --extra-arg=-LegacyFooting to isolate changes to stair contacts and seam recovery.
Use --extra-arg=-LegacyBraking or --extra-arg=-LegacyHandSwing to isolate
foot recovery at a stop or extension of the moving pilot's fingers.
For public benches use --suite pilot_bench, comparing with --extra-arg=-LegacyBenchFeet.
For first-person crouch and descent stills add --extra-arg=-PilotGlances
to a separate visual run. This adds a downward look on the upper flight.
For manual crouch entry and rise in #235 use --extra-arg=-LegacyPilotCrouch
as the control. Compare posture_transfers as well as planted contacts.
For residents use --suite resident_stride,resident_attention with
--extra-arg=-MeridianNext. Use -LegacyResidentStride or -LegacyResidentAttention
for a control and -ResidentStills for mid-action review photos. Use
-UniformResidentWalk to isolate starting foot, stride length and cadence.
For the west road junction use --suite resident_corners and compare with
-LegacyWalkTurns. This leaves route choice and pedestrian avoidance unchanged.
For spoken replies use --suite replies with and without -LegacyReplyArms.
Check visible_s alongside each recorded stroke, especially near interruptions.
For eye contact add --extra-arg=-GazeReview. Compare the same dialogue with
-LegacyEyeContact or use -NoPupilAlignment to isolate reference-pose offsets.
Use -PriorReplyFaces for the earlier brow, cheek and smile response. The
gaze report measures joint directions and distances in the evaluated rig.
For input and interaction coverage run --suite controller, including a
mid-gesture replay, transcript navigation and switching port tabs.
Omit PoseFrames for the timing run. The floor detector uses the low envelope
of each toe independently, so two body proportions can be compared directly.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
from statistics import median


def percentile(seq, fraction):
    values = sorted(seq)
    if not values:
        return None
    at = (len(values) - 1) * fraction
    i = math.floor(at)
    return round(values[i] + (values[math.ceil(at)] - values[i])*(at-i), 3)


def point(row, key):
    return (float(row[key+"_x"]), float(row[key+"_y"]), float(row[key+"_z"]))


def pose_time(row):
    # The recorded skeleton still reflects the previous command. Subtract
    # the pending frame duration when reading older AutoQA exports.
    if row.get("pose_time") not in (None, ""):
        return float(row["pose_time"])
    return float(row["time"]) - float(row["dt"])


def foot_contacts(rows, name, relative=False):
    key = "floor_" + name[-1]

    def height(r):
        if not relative:
            return point(r, name)[2]
        if r.get(key) in (None, ""):
            return None
        return point(r, name)[2] - float(r[key])

    stance = [height(r) for r in rows if int(r["grounded"]) and height(r) is not None]
    floor = percentile(stance, .07)
    if floor is None:
        return {}
    spans, path, speeds = [], [], []
    start = None
    previous = None
    travel = 0.
    for row in rows + [None]:
        if row:
            toe = point(row, name)
            t = pose_time(row)
            dt = t - previous[0] if previous is not None else 0.
        # Test stance by height alone. Rejecting large horizontal motion
        # would hide precisely the slipping this report is meant to show.
        if not row or not int(row["grounded"]) or height(row) is None or height(row) > floor + 2.8 or not 0. <= dt <= .105:
            if start and previous[0]-start[0] > .085:
                spans.append(math.dist(previous[1], start[1]))
                path.append(travel)
            start = previous = None
            travel = 0.
            continue
        now = (t, toe[:2])
        if start is None:
            start = now
        if previous and t > previous[0]:
            delta = math.dist(previous[1], now[1])
            travel += delta
            speeds.append(delta/(t-previous[0]))
        previous = now
    return {"floor_cm": floor, "stance_intervals": len(path),
            "ground_samples": len(stance), "low_cm_p01": percentile(stance, .01),
            "stance_speed_cm_s_p50": percentile(speeds, .50),
            "stance_speed_cm_s_p90": percentile(speeds, .90),
            "slip_cm_p50": percentile(spans, .50), "slip_cm_max": percentile(spans, 1.),
            "path_cm_max": percentile(path, 1.)}


def swing_interruptions(rows):
    """Locate isolated pauses in a moving foot, independent of frame duration.

    Require a stable capsule velocity and two quick, aligned steps of the
    same toe on either side. A normal reversal, a pressure change at a
    landing or a frame held during acceleration should not count here.
    """
    result = []
    for i,(a,b,c,d) in enumerate(zip(rows,rows[1:],rows[2:],rows[3:]), 2):
        group = (a,b,c,d)
        if not all(int(row["grounded"]) and row["sequence"] == b["sequence"] for row in group):
            continue
        steps = [pose_time(v)-pose_time(u) for u,v in zip(group,group[1:])]
        if min(steps) <= .001 or max(steps) > .065:
            continue

        def velocity(key):
            pts = [point(row,key)[:2] for row in group]
            return [tuple((j-k)/dt for j,k in zip(y,x)) for x,y,dt in zip(pts,pts[1:],steps)]

        def dot(x,y):
            return x[0]*y[0]+x[1]*y[1]

        root = velocity("root")
        speed = math.hypot(*root[1])
        if speed < 48. or max(math.dist(v,root[1]) for v in root) > speed*.21:
            continue
        for key in ("toe_l","toe_r"):
            past,now,future = velocity(key)
            p, f = math.hypot(*past), math.hypot(*future)
            if min(p,f) < max(130.,1.06*speed) or dot(past,future) < .86*p*f:
                continue
            # Project onto the entry direction. A backward slip is at
            # least as disruptive as a stationary sample at this point.
            forward = dot(now,past)/p
            if forward < .46*min(p,f):
                result.append({"foot":key,"frame":int(c.get("frame",i)), "time_s":round(pose_time(c),4),
                               "speed_cm_s": [round(p,1),round(forward,1),round(f,1)],
                               "lost_cm":round((min(p,f)-forward)*steps[1],2)})
    return result


def height_residual(rows, key):
    """Vertical distance from the line between neighbouring samples.

    Unequal frame times are intentional. A smoothly climbing viewpoint has
    zero residual, while an eye copying a 16 cm riser has visible jumps.
    """
    errors = []
    for a, b, c in zip(rows, rows[1:], rows[2:]):
        if any(r.get(key) in (None, "") or not int(r["grounded"]) for r in (a,b,c)):
            continue
        past = pose_time(b)-pose_time(a)
        future = pose_time(c)-pose_time(b)
        if 0 < past <= .105 and 0 < future <= .105:
            expected = (float(a[key])*future + float(c[key])*past)/(past+future)
            errors.append(abs(float(b[key])-expected))
    return {"samples": len(errors), "cm_p95": percentile(errors,.95), "cm_max": percentile(errors,1.)}


def support(rows):
    """Independent collision probes, including both heels where available."""
    gaps = []
    longest, current, samples = 0., 0., 0
    prior = None
    previous_clear = False
    for row in rows:
        if not int(row["grounded"]):
            current, prior = 0., None
            previous_clear = False
            continue
        local = []
        for side, joint in (("l","left"), ("r","right")):
            for bone, floor, height in (("toe_"+side, "floor_"+side, 2.44),
                                         (joint, "heel_floor_"+side, 7.85)):
                if row.get(floor) not in (None, ""):
                    local.append(float(row[bone+"_z"])-float(row[floor])-height*float(row.get("scale") or 1.))
        gaps.extend(local)
        dt = pose_time(row)-pose_time(prior) if prior else 0.
        expected = 4 if "heel_floor_l" in row else 2
        if len(local) == expected:
            samples += 1
        clear = len(local) == expected and min(local) > 3.
        if (clear and previous_clear and 0. < dt <= .105
                and math.dist(point(row,"root")[:2],point(prior,"root")[:2]) <= 12.*dt):
            current += dt
            longest = max(longest,current)
        else:
            current = 0.
        prior = row
        previous_clear = clear
    return {"complete_frames": samples, "joint_samples": len(gaps),
            "min_cm": percentile(gaps,0.), "low_cm_p01": percentile(gaps,.01),
            "below_one_cm": sum(g < -1. for g in gaps), "stationary_clear_ms": round(longest*1000.,2)}


def stair_lapses(rows):
    """Find isolated losses of contact on a continuous measured grade.

    Consecutive blanks across a real landing are expected. Use pose times
    for both the window and the local height error, including in a slow frame.
    """
    events = []
    for i, (a, b, c) in enumerate(zip(rows, rows[1:], rows[2:]), 1):
        if not all(int(r["grounded"]) for r in (a, b, c)):
            continue
        if not (int(a.get("profile", 0)) and int(c.get("profile", 0))) or int(b.get("profile", 0)):
            continue
        if float(a.get("rise_rate", 0)) * float(c.get("rise_rate", 0)) <= 0.:
            continue
        t = pose_time(b)
        past, future = t-pose_time(a), pose_time(c)-t
        if not (0. < past < .21 and 0. < future < .21):
            continue
        expected = (float(a["hips_z"])*future+float(c["hips_z"])*past)/(past+future)
        events.append({"frame": int(b.get("frame", i)), "time_s": round(t, 4),
                       "hip_error_cm": round(abs(float(b["hips_z"])-expected), 3)})
    return events


def hand_swing(rows):
    """Middle and end joints of each unoccupied finger during ground travel."""
    measured = [r for r in rows if int(r.get("finger_joints") or 0) > 0]
    if not measured:
        return {}
    samples = sum(int(r["finger_joints"]) for r in measured)
    extended = sum(int(r["extended_joints"]) for r in measured)
    return {"frames": len(measured), "joint_samples": samples, "extended_samples": extended,
            "extended_fraction": round(extended/samples, 6),
            "min_flex_deg": min(float(r["min_flex_deg"]) for r in measured)}


def start_stop_contacts(rows):
    """Low-toe travel during the first 640 ms after forward input changes.

    The command is applied after each measured pose. Include that last pose
    in the measurement to catch any immediate slide. As for the full take,
    contact windows end at airborne frames and gaps longer than 105 ms.
    """
    events = []
    for index, (a, b) in enumerate(zip(rows, rows[1:]), 1):
        if any(r.get("cmd_forward") in (None, "") for r in (a, b)):
            continue
        moving = abs(float(b["cmd_forward"])) > .01
        if moving == (abs(float(a["cmd_forward"])) > .01):
            continue
        t = pose_time(b)
        window = []
        for sample in rows[index:]:
            if pose_time(sample)-t > .64 or (abs(float(sample.get("cmd_forward") or 0.)) > .01) != moving:
                break
            window.append(sample)
        event = {"command": "start" if moving else "stop", "time_s": round(t, 4), "frames": len(window)}
        for foot, label in (("toe_l", "left"), ("toe_r", "right")):
            contact = foot_contacts(window, foot, relative=True)
            event[label+"_cm"] = contact.get("slip_cm_max")
        events.append(event)
    return events


def posture_transfers(rows):
    """Count single-frame boot jumps even when the boot lifts off the ground.

    The stance flag belongs to the measured pose. Start with the preceding
    solved toes and follow the change for 750 ms, or until it is reversed.
    """
    events = []
    for i, (a, b) in enumerate(zip(rows, rows[1:]), 1):
        if any(r.get("crouched") in (None, "") for r in (a, b)):
            continue
        low = int(b["crouched"])
        if int(a["crouched"]) == low:
            continue
        start = pose_time(b)
        samples = [a]
        for row in rows[i:]:
            if pose_time(row)-start > .75 or row.get("crouched") in (None, "") or int(row["crouched"]) != low:
                break
            samples.append(row)
        record = dict(direction="lower" if low else "rise", time_s=round(start, 4), frames=len(samples)-1)
        for toe, side in (("toe_l", "left"), ("toe_r", "right")):
            steps = []
            for prev, row in zip(samples, samples[1:]):
                dt = pose_time(row)-pose_time(prev)
                distance = math.dist(point(prev, toe)[:2], point(row, toe)[:2])
                if dt > 0.:
                    steps.append((distance, distance/dt, int(row.get("frame", i+len(steps)))))
            if steps:
                peak = max(steps)
                record[side] = dict(peak_cm=round(peak[0], 3), frame=peak[2],
                                    peak_cm_s=round(max(s[1] for s in steps), 2),
                                    slip_cm=foot_contacts(samples, toe, relative=True).get("slip_cm_max"))
        events.append(record)
    return events


def bench_contacts(rows):
    """Report entry and rise separately in the fixed seat-facing frame."""
    if not rows:
        raise ValueError("Empty bench take")
    # Bench samples already store the pose time in seconds. Older runs
    # have no rising flag. Locate the first dominant stand clip in those.
    measured = [dict(r, pose_time=r["time"], grounded=1) for r in rows]
    split = next((i for i, row in enumerate(measured)
                  if int(row.get("rising") or 0) or "_sit_out_" in row.get("clip", "")), len(rows))
    result = {"samples": len(rows), "planted_frames": sum(int(r.get("feet") or 0) for r in rows)}
    pitch = [float(r["look_pitch"]) for r in rows if r.get("look_pitch") not in (None, "")]
    if pitch:
        result["deepest_look_deg"] = round(math.degrees(min(pitch)), 1)
    for name, part in (("entry", measured[:split]), ("rise", measured[split:])):
        result[name] = {side: foot_contacts(part, toe)
                        for side, toe in (("left", "toe_l"), ("right", "toe_r"))}
    return result


def resident_corner(rows):
    """Compare directional commands with independent shoulder measurements."""
    if not rows or "bank" not in rows[0]:
        return {}
    rates, spacing = [], []
    attention = 0.
    for a, b in zip(rows, rows[1:]):
        dt = pose_time(b)-pose_time(a)
        if dt > 0:
            angle = float(b["body_yaw"])-float(a["body_yaw"])
            rates.append(abs(math.remainder(angle, 360.))/dt)
            if int(a["passing"]):
                attention += dt
    for row in rows:
        if row["spacing"] != "":
            spacing.append(float(row["spacing"]))
    peak = max(rows, key=lambda row: abs(float(row["bank"])))
    first = next((pose_time(r) for r in rows if abs(float(r["preview"])) > 1.), None)
    return {"approach_to_lean_s": round(pose_time(peak)-first, 3) if first is not None else None,
            "peak_lean_deg": float(peak["bank"]), "peak_twist_deg": max(abs(float(r["twist"])) for r in rows),
            "observed_lean_deg_p95": percentile([abs(float(r["spine_lean"])) for r in rows], .95),
            "observed_twist_deg_p95": percentile([abs(float(r["torsion"])) for r in rows], .95),
            "turn_speed_deg_s_p95": percentile(rates, .95), "passing_look_s": round(attention, 3),
            "nearest_cm": min(spacing, default=None)}


def resident_performance(rows):
    """Separate eye and lip targets from the measured skull turn.

    The eye pair gives the direction of the head. It does not include
    eyeball rotations. Measure durations from the sampled pose clock.
    """
    if not rows or "fixation_x" not in rows[0]:
        return {}
    eye, mouth, lead = 0, 0., 0.
    glances = []
    face_yaw = []
    side = 0
    glancing = False
    for i, row in enumerate(rows):
        t = pose_time(row)
        dt = pose_time(rows[i+1])-t if i+1 < len(rows) else 0.
        across, high = float(row["fixation_x"]), float(row["fixation_z"])
        next_side = (across > .75) - (across < -.75)
        if next_side and next_side != side:
            eye += 1
        if high < -5. and not int(row["speaking"]):
            mouth += dt
        side = next_side
        if row.get("face_yaw") not in (None, ""):
            face_yaw.append(abs(float(row["face_yaw"])))
        if int(row["glancing"]):
            if not glancing:
                glances.append([t, t])
            glances[-1][1] = t+dt
            glancing = True
        else:
            glancing = False
        if int(row["speaking"]):
            lead += dt
    return {"speaking_s": round(lead, 3), "eye_fixations": eye, "listening_mouth_s": round(mouth, 3),
            "glances_s": [[round(a, 3), round(b, 3)] for a, b in glances],
            "peak_weight_shift_cm": max(abs(float(row["balance"])) for row in rows),
            "peak_body_deg_s": max(abs(float(row["turn_speed"])) for row in rows),
            "peak_look_target_deg": max(abs(float(row["look_yaw"])) for row in rows),
            "observed_head_deg_p95": percentile(face_yaw, .95), "observed_frames": len(face_yaw)}


def gaze_review(rows):
    """Compare the two evaluated pupil axes with the actor's intended target.

    Conversational partners may look at a counter, the player's hand, or
    another resident. Report the camera independently. Leave the first
    150 ms after a blink, attention shift or held frame out of settled error.
    """
    settled, previous, key = [], None, None
    ready = 0.
    focused, solved, missing = 0, 0, 0
    for row in rows:
        t = float(row["time"])
        if previous is None or key != row["actor"] or not 0. < t - previous <= .12:
            ready = t + .15
        previous, key = t, row["actor"]
        if not int(row["focused"]):
            ready = t + .15
            continue
        focused += 1
        solved += int(row["solved"])
        if not all(row[side+"_deg"] not in (None, "") for side in ("left","right")):
            missing += 1
            ready = t + .15
            continue
        if abs(float(row["glance"])) > .18 or float(row["blink"]) > .25:
            ready = t + .15
            continue
        if t >= ready:
            settled.append(row)

    def summary(data):
        def readings(field):
            return [float(r[side+"_"+field]) for r in data for side in ("left","right")]
        error = readings("deg")
        return {"frames": len(data), "target_p50_deg": percentile(error, .50),
                "target_p95_deg": percentile(error, .95),
                "pitch_bias_deg": percentile(readings("pitch"), .50),
                "vergence_error_deg": percentile([abs(float(r["goal_deg"])-float(r["vergence_deg"])) for r in data], .50),
                "camera_p50_deg": percentile([a for a in readings("camera") if a>=0.], .50),
                "lid_gap_p50_cm": percentile([a for a in readings("lid_cm") if a>=0.], .50)}

    def phase(row):
        return next((name for name in ("game", "reading", "service", "speaking") if int(row[name])), "listening")

    def expression(data):
        # Measure each side and each person separately so differing rest
        # poses and bone lengths do not appear as a change in expression.
        def span(fields):
            spans = []
            for actor in {r["actor"] for r in data}:
                for key in fields:
                    values = [float(r[key]) for r in data if r["actor"] == actor
                              and r.get(key) not in ("",None) and float(r[key]) > 0.]
                    if len(values) >= 5:
                        spans.append(10.*(percentile(values,.9) - percentile(values,.1)))
            return round(median(spans),2) if spans else None

        gaps = [float(r[k]) for r in data for k in ("left_view_lid_cm","right_view_lid_cm")
                if r.get(k) not in ("",None) and float(r[k]) >= 0.]
        return {"frames":len(data), "visible_lid_p50_cm":percentile(gaps,.5),
                "brow_p90_p10_mm":span(("left_brow_cm","right_brow_cm")),
                "mouth_width_p90_p10_mm":span(("mouth_cm",))}

    turns = [r for r in settled if r.get("turn_gap") not in (None,"")]
    reveal = [r for r in settled if r.get("throw_time") not in (None,"") and 1.34 <= float(r["throw_time"]) <= 1.86]
    groups = sorted({phase(r) for r in settled})
    return {"focused": focused, "current_head": solved, "missing_pupil": missing,
            "settled": summary(settled),
            "expression": {"line":expression([r for r in turns if float(r["turn_gap"]) < -.15]),
                           "handoff":expression([r for r in turns if -.15 <= float(r["turn_gap"]) <= .86]),
                           "waiting":expression([r for r in turns if float(r["turn_gap"]) > 1.4]),
                           "reveal":expression(reveal)},
            "phases": {tag: summary([r for r in settled if phase(r) == tag]) for tag in groups}}


def reply_hands(rows):
    """Group raised hands from the same projection and cutoffs as SpaceReplyTake.

    Attribute a retreating hand to the turn that started it. The dialogue
    clock may restart several frames before the hand has reached its rest.
    """
    if not rows or "gesture" not in rows[0]:  # Hand games share the reply file prefix.
        return {}
    labels = {1: "left", 2: "right", 3: "both", 4: "seated"}
    strokes = []
    current = None
    visible = raised = 0
    for i, row in enumerate(rows):
        hand = labels.get(int(row["gesture"]))
        weight = float(row["weight"])
        if not hand or not int(row["free"]) or weight <= .4:
            current = None
            continue
        if not current or current["hand"] != hand:
            current = {"turn": int(row["turn"]), "hand": hand, "start_s": float(row["time"]),
                       "already_raised": i == 0, "visible_s": 0., "peak_weight": 0.}
            strokes.append(current)
        current["last_turn"] = int(row["turn"])
        current["end_s"] = float(row["time"])
        current["peak_weight"] = max(weight, current["peak_weight"])
        raised += 1
        if any(.045 < float(row[side+"_x"]) < .555 and .10 < float(row[side+"_y"]) < .70
               for side in ("left", "right")):
            current["visible_s"] += max(0., min(.10, float(row["dt"])))
            visible += 1
    duration = sum(item["visible_s"] for item in strokes)
    for item in strokes:
        item["visible_s"] = round(item["visible_s"], 3)
    return {"frames": len(rows), "hands_free": sum(int(row["free"]) for row in rows),
            "raised": raised, "visible": visible, "visible_s": round(duration, 3),
            "peak_wrist_step_cm": max(float(row[side+"_cm"]) for row in rows for side in ("left", "right")),
            "strokes": strokes}


def camera_tracking(rows):
    """Distinguish camera lag from pose variation in fixed-axis parallel tracking shots.

    The observer's height can change with stairs. Compare in the horizontal
    plane. Use the same set of completed views for both hypotheses. Constant
    velocity at a fixed frame rate is ambiguous without a known lens offset.
    """
    pairs = []
    for a,b in zip(rows, rows[1:]):
        if not all(b.get(k) not in (None,"") for k in ("eye_x","eye_y")):
            continue
        if int(b.get("first_person") or 0):
            return None
        eye = complex(float(b["eye_x"]), float(b["eye_y"]))
        now = complex(float(b["root_x"]), float(b["root_y"]))
        last = complex(float(a["root_x"]), float(a["root_y"]))
        if all(math.isfinite(abs(v)) for v in (eye,now,last)):
            pairs.append((eye,now,last))
    if len(pairs) < 5:
        return None
    def rms(values):
        center = sum(values)/len(values)
        return math.sqrt(sum(abs(v-center)**2 for v in values)/len(values))
    if rms([r for _,r,_ in pairs]) < .25:
        return None
    offset = [e-r for e,r,_ in pairs]
    distance = [abs(b-a) for a,b in zip(offset,offset[1:])]
    current = rms(offset)
    previous = rms([e-p for e,_,p in pairs])
    if rms([e for e,_,_ in pairs]) < .02:
        mode = "stationary"
    elif current < .02 and previous >= .02:
        mode = "current"
    elif previous < .02 and current >= .02:
        mode = "previous"
    else:
        mode = "indeterminate"
    return {"model":mode, "samples":len(pairs), "current_rms_cm":round(current,4),
            "previous_rms_cm":round(previous,4), "step_cm_p95":percentile(distance,.95),
            "step_cm_max":percentile(distance,1.)}


def describe(rows):
    if not rows:
        raise ValueError("Empty motion take")
    speed = []
    shoulder = []
    for a,b in zip(rows,rows[1:]):
        dt = pose_time(b)-pose_time(a)
        if dt <= 0:
            raise ValueError("Time must increase throughout a take")
        speed.append(math.dist(point(a,'root')[:2], point(b,'root')[:2])/dt)
        for key in ("hand_l","hand_r"):
            pa = [x-y for x,y in zip(point(a,key),point(a,"hips"))]
            pb = [x-y for x,y in zip(point(b,key),point(b,"hips"))]
            shoulder.append(math.dist(pa,pb)/dt)
    clips = Counter(row["sequence"] for row in rows)
    return {"samples": len(rows), "duration_s": float(rows[-1]["time"]),
            "profile_frames": sum(int(r.get("profile", 0)) for r in rows),
            "stair_lapses": stair_lapses(rows),
            "hand_swing": hand_swing(rows),
            "swing_interruptions": swing_interruptions(rows),
            "camera_tracking": camera_tracking(rows),
            "resident": resident_performance(rows),
            "corner": resident_corner(rows),
            "start_stop_contacts": start_stop_contacts(rows),
            "posture_transfers": posture_transfers(rows),
            "support": support(rows),
            "vertical_residual": {k: height_residual(rows,k+"_z") for k in ("root", "hips", "head", "eye")},
            "matched_frames": sum(int(r["matched"]) for r in rows),
            "sequences": dict(clips.most_common()),
            "changes": sum(a["sequence"] != b["sequence"] for a,b in zip(rows, rows[1:])),
            "speed_cm_s_p50": round(median(speed), 2) if speed else 0.,
            "hand_speed_cm_s_p99": percentile(shoulder, .99),
            "hip_range_cm": [percentile([point(r,"hips")[2] for r in rows], t) for t in (0.,1.)],
            "left": foot_contacts(rows, "toe_l"), "right": foot_contacts(rows, "toe_r"),
            "over_surface": {key: foot_contacts(rows, toe, relative=True) for key, toe in
                             (("left", "toe_l"), ("right", "toe_r"))}}


def make_sheet(files, target, title):
    from PIL import Image, ImageDraw
    cols = min(4, len(files))
    width, height = 356, 370
    out = Image.new("RGB",(width*cols, 46+height*math.ceil(len(files)/cols)),(15,23,32))
    pen = ImageDraw.Draw(out)
    pen.text((12,14), title, fill=(237,240,242))
    for i,p in enumerate(files):
        with Image.open(p) as still:
            # Extract the central square around the actor from each 16:9 image.
            side = min(still.size)
            left = (still.width-side)//2
            crop = still.crop((left,0,left+side,side)).convert("RGB").resize((width-10,width-10),Image.Resampling.LANCZOS)
        x,y = width*(i%cols)+5, 43+height*(i//cols)
        out.paste(crop,(x,y))
        sec = int(p.stem.split("_")[-1])/1000.
        pen.text((x+5,y+width-6),f"{sec:.3f} s",fill=(179,210,222))
    out.save(target,quality=92,subsampling=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wave",type=Path)
    args = parser.parse_args()
    raw = args.wave / "raw"
    records = {}
    labels = {68:"Jog",69:"Sprint and stop",70:"Sidestep and turn",71:"Crouch",
              72:"Jump and land",73:"Equip and move",
              86:"Stroll",87:"Walk around corner",88:"Pivot in place",
              232:"Walk to jog",233:"Sprint brake",234:"Opposing turns",235:"First person crouch",
              236:"Walk up",237:"Walk down",238:"Jog up",239:"First person descent",
              308:"Market ascent",309:"Market descent",310:"Uphill on grass",
              311:"Turn to answer",312:"Talking by the market",313:"Eye contact in passing",
              320:"Around the bend",321:"Sharing the corner"}
    for path in sorted(raw.glob("motion_*.csv")):
        scenario = int(path.stem.split("_")[-1])
        with path.open(encoding="utf-8-sig", newline="") as f:
            rec = describe(list(csv.DictReader(f)))
        records[scenario] = rec
        partner = raw / f"partner_{scenario}.csv"
        if partner.is_file():
            with partner.open(encoding="utf-8-sig", newline="") as f:
                rec["partner"] = describe(list(csv.DictReader(f)))
        slips = [rec[side].get("slip_cm_p50") for side in ("left","right")]
        title = f"{labels.get(scenario, scenario)}  /  {rec['matched_frames']} of {rec['samples']} frames motion matched"
        surface = [rec["over_surface"][side].get("slip_cm_p50") for side in ("left","right")]
        local = f", terrain corrected {surface}" if any(v is not None for v in surface) else ""
        print(f"{title}, toe displacement {slips} cm{local}, {rec['changes']} clip changes")
        if lens := rec.get("camera_tracking"):
            print(f"  Camera {lens['model']}, offset residual {lens['current_rms_cm']} cm RMS "
                  f"({lens['previous_rms_cm']} cm against previous position)")
        for actor in (rec, rec.get("partner", {})):
            if curve := actor.get("corner"):
                print(f"  Lean {curve['peak_lean_deg']} deg, measured p95 {curve['observed_lean_deg_p95']} deg, "
                      f"look at passerby {curve['passing_look_s']} s, nearest {curve['nearest_cm']} cm")
            if summary := actor.get("resident"):
                print(f"  {summary['eye_fixations']} eye fixations, {summary['listening_mouth_s']:.2f}s watching lips, "
                      f"head turn p95 {summary['observed_head_deg_p95']} deg, glances {summary['glances_s']}")
        stills = sorted(raw.glob(f"pose_{scenario}_*.png"))
        if stills:
            make_sheet(stills, args.wave / f"poses_{scenario}.jpg", title)
    for path in sorted(raw.glob("bench_*.csv")):
        if not path.stem.split("_")[-1].isdigit():
            continue
        scenario = int(path.stem.split("_")[-1])
        with path.open(encoding="utf-8-sig", newline="") as f:
            rec = bench_contacts(list(csv.DictReader(f)))
        records[scenario] = rec
        def peak(phase):
            return max((x["slip_cm_max"] for x in rec[phase].values() if x.get("slip_cm_max") is not None),
                       default=None)
        print(f"Bench {scenario}, peak toe displacement on entry {peak('entry')} cm, on rise {peak('rise')} cm")
    for path in sorted(raw.glob("reply_*.csv")):
        if not path.stem.split("_")[-1].isdigit():
            continue
        scenario = int(path.stem.split("_")[-1])
        with path.open(encoding="utf-8-sig", newline="") as f:
            rec = reply_hands(list(csv.DictReader(f)))
        if rec:
            records[scenario] = rec
            gestures = ", ".join(f"{s['hand']} {s['visible_s']}s" for s in rec["strokes"])
            print(f"Reply {scenario}, hands free {rec['hands_free']}/{rec['frames']}, "
                  f"visible {rec['visible']}/{rec['raised']} ({rec['visible_s']}s), "
                  f"peak wrist step {rec['peak_wrist_step_cm']} cm, {gestures or 'no raised hands'}")
    for path in sorted(raw.glob("gaze_*.csv")):
        if not path.stem.split("_")[-1].isdigit():
            continue
        scenario = int(path.stem.split("_")[-1])
        with path.open(encoding="utf-8-sig", newline="") as f:
            rec = gaze_review(list(csv.DictReader(f)))
        records.setdefault(scenario, {})["gaze"] = rec
        focus = rec["settled"]
        print(f"Gaze {scenario}, {focus['frames']}/{rec['focused']} settled, "
              f"target p50/p95 {focus['target_p50_deg']}/{focus['target_p95_deg']} deg, "
              f"camera p50 {focus['camera_p50_deg']} deg, missing {rec['missing_pupil']}")
    if not records:
        parser.error(f"No takes found in {raw}")
    (args.wave / "motion_report.json").write_text(json.dumps(records, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
