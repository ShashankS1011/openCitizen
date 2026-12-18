#!/usr/bin/env python3
"""Build a self-contained offline performance index for a set of AutoQA waves.

python3 Tools/qa/performance_review.py --root Saved/Review \
    --wave "fieldwide04_22=22 · Grouped 465 m" --wave "cadence04_22=22 · Pilot" \
    --focus fieldwide04_22/383

Supply --waves runs.json for an ordered JSON object of wave IDs to labels.
Each wave loads its own raw/auto_qa_metrics.json and optional gpu_frame_cost.json.
Override a GPU report with --gpu WAVE=path. The output retains relative links
to available captures and galleries. Run from any directory with --root.

Graphics reports with scope_paths_ms use mutually exclusive functional
groups with searchable timer paths. Reports without them retain the
original name-only grouping. Reprocess the CSV with gpu_frame_cost.py to add paths.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import re
import shlex
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[2] / "Saved/Review"
SAFE_WAVE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
PASS_NAMES = ("Base pass", "Main pass", "Nanite", "Lumen", "TSR", "Remaining")
# The first six retain the existing palette. These are mutually exclusive
# owners of *self* time, not the sums of named inclusive timers.
FUNCTIONS = (
    ("Base shading", "Work under BasePass outside the named Nanite and other specialized branches. This includes scene materials across many kinds of objects."),
    ("Nanite visibility", "The Nanite visibility buffer, including geometry draws, instance and cluster culling, and both raster passes."),
    ("Nanite shading", "Nanite::BasePass and its shading work, including binning. The separate depth output belongs to Nanite setup."),
    ("Lumen", "Lumen scene updates, card captures, screen probes, indirect lighting and reflections, including work performed by Nanite for Lumen."),
    ("TSR", "Temporal super resolution and its child passes."),
    ("Remaining", "All other recorded work, including gaps charged to parents. A name such as MainPass alone gives no reliable owner."),
    ("Shadows", "Shadow maps, page allocation, projection and related work, including Nanite geometry for shadow depths."),
    ("Direct lights", "Direct lighting, light lists and individual lights. Shadow projection and Lumen lighting are separate."),
    ("Clouds", "Volumetric clouds, cloud shadows, sky captures of clouds and compositing."),
    ("Hair", "Hair guides, strands, cards, visibility, shading and compositing."),
    ("Water", "Single-layer water depths and rendering. Lumen reflections appear under Lumen."),
    ("Nanite setup", "Other named Nanite work, including streaming, depth output and setup outside the visibility and shading branches."),
)
BASE, VISIBILITY, SHADING, LUMEN, TSR, OTHER, SHADOWS, LIGHTS, CLOUDS, HAIR, WATER, NANITE = range(len(FUNCTIONS))
IMAGES = (".png", ".jpg", ".jpeg", ".webp")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def number(value):
    return value if (type(value) in (int, float) and math.isfinite(value) and value >= 0.) else None


def group(timer):
    """Assign each exclusive timer exactly once. Never infer a parent tree."""
    key = timer.split("(",1)[0].strip().lower()
    if key == "basepass":
        return 0
    if key == "mainpass":
        return 1
    if key.startswith("nanite"):
        return 2
    if key.startswith("lumen"):
        return 3
    if key.startswith(("temporalsuperresolution", "tsr")):
        return 4
    return 5


def path_group(path):
    """Classify one exclusive interval using its entire Insights scope chain."""
    keys = {re.split(r"[\s(%]", text.strip(' "').lower(), maxsplit=1)[0].rstrip(":") for text in path}

    def has(*prefixes):
        return any(k.startswith(prefixes) for k in keys)

    # Shadow maps and Lumen reuse Nanite's backend. Shadow projection also
    # runs *inside* DirectLighting. Resolve the specific owner first.
    if has("shadowdepths", "shadowprojection", "rendervirtualshadowmaps", "virtualshadowmap",
           "fvirtualshadowmap", "shadow.virtual."):
        return SHADOWS
    if has("lumen", "updatelumenscene", "nanite::rasterizelumencards", "nanite::lumen", "slw::lumen"):
        return LUMEN
    if has("temporalsuperresolution", "tsr"):
        return TSR
    if has("volumetriccloud", "volcloud", "rendercloud"):
        return CLOUDS
    if has("hair"):
        return HAIR
    if "nanite::visbuffer" in keys:
        return VISIBILITY
    if "nanite::basepass" in keys:
        return SHADING
    # UE 5.8 has two NaniteBasePass wrappers. One emits depth before the
    # ordinary BasePass, the other dispatches Nanite::BasePass inside it.
    if has("nanite::", "nanitebasepass"):
        return NANITE
    if has("singlelayerwater", "slw::"):
        return WATER
    if "basepass" in keys:
        return BASE
    if ("directlighting" in keys or {"renderdeferredlighting", "lights"} <= keys
            or has("computelightgrid", "lightfunctionatlasgeneration")):
        return LIGHTS
    return OTHER


def hierarchy(report, label):
    """Validate the compact parent table before using any path for attribution.

    The two name marginals independently guard against dropped or grafted
    subtrees. Repeated names in different branches must stay separate here.
    """
    table = report["scope_paths_ms"]
    if not isinstance(table, list) or not table:
        raise ValueError(f"{label} has no path data")
    paths, nodes, siblings = [], [], set()
    child_time, child_count, name_count = Counter(), Counter(), Counter()
    by_name = {"exclusive_ms": Counter(), "inclusive_ms": Counter()}
    totals = [0.] * len(FUNCTIONS)
    for i, row in enumerate(table):
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError(f"{label} has an invalid path row {i}")
        parent, name, own, total = row
        if (type(parent) is not int or not isinstance(name, str) or not name.strip()
                or number(own) is None or number(total) is None
                or (i == 0 and (parent != -1 or name != "Frame"))
                or (i > 0 and not 0 <= parent < i) or (parent,name) in siblings):
            raise ValueError(f"{label} has an invalid scope or parent at row {i}")
        siblings.add((parent,name))
        child_time[parent] += total
        child_count[parent] += 1
        name_count[name] += 1
        by_name["exclusive_ms"][name] += own
        by_name["inclusive_ms"][name] += total
        path = (paths[parent] if i else ()) + (name,)
        paths.append(path)
        owner = path_group(path)
        totals[owner] += own
        nodes.append([parent, name, own, owner])
    # Each path duration was rounded to eight places in milliseconds.
    for i, (_, name, own, total) in enumerate(table):
        if abs(own + child_time[i] - total) > (2 + child_count[i]) * 5.01e-9:
            raise ValueError(f"{label} unbalanced path at row {i} ({name})")
    for column, actual in by_name.items():
        expected = report.get(column)
        if not isinstance(expected,dict) or not expected or expected.keys() - actual.keys():
            raise ValueError(f"{label} paths disagree with {column}")
        for name, duration in actual.items():
            reference = number(expected.get(name,0.))
            if (reference is None or (duration and name not in expected) or
                    abs(duration-reference) > .0000501 + name_count[name]*5.01e-9):
                raise ValueError(f"{label} paths disagree with {column} for {name}")
    if abs(sum(totals) - report["mean_ms"]) > .0005001 + len(table)*5.01e-9:
        raise ValueError(f"{label} paths do not reconstruct the graphics frame")
    return dict(groups=[round(t,8) for t in totals], nodes=nodes)


def timer_name(timer):
    # Timing Insights sometimes exports bare format strings without the
    # values, e.g. a TSR quality field. Keep the named event only.
    if "%" in timer:
        timer = timer.split("%", 1)[0].split("(", 1)[0]
    name = re.sub(r"[:;]+", " / ", timer).strip(" /")
    return name or "Unnamed scope"


def graphics(view, report, queue):
    if report is None:
        return None
    label = f"GPU report for #{view['id']}"
    if report.get("name") != view.get("name") or report.get("stage") != view["id"]:
        raise ValueError(f"{label} has a different camera")
    if not re.fullmatch(r"GPU\d+-Graphics\d+", queue):
        raise ValueError(f"{label} does not name a graphics queue")
    for src, dst in (("gpu_ms", "recorded_ms"), ("frame_ms","recorded_frame_ms")):
        a, b = number(view.get(src)), number(report.get(dst))
        if a is not None and b is not None and abs(a-b) > .011:
            raise ValueError(f"{label} differs from the run in {src}")
    mean = number(report.get("mean_ms"))
    n = number(report.get("frames"))
    scopes = report.get("exclusive_ms", {})
    if (not mean or not n or type(n) is not int or n > view["frames"]
            or not isinstance(scopes,dict) or not scopes):
        raise ValueError(f"{label} is incomplete")
    totals = [0.] * len(PASS_NAMES)
    items = []
    for name, value in scopes.items():
        if number(value) is None or not name:
            raise ValueError(f"{label} has an invalid scope")
        bucket = group(name)
        totals[bucket] += value
        if value:
            items.append([bucket, timer_name(name), value])
    # Rates are rounded to 4 decimals per scope and 3 decimals per frame.
    if abs(sum(totals)-mean) > .00051 + len(scopes)*.000051:
        raise ValueError(f"{label} exclusive times do not sum to the graphics frame")
    result = dict(mean=mean, frames=n, groups=[round(t,5) for t in totals],
                  timers=sorted(items,key=lambda item:-item[-1]), queue=queue,
                  aligned=report.get("alignment") == "marker")
    if "scope_paths_ms" in report:
        result["hierarchy"] = hierarchy(report, label)
    return result


def run_info(text):
    """Read the last effective output resolution and explicit capture switches."""
    commands = re.findall(r"LogInit:\s+Command Line:\s*([^\r\n]*)", text)
    flags = {}
    if commands:
        for item in shlex.split(commands[-1]):
            if item.startswith("-"):
                key, _, val = item.lstrip("-").partition("=")
                flags[key.casefold()] = val
    def metadata(key):
        values = re.findall(r'Metadata set\s*:\s*'+re.escape(key)+r'="([^"\r\n]+)"', text, re.I)
        return values[-1] if values else ""
    x = metadata("systemresolution.resx") or flags.get("resx", "")
    y = metadata("systemresolution.resy") or flags.get("resy", "")
    resolution = f"{int(x)} × {int(y)}" if x.isdigit() and y.isdigit() and int(x)*int(y)>0 else ""
    gpu = metadata("gpu")
    if not gpu:
        device = re.search(r"\bDeviceName:\s*([^\r\n]+)", text)
        gpu = device[1].strip() if device else ""
    if not re.fullmatch(r"[\w. +()\-®™]{1,72}", gpu):
        gpu = ""
    backend = "Vulkan" if "vulkan" in flags or "LogVulkanRHI:" in text else ""
    if "sm6" in flags:
        backend = (backend + " SM6").strip()
    traced = bool("Trace started (" in text or flags.keys() & {"trace","tracefile","tracehost","traceautoconnect"})
    status = "traced" if traced else "profile" if "autoqaprofilegpu" in flags else "plain" if flags else "unknown"
    lighting, people, stream = {}, {}, {}
    for stage, key, val in re.findall(r"\[lighting\] #(\d+) ([\w.]+)=(-?\d+(?:\.\d+)?)", text):
        lighting.setdefault(int(stage),{})[key.lower()] = float(val)
    for stage, detail in re.findall(r"\[auto-qa\] PEOPLE #(\d+)\s+([^\r\n]+)", text):
        people[int(stage)] = {k:int(v) for k,v in re.findall(r"(\w+)=(\d+)",detail)}
    for stage, settled in re.findall(r"\[auto-qa\] STREAM #(\d+).*?settled=([01])", text):
        stream[int(stage)] = settled == "1"
    # Old probes marked the terrain ready as soon as replacement chunks
    # finished. Some still drew cells being retired from the previous camera.
    retirements = {}
    for stage, count in re.findall(r"\[auto-qa\] COVER #(\d+)[^\r\n]*?\bretiring=(\d+)",text):
        retirements[int(stage)] = int(count)
        if int(count):
            stream[int(stage)] = False
    clip_ids = flags.get("autoqaclips","")
    clips = {int(i) for i in re.findall(r"\d+",clip_ids)}
    return dict(resolution=resolution, gpu=gpu, backend=backend, trace=status, flags=flags, light=lighting,
                people=people, stream=stream, retirements=retirements, clips=clips, all_clips=clip_ids.lower()=="all")


def conditions(info, stage):
    light, flags = info["light"].get(stage,{}), info["flags"]
    count = info["people"].get(stage,{})
    npc = None
    if {"detailed","distant","suspended"} <= count.keys():
        total = count["detailed"] + count["distant"]
        if total >= count["suspended"]:
            npc = [total-count["suspended"], total]
    # The telemetry counts appearances with unpaused pose updates. Visible
    # meshes and on-screen counts are distinct and must not substitute for it.
    quality = [light.get("sg."+k+"quality") for k in ("globalillumination","shadow","reflection")]
    lumen = light.get("r.lumen.diffuseindirect.allow")
    settings = []
    for key, name, unit in (("fieldcover","Field mode",""),("fullgrassm","Grass range request"," m"),
                             ("foreststreamm","Forest range request"," m"),("grassfraction","Grass fraction","")):
        if re.fullmatch(r"\d+(\.\d+)?",flags.get(key,"")):
            settings.append([name,flags[key]+unit])
    if "norhithread" in flags:
        settings.append(["RHI thread", "Disabled"])
    if "rdgasynccompute" in flags and flags["rdgasynccompute"] in ("0","1"):
        settings.append(["Async compute", "Disabled" if flags["rdgasynccompute"]=="0" else "Enabled"])
    if "nosound" in flags:
        settings.append(["Audio", "Disabled"])
    return dict(npc=npc, no_npcs="nonpcs" in flags, quality=quality,
                lumen=lumen if lumen in (0.,1.) else None, settings=settings,
                clip=bool(info["all_clips"] or stage in info["clips"]) if flags else None,
                settled=info["stream"].get(stage), retiring=info.get("retirements",{}).get(stage))


def href(path, root, output):
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        return None
    relative = os.path.relpath(path, output.parent).replace(os.sep,"/")
    return quote(relative, safe="/-._~")


def galleries(root, output):
    matches = {}
    for kind in ("full","planet","field","grass"):
        data = root/(kind+"-shots.json")
        page = href(root/("full-grass.html" if kind=="full" else kind+"-review.html"), root, output)
        if not data.is_file() or not page:
            continue
        for shot in load_json(data)["shots"]:
            anchor = shot.get("id")
            if not anchor or not SAFE_WAVE.fullmatch(anchor):
                continue
            for k in ("now","prior","first"):
                path = shot.get(k)
                if path:
                    matches.setdefault(path, (page+"#"+anchor, shot.get("title")))
    return matches


def assets(root, wave, view, output, galleries_by_path):
    name = view["name"]
    stem = Path(view.get("file") or (name+".png")).stem
    # Only look within this wave. A missing close-up must not silently
    # borrow a newer run that happens to reuse the stage number.
    stems = list(dict.fromkeys(k for k in (stem, name) if SAFE_WAVE.fullmatch(k)))
    candidates = []
    for folder in (root/("early_"+wave), root/wave/"raw", root/wave,
                   root/wave/"raw/preview", root/wave/"preview"):
        for base in stems:
            for ext in IMAGES:
                path = folder/(base+ext)
                link = href(path, root, output)
                if link:
                    candidates.append((path,link))
    link, gallery_title = next((galleries_by_path[p.relative_to(root).as_posix()] for p,_ in candidates
                                if p.relative_to(root).as_posix() in galleries_by_path), (None,None))
    title = re.sub(r"^\d+[_ -]*", "",name).replace("_"," ").strip()
    title = re.sub(r"\bonfoot\b", "on foot", title)
    title = re.sub(r"\b(?:1p|3p)\b", lambda m: "first person" if m[0]=="1p" else "third person",title)
    title = re.sub(r"\b(arden|kharis|karris|pelagos|vesper|cinder|mos|meridian|valehaven|wyvern)\b",
                   lambda m:m[0].capitalize(), title)
    return dict(image=candidates[0][1] if candidates else None, gallery=link,
                title=gallery_title or (title[:1].upper()+title[1:]) or name)


def collect(root, output, waves, gpu_files=None, focus=None):
    root, output = Path(root).resolve(), Path(output).resolve()
    captures, runs = [], []
    gallery = galleries(root,output)
    overrides = gpu_files or {}
    for wave, label in waves.items():
        if not SAFE_WAVE.fullmatch(wave) or not isinstance(label,str) or not label.strip():
            raise ValueError(f"Invalid run or label {wave}")
        base = root/wave
        if not base.resolve().is_relative_to(root):
            raise ValueError("Run is outside review library")
        metrics = base/"raw/auto_qa_metrics.json"
        if not metrics.is_file():
            metrics = base/"auto_qa_metrics.json"
        views = load_json(metrics)["views"]
        log = base/"auto_qa.log"
        if not log.is_file():
            log = root/(wave+".runlog")
        info = run_info(log.read_text(errors="replace") if log.is_file() else "")
        file = Path(overrides[wave]) if wave in overrides else base/"gpu_frame_cost.json"
        report = load_json(file) if wave in overrides or file.is_file() else None
        remaining = {}
        if report:
            for row in report["views"]:
                remaining.setdefault(row["stage"], []).append(row)
        start = len(captures)
        for view in views:
            if view.get("skipped") or not view.get("frames"):
                continue
            stage = view["id"]
            if type(stage) is not int or stage < 0 or type(view["frames"]) is not int or not number(view["frames"]):
                raise ValueError(f"Invalid stage in {wave}")
            matches = remaining.get(stage, [])
            detail = graphics(view,matches.pop(0),report["queue"]) if matches else None
            capture = dict(run=len(runs), stage=stage, key=f"{wave}/{stage}", graphics=detail,
                           frames=view["frames"], suite=view.get("suite","").replace("_"," "),
                           **{k:number(view.get(k)) for k in ("fps","frame_ms","p99_frame_ms","gpu_ms",
                                                               "game_ms","render_ms","draws")},
                           **assets(root,wave,view,output,gallery), **conditions(info,stage))
            if any(c["key"] == capture["key"] for c in captures[start:]):
                capture["key"] += f"/{len(captures)-start+1}"
            captures.append(capture)
        if any(remaining.values()):
            raise ValueError(f"Unmatched GPU stage in {wave}")
        if len(captures) > start:
            runs.append(dict(wave=wave, label=label.strip(), trace="traced" if report and report["views"] else info["trace"],
                             resolution=info["resolution"], gpu=info["gpu"], backend=info["backend"]))
    if not captures:
        raise ValueError("No measured views")
    if not set(overrides) <= set(waves):
        raise ValueError("GPU override has no matching run")
    if focus and focus not in {c["key"] for c in captures}:
        raise ValueError("Missing initial view "+focus)
    links = {k:href(root/(k+".html"), root, output) for k in ("index","field-review","planet-review")}
    return dict(runs=runs, views=captures, links=links, groups=PASS_NAMES, functions=FUNCTIONS,
                focus=focus or captures[0]["key"])


def build(root, output, waves, gpu_files=None, focus=None):
    data = collect(root,output,waves,gpu_files,focus)
    payload = json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False)
    payload = payload.replace("&",r"\u0026").replace("<",r"\u003c").replace(">",r"\u003e")
    target = Path(output)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(HTML.replace("<!--DATA-->", payload),encoding="utf-8")
    return data


def mappings(items):
    return {key:val for key,_,val in (item.partition("=") for item in items) if key and val}


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--waves",type=Path,help="JSON object mapping wave IDs to labels")
    cli.add_argument("--wave",action="append",default=[],metavar="WAVE=LABEL",help="Repeat for each run in display order")
    cli.add_argument("--gpu",action="append",default=[],metavar="WAVE=FILE",help="Use a different matching queue report")
    cli.add_argument("--focus",help="Initial view such as fieldwide04_22/383")
    cli.add_argument("--output",type=Path,help="Default is performance-review.html in the review root")
    args = cli.parse_args()
    output = args.output or args.root/"performance-review.html"
    waves = load_json(args.waves) if args.waves else {}
    additions, overrides = mappings(args.wave), mappings(args.gpu)
    if not isinstance(waves,dict) or len(additions)!=len(args.wave) or len(overrides)!=len(args.gpu):
        cli.error("Supply an ordered wave mapping and one label or file for each run")
    waves.update(additions)
    if not waves:
        cli.error("Provide --wave or --waves")
    data = build(args.root, output, waves, overrides, args.focus)
    traces = sum(bool(view["graphics"]) for view in data["views"])
    print(f"{output.name} · {len(waves)} requested runs · {len(data['views'])} views · {traces} graphics breakdowns")


HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; connect-src 'none'">
<title>SpaceGame · Performance</title>
<style>
:root{
  color-scheme:dark;--paper:#0b1015;--panel:#111a21;--ink:#f5f4ee;--dim:#a4b5c1;--line:#2b3840;
  --mint:#d3f2cf;--warm:#f5c28c;--low:#7e909c;--tab:#172129;
  --c0:#c7edbc;--c1:#81bcd8;--c2:#ceb7ee;--c3:#efbb81;--c4:#df92a2;--c5:#738692;
  --c6:#f2d86b;--c7:#49c8b1;--c8:#d5dfeb;--c9:#d7895d;--c10:#528fdb;--c11:#9996c2;
  font:15px/1.43 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;color:var(--ink);background:var(--paper)}
body{padding-bottom:35px;font-variant-numeric:tabular-nums}
h1,h2,h3,figure,p,dl,dd{margin:0}
button,input,select,a{font:inherit;color:inherit;border-radius:6px}
button,select,a{cursor:pointer}
button{padding:0;background:none;border:none}
button:disabled{cursor:default;opacity:.45}
a{text-decoration:none}
button:hover:not(:disabled),a[href]:hover{color:var(--mint)}
:focus-visible{outline:2px solid var(--mint);outline-offset:4px}
[hidden]{display:none!important}
.sr{position:absolute;width:1px;height:1px;clip-path:inset(50%);overflow:hidden;white-space:nowrap}
.wrap{max-width:1520px;margin:auto;padding-inline:clamp(18px,4.8vw,76px)}
.flex,header,nav,.top,.foot,.status,.tools,.panelhead{display:flex;align-items:center;justify-content:space-between;gap:12px}
header{min-height:67px;justify-content:flex-start;border-bottom:1px solid #1d2831}
.brand{font-size:20px;font-weight:650;letter-spacing:-.025em}
.brand i{display:inline-block;background:var(--mint);width:13px;height:13px;border-radius:50%;margin-right:10px;box-shadow:4px -2px 0 var(--paper),5px -3px #b9d9d7}
.crumb{color:#526573}
.section,nav,.plain,#summary,#context,.foot{font-size:14px;color:var(--dim)}
nav{gap:24px;margin-left:auto}
a:not([href]){cursor:default}
.plain{white-space:nowrap}
.accent{color:var(--mint);font-weight:540}
.plain:hover{text-decoration:underline;text-underline-offset:4px}
.top{justify-content:flex-start;gap:20px;padding:22px 0}
h1,h2{font-weight:560;letter-spacing:-.037em;line-height:1.16}
h1{font-size:clamp(30px,2.9vw,44px)}
h2{font-size:24px}
h3{font-size:16px;letter-spacing:-.015em;font-weight:560}
#guide{margin-left:auto}
#guide span{font-size:12px;display:inline-grid;place-items:center;margin-left:4px;border:1px solid #526573;border-radius:50%;width:18px;height:18px}
#selected{display:grid;grid-template-columns:minmax(0,1.18fr) minmax(416px,1fr);gap:clamp(25px,3vw,50px);align-items:stretch;scroll-margin-top:20px}
figure{background:var(--panel);border-radius:10px;position:relative;overflow:hidden;isolation:isolate;display:flex;align-items:flex-end}
figure:before{content:"";width:100%;display:block;aspect-ratio:16/9;flex-shrink:0}
#image,#shot,figure:after,#blank{position:absolute;inset:0;width:100%;height:100%}
#image{display:block;object-fit:cover}
#shot:focus-visible{outline-offset:-3px}
#blank{display:grid;place-items:center;color:var(--dim)}
figure:after{content:"";pointer-events:none;background:linear-gradient(10deg,#050c13ee,#050c138c 24%,transparent 55%)}
figcaption{position:absolute;inset:auto 0 0;padding:clamp(18px,2vw,30px);z-index:1;pointer-events:none}
.mono,.stage,.micro{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12px;letter-spacing:.035em}
#eyebrow{color:#ebf6e9;text-transform:uppercase;text-shadow:0 1px 6px #04101a}
#scene{margin:6px 0 11px;line-height:1.07;font-size:clamp(25px,2.5vw,40px);overflow-wrap:anywhere;text-shadow:0 2px 12px #05162599}
.shotlinks{display:flex;gap:18px;font-size:14px;color:#ebf6e9;font-weight:530}
.shotlinks a{pointer-events:auto}
.arrows{position:absolute;top:14px;right:14px;z-index:2;display:flex;gap:6px}
.arrows button,.close{width:38px;height:38px;display:grid;place-items:center;background:#09141dde;border-radius:6px;font-size:21px;color:var(--ink);line-height:1}
.arrows button:hover:not(:disabled){background:#0b1015}
.reading{display:flex;flex-direction:column;justify-content:space-between;gap:19px;min-width:0;padding-block:5px}
#runname{font-size:17px;overflow-wrap:anywhere}
.record{display:inline-flex;align-items:center;gap:7px;font-size:13px;white-space:nowrap;color:var(--dim)}
.record:before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--low)}
.record.plainrun:before{background:var(--mint)}
.record.measured:before{background:var(--warm)}
.record.measured{color:var(--warm)}
.stats{display:grid;grid-template-columns:.84fr 1fr 1fr;gap:10px}
.stats dt{font-size:14px;color:var(--dim);margin-bottom:2px}
.stats dd{font-size:clamp(29px,2.7vw,44px);letter-spacing:-.045em;font-weight:550;line-height:1.18;white-space:nowrap}
.stats small{font-size:15px;color:var(--dim);letter-spacing:0;font-weight:450;margin-left:4px}
#fps{color:var(--mint)}
#chartTitle,#chartNumber{font-size:14px;color:var(--dim);letter-spacing:0;font-weight:450}
#chartTitle{color:var(--ink);font-weight:540}
#chartTitle button:hover{text-decoration:underline;text-underline-offset:4px}
.stack{display:flex;width:100%;height:15px;border-radius:4px;overflow:hidden;gap:2px;margin:12px 0 13px}
.stack button{background:var(--tint);border-radius:0;min-width:0}
.stack button:hover{filter:brightness(1.27)}
.stack button:focus-visible{outline-offset:-3px;outline-color:white}
.legend{display:grid;grid-template-columns:1fr 1fr;gap:2px clamp(20px,3.5vw,66px)}
.legend button{padding:4px 0;display:flex;gap:7px;white-space:nowrap;align-items:center;font-size:14px;color:var(--dim)}
.legend i,.scope i{width:9px;height:9px;display:inline-block;border-radius:2px;background:var(--tint);flex:none}
.legend b{font-weight:480;color:var(--ink);margin-left:auto}
.legend small{font-size:12px;color:var(--dim)}
.legend.functional{gap:2px clamp(14px,2vw,30px);grid-template-columns:repeat(2,minmax(0,1fr))}
.legend.functional button{gap:6px;font-size:13px;padding:2px 0;line-height:1.4;text-align:left}
.legend.functional button span{white-space:normal}
#context{border-top:1px solid var(--line);padding-top:15px;font-size:13px;gap:14px}
#settings{font-size:13px}
#chart{color:var(--dim);font-size:14px}
.lanes{display:grid;gap:12px;align-items:center;margin-top:15px}
.lanes div{display:grid;grid-template-columns:105px 1fr 78px;align-items:center;gap:12px}
.lanes b{text-align:right;font-weight:480;color:var(--ink)}
.lanes i{position:relative;height:7px;background:#273640;border-radius:2px}
.lanes i:after{position:absolute;content:"";inset:0 auto 0 0;width:var(--size);background:#87b8ce;border-radius:2px}
.lanes div:last-child i:after{background:var(--mint)}
.browse{margin-top:clamp(24px,2.4vw,42px)}
.browse,.tools{min-width:0}
.browse>.flex{justify-content:flex-start;gap:16px}
#found{font-size:14px;font-weight:480;color:var(--dim);letter-spacing:0;margin-left:4px}
#same{color:var(--mint);font-size:13px;padding:5px 11px;border:1px solid #41544a;border-radius:999px}
#same[aria-pressed=true]{background:var(--mint);color:#172d20}
#same:hover{border-color:var(--mint)}
.tools{display:grid;grid-template-columns:1.15fr 1fr .88fr .85fr;margin:15px 0 12px}
input,select,.search{background:#111b22;min-width:0;height:39px;width:100%;border:1px solid #2c3941;padding:0 11px;border-radius:6px;font-size:14px}
select{padding-right:4px;text-overflow:ellipsis}
.search{display:flex;align-items:center;gap:8px}
.search:focus-within{outline:2px solid var(--mint);outline-offset:2px}
.search svg{fill:none;stroke:var(--dim);stroke-width:1.6;flex:none}
input{border:0;padding:0;background:none;height:auto}
input:focus-visible{outline:none}
input::placeholder{color:var(--dim)}
table{width:100%;border-collapse:collapse;table-layout:fixed;text-align:left;font-size:14px}
th,td{border-bottom:1px solid #243038;text-align:left;padding:12px 10px;vertical-align:middle}
th{color:var(--dim);font-size:13px;font-weight:470;white-space:nowrap}
th:first-child{width:23%}
th:nth-child(2){width:19%}
th:nth-child(3){width:13%}
th:nth-child(4){width:7%}
th:nth-child(n+5):not(.scale){width:8.5%}
th button:after{margin-left:4px}
th[aria-sort] button{color:var(--mint)}
th[aria-sort=ascending] button:after{content:"↑"}
th[aria-sort=descending] button:after{content:"↓"}
.num{text-align:right}
td.num{white-space:nowrap}
td.num span{display:none}
td button{text-align:left;display:flex;align-items:baseline;gap:8px}
.stage{font-size:12px;color:#94aab7;min-width:4ch}
td:not(.num){overflow-wrap:anywhere}
tbody tr{cursor:pointer}
tbody tr:hover{background:#17242d}
tbody tr.active{background:#1b3029;color:var(--mint);box-shadow:inset 3px 0 var(--mint)}
tbody tr.active .stage{color:var(--mint)}
td .record{font-size:12px}
td.scale{padding-inline:18px 11px}
th.scale{padding-left:18px;letter-spacing:.01em;color:var(--warm)}
th.scale span:first-child{color:var(--mint)}
.scale i{display:block;position:relative;width:100%;height:5px;border-radius:2px;background:#25343e}
.scale i:before,.scale i:after{content:"";position:absolute;display:block}
.scale i:before{width:var(--mean);height:100%;left:0;top:0;border-radius:2px;background:#a9c9ad}
.scale i:after{width:2px;top:-3px;height:11px;left:var(--tail);background:var(--warm);opacity:var(--known)}
#empty{padding:35px;text-align:center;background:#0f181e;border-radius:8px}
.foot{padding-top:23px;font-size:13px;flex-wrap:wrap}
#return{color:var(--mint)}
dialog{background:#101920;color:var(--ink);border:1px solid #34434b;width:min(550px,94vw);max-width:94vw;max-height:86dvh;border-radius:12px;padding:0;box-shadow:0 30px 90px #0009}
dialog::backdrop{background:#05090dd6}
.panelhead{position:sticky;top:0;background:#101920;z-index:1;border-bottom:1px solid var(--line);padding:17px 23px}
.panelhead h2{font-size:22px}
.close{font-size:25px;width:32px;height:32px;flex-shrink:0}
#info{padding:18px 23px 24px;color:var(--dim);overflow-wrap:anywhere}
#info h3{color:var(--ink);margin-top:19px}
#info p{margin:5px 0 10px}
#info div.flex{align-items:start;padding-block:8px;border-bottom:1px solid #26343c}
#info b{font-weight:510;color:var(--ink);text-align:right;max-width:65%}
#info .scope{font-size:14px;justify-content:flex-start;gap:10px;padding:9px 0;align-items:baseline}
#info .scope b{margin-left:auto;white-space:nowrap}
#info select{margin:9px 0}
#info .crumbs{font-size:12px;display:block;margin-top:2px;color:#95a8b6}
#info .scope .leaf{color:var(--ink);min-width:0}
#info .inspect{font-size:13px;text-decoration:underline;text-underline-offset:3px;color:var(--mint)}
#info .scope-total{color:var(--ink);font-size:14px;font-weight:550;padding-top:6px}
#info .scope-query{height:34px;border:1px solid var(--line);padding:0 9px;font-size:13px}
#info .scope-query:focus-visible{outline:2px solid var(--mint);outline-offset:2px}
#info .scope summary{cursor:pointer}
#info .scope details{flex:1;min-width:0}
#info .scope summary::marker{color:#95a8b6}
#info .scope code{display:block;font-size:12px;color:var(--dim);padding-block:7px}
@media(max-width:1060px) and (min-width:901px),(max-width:460px){
  .legend.functional small{display:none}
  .legend.functional{column-gap:14px}
}
@media(max-width:1160px){
  .wrap{padding-inline:3.4vw}
  #selected{grid-template-columns:minmax(0,1.1fr) minmax(390px,1fr)}
  .reading{gap:15px}
  .legend{column-gap:25px}
  .scale{display:none}
  th:first-child{width:28%}
  th:nth-child(2){width:20%}
  th:nth-child(3){width:15%}
  th:nth-child(4){width:7%}
  th:nth-child(n+5):not(.scale){width:10%}
}
@media(max-width:900px){
  .wrap{padding-inline:clamp(16px,4vw,36px)}
  #selected{grid-template-columns:minmax(0,1fr);gap:17px}
  .reading{padding-block:0;gap:16px}
  .stats{grid-template-columns:repeat(3,1fr)}
  .stats dd{font-size:34px}
  .legend{column-gap:8vw}
  .stats small{font-size:14px}
  .tools{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
  .section{font-size:13px}
  td,th{padding-inline:7px}
  nav{gap:14px}
}
@media(max-width:760px){
  header{min-height:54px;gap:10px}
  nav{display:none}
  .top{padding-block:16px;gap:7px;flex-wrap:wrap}
  #summary{order:3;flex-basis:100%;font-size:13px}
  #guide{font-size:13px}
  #guide span{width:16px;height:16px}
  .brand{font-size:18px}
  #scene{font-size:clamp(23px,5.8vw,33px);margin:4px 0 8px}
  .arrows{top:10px;right:10px}
  .arrows button{width:34px;height:34px}
  figcaption{padding:16px}
  .shotlinks{font-size:13px}
  .record{font-size:12px}
  #runname{font-size:16px}
  .stats dd{font-size:clamp(24px,6.8vw,34px)}
  .stats dt,.stats small,#chartTitle,#chartNumber{font-size:13px}
  .stats{grid-template-columns:.77fr 1fr 1fr}
  .stack{margin:9px 0 8px;height:12px}
  .legend{gap:0 6vw}
  .legend button{font-size:13px}
  .lanes div{grid-template-columns:94px 1fr 66px;gap:8px;font-size:13px}
  #context{padding-top:11px;font-size:12px}
  #settings{font-size:12px}
  .tools{gap:8px;margin:13px 0}
  .tools input,.tools select,.search{font-size:13px;padding-inline:6px}
  .search{gap:1px}
  .search svg{width:15px}
  table,tbody{display:block}
  thead{display:none}
  tbody tr{border-top:1px solid var(--line);display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px 3px;padding:14px 10px}
  td{display:block;border:none;padding:0}
  td button{font-size:16px}
  td:first-child{grid-column:1/-1}
  td:nth-child(2),td:nth-child(3){grid-column:span 2;align-self:center;font-size:12px;color:var(--dim)}
  td:nth-child(3){text-align:right}
  td.num{text-align:left;margin-top:5px}
  td.num span{display:block;color:var(--dim);font-size:11px}
  td.scale{display:none}
  .panelhead{padding:14px 17px}
  #info{padding:12px 17px;font-size:14px}
}
@media(max-width:380px){
  .legend{column-gap:13px}
  .legend button{gap:5px}
  .legend small{display:none}
  .stats dd{font-size:22px}
  #guide{font-size:12px}
  .top h1{font-size:26px}
  .record{white-space:normal}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}

</style>
</head>
<body>
<header class="wrap">
  <a id="home" class="brand"><i></i>SpaceGame</a>
  <span class="crumb">/</span><span class="section">Performance</span>
  <nav aria-label="Galleries"><a id="planet">Worlds &amp; outposts ↗</a><a id="field">Flight &amp; field ↗</a></nav>
</header>
<main class="wrap">
  <div class="top">
    <h1>Frame times</h1>
    <span id="summary"></span>
    <button class="plain" id="guide">Reading the numbers <span aria-hidden="true">?</span></button>
  </div>
  <section id="selected" aria-labelledby="scene">
    <figure>
      <a id="shot" aria-label="Open full-size screenshot"><img id="image" alt=""></a>
      <p id="blank" hidden>No screenshot saved</p>
      <div class="arrows"><button id="prev" aria-label="Previous view" title="Previous view (left arrow)">←</button><button id="next" aria-label="Next view" title="Next view (right arrow)">→</button></div>
      <figcaption>
        <span id="eyebrow" class="mono"></span>
        <h2 id="scene"></h2>
        <div class="shotlinks"><a id="full">Full image ↗</a><a id="gallery">Open gallery ↗</a></div>
      </figcaption>
    </figure>
    <div class="reading">
      <div class="flex status"><h3 id="runname"></h3><span id="capture" class="record"></span></div>
      <dl class="stats" aria-label="Run metrics">
        <div><dt>FPS</dt><dd id="fps"></dd></div>
        <div><dt>Mean frame</dt><dd id="avg"></dd></div>
        <div><dt>P99 frame</dt><dd id="tail"></dd></div>
      </dl>
      <div id="plots">
        <div class="flex"><h3 id="chartTitle"></h3><span id="chartNumber"></span></div>
        <div id="chart"></div>
      </div>
      <div id="context" class="flex"><span id="spec"></span><button class="plain accent" id="settings">Run details ↗</button></div>
    </div>
  </section>
  <div class="browse" id="browse">
    <div class="flex">
      <h2>Views <span id="found"></span></h2>
      <button id="same" aria-pressed="false" title="Compare this camera across runs">Same camera</button>
    </div>
    <div class="tools">
      <label class="search" aria-label="Search views">
        <svg width="17" height="17" viewBox="0 0 20 20" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="M12.5 12.5L18 18"/></svg>
        <input id="query" type="search" placeholder="View or #">
      </label>
      <select id="run" aria-label="Run"><option value="">All runs</option></select>
      <select id="type" aria-label="Capture type">
        <option value="">All captures</option><option value="plain">No trace</option>
        <option value="clean">No trace or clip</option><option value="traced">Traced</option>
        <option value="passes">GPU breakdown</option><option value="clip">Clip capture</option>
      </select>
      <select id="order" aria-label="Sort views"><option value="">Run order</option>
        <option value="fps+">Lowest FPS</option><option value="fps-">Highest FPS</option>
        <option value="frame_ms-">Highest mean</option><option value="p99_frame_ms-">Highest P99</option>
        <option value="gpu_ms-">Highest GPU</option><option value="stage+">Camera number</option>
      </select>
    </div>
    <table aria-label="Performance by camera" id="results">
      <thead><tr>
        <th scope="col"><button data-sort="title">View</button></th>
        <th scope="col"><button data-sort="label">Run</button></th>
        <th scope="col"><button data-sort="capture">Capture</button></th>
        <th scope="col" class="num"><button data-sort="fps">FPS</button></th>
        <th scope="col" class="num"><button data-sort="frame_ms">Mean ms</button></th>
        <th scope="col" class="num"><button data-sort="p99_frame_ms">P99 ms</button></th>
        <th scope="col" class="num"><button data-sort="gpu_ms">GPU ms</button></th>
        <th scope="col" class="scale"><span>Mean</span> · <span>P99</span></th>
      </tr></thead>
      <tbody id="rows"></tbody>
    </table>
    <div id="empty" hidden>No matching views. <button class="plain accent" id="reset">Clear filters</button></div>
    <div class="foot"><span id="hint">Select a view or use the arrow keys to inspect its frame times.</span>
      <a href="#selected" id="return">Back to selected view ↑</a>
    </div>
  </div>
</main>
<dialog id="panel" aria-labelledby="heading">
  <div class="flex panelhead"><h2 id="heading"></h2><button class="close" id="close" aria-label="Close" autofocus>×</button></div>
  <div id="info"></div>
</dialog>
<div id="live" class="sr" aria-live="polite"></div>
<noscript>This offline review needs JavaScript.</noscript>
<script type="application/json" id="data"><!--DATA--></script>
<script>
"use strict";
const $ = id => document.getElementById(id);
const {views,runs,links,groups,functions,focus} = JSON.parse($("data").textContent);
const run = v => runs[v.run];
const finite = n => Number.isFinite(n);
const fmt = (v,d=2) => finite(v) ? v.toFixed(d) : "—";
const nfmt = v => finite(v) ? v.toLocaleString("en-US") : "Unknown";
const el = (tag,cls="",text="") => {
  const item = document.createElement(tag);
  if (cls) item.className = cls;
  if (text!=="") item.textContent = text;
  return item;
};
const link = (id,path) => {
  const a = $(id);
  if (path) a.setAttribute("href",path); else a.removeAttribute("href");
  if (id!=="home") a.hidden = !path;
};
const tint = (item,i) => item.style.setProperty("--tint","var(--c"+i+")");
const pct = v => Math.max(0,Math.min(100,v))+"%";
const known = x => x || "Unknown";
const traceName = v => ({plain:"No trace",traced:"Traced",profile:"Profiled",unknown:"Unknown"})[run(v).trace];
const captureName = v => traceName(v) + (v.clip?" · Clip":"");
const captureClass = v => "record "+(run(v).trace==="plain" ? "plainrun" : run(v).trace==="unknown" ? "" : "measured");
const population = v => v.no_npcs ? "NPCs off" : v.npc ? v.npc[0]+" active NPC"+(v.npc[0]===1?"":"s") : "NPCs unknown";
const lighting = v => finite(v.quality[0]) ? "GI "+v.quality[0] : "GI unknown";
const label = v => "#"+v.stage+" · "+run(v).label;
const find = token => views.find(v=>v.key===token);
let selected = find(location.hash.slice(1)) || find(focus) || views[0];
let visible = [], same = null, sort = "", reverse = false;
let previousFilters = null;
const maxTime = Math.max(1,...views.map(v=>Math.max(v.frame_ms||0,v.p99_frame_ms||0)));
const headerButtons = [...document.querySelectorAll("[data-sort]")];
link("home",links.index);
link("planet",links["planet-review"]);
link("field",links["field-review"]);
runs.forEach((r,i)=> $("run").add(new Option(r.label,String(i))));
const plural=(n,key)=>n+" "+key+(n===1?"":"s");
$("summary").textContent = [plural(runs.length,"run"),plural(views.length,"view"),plural(views.filter(v=>v.graphics).length,"GPU breakdown")].join(" · ");

function note(text){$("info").append(el("p","",text));}
function subtitle(text){$("info").append(el("h3","",text));}
function pair(name,value){
  const row=el("div","flex");
  row.append(el("span","",name),el("b","",value));
  $("info").append(row);
}
function dialog(title){
  $("heading").textContent = title;
  $("info").replaceChildren();
  if (!$("panel").open) $("panel").showModal();
  $("panel").scrollTop=0;
}
function guide(){
  dialog("Reading the numbers");
  subtitle("Frame time and FPS");
  note("FPS is the number of frames delivered per second over the whole AutoQA measurement. The mean is elapsed time per frame in milliseconds. Shorter is faster.");
  note("P99 is the time that 99% of frames met or beat. A large gap above the mean can indicate uneven motion. The thin yellow tick in each row marks P99.");
  subtitle("GPU and queue time");
  note("GPU ms is the mean GPU busy time sampled by Unreal. The graphics queue includes gaps between submissions. Its breakdown uses complete frames from the middle of the measurement, so the numbers can differ.");
  note("Select a color to inspect its timers. The function chart follows each timer’s parent path and counts only its own work. Nanite culling for shadow maps contributes to Shadows, for example. The base shading group includes many materials across the scene.");
  note("Older captures have names only. Their Main pass may combine work from several branches. TSR is temporal super resolution.");
  subtitle("Capture settings");
  note("Traced runs have Unreal Insights instrumentation. No trace means the command line and log show no timing trace. Clip indicates a video capture request. Tracing and recording can affect speed.");
  note("Compare the same camera with the same settings. GI is the recorded global illumination quality level. Active NPCs are characters with unpaused pose updates at the end of the measurement.");
}
function setup(){
  const v=selected, r=run(v), g=v.graphics;
  dialog("Run details");
  subtitle(label(v));
  note(v.title);
  pair("Run",r.wave);
  pair("Graphics device",known(r.gpu));
  pair("Output resolution",known(r.resolution));
  pair("Renderer",known(r.backend));
  pair("Global illumination",finite(v.quality[0])?"Level "+v.quality[0]:"Unknown");
  pair("Shadows",finite(v.quality[1])?"Level "+v.quality[1]:"Unknown");
  pair("Reflections",finite(v.quality[2])?"Level "+v.quality[2]:"Unknown");
  pair("Lumen indirect light",v.lumen===null?"Unknown":v.lumen?"Allowed":"Disabled");
  pair("NPC pose updates",v.no_npcs?"Spawning disabled":v.npc?v.npc[0]+" active of "+v.npc[1]:"Unknown");
  pair("Terrain settled",v.settled===null?"Unknown":v.settled?"Yes":"No");
  if (v.retiring) note(v.retiring+" cells from the previous camera were still retiring. Treat the timing as provisional.");
  for (const [key,val] of v.settings) pair(key,val);
  subtitle("Measurement");
  pair("Capture",traceName(v));
  pair("Video clip",v.clip===null?"Unknown":v.clip?"Requested":"No request");
  pair("AutoQA frames",nfmt(v.frames));
  pair("FPS",fmt(v.fps));
  pair("Mean frame",finite(v.frame_ms)?fmt(v.frame_ms)+" ms":"Unknown");
  pair("P99 frame",finite(v.p99_frame_ms)?fmt(v.p99_frame_ms)+" ms":"Unknown");
  pair("Average draw calls",nfmt(Math.round(v.draws??NaN)));
  for (const [name,n] of [["Game thread",v.game_ms],["Render thread",v.render_ms],["GPU busy",v.gpu_ms]]){
    pair(name,finite(n)?fmt(n)+" ms":"Unknown");
  }
  if (g){
    pair("Queue",g.queue);
    pair("Grouping",g.hierarchy?"Function from timer paths":"Timer names only");
    pair("Complete frames",nfmt(g.frames));
    pair("Alignment",g.aligned?"Trace marker":"Engine clock estimate");
  }
  note("Thread and GPU timings can overlap. NPC counts measure unpaused pose updates, including characters outside the camera view.");
}
const byTime = h => h.groups.map((_,i)=>i).filter(i=>h.groups[i]>0)
  .sort((a,b)=>h.groups[b]-h.groups[a]);
const scopeTime = (n,d=3) => n>0 && n<10**-d ? "< "+fmt(10**-d,d) : fmt(n,d);
function inspectSwitch(text,action){
  const button=el("button","inspect",text);
  button.onclick=action;
  $("info").append(button);
}
function paths(g,index){
  const h=g.hierarchy, selects=el("select"), query=el("input","scope-query");
  selects.setAttribute("aria-label","GPU function");
  selects.add(new Option("All functions · "+fmt(g.mean)+" ms","-1"));
  byTime(h).forEach(i=>selects.add(new Option(functions[i][0]+" · "+scopeTime(h.groups[i])+" ms",String(i))));
  selects.value=String(index);
  query.type="search";
  query.placeholder="Find a timer or parent";
  query.setAttribute("aria-label","Find a timer or parent");
  const totals=el("p","scope-total"), explanation=el("p"), list=el("div");
  totals.setAttribute("aria-live","polite");
  const chains=[];
  const events=h.nodes.map(([parent,raw,time,group])=>{
    const chain=parent<0?[raw]:[...chains[parent],raw];
    chains.push(chain);
    const clean=s=>s.replace(/^"|"$/g,"").split("%")[0].replace(/\([^)]*$/,"").trim().replace(/:$/,"")||"Unnamed scope";
    const parents=chain.slice(0,-1);
    const start=parents.findIndex(s=>!["Frame","SceneRender","RenderGraphExecute","Scene"].includes(s));
    const trail=start<0 ? [functions[group][0]] : parents.slice(start).map(clean);
    return {time,group,name:clean(raw),breadcrumb:trail.join(" › "),path:chain.join(" › ")};
  }).filter(x=>x.time>0).sort((a,b)=>b.time-a.time);
  const update=()=>{
    const pick=Number(selects.value), q=query.value.trim().toLowerCase();
    const rows=events.filter(x=>(pick===-1||x.group===pick) && x.path.toLowerCase().includes(q));
    const sum=rows.reduce((n,x)=>n+x.time,0);
    explanation.textContent=pick===-1
      ? "Each row counts only that timer’s own work. Expand a timer to see its complete path."
      : functions[pick][1];
    totals.textContent=scopeTime(sum)+" ms · "+fmt(100*sum/g.mean,1)+"% of queue · "+plural(rows.length,"path");
    list.replaceChildren();
    for(const x of rows){
      const item=el("div","flex scope"), row=el("details"), summary=el("summary","leaf",x.name);
      tint(item,x.group);
      summary.append(el("small","crumbs",x.breadcrumb));
      row.append(summary,el("code","",x.path));
      item.append(el("i"),row,el("b","",scopeTime(x.time)+" ms"));
      list.append(item);
    }
    if(!rows.length) list.append(el("p","","No matching timer paths."));
  };
  inspectSwitch("Group by timer name",()=>scopes(-1,true));
  $("info").append(selects,explanation,query,totals,list);
  selects.onchange=update;
  query.oninput=update;
  update();
}
function scopes(index,flat=false){
  const g=selected.graphics;
  if (!g) return;
  dialog("Graphics queue");
  subtitle(label(selected));
  note(g.frames+" complete frames · "+fmt(g.mean)+" ms mean · "+(g.aligned?"Trace marker":"Engine clock estimate"));
  if (g.hierarchy && !flat) return paths(g,index);
  if (g.hierarchy) inspectSwitch("Group by function",()=>scopes(-1));
  note("Timers with the same name are merged even when they belong to different passes.");
  const filters=el("select");
  filters.setAttribute("aria-label","GPU category");
  filters.add(new Option("All exclusive timers","-1"));
  groups.forEach((name,i)=>filters.add(new Option(name+" · "+fmt(g.groups[i])+" ms",String(i))));
  filters.value=String(index);
  const list=el("div");
  $("info").append(filters,list);
  const update=()=>{
    list.replaceChildren();
    for (const [group,name,time] of g.timers){
      if (Number(filters.value)!==-1 && Number(filters.value)!==group) continue;
      const item=el("div","flex scope");
      tint(item,group);
      item.append(el("i"),el("span","",name),el("b","",time<.01?"< 0.01 ms":fmt(time)+" ms"));
      list.append(item);
    }
    if (!list.children.length) list.append(el("p","","No recorded time in this group."));
  };
  filters.onchange=update;
  update();
  note("Each timer excludes its children. Groups follow the timer names. Remaining includes work outside the named passes and gaps recorded in parent scopes.");
}
function plot(v){
  const g=v.graphics;
  const title=$("chartTitle"), number=$("chartNumber"), chart=$("chart");
  chart.replaceChildren();
  if (g){
    const button=el("button","",g.hierarchy?"Queue by function ↗":"Queue by timer ↗");
    button.onclick=()=>scopes(-1);
    title.replaceChildren(button);
    number.textContent=fmt(g.mean)+" ms · "+g.frames+" frames";
    const bar=el("div","stack"),legend=el("div","legend");
    bar.setAttribute("aria-label","Exclusive queue times");
    const h=g.hierarchy;
    const order=h?byTime(h):groups.map((_,i)=>i);
    if(h) legend.classList.add("functional");
    order.forEach(i=>{
      const name=h?functions[i][0]:groups[i];
      const value=(h||g).groups[i],desc=name+" · "+scopeTime(value,2)+" ms";
      if (value>0){
        const segment=el("button");
        segment.style.flex=String(value)+" 1 0";
        tint(segment,i);
        segment.title=desc;
        segment.setAttribute("aria-label",desc);
        segment.onclick=()=>scopes(i);
        bar.append(segment);
      }
      const key=el("button");
      const cost=el("b","",scopeTime(value,2));
      cost.append(el("small",""," ms"));
      key.append(el("i"),el("span","",name),cost);
      key.onclick=()=>scopes(i);
      tint(key,i);
      legend.append(key);
    });
    chart.append(bar,legend);
  }else{
    title.textContent="Overlapping timings";
    number.textContent=nfmt(v.frames)+" frames";
    const box=el("div","lanes");
    const values=[["Game thread",v.game_ms],["Render thread",v.render_ms],["GPU busy",v.gpu_ms]];
    const span=Math.max(1,v.frame_ms||0,...values.map(pair=>pair[1]||0));
    for (const [title,time] of values){
      const row=el("div"),meter=el("i");
      meter.style.setProperty("--size",pct(time/span*100));
      row.append(el("span","",title),meter,el("b","",finite(time)?fmt(time)+" ms":"—"));
      box.append(row);
    }
    chart.append(box);
  }
}
function paint(v,save=true){
  selected=v;
  const r=run(v);
  $("scene").textContent=v.title+(v.settled===false?" · still streaming":"");
  $("eyebrow").textContent="#"+v.stage+" · "+(v.suite||"AutoQA");
  $("runname").textContent=r.label;
  $("capture").className=captureClass(v);
  $("capture").textContent=captureName(v);
  $("fps").textContent=fmt(v.fps,1);
  for (const [id,val] of [["avg",v.frame_ms],["tail",v.p99_frame_ms]]){
    $(id).textContent=fmt(val,1);
    if (finite(val)) $(id).append(el("small","","ms"));
  }
  $("spec").textContent=[r.gpu,r.resolution,lighting(v),population(v)].filter(Boolean).join(" · ");
  link("shot",v.image);
  link("full",v.image);
  link("gallery",v.gallery);
  $("blank").hidden=!!v.image;
  if (v.image && $("image").getAttribute("src")!==v.image) $("image").src=v.image;
  if (v.image) $("image").alt=v.title+" in "+r.label; else $("image").removeAttribute("src");
  plot(v);
  $("same").textContent=same!==null?"All views ×":"Same camera";
  $("same").setAttribute("aria-pressed",String(same!==null));
  $("same").disabled=same===null && views.filter(other=>other.stage===v.stage).length<2;
  $("prev").disabled=$("next").disabled=visible.length<2;
  for (const tr of $("rows").children){
    const active=tr.dataset.key===v.key;
    tr.classList.toggle("active",active);
    tr.querySelector("button").setAttribute("aria-pressed",String(active));
  }
  $("live").textContent=v.title+" · "+r.label+" · "+fmt(v.fps,1)+" FPS";
  if (save && location.hash!=="#"+v.key) history.replaceState(null,"","#"+v.key);
}
function go(v){
  if (!v) return;
  paint(v);
  if ($("selected").getBoundingClientRect().top<0) $("selected").scrollIntoView({block:"start"});
}
function step(d){
  if (visible.length<2) return;
  go(visible[(visible.indexOf(selected)+d+visible.length)%visible.length]);
}
function row(v){
  const tr=el("tr");
  tr.dataset.key=v.key;
  const title=el("td"),show=el("button");
  show.setAttribute("aria-label","Inspect "+v.title+" in "+run(v).label);
  show.append(el("span","stage","#"+v.stage),el("span","",v.title+(v.settled===false?" · still streaming":"")));
  title.append(show);
  const status=el("td");
  status.append(el("span",captureClass(v),captureName(v)));
  tr.append(title,el("td","",run(v).label),status);
  const fields=[["FPS","fps"],["Mean ms","frame_ms"],["P99 ms","p99_frame_ms"],["GPU ms","gpu_ms"]];
  for (const [name,key] of fields){
    const cell=el("td","num");
    cell.append(el("span","",name),document.createTextNode(fmt(v[key],1)));
    tr.append(cell);
  }
  const col=el("td","scale"),track=el("i");
  col.setAttribute("aria-hidden","true");
  col.title="Mean and P99 on a shared scale up to "+fmt(maxTime,1)+" ms";
  track.style.setProperty("--mean",pct(100*v.frame_ms/maxTime));
  track.style.setProperty("--tail",pct(100*v.p99_frame_ms/maxTime));
  track.style.setProperty("--known",finite(v.p99_frame_ms)?"1":"0");
  col.append(track);
  tr.append(col);
  tr.onclick=()=>go(v);
  return tr;
}
function value(v){
  if (sort==="label") return run(v).label;
  if (sort==="capture") return captureName(v);
  return v[sort];
}
function refresh(){
  const search=$("query").value.toLowerCase().trim().split(/\s+/);
  const chosen=$("run").value,kind=$("type").value;
  visible=views.filter(v=>{
    const r=run(v);
    if (chosen!=="" && Number(chosen)!==v.run) return false;
    if (same!==null && v.stage!==same) return false;
    if (kind==="passes" && !v.graphics) return false;
    if (kind==="clip" && !v.clip) return false;
    if (kind==="clean" && (v.clip!==false || r.trace!=="plain")) return false;
    if ((kind==="plain" || kind==="traced") && r.trace!==kind) return false;
    const text=[v.title,v.suite,r.label,r.wave,"#"+v.stage,"#"+String(v.stage).padStart(2,"0")].join(" ").toLowerCase();
    return search.every(word=>text.includes(word));
  });
  if (sort) visible.sort((a,b)=>{
    const x=value(a), y=value(b);
    if (x==null || y==null) return Number(x==null)-Number(y==null);
    return (typeof x==="string" ? x.localeCompare(y) : x-y)*(reverse?-1:1);
  });
  for (const button of headerButtons) {
    const th=button.parentNode;
    if (sort===button.dataset.sort) th.setAttribute("aria-sort",reverse?"descending":"ascending");
    else th.removeAttribute("aria-sort");
  }
  $("found").textContent=visible.length===views.length?String(visible.length):visible.length+" / "+views.length;
  $("empty").hidden=visible.length>0;
  $("rows").replaceChildren(...visible.map(row));
  const next=visible.length && !visible.includes(selected)?visible[0]:selected;
  paint(next,next!==selected);
}
$("same").onclick=()=>{
  const fields=["query","run","type"];
  if (same===null){
    same=selected.stage;
    previousFilters=fields.map(id=>$(id).value);
    fields.forEach(id=>$(id).value="");
  }else{
    same=null;
    fields.forEach((id,i)=>$(id).value=previousFilters[i]);
  }
  refresh();
};
$("query").oninput=refresh;
$("run").onchange=$("type").onchange=refresh;
$("reset").onclick=()=>{
  same=null;
  for (const id of ["query","run","type"]) $(id).value="";
  refresh();
};
$("order").onchange=()=>{
  const mode=$("order").value;
  sort=mode.slice(0,-1);
  reverse=mode.endsWith("-");
  refresh();
};
for (const button of headerButtons) button.onclick=()=>{
  const key=button.dataset.sort;
  reverse=sort===key?!reverse:["_ms","fps"].some(s=>key.endsWith(s));
  sort=key;
  const code=sort+(reverse?"-":"+");
  $("customOrder")?.remove();
  if (![...$("order").options].some(option=>option.value===code)){
    const option=new Option(button.textContent+(reverse?" ↓":" ↑"),code);
    option.id="customOrder";
    $("order").add(option);
  }
  $("order").value=code;
  refresh();
};
$("prev").onclick=()=>step(-1);
$("next").onclick=()=>step(1);
$("guide").onclick=guide;
$("settings").onclick=setup;
$("close").onclick=()=>$("panel").close();
$("panel").addEventListener("click",e=>{if(e.target===$("panel")) $("panel").close();});
$("return").onclick=e=>{e.preventDefault();$("selected").scrollIntoView({block:"start"});};
window.addEventListener("keydown",e=>{
  if ($("panel").open || e.altKey || e.ctrlKey || e.metaKey || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  if (e.key==="ArrowLeft" || e.key==="ArrowRight"){e.preventDefault(); step(e.key==="ArrowRight"?1:-1);}
});
window.addEventListener("hashchange",()=>{
  const v=find(location.hash.slice(1));
  if (v){$("reset").click(); go(v);}
});
refresh();

</script>
</body>
</html>
'''

if __name__ == "__main__":
    main()
