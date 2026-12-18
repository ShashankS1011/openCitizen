#!/usr/bin/env python3
"""Check the stationary Arden captures and attach their timings to a review.

Examples from the project root
  python3 -B Tools/qa/grass_measurements.py --pair fieldraw04_24 fulltop04_24 384
  python3 -B Tools/qa/grass_measurements.py --gallery full-shots.json
The gallery mode resolves the actual original PNG of each side and refuses
to mix controls. GPU memory is sampled for the measured window only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
from functools import lru_cache
import io
import json
from pathlib import Path
import re

if __package__:
    from . import performance_review as perf, terrain_cost as terrain
else:
    import performance_review as perf
    import terrain_cost as terrain

RADIUS = {344: 6818, 382: 6826, 383: 3961, 384: 297, 385: 3040}
VARIABLE = {"autoqashotdir", "abslog", "tracefile", "autoqaplan", "streamgraceseconds",
            "fullgrassm", "fullframegrass", "fieldcontrol", "fieldfrustum", "surveygrassm"}
ISSUES = re.compile(r"buffer overflow detected|GPU.?Scene.{0,32}(?:overflow|exceeded)|"
                    r"VK_ERROR_DEVICE_LOST|out of video memory|out of device memory",re.I)


def samples(text, csvtext, sid):
    # Both sources are UTC on the game machine. Include neither the startup
    # allocation high-water mark nor memory belonging to other cameras.
    def when(tag):
        m = re.findall(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d+)\][^\n]*"
                       rf"\[auto-qa\] {tag} #{sid}\s", text, re.M)
        if len(m)!=1:
            raise ValueError(f"#{sid} expected one {tag} timestamp")
        return dt.datetime.strptime(m[0],"%Y.%m.%d-%H.%M.%S:%f")
    begin,end = when("STREAM"),when("VIEW")
    values=[]
    for row in csv.reader(io.StringIO(csvtext)):
        if not row:
            continue
        t=dt.datetime.strptime(row[0],"%Y/%m/%d %H:%M:%S.%f")
        if begin<=t<=end:
            used,total,load=map(int,row[1:])
            if not 0<used<=total or not 0<=load<=100:
                raise ValueError(f"Invalid device data at {t}")
            values.append(used)
    return max(values,default=None),len(values)


def setup_seconds(log, sid):
    """Total wall time to reach the settled state, including the QA warm-up."""
    matches=re.findall(rf"\[auto-qa\] STREAM #{sid} elapsed=(\d+(?:\.\d+)?) settled=1\b",log)
    if len(matches)!=1:
        raise ValueError(f"#{sid} missing or repeated settled time")
    return float(matches[0])


def population(text, sid):
    rows=re.findall(rf"^\[.*?\[auto-qa\] COVER #{sid} ([^\n]+)",text,re.M)
    if len(rows)!=1:
        raise ValueError(f"#{sid} missing or repeated cover report")
    c={k:int(v) for k,v in re.findall(
        r"\b(trees|cover|records|retiring|grouped|clumps|directInFrame|groupedTufts|fieldMode|cards|roots)=(\d+)\b",rows[0])}
    required={"trees","cover","records","retiring","grouped","clumps"}
    if not required<=c.keys() or c["retiring"] or c["trees"]<1:
        raise ValueError(f"#{sid} unresolved population")
    h=re.search(r"\bagl=(\d+(?:\.\d+)?)",rows[0])
    if not h:
        raise ValueError(f"#{sid} missing altitude")
    c["agl"]=float(h[1])
    direct=c["records"]-c["grouped"]
    if not (0<=direct<=c["records"]<=c["cover"] and c["clumps"]==direct+c.get("groupedTufts",0)
            and 0<=c.get("directInFrame",0)<=direct):
        raise ValueError(f"#{sid} inconsistent instance or tuft counts")
    return c


def grouped(text, sid, counts):
    # Require a separate build record for the same stage and reconcile
    # both numbers with what the components actually report after sampling.
    parts=re.split(r"\[auto-qa\] stage \d+/\d+ \(#(\d+) ",text)
    stages=[p for k,p in zip(parts[1::2],parts[2::2]) if int(k)==sid]
    records=re.findall(r"\[field-geometry\] ([^\n]+)",stages[0]) if len(stages)==1 else []
    if len(records)!=1:
        raise ValueError(f"#{sid} unverified geometry")
    data=dict(re.findall(r"(\w+)=(\d+(?:\.\d+)?)",records[0]))
    keys={"target","groupedTufts","groups","uploaded","exposedEdge","extent","centreTufts"}
    if not keys<=data.keys():
        raise ValueError(f"#{sid} incomplete geometry report")
    tufts=int(data["groupedTufts"])
    groups=int(data["groups"])
    target=float(data["target"])
    if (not groups or tufts!=counts.get("groupedTufts") or not 12*groups<=tufts<=97*groups
            or groups!=counts["grouped"] or groups!=int(data["uploaded"])
            or abs(target-tufts)>max(target*.005,64) or int(data["exposedEdge"])
            or float(data["extent"])<RADIUS.get(sid,7400) or not 0<int(data["centreTufts"])<=tufts):
        raise ValueError(f"#{sid} density, reach or upload failed")
    return data


def streamed(log, sid, counts, opts, material):
    """Cross-check the camera, rendered instances and selected material together.

    A card may overlap real geometry. Count it as a draw instance, never as
    another copy of all of its plants. The optical layer has no instance count.
    """
    if "ardengrasslod" not in opts:
        if counts.get("fieldMode") or "Sward" in material:
            raise ValueError(f"#{sid} field active without a matching switch")
        return
    if opts["ardengrasslod"] not in ("1","2","3","4"):
        raise ValueError(f"#{sid} unexpected LOD mode")
    mode=int(opts["ardengrasslod"])
    family=r"Sward(?:Inland|Low|Walk)?27"
    if "ardenflightmeadow" in opts:
        if "ardenflightground" not in opts or opts["ardenflightmeadow"]:
            raise ValueError(f"#{sid} missing live meadow selector")
        family+="|SwardMeadow30"
    if "ardenflightclose" in opts:
        if "ardenflightmeadow" not in opts or opts["ardenflightclose"]:
            raise ValueError(f"#{sid} missing close selector prerequisites")
        family+="|SwardRise31"
        family+="|Sward"+("Relief" if "ardenflightrelief" in opts else "")+"(?:Step|Foot)31"
    if "ardenflightrelief" in opts and ("ardenflightclose" not in opts or opts["ardenflightrelief"]):
        raise ValueError(f"#{sid} relief trials need close ground")
    if "ardenflightground" in opts:
        if ("swardplateau" in opts or "traceflightground" not in opts
            or mode not in (1,2) or opts["ardenflightground"]):
            raise ValueError(f"#{sid} mixed or unmeasured flight materials")
    if "swardplateau" in opts or "ardenflightground" in opts:
        family+="|SwardPlateau(?:Wide|Bench)28"
    if (opts.get("ardenband")!="5" or not {"norhithread","tracefieldcover"}<=opts.keys()
        or {"fullframegrass","fieldcontrol","fieldfrustum","ardenair","ardenwalk"} & opts.keys()
        or counts.get("fieldMode")!=mode or not {"cards","roots","groupedTufts"}<=counts.keys()
        or not re.fullmatch(rf"/Game/Planet/(M_PlanetGround_Arden_(?:{family}))\.\1",material)
        or "[field-pages] enabled mode="+str(mode) not in log
        or "returning to native scatter" in log):
        raise ValueError(f"#{sid} missing or mixed grass modes")
    groups,roots,cards=counts["grouped"],counts["roots"],counts["cards"]
    tufts=counts["groupedTufts"]
    if (groups+roots!=counts["records"] or groups+roots+cards>counts["cover"]
        or not 12*groups<=tufts<=97*groups or (mode!=2 and cards)
        or (mode==3 and (groups or roots)) or (mode==4 and not groups)
        or (sid in (344,382,383) and mode!=3 and (not groups or not roots))
        or (sid in (344,382,383,384,391) and mode==2 and not cards)):
        raise ValueError(f"#{sid} inconsistent card or plant counts")
    if mode==3:
        return
    # A stage can reuse an already published camera. Use the last completed
    # upload preceding its measurement. Reject any remapping during sampling.
    start=re.search(rf"\[auto-qa\] STREAM #{sid} ",log)
    stop=re.search(rf"\[auto-qa\] COVER #{sid} ",log)
    if not start or not stop or start.start()>=stop.start():
        raise ValueError(f"#{sid} no stable timing boundary")
    commits=re.findall(r"\[field-pages\] mode=(\d+) commit=(\d+) ([^\n]+)",log[:start.start()])
    if not commits or "[field-pages] mode=" in log[start.start():stop.start()]:
        raise ValueError(f"#{sid} missing or late foliage upload")
    active,sequence,detail=commits[-1]
    uploaded={k:int(v) for k,v in re.findall(r"\b(groups|roots|tufts|cards)=(\d+)\b",detail)}
    if (int(active)!=mode or not int(sequence) or uploaded!=dict(
            groups=groups,roots=roots,tufts=counts["clumps"],cards=cards)):
        raise ValueError(f"#{sid} upload and live field disagree")


@lru_cache(maxsize=20)
def load(root,name):
    if not perf.SAFE_WAVE.fullmatch(name):
        raise ValueError("Unexpected capture name")
    folder=root/name
    log=(folder/"auto_qa.log").read_text(errors="replace")
    info=perf.run_info(log)
    opts=info["flags"]
    checks={"fieldcover":"3", "grassfraction":"1","rdgasynccompute":"0","foreststreamm":"4500"}
    if (ISSUES.search(log) or info["trace"]!="traced" or info["resolution"]!="1920 × 1080"
        or info["backend"]!="Vulkan SM6" or not info["gpu"]
        or not {"autoqa","surveywater","nofielddrawlimit","nonpcs","nosound","ardenground"}<=opts.keys()
        or any(opts.get(k)!=v for k,v in checks.items())
        or Path(opts.get("tracefile","")).name!=name+".utrace"
        or Path(opts.get("autoqashotdir","")).name!="AutoQA_"+name
        or {"referencegroundcost","referencenotrees","priornaturalcull"} & opts.keys()):
        raise ValueError(f"{name} failed to validate graphics settings or frame health")
    metrics=terrain.read(folder/"auto_qa_metrics.json")
    if any(metrics["total_hygiene"].values()) or metrics.get("sample_violations"):
        raise ValueError(f"{name} QA violations")
    trace=terrain.read(folder/"gpu_frame_cost.json")
    ids=terrain.ARDEN+terrain.APPROACH
    rows=terrain.index(metrics["views"],"id",ids,name)
    timing=terrain.index(trace["views"],"stage",ids,name)
    vram=root/(name+".vram.csv")
    return log,info,rows,timing,trace["queue"],vram.read_text() if vram.is_file() else ""


def measure(root,name,sid,*,lod=False):
    log,info,rows,timing,queue,vram=load(root,name)
    view=rows[sid]
    report=timing[sid]
    c=population(log,sid)
    opts=info["flags"]
    if (not info["stream"].get(sid) or not view["interaction"].get("passed")
        or not re.search(rf"\[texels\] #{sid} render=100\.0% ", log)
        or info["light"][sid].get("r.lumen.diffuseindirect.allow")!=1):
        raise ValueError(f"{name} #{sid} incomplete, reduced rendering or lighting disabled")
    if not lod and "ardengrasslod" in opts:
        raise ValueError(f"{name} requires a distance representation comparison")
    terrain.checked_row("pages" if lod else "raw",view,report,queue,info,c)
    pass_ms=perf.hierarchy(report,name)["groups"]
    peak,count=samples(log,vram,sid)
    copy=grouped(log,sid,c) if "fullframegrass" in opts else {}
    if not copy and c["grouped"] and not (lod and "ardengrasslod" in opts):
        raise ValueError(f"{name} unreported groups")
    ground=re.findall(rf"\[texels\] #{sid} ground=(\S+)",log)
    if len(ground)!=1 or "M_PlanetGround_Arden" not in ground[0]:
        raise ValueError(f"{name} incorrect material")
    if lod:
        streamed(log,sid,c,opts,ground[0])
    context=(info["gpu"],info["backend"],info["light"][sid],ground[0],
             {k:v for k,v in opts.items() if k not in VARIABLE},view["note"],c["trees"],c["cover"]-c["records"]-c.get("cards",0))
    data=dict(wave=name,stage=sid,frame_ms=view["frame_ms"],fps=view["fps"],p99_ms=view["p99_frame_ms"],
              gpu_ms=view["gpu_ms"],trace_frames=report["frames"],base_ms=round(pass_ms[perf.BASE],2),
              visibility_ms=round(pass_ms[perf.VISIBILITY],2),shading_ms=round(pass_ms[perf.SHADING],2),
              peak_mib=peak,memory_samples=count,trees=c["trees"],records=c["records"],tufts=c["clumps"],
              grouped=c["grouped"],grouped_tufts=c.get("groupedTufts",0),direct_in_frame=c.get("directInFrame"),
              grouped_centres=int(copy["centreTufts"]) if copy else None,radius_m=int(opts["fullgrassm"]),
              extent_m=int(float(copy["extent"])) if copy else None,
              moved_groups=int(copy["offsetGroups"]) if "offsetGroups" in copy else None,
              setup_s=setup_seconds(log,sid),build_s=round(sum(float(copy[k]) for k in ("depth","place","upload")),3) if copy else None)
    if lod:
        data.update(mode=c.get("fieldMode",0),cards=c.get("cards",0),roots=c["records"]-c["grouped"])
    return context,data


def compare(root,prior,now,sid):
    a,left=measure(root,prior,sid)
    b,right=measure(root,now,sid)
    if a!=b:
        raise ValueError(f"#{sid} unmatched camera, scene, settings or material")
    if prior.rsplit("_",1)[-1]!=now.rsplit("_",1)[-1]:
        raise ValueError(f"#{sid} mixed builds")
    if not right["extent_m"] and right["radius_m"]<RADIUS[sid]:
        raise ValueError(f"#{sid} insufficient range for the complete view")
    return [left,right]


def compare_surface(root,prior,now,sid):
    """Allow only the Arden ground shader to change between full-field runs."""
    controls,left=measure(root,prior,sid)
    trial,right=measure(root,now,sid)
    # The selected material path and opt-in ground switch are the only
    # differences allowed. Check every draw population and the actual GPU.
    if prior.rsplit("_",1)[-1]!=now.rsplit("_",1)[-1]:
        raise ValueError(f"#{sid} mixed builds")
    def stable(c):
        return (*c[:3],{k:v for k,v in c[4].items() if k not in {"ardenband","ardenwalk"}},*c[5:])
    if stable(controls)!=stable(trial) or controls[3]==trial[3]:
        raise ValueError(f"#{sid} unmatched shader comparison")
    same=("trees","records","tufts","grouped","grouped_tufts","direct_in_frame",
          "grouped_centres","radius_m","extent_m")
    if any(left[k]!=right[k] for k in same) or not left["extent_m"]:
        raise ValueError(f"#{sid} different vegetation in shader comparison")
    return [left,right]


def flight_assignment(log,sid,material,*,plateau):
    """Require a live binding in this view or a direct surface hit below it."""
    base=r"M_PlanetGround_Arden_"
    sub=base+(r"SwardPlateau(?:Wide|Bench)28" if plateau else r"Air(?:Near|Blend|Field)27")
    if plateau:
        ready=r"\[SwardPlateau\] mode=[12] [^\n]* ready=1\b"
        binding=r"\[SwardPlateau\] "+sub+r" assigned=[1-9][0-9]* live=[1-9][0-9]*\b"
    else:
        ready=r"\[FlightGround\] Air=2 ceiling=345\.00\b"
        binding=r"\[FlightGround\] Air assigned "+sub+r" remaining rise="
    start=re.search(rf"\[auto-qa\] stage \d+/\d+ \(#{sid} ",log)
    stop=re.search(rf"\[auto-qa\] STREAM #{sid} ",log)
    if not (start and stop and start.start()<stop.start() and re.search(ready,log[:start.start()])):
        raise ValueError(f"#{sid} flight shader never ready")
    if re.fullmatch(r"/Game/Planet/("+sub+r")\.\1",material):
        return
    # Underfoot the original shader can still be the correct one, e.g. a
    # grazing view with the cheaper material used on distant hills only.
    if not re.search(binding,log[start.start():stop.start()]):
        raise ValueError(f"#{sid} no observed flight shader assignment")


def live_assignment(log,sid,mode,*,meadow=False,required=False,close=False,require_close=False,inactive_close=False,relief=False,require_relief=False):
    """Require the exact material counts at settle, not an earlier camera's allocations."""
    start=re.search(rf"\[auto-qa\] stage \d+/\d+ \(#{sid} ",log)
    stop=re.search(rf"\[auto-qa\] STREAM #{sid} ",log)
    if not (start and stop and start.start()<stop.start()):
        raise ValueError(f"#{sid} missing flight survey boundaries")
    if mode and not re.search(rf"\[flight-surface\] mode={mode} ready=1\b",log[:start.start()]):
        raise ValueError(f"#{sid} flight materials not ready")
    survey=re.findall(rf"\[flight-surface\] survey #{sid} active=([01]) wide=(\d+) bench=(\d+) original=(\d+)\b(?: meadow=(\d+)\b)?"
                      r"(?: step=(\d+) foot=(\d+) rise=(\d+))?\s*$",
                      log[start.start():stop.start()],re.M)
    if len(survey)!=1:
        raise ValueError(f"#{sid} missing or ambiguous flight snapshot")
    active,wide,bench,original=map(int,survey[0][:4])
    fields=int(survey[0][4] or "0")
    if ((fields and not meadow) or (meadow and not survey[0][4]) or (required and fields==0)):
        raise ValueError(f"#{sid} meadow shader count did not match the launch")
    near=sum(int(count or 0) for count in survey[0][5:])
    if ((near and (not close or inactive_close)) or (require_close and not near) or
        (close and (not meadow or not survey[0][5] or "[flight-surface] close=1" not in log[:start.start()]))):
        raise ValueError(f"#{sid} close shader count did not match the launch")
    paired=sum(int(count or 0) for count in survey[0][5:7])
    if ((relief and not close) or (require_relief and not paired) or
        (relief!=("[flight-surface] relief=1" in log[:start.start()]))):
        raise ValueError(f"#{sid} no matching relief shader evidence")
    if (mode and (not active or wide+bench+fields+near==0)) or (not mode and active+wide+bench+original+fields+near):
        raise ValueError(f"#{sid} flight shader not used as requested")


