#!/usr/bin/env python3
"""Ranks what is inside what on our people, from the poses a run recorded with -BodyTape. See README.md in this folder.

    python3 Tools/qa/body/body_check.py --acts all --solve            every everyday act of this source tree, without the game, in 20 s
    python3 Tools/qa/body/body_check.py --joins 48 --solve           48 minutes of going from any act to any other: finished, called away, begun on top; 20 s
    python3 Tools/qa/body/body_check.py <run folder or tape...> [--fine] [--most 400] [--for .25] [--top 30] [--solve] [--draw 6 --out sheet.jpg] [--act words] [--before]

What counts is what anybody sees at once from three metres: an upper arm, a forearm, a leg or a weapon that goes through trunk, head or thighs.
Drawn side by side, nothing shows up to about 350 cm3; at 500 a forearm is plainly in the belly.
Besides that, each its own kind in the one ranked list:
  twisted      an elbow stuck out behind at the height of the shoulder; a knee bent the wrong way for the hips above it; neck or back past what people do (degrees)
  rolled       skin wrung round an arm or a leg that is where it should be: hardly seen, so only with --fine or --only rolled
  jump         a joint that turns faster than anybody's, if only for a frame (degrees a second)
  at the change  the same, as somebody's simple body from afar gives way to the one in full
  stretched    a limb that is not its own length (cm);  raised: an elbow over the shoulder, an arm flung up, or a hand held out from a rifle at rest, with nothing that asks for it
  person, load a limb in somebody else; what is carried in its bearer or in others (cm3)
  through      a limb in furniture, a wall, the ground (cm);  turned away: chest or back off what the act is about (degrees)
  whirled      the whole body turned about faster than anybody turns (degrees in one go)
  flipped      the hips turned by over 60 degrees from one frame to the next, lying down too; every time on its own row (degrees)
  held off     sitting back with the arm out straight to what it holds, for over two seconds (% of the arm's length)
  gets nowhere legs under way while the body stays on one spot (seconds)
  skates       along at a run with a knee on the ground (cm a second)
  to and fro   turned away on the spot and straight back, twice or more (degrees)
  found standing  somebody comes into sight sitting or kneeling and only then goes down to it (cm)
  in the air   somebody who stands or walks with nothing under them (cm)
  off the floor  somebody standing with both feet over or under the floor for a second or more (cm)
The last five need bodythings_<stage>.csv, which the game writes beside the tape.

--fine   everything, hands, fingers and sleeves too, from 60 cm3 (to look at, not to pass)
--most   cm3 inside something else that a part may have before it counts (default 400, with --fine 60)
--for    for how many seconds in a row (default .25)
--only   only these kinds, by commas (inside, twisted, jump, ...); --margin: degrees past the learned range that still pass (default 15)
--act    only acts whose name contains this
--before the pose as it came to the last solve; --solve: run the last solve of this source tree on it here, without the game
--draw   pictures of the worst ones, the real dressed mesh, red where a part is under the surface of another
Exit code 1 when anything is over the limit.
"""
import argparse
import csv
import io
import os
from collections import defaultdict
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = Path(os.environ.get("BODY_CACHE", Path.home() / ".cache/spacegame_body"))


def tool(name="body_check"):
    WORK.mkdir(parents=True, exist_ok=True)
    out = WORK / name
    sources = [HERE / f"{name}.cpp", HERE / "tape.h", HERE / "solve.h", *HERE.glob("limits.inl"), *(ROOT / "Source/SpaceGame/Public").glob("SpaceDaily*.h"), ROOT / "Source/SpaceGame/Private/SpaceDailyActs.h", ROOT / "Source/SpaceGame/Private/SpaceGroundPose.h", ROOT / "Source/SpaceGame/Private/SpaceBodyShapes.inl", *(ROOT / "Source/SpaceGame/Public").glob("SpaceBody*.h")]
    if not out.exists() or any(s.stat().st_mtime > out.stat().st_mtime for s in sources):
        subprocess.run(["clang++", "-std=c++20", "-O2", "-I", str(ROOT / "Source/SpaceGame/Public"), str(HERE / f"{name}.cpp"), "-o", str(out)], check=True)
    return out


