#!/usr/bin/env python3
"""Build a standalone comparison of the 23b graphics queue captures.

python3 Tools/qa/terrain_cost.py --root Saved/Review --output Saved/Review/terrain-cost.html
Use --pelagos 24 to replace just the port pair with the later tree quartet.
Use --partial during collection. Missing or ineligible samples never become zeros.
"""
from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
import re
import sys

# Reuse the performance page's existing run and exclusive-timer verification.
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/"Tools/qa/performance_review.py").is_file())
if __package__ and (HERE/"performance_review.py").is_file():
    from .performance_review import graphics, run_info
else:
    sys.path.insert(0, str(ROOT/"Tools/qa"))
    from performance_review import graphics, run_info

ARDEN = (344, 382, 383, 384, 385)
APPROACH = (389, 390, 391)
PORT = (360, 24)
FIELDS = ("raw", "zero", "plain", "nil")
PAIRS = ("sea", "simple")
TREES = ("sea","bare","simple","neither")
WAVES = dict(zip(FIELDS+PAIRS, [x+"04_23b" for x in (
    "fieldraw", "fieldzero", "fieldplain", "fieldnil", "pelagos", "pelplain")]))
LATER = {**{k:WAVES[k] for k in FIELDS}, **dict(zip(TREES,
    ("pelagos04_24","pelbare04_24","pelplain04_24","pelnil04_24")))}
# Camera ID and internal name must both match. #344 and #382 share one eye point.
LENSES = {
    344: ("344_up_the_valley", "Up the valley", "Toward the summit", 1.72),
    382: ("382_arden_fescue", "Meadow grass", "5.6° down", 1.72),
    383: ("383_arden_graze", "Low pass", "18° down", 28),
    384: ("384_arden_grass_overhead", "Overhead", "56° down", 101),
    385: ("385_arden_valley_approach", "Valley approach", "32° down", 345),
    389: ("389_arden_kilometre", "One kilometre", "32° down", 1000),
    390: ("390_arden_four_hundred", "Four hundred metres", "32° down", 400),
    391: ("391_arden_hundred", "One hundred metres", "32° down", 100),
    360: ("360_tidewatch_port", "Tidewatch port", "Site datum", None),
    24: ("24_tidewatch_pelagos", "Tidewatch arrivals", "On foot", None),
}
TRIAL = {
    "raw":"Full scene", "zero":"Grass off", "plain":"Simple ground",
    "nil":"Simple, grass off", "sea":"Full scene", "simple":"Simple ground",
    "bare":"Trees hidden", "neither":"Simple, trees hidden"
}
OMIT = {"autoqashotdir","abslog","tracefile","referencegroundcost","referencenotrees"}
GRID = "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"
MEADOW = "/Game/Planet/M_PlanetGround_Arden.M_PlanetGround_Arden"
COAST = "/Game/Planet/M_PlanetGround.M_PlanetGround"


def read(path):
    def unique(kv):
        out={}
        for k,v in kv:
            if k in out:
                raise ValueError(f"{path.name} repeats {k}")
            out[k]=v
        return out
    return json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)


def index(rows, key, ids, source):
    result={}
    for row in rows:
        stage = row[key]
        if type(stage) is not int or stage not in ids or stage in result:
            raise ValueError(f"{source} unexpected or duplicate stage {stage!r}")
        if row.get("name") != LENSES[stage][0]:
            raise ValueError(f"{source} #{stage} camera label mismatch")
        result[stage]=row
    return result


def number(x, positive=True):
    return type(x) in (int,float) and math.isfinite(x) and (x>0 if positive else x>=0)


def parse_num(note,key):
    # An outpost's camera=1 means a camera was active. Only 'm' denotes a height.
    m=re.search(rf"(?<!\S){key}=(-?\d+(?:\.\d+)?)m(?=\s|$)",note)
    return float(m[1]) if m else None


def lens(view,cover):
    stage=view["id"]
    note=view.get("note","")
    if stage in ARDEN+APPROACH:
        z = parse_num(note,"above")
        if any(v!=LENSES[stage][3] for v in (z,parse_num(note,"camera"),cover.get("agl"))):
            raise ValueError(f"#{stage} measured height and camera specification disagree")
        return f"{z:g} m"
    if stage==360:
        # SpaceOutpostViews.h, 23b. Approach anchor (131,178,80), then rise along site up.
        rise=parse_num(note,"rise")
        if rise is not None and "world_tidewatch" in note and rise>=0:
            base=f"{80+rise:g} m site"
            return base+(f' · {cover["agl"]:.2f} m above terrain' if "agl" in cover else "")
    if stage==24 and "agl" in cover:
        return f'On foot · {cover["agl"]:.2f} m above terrain'
    return "On foot" if stage==24 else "Height unreported"


def get_cover(log):
    out={}
    for sid,s in re.findall(r"\[auto-qa\] COVER #(\d+)\s+([^\r\n]+)",log):
        stage=int(sid)
        if stage not in ARDEN+PORT or "trees=" not in s:
            continue
        if stage in out:
            raise ValueError(f"#{stage} repeated cover report")
        c = dict(re.findall(r"\b(agl|trees|cover|records|retiring|grouped)=(-?[\d.]+)",s))
        if len(c)!=6:
            raise ValueError(f"#{stage} incomplete cover report")
        c = {k:float(v) if k=="agl" else int(v) for k,v in c.items()}
        if (not math.isfinite(c["agl"]) or min(c["trees"],c["records"],c["retiring"])<0 or
            c["records"]>c["cover"] or (stage in ARDEN and c["grouped"])):
            raise ValueError(f"#{stage} unexpected field distribution")
        out[stage]=c
    return out


def surfaces(log):
    result={}
    for stage,stats in re.findall(r"\[auto-qa\] SURFACE #(\d+)\s+([^\r\n]+)",log):
        sid=int(stage)
        if sid in PORT:
            if sid in result:
                raise ValueError(f"#{sid} repeated surface diagnostic")
            d={k:int(v) for k,v in re.findall(r"\b(under_eye|pending|meshes|trees|cover)=(\d+)",stats)}
            if len(d)!=5 or not d["under_eye"] or d["pending"] or not d["meshes"]:
                raise ValueError(f"#{sid} incomplete terrain")
            result[sid]=d
    return result