def compare_flight_material(root,prior,now,sid,*,plateau=False,live=False,meadow_only=False,close_only=False,relief_only=False):
    """A paired material trial must preserve the entire vegetation population."""
    a,left=measure(root,prior,sid,lod=plateau)
    b,right=measure(root,now,sid,lod=plateau)
    field="ardenflightground" if live else ("swardplateau" if plateau else "ardenair")
    if meadow_only:
        field="ardenflightmeadow"
    if close_only:
        field="ardenflightclose"
    if relief_only:
        field="ardenflightrelief"
    flags=dict(b[4])
    variant_only=meadow_only or close_only or relief_only
    with_relief=live and "ardenflightrelief" in flags
    if with_relief and not variant_only:
        del flags["ardenflightrelief"]
    with_close=live and "ardenflightclose" in flags
    # Meadow can be isolated with the close selector armed only when the settled
    # survey proves all three close counts are present and zero.
    if with_close and (not variant_only or meadow_only):
        del flags["ardenflightclose"]
    with_meadow=live and "ardenflightmeadow" in flags
    if with_meadow and not variant_only:
        del flags["ardenflightmeadow"]
    mode=flags.pop(field,None)
    if (prior.rsplit("_",1)[-1]!=now.rsplit("_",1)[-1] or field in a[4] or
        mode!=("" if plateau else "2") or a[:3]!=b[:3] or a[4]!=flags or a[5:]!=b[5:]):
        raise ValueError(f"#{sid} unmatched flight shader comparison")
    same=("trees","records","tufts","grouped","grouped_tufts","direct_in_frame",
          "grouped_centres","radius_m","extent_m")
    if plateau:
        same+=("cards","mode","roots")
        if left["mode"] not in (1,2):
            raise ValueError(f"#{sid} unsupported plateau reference")
    elif not left["extent_m"]:
        raise ValueError(f"#{sid} missing full field")
    if any(left[k]!=right[k] for k in same):
        raise ValueError(f"#{sid} different flight vegetation")
    log=(root/now/"auto_qa.log").read_text(errors="replace")
    if live:
        if "traceflightground" not in flags or {"swardplateau","ardenair"} & flags.keys():
            raise ValueError(f"#{sid} mixed flight material trials")
        if variant_only and (flags.get("ardenflightground")!="" or ((close_only or relief_only)
                            and not with_meadow) or (relief_only and not with_close)):
            raise ValueError(f"#{sid} missing shared flight selector")
        live_assignment((root/prior/"auto_qa.log").read_text(errors="replace"),sid,
                        left["mode"] if variant_only else 0,meadow=close_only or relief_only,
                        close=relief_only,require_relief=relief_only)
        live_assignment(log,sid,left["mode"],meadow=with_meadow,required=meadow_only,
                        close=with_close,require_close=close_only,inactive_close=meadow_only,relief=with_relief,
                        require_relief=relief_only)
    else:
        flight_assignment(log,sid,b[3],plateau=plateau)
    return [left,right]