def tapes(paths):
    found = []
    for p in map(Path, paths):
        found += sorted(p.rglob("bodytape_*.bin")) if p.is_dir() else [p]
    if not found:
        sys.exit("no bodytape_*.bin there: was the game run with -BodyTape?")
    return found


UNIT = {"flipped": "deg", "inside": "cm3", "twisted": "deg", "head": "deg", "rolled": "deg", "in the air": "cm", "off the floor": "cm", "whirled": "deg", "found standing": "cm", "to and fro": "deg", "gets nowhere": "s", "skates": "cm/s", "jump": "d/s", "just found": "d/s", "at the change": "d/s", "stretched": "cm", "raised": "cm", "held off": "%", "person": "cm3", "load": "cm3", "through": "cm", "turned away": "deg"}
WEIGHT = {"flipped": 1.5, "inside": 1.2, "twisted": 1., "head": 1.2, "rolled": .3, "in the air": 1.5, "off the floor": 1.5, "whirled": 1.2, "found standing": 1.2, "to and fro": 1.2, "gets nowhere": 1.3, "skates": 1.2, "jump": .5, "just found": .3, "at the change": .8, "stretched": .6, "raised": .8, "held off": .8, "person": 1., "load": .7, "through": .8, "turned away": 1.}
LEAST = {"flipped": 0., "jump": 0., "just found": 0., "at the change": 0., "whirled": 0., "found standing": 0., "to and fro": 0., "gets nowhere": 0., "turned away": .5, "head": .4, "held off": 2., "stretched": .1, "off the floor": 1.}  # seconds in a row; the others --for


def lasting(seconds):
    return .5 + min(seconds, 4.) / 4.


def name_of(label, row):
    act, overlay, clip, upper, prop, cover = (label.split("|") + [""] * 6)[:6]
    if act != "-":
        return act
    clip = clip.split(" ")[-1]
    words = [cover] if cover else []
    if float(row["seated"]) > .5:
        words.append("seated")
    if float(row["kneel"]) > .5:
        words.append("down on the ground")
    return " ".join(words + [clip if upper in ("None", "") else f"{clip}+{upper}"])


def counts(pair):
    part, _, into = pair.partition(" in ")
    if into == "each other":
        return True
    if part.endswith(("thigh", "calf")):  # (from faults.cpp)
        return True
    return part.endswith(("upper arm", "forearm", "weapon")) and into in ("hips", "belly", "ribs", "chest", "head", "left thigh", "right thigh")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--acts", default="", help="plays the everyday acts whose name contains this (or all) here, without the game")
    ap.add_argument("--joins", type=float, default=0., help="minutes of joins between any two everyday acts, without the game")
    ap.add_argument("--outfit", action="append", help="for --acts; default a vest, a coat and a woman's overall")
    ap.add_argument("--most", type=float, default=None)
    ap.add_argument("--fine", action="store_true")
    ap.add_argument("--for", dest="least", type=float, default=.25)
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--act", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--margin", type=float, default=15.)
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--solve", action="store_true")
    ap.add_argument("--draw", type=int, default=0)
    ap.add_argument("--out", default="body_check.jpg")
    ap.add_argument("--csv", default="")
    o = ap.parse_args()
    if o.most is None:
        o.most = 60. if o.fine else 400.
    own = Path(tempfile.mkdtemp(prefix="tape_", dir=WORK)) if o.acts or o.joins else None  # (a tape is 280 MB: one at a time, and gone when it has been read)
    try:
        return judge(o, own)
    finally:
        if own:
            shutil.rmtree(own, ignore_errors=True)


