"""Build a local flight player with true per-frame altitude from the packaged game.

Run python3 -B Tools/qa/descent_review.py glide04_27 [glide04_28 ...].
Put the preferred take first. Switching takes keeps the same point on the route.
"""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
import json
from pathlib import Path
import re

DEFAULT = Path(__file__).resolve().parents[2] / "Saved/Review"
POSE = re.compile(r"\[meadow-film\] frame=(\d+) t=([\d.]+) .*? fov=([\d.]+) height=([\d.]+)")
CHAPTERS = (1000, 400, 225, 158, 100, 46, 20, 7.5)


def track(text, metadata):
    records = POSE.findall(text)
    if (len(records) < 2 or metadata.get("timing") != "native" or
            metadata["frames"] != metadata["readbacks"] or metadata["frames"] != len(records)):
        raise ValueError("Expected one original camera pose for each frame")
    sample = []
    for index, (raw, stamp, fov, height) in enumerate(records):
        t, h = float(stamp), float(height)
        if (int(raw) != index or (index and t <= sample[-1][0]) or
                float(fov) != 88 or not 0 < h < 1100):
            raise ValueError(f"Invalid camera sequence at frame {index}")
        sample.append([t, h])
    if (sample[0][0] != 0 or abs(sample[0][1] - 1051.751) > .5 or
            abs(sample[-1][1] - 7.5) > .05 or sample[-1][0] < 30 or
            abs(sample[-1][0] - metadata["duration"]) > .002):
        raise ValueError("Camera path or playback duration mismatch")
    chapters = [min(range(len(sample)), key=lambda i: abs(sample[i][1]-height)) for height in CHAPTERS]
    return sample, chapters


PAGES = re.compile(
    r"\[field-pages\] mode=([12]) commit=\d+ .*?\bgroups=(\d+) roots=(\d+) tufts=(\d+) cards=(\d+) "
    r"uploaded=\d+ .*?\bpublish=([\d.]+)ms")


def residency(log, mode, count):
    """Last committed actor counts at each recorded pose, including off-screen pages."""
    rows = []
    current = None
    work = 0.
    for line in log.splitlines():
        marker = PAGES.search(line)
        if marker:
            if marker[1] != mode:
                raise ValueError("Mixed field streams")
            current = [int(value) for value in marker.groups()[1:5]]
            groups, roots, tufts, cards = current
            if roots + groups > tufts or (cards and mode == "1"):
                raise ValueError("Inconsistent grass population")
            work += float(marker[6])
        elif pose := POSE.search(line):
            if current is None or int(pose[1]) != len(rows):
                raise ValueError("Missing field commit or camera")
            # First pose follows the loading and settling period.
            rows.append([*current,round(work,2) if rows else 0.])
            work = 0.
    if len(rows) != count:
        raise ValueError("Unmatched plant counts")
    return rows


COUNTER = re.compile(r"^\[[^]\n]+\]\[\s*(\d{1,3})\][^\n]*?\[meadow-film\] frame=(\d+) t=([\d.]+)",re.M)


def rates(log, frames, measured):
    """Count game frames even when the movie captures every second draw.

    UE logs the frame counter modulo 1000. Consecutive poses are typically
    1 or 2 game frames apart. Use complete recorded intervals surrounding
    one second of motion, sliding the window inwards near either endpoint.
    """
    matches=COUNTER.findall(log)
    if len(matches)!=len(frames) or not matches or frames[-1][0]<1:
        raise ValueError("Missing game frame counters")
    ticks=[0]
    times=[t for t,_ in frames]
    prev=None
    for i,(raw,index,stamp) in enumerate(matches):
        counter=int(raw)
        if i!=int(index) or abs(float(stamp)-times[i])>.00000051:
            raise ValueError("Mismatched capture clock")
        if prev is not None:
            step=(counter-prev)%1000
            if not 1<=step<=12 or not 0<times[i]-times[i-1]<=.5:
                raise ValueError("Missing or implausible game frames")
            ticks.append(ticks[-1]+step)
        prev=counter
    # The 38 s measurement continues for two seconds past the movie.
    if not 1<=measured-ticks[-1]<=250:
        raise ValueError("Pose counters inconsistent with stage duration")
    sample=[]
    for t in times:
        left=min(max(0.,t-.5),times[-1]-1.)
        a=max(0,bisect_right(times,left+1e-8)-1)
        b=min(len(times)-1,bisect_left(times,left+1.-1e-8))
        sample.append(round((ticks[b]-ticks[a])/(times[b]-times[a]),2))
    return sample