def compare_live(root,prior,now,sid):
    return compare_flight_material(root,prior,now,sid,plateau=True,live=True)


def compare_meadow(root,prior,now,sid):
    return compare_flight_material(root,prior,now,sid,plateau=True,live=True,meadow_only=True)


def compare_close(root,prior,now,sid):
    return compare_flight_material(root,prior,now,sid,plateau=True,live=True,close_only=True)


def compare_relief(root,prior,now,sid):
    return compare_flight_material(root,prior,now,sid,plateau=True,live=True,relief_only=True)


def compare_plateau(root,prior,now,sid):
    return compare_flight_material(root,prior,now,sid,plateau=True)


def compare_placement(root,prior,now,sid):
    """Require all density decisions unchanged across a staggered-placement test."""
    controls,left=measure(root,prior,sid)
    trial,right=measure(root,now,sid)
    if prior.rsplit("_",1)[-1]!=now.rsplit("_",1)[-1]:
        raise ValueError(f"#{sid} mixed builds")
    opts=controls[4].copy()
    if "squaregrass" not in opts:
        raise ValueError(f"#{sid} missing original lattice")
    del opts["squaregrass"]
    if (*controls[:4],opts,*controls[5:])!=trial:
        raise ValueError(f"#{sid} unmatched placement comparison")
    same=("trees","records","tufts","grouped","grouped_tufts","direct_in_frame",
          "grouped_centres","radius_m","extent_m")
    if (any(left[k]!=right[k] for k in same) or not left["extent_m"]
            or left["moved_groups"]!=0 or not 0<(right["moved_groups"] or 0)<=right["grouped"]):
        raise ValueError(f"#{sid} different population or missing offsets")
    return [left,right]