def judge(o, own):
    made = []
    if o.acts or o.joins:
        for outfit in o.outfit or (["drifter_averagemale"] if o.joins else None) or ["transit_averagemale", "drifter_averagemale", "crew_averagefemale"]:
            made.append((own / f"bodytape_{outfit}.bin", outfit))
    env = dict(os.environ, **({"SOLVE": "1"} if o.solve else {}))
    env.update({"MARGIN": str(o.margin)}, **({"BEFORE": "1"} if o.before else {}))
    exe, more = tool(), tool("faults")
    only = [k.strip() for k in o.only.split(",") if k.strip()]
    leaps = [0, 0, 0., 0, 0]  # moments in which a limb leapt, those of people just come into sight, minutes of people
    held = defaultdict(lambda: [0, 0, 0, 0])  # stage -> frames, held back, an arm, trunk or legs
    others = {}  # kind, act, what -> worst, limit, seconds over, longest run, where
    side = "b:" if o.before else "a:"
    spans = defaultdict(lambda: [0., 0., 0., None])  # act, pair -> worst cm3, seconds over, longest run, where
    seen = defaultdict(float)
    total = defaultdict(float)
    for tape, outfit in made + [(t, None) for t in (tapes(o.runs) if o.runs else [])]:
        if outfit:
            subprocess.run([str(tool("sweep")), str(skins([outfit]) / f"SKM_Orbital_{outfit}.skin"), str(tape), "12", "" if o.acts == "all" else o.acts], check=True, stdout=subprocess.DEVNULL, env=dict(os.environ, **({"CHAIN": str(o.joins)} if o.joins else {})))
        text = subprocess.run([str(exe), "check", str(tape)], check=True, capture_output=True, text=True, env=env).stdout
        things = Path(tape).with_name(Path(tape).name.replace("bodytape_", "bodythings_").replace(".bin", ".csv"))
        if outfit and Path(tape).stat().st_size < 4096:
            sys.exit(f"no act has '{o.acts}' in its name")
        found = subprocess.run([str(more), str(tape), *([str(things)] if things.exists() else [])], check=True, capture_output=True, text=True, env=env).stdout
        for line in found.splitlines():
            if line.startswith("#leaps"):
                leaps = [a + float(b) for a, b in zip(leaps, line.split("\t")[2:])]
                continue
            if line.startswith("#held"):
                _, stage, *n = line.split("\t")
                held[stage] = [a + int(b) for a, b in zip(held[stage], n)]
                continue
            kind, what, label, worst, limit, over, longest, t, frame, who, garment, seated, kneel, stage = line.split("\t")
            act = name_of(label, {"seated": seated, "kneel": kneel})
            kind = "inside" if kind == "clip" else kind
            if (o.act and o.act.lower() not in act.lower()) or (kind not in only if only else kind == "rolled" and not o.fine) or float(longest) < LEAST.get(kind, o.least):
                continue
            was = others.setdefault((kind, act, what), [0., float(limit), 0., 0., None])
            was[2] += float(over)
            was[3] = max(was[3], float(longest))
            if float(worst) > was[0]:
                was[0], was[4] = float(worst), (tape, frame, who, garment, stage, float(t))
        if o.csv:
            Path(o.csv).write_text(text)
        if outfit and not o.draw:
            Path(tape).unlink()
        runs, last = defaultdict(float), {}
        reader = csv.DictReader(io.StringIO(text))
        pairs = [c for c in reader.fieldnames if c.startswith(side) and (o.fine or counts(c[2:]))]
        for row in reader:
            act = name_of(row["label"], row)
            if o.act and o.act.lower() not in act.lower():
                continue
            t, who = float(row["time"]), row["who"]
            dt = min(max(t - last.get(who, t), 0.), .1)
            last[who] = t
            seen[act] += dt
            for c in pairs:
                v = float(row[c]) if row[c] != "0" else 0.
                total[act] += v * dt
                key = (act, c[2:])
                if v > o.most:
                    runs[who, c] += dt
                    s = spans[key]
                    s[1] += dt
                    s[2] = max(s[2], runs[who, c])
                    if v > s[0]:
                        s[0], s[3] = v, (tape, row["frame"], who, row["garment"], row["stage"], t)
                else:
                    runs[who, c] = 0.
    # Ranked together: how many times over its limit, a little more the longer it lasts.
    bad = [((s[0] / o.most) * WEIGHT["inside"] * lasting(s[1]), k, s, "inside", "cm3") for k, s in spans.items() if s[2] >= o.least and (not only or "inside" in only)]
    bad += [(min(s[0] / s[1], 6.) * WEIGHT[k[0]] * lasting(s[2]), k[1:], [s[0], s[2], s[3], s[4]], k[0], UNIT[k[0]]) for k, s in others.items()]
    bad.sort(key=lambda x: x[0], reverse=True)
    kinds = defaultdict(int)
    for _, _, _, kind, _ in bad:
        kinds[kind] += 1
    print(f"{len(seen)} acts, {sum(seen.values()):.0f} s of people. Over the limit: {len(bad)} faults in {len({b[1][0] for b in bad})} acts"
          f"{' (' + ', '.join(f'{n} {k}' for k, n in sorted(kinds.items(), key=lambda x: -x[1])) + ')' if bad else ''}. "
          f"Everything together: {sum(total.values()) / max(sum(seen.values()), 1e-6):.0f} cm3 inside something on the average.")
    print(f"{'kind':11} {'act':34} {'what':34} {'worst':>12} {'seconds':>8} {'of':>6}  where")
    for _, (act, pair), s, kind, unit in bad[:o.top]:
        tape, frame, who, garment, stage, t = s[3]
        print(f"{kind:11} {act[:34]:34} {pair[:34]:34} {s[0]:7.0f} {unit:4} {s[1]:8.1f} {seen[act]:6.0f}  {stage} t{t:.1f} {frame}:{who} {garment.replace('SKM_Orbital_', '')}")
    if leaps[2]:
        print(f"Leaps: {leaps[0]:.0f} moments in {leaps[2]:.0f} minutes of people = {leaps[0] / leaps[2]:.3f} a minute ({leaps[3]:.0f} go somewhere, the others only roll in the sleeve); just found {leaps[1]:.0f} = {leaps[1] / leaps[2]:.3f} a minute ({leaps[4]:.0f} go somewhere)")
    if not o.before and any(n[1] for n in held.values()):
        # (It hides leaps that come from elsewhere. A scene where it works often is not mended yet.)
        most = sorted(held.items(), key=lambda x: -x[1][1] / max(x[1][0], 1))
        print("Held back by the speed limit, % of frames (arm / back, neck and legs): " + ", ".join(f"{k} {100 * n[1] / max(n[0], 1):.1f} ({100 * n[2] / max(n[0], 1):.1f}/{100 * n[3] / max(n[0], 1):.1f})" for k, n in most[:12]))
    if o.draw and bad:
        draw(exe, bad[:o.draw], o.out, env, ":b" if o.before else "")
    return 1 if bad else 0