def validate_flags(key,info,log,later=False):
    opts=info["flags"]
    ref=key in ("plain","nil","simple","neither")
    recording=(LATER if later else WAVES)[key]
    if ("referencegroundcost" in opts)!=ref or "autoqa" not in opts or info["trace"]!="traced":
        raise ValueError(f"{key} ground control or tracing mismatch")
    if not all((info["resolution"],info["backend"],info["gpu"])):
        raise ValueError(f"{key} missing capture settings")
    if (Path(opts.get("autoqashotdir","")).name != "AutoQA_"+recording
        or Path(opts.get("tracefile","")).name != recording+".utrace"):
        raise ValueError(f"{key} run label mismatch")
    if (opts.get("rdgasynccompute")!="0" or "nosound" not in opts
        or ("nonpcs" in opts)!=(key in FIELDS or later)):
        raise ValueError(f"{key} unexpected audio, NPC or async setting")
    if ("referencenotrees" in opts)!=(key in ("bare","neither")):
        raise ValueError(f"{key} wrong tree control")
    if key in FIELDS:
        if (opts.get("grassfraction") != ("0" if key in ("zero","nil") else "1")
                or opts.get("fieldcover")!="3" or opts.get("fullgrassm")!="158"
                or "ardenground" not in opts or "[ArdenGround] material=/Game/Planet/M_PlanetGround_Arden." not in log):
            raise ValueError(f"{key} unexpected grass or Arden material control")
    ignore=OMIT | ({"grassfraction"} if key in FIELDS else set())
    return {k:v for k,v in opts.items() if k not in ignore}


def verify_material(key,views,log):
    # Check the surface that actually reached each camera. An ineffectual
    # runtime switch is not a valid shader reference.
    wanted = GRID if key in ("plain","nil","simple","neither") else MEADOW if key in FIELDS else COAST
    got = {}
    for sid,mat in re.findall(r"\[texels\] #(\d+) ground=(\S+)",log):
        got.setdefault(int(sid),[]).append(mat)
    for sid,v in views.items():
        if v.get("frames") and not v.get("skipped") and got.get(sid)!=[wanted]:
            raise ValueError(f"{key} #{sid} missing, repeated or wrong ground material")


def checked_row(key,view,report,queue,info,cover,surface=None,later=False):
    sid=view["id"]
    label=f"{key} #{sid}"
    frames=view.get("frames")
    if (view.get("skipped") or not frames) and not report:
        return None
    if (view.get("skipped") or type(frames) is not int or frames<=0
            or not all(number(view.get(k)) for k in ("fps","frame_ms","gpu_ms"))):
        raise ValueError(f"{label} invalid measured view")
    if view.get("interaction",{}).get("probed") and not view["interaction"].get("passed"):
        raise ValueError(f"{label} camera failed")
    if any(view.get("hygiene",{}).values()):
        raise ValueError(f"{label} QA hygiene fault")
    if info["stream"].get(sid) is False or "settled=0" in view.get("note",""):
        raise ValueError(f"{label} streaming still active")
    if not info["light"].get(sid):
        raise ValueError(f"{label} lighting settings absent")
    if surface and cover and any(cover[k]!=surface[k] for k in ("trees","cover")):
        raise ValueError(f"{label} conflicting population diagnostics")
    if later and sid in PORT:
        if not cover or cover["retiring"] or info["stream"].get(sid) is not True or cover["trees"]<=0:
            raise ValueError(f"{label} no settled Pelagos population")
        if info["people"].get(sid,{}).get("visible",0):
            raise ValueError(f"{label} NPCs remained visible")
    if key in FIELDS:
        if not cover or cover["retiring"] or not info["stream"].get(sid):
            raise ValueError(f"{label} unresolved field")
        if key in ("zero","nil") and cover["records"]:
            raise ValueError(f"{label} grass-off still has grass records")
        if key in ("raw","plain") and not cover["records"] and sid!=385:
            raise ValueError(f"{label} no grass loaded")
    z=lens(view,cover)
    row=dict(key=key, stage=sid, name=view["name"], height=z, fps=view["fps"],
             qa=frames, qa_ms=view["frame_ms"], busy=view["gpu_ms"], n=None, us=None,
             records=cover.get("records"), settled=info["stream"].get(sid),
             light=info["light"].get(sid,{}), nearby=info.get("people",{}).get(sid,{}).get("within_12m"),
             population=cover or surface,
             place=(view.get("note",""),cover.get("trees"),cover.get("cover",0)-cover.get("records",0),
                    surface.get("meshes") if surface else None))
    if report is None:
        return row
    if not isinstance(queue,str) or not number(report.get("mean_ms")):
        raise ValueError(f"{label} missing queue or mean")
    checked=graphics(view,report,queue)
    if (checked["frames"]<4 or not number(report.get("recorded_frame_ms")) or
            not number(report.get("recorded_ms")) or not number(report.get("begin"),False)
            or not number(report.get("end")) or report.get("alignment") not in ("marker","initialization clock")
            or checked["frames"]*checked["mean"]>(report["end"]-report["begin"])*1000+.02+checked["frames"]*.0005):
        raise ValueError(f"{label} missing or inconsistent trace window")
    row.update(n=checked["frames"], us=round(1000*checked["mean"]), align=report["alignment"])
    return row