def compare_lod(root,prior,now,sid,*,flight=False):
    """Same camera and quality. Only the representation is allowed to change."""
    a,left=measure(root,prior,sid,lod=True)
    b,right=measure(root,now,sid,lod=True)
    allowed={"ardengrasslod"}
    if flight:
        allowed.update(("ardenflightground","ardenflightmeadow","ardenflightclose","ardenflightrelief"))
        if (left["mode"] or left["extent_m"]!=7400 or right["mode"] not in (1,2) or
            allowed.intersection(a[4]) or a[4].get("traceflightground")!="" or
            b[4].get("ardenflightground")!="" or {"swardplateau","ardenair"} & b[4].keys()):
            raise ValueError(f"#{sid} missing full geometry control or live flight selector")
        for wave,opts,data in ((prior,a[4],left),(now,b[4],right)):
            live_assignment((root/wave/"auto_qa.log").read_text(errors="replace"),sid,data["mode"],
                            meadow="ardenflightmeadow" in opts,close="ardenflightclose" in opts,
                            relief="ardenflightrelief" in opts)
    def fixed(context):
        # The page-aware family has an additional coverage network on top of
        # the Arden ground graph. Keep all non-experimental flags identical.
        flags={k:v for k,v in context[4].items() if k not in allowed}
        return context[:3]+(flags,)+context[5:]
    if (prior.rsplit("_",1)[-1]!=now.rsplit("_",1)[-1] or fixed(a)!=fixed(b)
            or left["mode"]==right["mode"] or left["radius_m"]!=right["radius_m"]
            or not right["mode"] or (not left["mode"] and not left["extent_m"])):
        raise ValueError(f"#{sid} unmatched camera, build, setting, or missing full reference")
    if left["mode"] and a[3]!=b[3]:
        raise ValueError(f"#{sid} unexpected ground variation")
    if {left["mode"],right["mode"]}=={1,2}:
        if any(left[k]!=right[k] for k in ("roots","tufts","grouped","grouped_tufts")):
            raise ValueError(f"#{sid} billboards changed foreground density")
    return [left,right]


