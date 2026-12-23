"""Publish two continuous cockpit descents from the final 36 s of each flight.

Both runs use -RaiderAirTest -CheckOrbitalDescent -RaiderClips=2 -ClipAt=60
-ClipSeconds=36 -ClipFPS=8. Encode sequence/2/*.jpg to approach.mp4 at 8 fps.
The instrumented run also uses -ReviewTextureData. No game data is modified.
"""
import argparse
import csv
import json
from pathlib import Path
from statistics import quantiles


def run(root, name, label):
    folder = root / "terrain41" / name
    capture = folder / "captures"
    report = capture / "raider_orbital.json"
    data = json.loads(report.read_bytes())
    if not data["complete"] or not data["ok"] or (folder / "exit").read_text().strip() != "0":
        raise ValueError(f"Incomplete run in {folder}")
    rows = data["samples"]
    clip = [r for r in rows if r["clip_frame"] >= 0]
    if ([r["clip_frame"] for r in clip] != list(range(288))
            or any((r["width"], r["height"]) != (1920, 1080) for r in rows)):
        raise ValueError(f"Missing frames or mixed resolutions in {folder}")

    def link(path):
        if not path.is_file():
            raise FileNotFoundError(path)
        return path.relative_to(root).as_posix()

    photos = []
    for row in rows:
        if "image" in row and row["time_s"] >= clip[0]["time_s"]:
            nearest = min(clip, key=lambda r: abs(r["time_s"]-row["time_s"]))
            photos.append(dict(url=link(capture / row["image"]), image=row["image"],
                               at=nearest["clip_frame"]/8, height=round(row["camera_agl_m"], 1),
                               speed=round(row["speed_mps"])))
    result = dict(label=label, photos=photos, video=link(folder / "approach.mp4"), report=link(report),
                  fps=round(len(rows)/rows[-1]["wall_s"], 1),
                  p95=round(quantiles([r["wall_ms"] for r in rows[1:]], n=100)[94], 1))
    if "ground_target" in rows[-1]:
        low = [r for r in rows if r["camera_agl_m"] < 2000]
        sight = [r["ahead_material"] for r in low if "ahead_material" in r]
        maps = []
        for f in sorted((capture / "ground").glob("textures_*.csv")):
            with f.open() as stream:
                maps.extend(row for row in csv.DictReader(stream) if row["role"] or
                            row["path"].startswith("/Game/Planet/Ground/"))
        result.update(samples=len(low), below=sum(r["ground_level"] < r["ground_target"] for r in low),
                      sight=len(sight), materials=sorted(set(sight)), maps=len(maps),
                      reduced=sum(r["resident_mips"] != r["total_mips"] for r in maps))
    return result


def build(root):
    runs = [run(root, "fly_release", "Linux v0.4"), run(root, "fly_gamma", "Streaming test")]
    if not runs[0]["photos"] or [p["image"] for p in runs[0]["photos"]] != [p["image"] for p in runs[1]["photos"]]:
        raise ValueError("Different checkpoint photos")
    html = Path(__file__).with_suffix(".html").read_text()
    html = html.replace("@@RUNS@@", json.dumps(runs, ensure_ascii=False).replace("<", r"\u003c"))
    if not (root / "terrain-cold-tests.html").exists():
        html = html.replace('<a href="terrain-cold-tests.html">Earlier spawn tests ↗</a>', '')
    out = root / "terrain-loading.html"
    pending = out.with_suffix(".tmp")
    pending.write_text(html)
    pending.replace(out)
    print(out, {k:v for k,v in runs[1].items() if k != "photos"})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2] / "Saved/Review")
    build(cli.parse_args().root)