def wave(root,key,later=False):
    where=root/(LATER if later else WAVES)[key]
    metrics=where/"raw/auto_qa_metrics.json"
    if not metrics.exists():
        metrics=where/"auto_qa_metrics.json"
    logpath=where/"auto_qa.log"
    if not logpath.exists():
        logpath=root/(where.name+".runlog")
    gpu=where/"gpu_frame_cost.json"
    if not metrics.exists():
        if gpu.exists():
            raise ValueError(f"{key} missing corresponding QA measurements")
        return None
    ids=ARDEN if key in FIELDS else PORT
    capture=read(metrics)
    if capture.get("sample_violations") or any(capture.get("total_hygiene",{}).values()):
        raise ValueError(f"{key} flagged QA capture")
    views=index(capture["views"],"id",ids,key)
    log=logpath.read_text(errors="replace")
    info=run_info(log)
    opts=validate_flags(key,info,log,later)
    verify_material(key,views,log)
    c=get_cover(log)
    s=surfaces(log)
    report=read(gpu) if gpu.is_file() else {"views":[]}
    rows=index(report["views"],"stage",ids,key)
    if rows.keys()-views.keys():
        raise ValueError(f"{key} orphaned measurement")
    queue=report.get("queue")
    views={sid:checked_row(key,v,rows.get(sid),queue,info,c.get(sid,{}),s.get(sid),later) for sid,v in views.items()}
    return dict(views=views,opts=opts,hw=(info["resolution"],info["gpu"],info["backend"]),queue=queue)


def effects(cell,trees=False):
    """All values below are integer microseconds, from 3-decimal queue means."""
    def diff(a,b):
        return a-b if a is not None and b is not None else None
    r,z,p,n=(cell.get(k) for k in (TREES if trees else FIELDS))
    result=dict(grass=diff(r,z),ground=diff(r,p),combined=diff(r,n),
        base=n,grass_simple=diff(p,n),ground_bare=diff(z,n),
        joint=diff(diff(r,z),diff(p,n)))
    return {k.replace("grass","trees"):v for k,v in result.items()} if trees else result


def match(captures,stage,keys):
    rows={k:captures[k]["views"].get(stage) if captures[k] else None for k in keys}
    good=[v for v in rows.values() if v]
    if good:
        for v in good:
            k=v["key"]
            if v["light"]!=good[0]["light"] or v["place"]!=good[0]["place"] or v["height"]!=good[0]["height"]:
                raise ValueError(f"{k} #{stage} camera, lighting or other cover mismatch")
            if captures[k]["opts"]!=captures[good[0]["key"]]["opts"]:
                raise ValueError(f"{k} unmatched launch options")
        if len({v["align"] for v in good if v["us"] is not None})>1:
            raise ValueError(f"#{stage} trace alignment mismatch")
        if len({v["records"] for v in good if v["key"] in ("raw","plain")})>1:
            raise ValueError(f"#{stage} grass distribution differs")
        if keys==TREES and any(v["population"]!=good[0]["population"] for v in good):
            raise ValueError(f"#{stage} Pelagos populations differ")
    ms={k:v["us"] for k,v in rows.items() if v}
    delta=effects(ms,keys==TREES) if keys!=PAIRS else effects({"raw":ms.get("sea"),"plain":ms.get("simple")})
    return dict(stage=stage,height=good[0]["height"] if good else None,rows=rows,delta=delta,
        empty=any(v["records"]==0 and v["key"] in ("raw","plain") for v in good))


def collect(root,partial=False,later=False):
    captures={k:wave(Path(root),k,later) for k in (LATER if later else WAVES)}
    hw={c["hw"] for c in captures.values() if c}
    queues={c["queue"] for c in captures.values() if c and c["queue"]}
    if len(hw)!=1 or len(queues)>1:
        raise ValueError("Expected a common device, backend, resolution and graphics queue")
    groups=[match(captures,i,FIELDS if i in ARDEN else TREES if later else PAIRS) for i in ARDEN+PORT]
    missing=[f"{k} #{g['stage']}" for g in groups for k,v in g["rows"].items() if (not v or v["us"] is None)
             and (later or k!="simple" or captures["simple"] is not None)]
    if missing and not partial:
        raise ValueError("Missing reports for "+", ".join(missing))
    return dict(groups=groups,hw=next(iter(hw)),queue=next(iter(queues),None),
         partial=missing,extra=captures["simple"] is not None,later=later)