def compare_flight(root,prior,now,sid):
    """Compare the 7.4 km full field with the live flight stack in the same build."""
    return compare_lod(root,prior,now,sid,flight=True)


def gallery(root,source):
    path=root/source
    book=terrain.read(path)
    pairs=[]
    compare_fn={"grass":compare,"surface":compare_surface,"placement":compare_placement,"lod":compare_lod,
                "air":compare_flight_material,"plateau":compare_plateau,"live":compare_live,"meadow":compare_meadow,
                "close":compare_close,"flight":compare_flight,"relief":compare_relief}.get(book.get("comparison","grass"))
    if compare_fn is None:
        raise ValueError("Unsupported comparison")
    for shot in book["shots"]:
        paths=[Path(shot[k]) for k in ("prior","now")]
        if paths[0].name!=paths[1].name or any(len(p.parts)!=2 or not p.parts[0].startswith("early_") for p in paths):
            raise ValueError("Expected matching original screenshots")
        sid=int(paths[0].stem.split("_",1)[0])
        if paths[0].name!=terrain.LENSES[sid][0]+".png":
            raise ValueError("Camera name mismatch")
        pair=compare_fn(root,*(p.parts[0][6:] for p in paths),sid)
        pairs.extend(pair)
        shot["timings"]=pair
    dest=path.with_suffix(".csv")
    s=io.StringIO()
    writer=csv.DictWriter(s,fieldnames=pairs[0].keys())
    writer.writeheader()
    writer.writerows(pairs)
    dest.write_text(s.getvalue())
    path.write_text(json.dumps(book,ensure_ascii=False,indent=2)+"\n")
    print(f"Verified {len(pairs)//2} matched comparisons. Saved {dest}")


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--root",type=Path,default=perf.ROOT)
    action=arg.add_mutually_exclusive_group(required=True)
    action.add_argument("--pair",nargs=3,metavar=("REFERENCE","FULL","CAMERA"))
    action.add_argument("--gallery",type=Path)
    args=arg.parse_args()
    if args.pair:
        print(json.dumps(compare(args.root,*args.pair[:2],int(args.pair[2])),indent=2))
    else:
        gallery(args.root,args.gallery)