def skins(names):
    folder = WORK / "skin"
    folder.mkdir(exist_ok=True)
    want = [n.replace("SKM_Orbital_", "").replace("SK_StreetWear_", "") for n in names]
    want = [n for n in want if not (folder / f"SKM_Orbital_{n}.skin").exists()]
    # (somebody with no outfit of ours on has nothing to be drawn from: left out, not the end of the whole check)
    want = [n for n in want if (HERE.parents[2] / f"SourceAssets/generated/orbital_workwear/SKM_Orbital_{n}.fbx").exists()]
    if want:
        subprocess.run([sys.executable, str(HERE / "garments.py"), str(folder), *want], check=True, stdout=subprocess.DEVNULL)
    return folder


def draw(exe, bad, out, env, before=""):
    """out: a sheet with one row for each: from in front, from their left, from their right, from behind."""
    from PIL import Image
    folder = skins({s[3][3] for _, _, s, *_ in bad})
    bad = [b for b in bad if (folder / f"SKM_Orbital_{b[2][3][3].replace('SKM_Orbital_', '').replace('SK_StreetWear_', '')}.skin").exists()]
    pictures = []
    for _, _, s, *_ in bad:
        tape, frame, who = s[3][:3]
        ppm = WORK / "one.ppm"
        print(subprocess.run([str(exe), "draw", str(folder), str(ppm), str(tape), f"{frame}:{who}{before}"], capture_output=True, text=True, env=env).stdout, end="")
        if ppm.exists():
            pictures.append(Image.open(ppm).copy())
            ppm.unlink()
    if pictures:
        sheet = Image.new("RGB", (pictures[0].width, sum(p.height for p in pictures)))
        y = 0
        for p in pictures:
            sheet.paste(p, (0, y))
            y += p.height
        sheet.save(out, quality=88)
        print(out)


if __name__ == "__main__":
    sys.exit(main())