def assets(root):
    """Reuse the original JPEG contact sheets, framing each tile in CSS.

    Only attached when the exact 23b suite/order, dimensions and source
    previews are present. Missing evidence is never borrowed across waves.
    """
    from base64 import b64encode
    try:
        from PIL import Image
    except ImportError:
        return "",{}
    styles=[]
    found={}
    for key in FIELDS:
        wave_dir=Path(root)/WAVES[key]
        path=wave_dir/"raw/auto_qa_metrics.json"
        if not path.exists():
            path=wave_dir/"auto_qa_metrics.json"
        if not path.exists():
            continue
        views=read(path)["views"]
        for code,suite,sheet,ids,cols,width in (
            ("hill","mountains","sheet_79_mountains.jpg",ARDEN[:1],4,620),
            ("grass","grass_survey","sheet_82_grass.jpg",ARDEN[1:],2,720)):
            f=wave_dir/sheet
            rows=[v for v in views if v.get("suite")==suite]
            if (not f.is_file() or tuple(v["id"] for v in rows)!=ids or
                any(v.get("skipped") or v.get("file")!=v["name"]+".png" or
                    not (wave_dir/"raw/preview"/(v["name"]+".jpg")).is_file() for v in rows)):
                continue
            tileh=width*9//16
            # Mirrors build_contact_sheets in auto_qa_runner. Exclude header and FPS badge.
            size=(cols*(width+10)+10, 44+2*(tileh+10)+10)
            with Image.open(f) as photo:
                if photo.size!=size or photo.format!="JPEG":
                    continue
                photo.verify()
            tag=f"{key}-{code}"
            b64=b64encode(f.read_bytes()).decode("ascii")
            styles.append(f'.{tag}{{background-image:url(data:image/jpeg;base64,{b64})}}')
            for idx,sid in enumerate(ids):
                x=16+(idx%cols)*(width+10)
                y=86+(idx//cols)*(tileh+10)
                w=width-12
                pos=f"{100*x/(size[0]-w):.5f}% {100*y/(size[1]-w/2.25):.5f}%"
                attr=f'background-position:{pos};background-size:{100*size[0]/w:.5f}% auto'
                found[sid,key]=(f'<div class="tile {tag}" role="img" style="{attr}" '
                              f'aria-label="#{sid} {LENSES[sid][1]}, {TRIAL[key].lower()}"></div>')
    return "\n".join(styles),found


def value(us,sign=False,places=2):
    if us is None:
        return "—"
    prefix="−" if us<0 else "+" if us and sign else ""
    if 0<abs(us)<.5*10**(3-places):
        return prefix+f"<{10**-places:.{places}f}".replace("<","&lt;")
    return prefix+f"{abs(us)/1000:.{places}f}"


def timing(v,kind):
    if not v:
        return "—"
    if kind=="fps":
        return f'{v["fps"]:.2f}'
    if kind=="frames":
        return f'{v["n"] or "—"} / {v["qa"]}'
    return value(v["us"])


def column(label,v,css=""):
    return f'<span class="datum {css}"><small>{label}</small>{v}</span>'


def relative_bar(key,us,limit):
    if us is None:
        return "—"
    scale=100*abs(us)/limit
    if us<0:
        key+=" minus"
    return (f'<span class="band {key}"><i style="--w:{scale:.4f}%" aria-hidden="true"></i>'
            f'<span>{value(us,True)}</span></span>')


def main_row(g,limit,selected):
    i=g["stage"]
    v=g["rows"]["raw"]
    d=g["delta"]
    z=g["height"] or "—"
    tag="No grass in range" if g["empty"] else LENSES[i][2]
    cells=(f'<span class="id">#{i}</span><span class="lens">{LENSES[i][1]}<small>{tag}</small></span>'
           +column("Height",z,"height")+column("FPS",timing(v,"fps"),"mint")
           +column("Queue",timing(v,"ms"))
           +column("Grass Δ",relative_bar("leaf",d["grass"],limit))
           +column("Ground Δ",relative_bar("earth",d["ground"],limit))
           +column("Both Δ",value(d["combined"],True))+column("Interaction",value(d["joint"],True),"joint"))
    state=str(i==selected).lower()
    return (f'<button class="camera cols" aria-pressed="{state}" aria-controls="view-{i}" data-pick="{i}">'
            f'{cells}</button>')


def waterfall(g):
    d=g["delta"]
    trees=g["stage"] in PORT
    total=g["rows"]["sea" if trees else "raw"]
    if not total or any(x is None for x in d.values()):
        return '<p class="incomplete">The full breakdown needs four matched graphics traces.</p>'
    grass="Trees on simple ground" if trees else "Grass on simple ground"
    if g["empty"]:
        grass="Grass switch residual"
    parts=[
        ("base","Other work · baseline",d["base"]),
        ("leaf",grass,d["trees_simple" if trees else "grass_simple"]),
        ("earth","Ground, trees hidden" if trees else "Ground with grass off",d["ground_bare"]),
        ("joint","Interaction",d["joint"])]
    marks=[0]
    for _,_,v in parts:
        marks.append(marks[-1]+v)
    assert marks[-1]==total["us"]
    low,high=min(marks),max(marks)
    span=max(1,high-low)
    parts.append(("gross","Full frame",total["us"]))
    result=[]
    for idx,(css,name,cost) in enumerate(parts):
        start=marks[idx] if idx!=4 else 0
        left=100*(min(start,start+cost)-low)/span
        width=100*abs(cost)/span
        reverse=" reverse" if cost<0 else ""
        track=(f'<i class="track {css}{reverse}" aria-hidden="true"><i style="left:{left:.4f}%;'
               f'width:{width:.4f}%"></i></i>')
        result.append(f'<div class="cost {css}"><span>{name}</span>{track}'
                      f'<b>{value(cost,0<idx<4,3)}</b></div>')
    return '<div class="waterfall">'+"".join(result)+'</div>'


def detail(g,tiles,selected):
    sid,rows=g["stage"],g["rows"]
    trees=sid in PORT
    if trees:
        pop=next((v["population"] for v in rows.values() if v),None)
        count=(f'{pop["trees"]:,} trees · {pop["cover"]:,} cover instances · 0 retiring'
               if pop else "Population unavailable")
        subtitle=f'{g["height"] or "—"} · {count}'
    else:
        records=next((v["records"] for k,v in rows.items() if k in ("raw","plain") and v),None)
        count=f"{records:,} grass instances in range" if records is not None else "Grass count unavailable"
        subtitle=f'{g["height"] or "—"} · {LENSES[sid][2].lower()} · {count}'
    cards=[]
    photos=all((sid,k) in tiles for k in FIELDS)
    for k,v in rows.items():
        img=tiles[sid,k] if photos else ""
        status=(f'<span>{timing(v,"fps")} FPS</span><span>{timing(v,"frames")} frames</span>'
                if v else "<span>Missing view</span>")
        title=TRIAL[k]
        if g["empty"] and k in ("raw","plain"):
            title="Full setting" if k=="raw" else "Simple ground"
        cards.append(f'<figure data-trial="{k}">{img}<figcaption><strong>{title}</strong>'
            f'<b>{timing(v,"ms")} ms</b></figcaption><p>{status}</p></figure>')
    d=g["delta"]
    if trees:
        note=(f'Vs full, trees hidden Δ <strong class="leaf">{value(d["trees"],True)} ms</strong> · '
              f'simple ground Δ <strong class="earth">{value(d["ground"],True)} ms</strong> · '
              f'both Δ <strong>{value(d["combined"],True)} ms</strong>.')
    elif g["empty"]:
        note="No grass instances were in draw range here. The grass switch and interaction measure variation between captures."
    elif d["joint"] is None:
        note="A dash means the matched trace is missing. No cost has been assumed."
    elif d["joint"]<0:
        note=(f'Together, the two changes add {value(d["combined"])} ms to the baseline, '
              f'{value(-d["joint"])} ms less than their separate effects there.')
    elif d["joint"]>0:
        note=(f'Together, the two changes add {value(d["combined"])} ms to the baseline, '
              f'{value(d["joint"])} ms more than their separate effects there.')
    else:
        note="The two effects add exactly at this precision."
    cls="details current" if sid==selected else "treeview" if trees else "details"
    baseline="trees hidden" if trees else "grass off"
    return f'''<article id="view-{sid}" class="{cls}" aria-label="Camera {sid}">
      <div class="line"><h2><span class="id">#{sid}</span> {LENSES[sid][1]}</h2><p>{subtitle}</p></div>
      <div class="split">
        <div class="trials"><h3>Matched runs</h3><p>Queue time, QA frame rate and trace / QA frames</p>
          <div class="cards">{"".join(cards)}</div></div>
        <div class="steps"><h3>One frame, counted once <small>ms</small></h3>
          <p>The baseline includes simple ground with {baseline}.</p>
          {waterfall(g)}<p class="take">{note}</p></div>
      </div></article>'''


def port(groups,extra,later=False):
    if later:
        panels="".join(detail(g,{},None) for g in groups)
        return f'''<section id="pelagos" class="pel">
        <div class="line"><h2>Tidewatch · Pelagos</h2><p>24 · trees and ground · NPCs off</p></div>
        <p>Hiding the trees removes tree rendering and shadows. The generated stands and ground cover remain in place.
        Heights above terrain use the planet height field, including under the landing pad.</p>{panels}</section>'''
    output=[]
    unconfirmed=[]
    changes=[]
    caution=[]
    for g in groups:
        sid=g["stage"]
        v=g["rows"]
        z=g["height"] or "Height unreported"
        if any(x and x["settled"] is not True for x in v.values()):
            unconfirmed.append(f"#{sid}")
        if extra and all(v[k] and v[k]["nearby"] is not None for k in PAIRS):
            a,b=(v[k]["nearby"] for k in PAIRS)
            if a!=b:
                changes.append(f'At #{sid}, the walker had {a} nearby NPCs in the full run and {b} in the simple run.')
        def trial(k):
            row=v.get(k)
            if not row:
                return '<div class="trial unavailable">No trace</div>'
            return (f'<div class="trial"><small>{TRIAL[k]}</small><b>{timing(row,"ms")} ms</b>'
                f'<span>{timing(row,"fps")} FPS</span><span>{timing(row,"frames")} frames</span></div>')
        pair=""
        if extra:
            populations=[v[k]["population"] if v[k] else None for k in PAIRS]
            status="Unchecked"
            if all(populations):
                a,b=populations
                if a!=b:
                    status="Approximate"
                    mismatch=[]
                    for prop in ("trees","cover"):
                        if a[prop]!=b[prop]:
                            noun="trees" if prop=="trees" else "ground cover instances"
                            mismatch.append(f'{a[prop]:,} vs {b[prop]:,} {noun} (Δ {abs(a[prop]-b[prop]):,})')
                    caution.append(f'#{sid} had {" and ".join(mismatch)}.')
                else:
                    caution.append(f'#{sid} lacks a retirement count.')
            else:
                caution.append(f'#{sid} lacks population counts.')
            delta=value(g["delta"]["ground"],True)
            pair=trial("simple")+column("Observed Δ",f'{delta}<em>{status}</em>',"earth")
        output.append(f'<div class="dock row"><span><span class="id">#{sid}</span> {LENSES[sid][1]}'
                      f'<small>{z}</small></span>{trial("sea")}{pair}</div>')
    note=("These differences include scene variation. "+" ".join(caution)+" " if extra else "Only the original ground material was tested here. ")
    if changes:
        note+=" ".join(changes)+" "
    note+="The port height uses the site datum. The on-foot view has no recorded eye height."
    if unconfirmed:
        note+=f' Streaming readiness was unreported for {", ".join(unconfirmed)}.'
    second='<span>Simple ground</span><span>Observed Δ ms</span>' if extra else ""
    cls="" if extra else " single"
    return f'''<section id="pelagos" class="pel{cls}">
        <div class="line"><h2>Tidewatch · Pelagos</h2><p>Separate comparison · trace / QA frames</p></div>
        <div class="dock head" aria-hidden="true"><span>Camera</span><span>Full scene</span>{second}</div>
        {"".join(output)}<p class="explain">{note}</p></section>'''


# Palette, header, and character sizing follow performance_review.py. Keep the
# file portable with no links to assets in the original review tree.
CSS = """
:root{
  color-scheme:dark;--paper:#0b1015;--panel:#111a21;--ink:#f5f4ee;--dim:#a4b5c1;--line:#2b3840;
  --mint:#d3f2cf;--warm:#f5c28c;--tab:#172129;--leaf:#c7edbc;--earth:#efbb81;--joint:#ceb7ee;
  font:15px/1.43 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;color:var(--ink);background:var(--paper)}
body{padding-bottom:34px;font-variant-numeric:tabular-nums}
h1,h2,h3,figure,p{margin:0}
button,a,summary{font:inherit;color:inherit;cursor:pointer}
a{color:inherit;text-decoration:none}
button{padding:0;background:none;border:none}
a:hover,summary:hover{color:var(--mint)}
:focus-visible{outline:2px solid var(--mint);outline-offset:3px}
.wrap{max-width:1450px;margin:auto;padding-inline:clamp(18px,4.8vw,76px)}
header,nav,.line,.intro,figure p,figcaption{display:flex;align-items:center;justify-content:space-between;gap:12px}
header{min-height:67px;justify-content:flex-start;border-bottom:1px solid #1d2831}
.brand{font-size:20px;font-weight:650;letter-spacing:-.025em}
.brand i{display:inline-block;background:var(--mint);width:13px;height:13px;border-radius:50%;margin-right:10px;box-shadow:4px -2px 0 var(--paper),5px -3px #b9d9d7}
.crumb{color:#526573}
nav{margin-left:auto;gap:21px}
.section,nav,p{font-size:14px;color:var(--dim)}
.intro{padding:26px 0 24px;align-items:center;gap:6%}
h1{font-size:clamp(30px,3.2vw,48px);line-height:1.14;letter-spacing:-.04em;font-weight:655}
h2{font-size:24px;font-weight:640;letter-spacing:-.025em}
h3{font-size:17px;font-weight:625;letter-spacing:-.012em}
h3 small{font-size:13px;color:var(--dim);float:right;padding-top:3px}
.intro p{margin-top:6px}
.intro .lede{max-width:48%;color:var(--ink);font-size:16px;line-height:1.55;margin:0}
.lede strong{white-space:nowrap}
.leaf{color:var(--leaf)}
.earth{color:var(--earth)}
.joint{color:var(--joint)}
.mint{color:var(--mint)}
b,strong{font-weight:620}
.warning{padding:10px 15px;background:#241f19;border-left:2px solid var(--warm);color:var(--warm);margin-bottom:18px}
.line{margin-bottom:12px;align-items:baseline}
.line p{text-align:right}
.cols{display:grid;grid-template-columns:48px minmax(120px,1.42fr) .76fr .69fr .8fr 1.22fr 1.22fr .8fr .95fr;
  align-items:center;text-align:right;column-gap:clamp(9px,1.3vw,20px);padding:8px 16px}
.id,.lens,.cols>:nth-child(2){text-align:left}
.id{font-size:14px;color:var(--dim);font-weight:515;letter-spacing:0}
h2 .id{font-size:.85em;margin-right:5px}
.row,.camera{width:100%;border-top:1px solid var(--line);min-height:56px}
.head{font-size:13px;color:var(--dim);font-weight:550}
.camera{position:relative}
.camera[aria-pressed=true]{background:var(--tab);box-shadow:inset 3px 0 var(--mint)}
.camera[aria-pressed=true] .id{color:var(--mint)}
.camera:hover{background:#1c2b33}
.camera:focus-visible{z-index:1}
.lens{font-weight:565;line-height:1.33}
.lens small,.row small,.datum small{display:block;font-size:12px;color:var(--dim);font-weight:425;margin-top:2px}
.datum small,.trial small,.row .datum small{display:none}
.band{display:block;position:relative;padding:4px 8px}
.band span{position:relative;font-weight:615}
.band i{position:absolute;inset:0 auto 0 0;border-left:2px solid;width:var(--w);background:color-mix(in srgb,currentColor 12%,transparent)}
.band.leaf i{color:var(--leaf)}
.band.earth i{color:var(--earth)}
.band.minus i{inset:0 0 0 auto;border:0;border-right:2px solid}
.head .bar{padding-right:8px}
.explain{font-size:13px;margin:0;border-top:1px solid var(--line);padding:11px 0 5px}
.enhanced .details:not(.current){display:none}
.details,.pel{margin-top:24px;scroll-margin:20px}
.split{display:grid;grid-template-columns:1.08fr 1fr;gap:clamp(20px,3vw,56px)}
.steps,.trials{min-width:0}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:18px 14px;margin-top:14px}
figure{min-width:0}
.tile{width:100%;aspect-ratio:2.25;background-repeat:no-repeat;border-radius:6px;margin-bottom:7px;background-color:#1f2c36}
figure p,figcaption{gap:2px 9px;flex-wrap:wrap}
figcaption{font-size:14px}
figure p{font-size:13px;margin-top:2px}
figcaption b,.trial b{font-weight:550}
.waterfall{margin-top:15px}
.cost{display:grid;grid-template-columns:168px minmax(0,1fr) 65px;align-items:center;gap:14px;
  line-height:1.3;font-size:14px;padding:13px 0;border-bottom:1px solid var(--line)}
.cost.base{color:#81bcd8}
.cost.gross{font-weight:640;border:none}
.track{height:14px;position:relative;display:block;background:#18242d;border-radius:2px}
.track i{height:100%;display:block;position:absolute;background:currentColor;border-radius:2px}
.track.reverse i{background:repeating-linear-gradient(-55deg,currentColor 0 2px,transparent 2px 4px);outline:1px solid currentColor}
.cost b{text-align:right}
.incomplete{padding:24px 0}
.take{max-width:59ch;padding:14px 18px;margin-top:14px;background:var(--panel);border-radius:6px;color:var(--ink)}
.pel{padding-top:23px;border-top:1px solid var(--line);margin-top:35px}
.treeview{margin-top:20px;padding-top:20px;border-top:1px solid var(--line)}
.treeview .cards{grid-template-columns:1fr;gap:12px}
.treeview figure{border-bottom:1px solid var(--line);padding:8px 0}
.dock{display:grid;grid-template-columns:1fr 1.18fr 1.18fr .46fr;gap:14px;align-items:center;padding:10px 0}
.dock>:last-child{text-align:right}
.single .dock{grid-template-columns:1fr 1fr}
.single .dock>:last-child{text-align:left}
.row .id{margin-right:6px}
.row .datum em{display:block;font-size:12px;font-style:normal}
.trial{display:flex;gap:2px 15px;align-items:baseline;flex-wrap:wrap}
.trial span{color:var(--dim);font-size:13px}
details{border-top:1px solid var(--line);margin-top:20px;padding-top:18px;scroll-margin:25px}
summary{font-weight:615}
details p{margin-top:10px;max-width:112ch}
details strong{color:var(--ink)}
code{font-size:13px;overflow-wrap:anywhere}
@media(max-width:1140px){
  .wrap{padding-inline:3.5vw}
  .split{gap:26px}
  .intro{gap:22px}
  .intro .lede{font-size:15px}
  .cols{column-gap:12px;padding-inline:10px;font-size:14px}
  .head{font-size:13px}
  .cost{grid-template-columns:157px minmax(0,1fr) 62px;gap:10px;font-size:13px}
  .trial b{width:100%}
  .trial{column-gap:10px}
  .dock{grid-template-columns:.9fr 1fr 1fr .46fr}
}
@media(max-width:925px){
  .intro,.line{flex-wrap:wrap;gap:6px}
  .line p{text-align:left}
  .intro .lede{max-width:100%;margin-top:4px}
  .cols{grid-template-columns:36px minmax(108px,1.16fr) .7fr .68fr .7fr 1.02fr 1.02fr .75fr .86fr;column-gap:7px;font-size:13px}
  .cols.head{font-size:12px}
  .id{font-size:13px}
  .split{grid-template-columns:1fr}
  .cost{font-size:14px;grid-template-columns:173px minmax(0,1fr) 64px}
  .take{max-width:100%}
  .cards{gap:16px 20px}
  .dock{grid-template-columns:1.12fr 1fr 1fr .53fr}
  .row .id{display:block;margin-bottom:3px}
}
@media(max-width:745px){
  .wrap{padding-inline:clamp(14px,4.3vw,22px)}
  header{flex-wrap:wrap;gap:4px 12px;padding:13px 0}
  nav{font-size:13px;gap:14px}
  .intro{padding:19px 0}
  h2{font-size:21px}
  .intro .lede{font-size:14px}
  .head{display:none}
  .camera{grid-template-columns:repeat(4,minmax(0,1fr));font-size:14px;gap:9px 5px;padding:12px;text-align:left}
  .camera .id{grid-column:1;grid-row:1;align-self:start;padding-top:1px}
  .lens{grid-column:2/4;grid-row:1}
  .height{grid-column:4;grid-row:1;text-align:right;align-self:start}
  .datum small,.row .datum small,.row .trial small{display:block;font-size:11px;margin:0 0 2px}
  .height small{display:none}
  .camera .datum:nth-child(4){grid-column:1;grid-row:2}
  .camera .datum:nth-child(5){grid-column:2;grid-row:2}
  .camera .datum:nth-child(6){grid-column:1;grid-row:3}
  .camera .datum:nth-child(7){grid-column:2;grid-row:3}
  .camera .datum:nth-child(8){grid-column:3;grid-row:3}
  .camera .datum:nth-child(9){grid-column:4;grid-row:3}
  .band{padding:2px 4px}
  .band i{height:3px;inset:auto auto -3px 0;border:0;background:currentColor;opacity:.65}
  .band.minus i{inset:auto 0 -3px auto}
  .cards{gap:14px 12px}
  .dock,.single .dock{grid-template-columns:1fr 1fr .65fr;align-items:start;padding:12px 0}
  .single .dock{grid-template-columns:1fr 1fr}
  .row>:first-child{grid-column:1/-1;font-weight:570}
  .row .id{display:inline}
  .row .trial{display:block}
  .trial span{display:block}
  .row .datum,.trial b{font-size:14px}
  .cost{grid-template-columns:150px minmax(0,1fr) 62px;font-size:13px;gap:8px}
}
@media(max-width:520px){
  nav{width:100%;justify-content:flex-start;gap:20px}
  .section{font-size:13px}
  .camera .datum:nth-child(4){grid-column:3;grid-row:2}
  .camera .datum:nth-child(5){grid-column:4;grid-row:2}
  .lens{grid-column:1/3;grid-row:2}
  .lens small{font-size:11px}
  .height{grid-column:3/5}
  .camera{padding:10px 8px 14px;row-gap:5px}
  .camera .id{grid-column:1/3}
  .datum small{font-size:10.5px}
  .intro p{font-size:13px}
  .cards{gap:15px 10px}
  figure p,figcaption{display:block}
  figure p span,figcaption b,figcaption strong{display:block}
  figure p{font-size:12px}
  figcaption{font-size:13px}
  .cost{grid-template-columns:127px minmax(0,1fr) 57px}
  .dock{gap:10px 7px;font-size:14px}
  .trial span{font-size:12px}
}
@media(max-width:355px){
  .camera,.row .datum,.trial b{font-size:13px}
  .cost{grid-template-columns:103px minmax(0,1fr) 55px;font-size:12px}
  .trial span{font-size:11px}
  .row .datum em{font-size:10px}
}
@media print{
  .enhanced .details:not(.current){display:block}
  .details,.pel{break-inside:avoid}
  body{print-color-adjust:exact;-webkit-print-color-adjust:exact}
  nav{display:none}
}
"""


JS = """
(() => {
 const rows = [...document.querySelectorAll('.camera')];
 const panels = [...document.querySelectorAll('.details')];
 function choose(row, reveal) {
   for(const b of rows) b.setAttribute('aria-pressed', b===row ? 'true' : 'false');
   const id=row.getAttribute('aria-controls');
   const panel=document.getElementById(id);
   for(const p of panels) p.classList.toggle('current', p===panel);
   if(reveal) {
     if(location.hash!=='#'+id) {
       try {history.replaceState(null,'','#'+id)} catch {}
     }
     const y=panel.getBoundingClientRect().top;
     if(innerWidth<746 || y>innerHeight-160 || y<0) panel.scrollIntoView({block:'start'});
   }
 }
 function target() {
   const row=rows.find(b=>b.getAttribute('aria-controls')===location.hash.slice(1));
   if(row) choose(row,false);
 }
 rows.forEach((row,i)=>{
   row.addEventListener('click',()=>choose(row,true));
   row.addEventListener('keydown',e=>{
     if(e.key==='ArrowUp'||e.key==='ArrowDown') {
       e.preventDefault();
       const next=rows[(i+(e.key==='ArrowUp'?-1:1)+rows.length)%rows.length];
       next.focus();
       choose(next,false);
     }
   });
 });
 target();
 document.documentElement.classList.add('enhanced');
 addEventListener('hashchange',target);
})();
"""


def insight(fields):
    verdant=[g["delta"] for g in fields if g["height"] and not g["empty"]]
    if len(verdant)==4 and all(d[k] and d[k]>0 for d in verdant for k in ("grass","ground")):
        def extent(key,cls):
            vals=[d[key] for d in verdant]
            return f'<strong class="{cls}">{value(min(vals))}–{value(max(vals))} ms</strong>'
        return (f'Across four grassy views, simple ground saved {extent("ground","earth")} per frame. '
                f'With detailed ground, removing grass saved {extent("grass","leaf")}.')
    return ("Four renders per camera isolate the cost of the grass meshes, the ground material "
            "and the interaction between them.")


def method(data):
    sources=LATER if data["later"] else WAVES
    waves=[k for k in sources if data["later"] or k!="simple" or data["extra"]]
    names=", ".join(f'<code>{sources[k]}</code>' for k in waves)
    npc="NPCs are off on both worlds." if data["later"] else "Arden also has NPCs off."
    extra="For Pelagos, substitute trees for grass." if data["later"] else ""
    queue=html.escape(data["queue"] or "graphics queue")
    windows={v["align"] for g in data["groups"] for v in g["rows"].values() if v and v["us"] is not None}
    align={"marker":"camera markers","initialization clock":"the initialization clock"}
    how=" and ".join(align[k] for k in sorted(windows))
    trace=f'Trace windows use {how}. ' if how else ""
    return f'''<details id="method"><summary>How to read these measurements</summary>
      <p><strong>Measurements.</strong> Each time is the mean elapsed time per complete frame on
      <code>{queue}</code>, including any waits. {trace}Frame counts show retained trace frames
      first, then all QA frames. FPS comes from the full QA window. Each setting has one run,
      so small differences can reflect run variation.</p>
      <p><strong>Matched controls.</strong> Each camera keeps the same launch and lighting settings across
      its runs. Audio and async compute are off. {npc} The grass switch changes the
      fraction of grass meshes from 1 to 0. In-range grass counts use each mesh’s draw distances,
      before frustum or occlusion tests.
      Simple ground replaces the surface material with Unreal’s WorldGrid material and keeps the terrain mesh.</p>
      <p><strong>Frame accounting.</strong> Effects include changes to the whole graphics frame.
      No specific share of the base pass is assigned to terrain. The Arden baseline includes all
      remaining rendering work with simple ground and grass off. Compare each option by itself against this
      baseline, then add the interaction to reconstruct the full frame.</p>
      <p><strong>Interaction</strong> = full − grass off − simple ground + baseline.
      <strong>Both Δ</strong> = Grass Δ + Ground Δ − Interaction. {extra}
      The chart uses the full precision of the reported means before rounding.
      Hatched segments represent negative contributions.</p>
      <p><strong>Sources.</strong> {names}. Metrics come from <code>gpu_frame_cost.json</code>,
      <code>auto_qa_metrics.json</code> and the matching QA log.</p>
      </details>'''


def render(root,data,photos=True,selected=383):
    if selected not in ARDEN:
        raise ValueError("Select a valid Arden camera")
    fields=data["groups"][:len(ARDEN)]
    coast=data["groups"][len(ARDEN):]
    styles,tiles=assets(root) if photos else ("",{})
    limit=max(1,max(abs(g["delta"][k] or 0) for g in fields for k in ("grass","ground")))
    grid="".join(main_row(g,limit,selected) for g in fields)
    views="".join(detail(g,tiles,selected) for g in fields)
    device=" · ".join(html.escape(x) for x in data["hw"])
    batch="23b + 24" if data["later"] else "23b"
    warn=""
    if data["partial"]:
        names=", ".join(data["partial"])
        warn=f'<p role="status" class="warning">Partial captures · Missing trace data for {names}. A dash marks unavailable results.</p>'
    guard=""
    if fields[-1]["empty"]:
        guard=(" At 345 m no grass was in range, so the grass switch measures variation between runs.")
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; connect-src 'none'">
<title>SpaceGame · Grass and terrain</title>
<style>{CSS}
{styles}</style>
</head>
<body><div class="wrap">
<header><span class="brand"><i></i>SpaceGame</span><span class="crumb">/</span><span class="section">Performance</span>
<nav aria-label="Report sections"><a href="#arden">Arden</a><a href="#pelagos">Tidewatch</a><a href="#method" onclick="document.getElementById('method').open=true">Method</a></nav></header>
<main>
<div class="intro"><div><h1>Grass and terrain</h1><p>{batch} · {device}</p></div><p class="lede">{insight(fields)}</p></div>
{warn}
<section id="arden" aria-label="Arden">
<div class="line"><h2>Arden</h2><p>Choose a camera to compare runs · graphics queue time in ms</p></div>
<div role="group" aria-label="Camera measurements">
<div class="head cols" aria-hidden="true"><span class="id">ID</span><span>Camera</span><span>Height</span>
<span>FPS</span><span>Full ms</span><span class="bar leaf">Grass Δ</span><span class="bar earth">Ground Δ</span>
<span>Both Δ</span><span class="joint">Interaction</span></div>
{grid}</div>
<p class="explain">Each Δ is the full frame minus its control. Grass and Ground share an interaction.
Use Both for the combined saving.{guard}</p>
<div aria-live="polite">{views}</div>
</section>
{port(coast,data["extra"],data["later"])}
{method(data)}
</main></div><script>{JS}</script></body>
</html>'''


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path, default=ROOT/"Saved/Review", help="Parent of the six capture directories")
    p.add_argument("--output",type=Path,default=HERE/"terrain-cost.html")
    p.add_argument("--partial",action="store_true",help="Render incomplete captures with explicit gaps")
    p.add_argument("--no-photos",action="store_true",help="Leave out contact sheet insets")
    p.add_argument("--camera",type=int,choices=ARDEN,default=383,help="Initial detail camera")
    p.add_argument("--pelagos",choices=("23b","24"),default="23b",help="Port pair or tree quartet")
    args=p.parse_args(argv)
    try:
        data=collect(args.root,args.partial,args.pelagos=="24")
        document=render(args.root,data,not args.no_photos,args.camera)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        p.error(str(exc))
    args.output.write_text(document,encoding="utf-8")
    photos=document.count('role="img"')
    print(f'{args.output}: {len(document.encode("utf-8")):,} bytes, {photos} photos')
    if data["partial"]:
        print("Missing traces:",", ".join(data["partial"]))
    for g in data["groups"]:
        d=g["delta"]
        fields=("grass" if g["stage"] in ARDEN else "trees","ground","combined","joint","base")
        limited=g["stage"] in PORT and not data["later"]
        if limited:
            fields=("ground",)
        print(f'#{g["stage"]}  {g["height"] or "—"}  '+
              "  ".join(k+" "+value(d[k],k!="base",3)+" ms" for k in fields)+
              ("  [population unmatched or unchecked]" if limited else ""))


if __name__=="__main__":
    main()