def manifest(root, name):
    if not re.fullmatch(r"[a-z0-9]+04_[0-9]+[a-z]?", name):
        raise ValueError(name)
    folder = root / name
    log = (folder / "auto_qa.log").read_text(errors="replace")
    movie = folder / "raw/clips/392.mp4"
    meta = json.loads(movie.with_suffix(".json").read_text())
    frames, chapters = track(log, meta)
    metrics = json.loads((folder / "auto_qa_metrics.json").read_text())
    views = [v for v in metrics["views"] if v["id"] == 392]
    if (not movie.is_file() or movie.stat().st_size < 1024 or len(views) != 1 or
            not views[0]["interaction"]["passed"] or any(metrics["total_hygiene"].values()) or
            "[field-view] pixels=1920x1080 horizontal=88.00" not in log or
            "[texels] #392 render=100.0%" not in log or "Tesla T4" not in log or
            not re.search(r"\[clip\] saved=\d+ missed=0 stills=1\b", log) or
            any(f"[lighting] #392 {k}=1." not in log for k in
                ("r.Nanite", "r.Lumen.DiffuseIndirect.Allow")) or
            "[lighting] #392 sg.ShadowQuality=3." not in log):
        raise ValueError(f"{name} incomplete or mismatched capture")
    matches = re.findall(r"\[field-pages\] enabled mode=([12])\b", log)
    if (len(matches) != 1 or "returning to native scatter" in log or
            f"-ArdenGrassLOD={matches[0]}" not in log or "-NoNpcs" not in log):
        raise ValueError(f"{name} invalid grass mode")
    label = "With billboards" if matches[0] == "2" else "Ground blend"
    # Old launch profiles can still contain the retired comparison flags.
    # The selected material is authoritative for a current flight.
    continuous = "[ArdenGround] material=/Game/Planet/M_PlanetGround_Arden_Sward41." in log
    if continuous:
        label += " + continuous terrain"
    elif "-ArdenFlightGround" in log:
        if ("-TraceFlightGround" not in log or f"[flight-surface] mode={matches[0]} ready=1" not in log
                or not re.search(r"\[flight-surface\] live=[1-9]",log)):
            raise ValueError(f"{name} flight materials not observed")
        label += " + flight terrain" if "-ArdenFlightMeadow" not in log else " + low flight terrain"
    elif "-SwardPlateau" in log:
        label += " + terrain trial"
    plants = residency(log, matches[0], len(frames))
    version = name.split("_")[-1]
    view = views[0]
    if not continuous and "-ArdenFlightClose" in log:
        if "-ArdenFlightMeadow" not in log or "[flight-surface] close=1" not in log:
            raise ValueError("Missing close shader bank")
        label="Flight and close terrain"
    if not continuous and "-ArdenFlightRelief" in log:
        if "-ArdenFlightClose" not in log or "[flight-surface] relief=1" not in log:
            raise ValueError("Missing paired relief bank")
        label="Flight and paired relief"
    return dict(name=name, label=f"{label} · {version}", version=version,
                rates=rates(log,frames,view["frames"]),
                path=movie.relative_to(root).as_posix(), mb=round(movie.stat().st_size/1048576),
                frames=frames, chapters=chapters, plants=plants, fps=view["fps"], mean=view["frame_ms"],
                p99=view["p99_frame_ms"], gpu=view["gpu_ms"])


def build(root, names):
    shots = [manifest(root, name) for name in names]
    if len({r["label"] for r in shots}) != len(shots):
        raise ValueError("Select unique variants")
    data = json.dumps(dict(heights=CHAPTERS, shots=shots), separators=(",", ":"), ensure_ascii=False)
    out = root / "arden-descent.html"
    out.write_text(Path(__file__).with_suffix(".html").read_text().replace("@@FLIGHT@@", data))
    print(out, len(shots), "takes", sum(len(s["frames"]) for s in shots), "matched frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--root", type=Path, default=DEFAULT)
    args = parser.parse_args()
    build(args.root, args.names)

