#!/usr/bin/env python3
"""Compare -ReviewTextureData captures with original scan dimensions.

Run in a surface_detail AutoQA folder with raw/textures_N.csv. Width/height
are the packaged top mip. Material roles identify the ground section under
the camera. Loaded art outside that section may be intentionally streamed.
Use --editor for an audit_surface_channels.json with source dimensions, and
--require-river to ensure the new Ganges pack is in use on the river pass.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re

GENERATED = Path(__file__).resolve().parents[2] / "SourceAssets/generated"
GROUND = "/Game/Planet/Ground/"
ART = ("/Game/Art/Megascans/3DAssets/", "/Game/Art/Megascans/Plants/")
RIVER = {GROUND+"T_Ganges_"+name for name in ("D", "N", "ARMH")}


# Static texture objects are graph inputs, not MID parameters. A complete
# runtime audit must include their asset paths separately.
FOUNDATION = {GROUND + f"T_{layer}_{tag}" for layer in
              ("Bare", "Dry", "Forest", "Grass", "Rock", "Sand", "Snow") for tag in "DNA"}
ROSETTES = {"/Game/Planet/Cover/T_Cheiridopsis_" + tag for tag in ("D", "N", "Alpha", "ARM")}


def sources(folder, editor=None):
    sizes = {}
    if editor:
        data = json.loads(editor.read_text())["textures"]
        sizes.update((p, tuple(t["size"])) for p, t in data.items() if p.startswith(ART))
    source = json.loads((folder / "surface_scans/manifest.json").read_text())["assets"]
    for entry in source.values():
        for suffix in ("_BC", "_N", "_ORM"):
            sizes[entry["folder"] + "/" + entry["texture"] + suffix] = tuple(entry["size_px"])
    for optics in json.loads((folder / "surface_optics/manifest.json").read_text()).values():
        sizes[optics["folder"] + "/" + optics["name"]] = tuple(optics["size_px"])
    sizes.update(dict.fromkeys(RIVER | FOUNDATION | ROSETTES, (4096, 4096)))
    return sizes


def resident_size(row):
    total, stored = int(row["total_mips"]), int(row["resident_mips"])
    if not 0 <= stored <= total:
        raise ValueError(f"Impossible residency {stored}/{total} on {row['path']}")
    if not stored:
        return (0, 0)
    return tuple(max(1, int(row[d]) >> (total-stored)) for d in ("width", "height"))


def check(row, full):
    issues = []
    actual = (int(row["width"]), int(row["height"]))
    resident = resident_size(row)
    if full != actual:
        issues.append(f"cooked {actual} vs source {full}")
    if resident != actual and (row["role"] or row["path"] in RIVER):
        issues.append(f"resident {resident} vs cooked {actual}")
    if row["role"] or row["path"] in RIVER | FOUNDATION | ROSETTES:
        path = row["path"]
        if bool(int(row["srgb"])) != path.endswith(("_D", "_BC")):
            issues.append("colour space")
        if path.endswith("_N") and row["format"] != "PF_BC5":
            issues.append("normal map format " + row["format"])
        if path.endswith(("_ORM", "_ARMH", "_A")) and row["format"] in ("PF_DXT1", "PF_BC5", "PF_BC4"):
            issues.append("missing height channel")
    return issues


def inspect(directory, sizes, require_river=False, require_foundation=False, require_rosettes=False):
    log = (directory / "auto_qa.log").read_text(errors="replace")
    render = {int(n): (float(p), float(a), float(b)) for n, p, a, b in
              re.findall(r"\[texels\] #(\d+) render=([\d.]+)% .*?max_aniso=(\d+) bias=([-\d.]+)", log)}
    # UE assigns a fallback mask to every parameter, including switches whose
    # value is zero. Record only optical roles enabled on this material.
    optics = {int(n): (float(a), float(b)) for n, a, b in
              re.findall(r"\[texels\] #(\d+) OpticalMaps=([\d.]+)/([\d.]+)", log)}
    tables = sorted((directory / "raw").glob("textures_*.csv"))
    if not tables:
        raise ValueError("No texture tables. Capture with -ReviewTextureData.")
    stages, defects, loaded, best, selected = {}, {}, set(), {}, set()
    for table in tables:
        stage = int(table.stem.split("_")[-1])
        if render.get(stage) != (100., 16., 0.):
            defects[f"#{stage}"] = ["render percentage, anisotropy or bias " + str(render.get(stage))]
        with table.open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        paths = {r["path"] for r in rows}
        if require_river and stage in (376, 386, 387, 388):
            for missing in RIVER - paths:
                defects[missing] = [f"missing in river view #{stage}"]
        if require_foundation:
            for path in FOUNDATION:
                if path not in paths:
                    defects[path] = [f"missing base material channel in #{stage}"]
        if require_rosettes and stage in (370, 371):
            for path in ROSETTES - paths:
                defects[path] = [f"missing succulent map in #{stage}"]
        roles = {}
        disabled = {role for role, value in zip(("ScanOptics", "LooseOptics"), optics.get(stage, ()))
                    if value < .5}
        for row in rows:
            path = row["path"]
            row["role"] = "|".join(k for k in row["role"].split("|") if k not in disabled)
            if path in FOUNDATION:
                if not require_foundation:
                    continue
                selected.add(path)
                row["role"] = "bed_" + path.rsplit("/", 1)[-1]
            if not row["role"] and path not in sizes:
                continue
            for role in filter(None, row["role"].split("|")):
                roles[role] = path.rsplit("/", 1)[-1]
                selected.add(path)
            if path not in sizes:
                defects[path] = ["unidentified material source"]
                continue
            loaded.add(path)
            best[path] = max(best.get(path, (0, 0)), resident_size(row))
            issues = check(row, sizes[path])
            if issues:
                defects[path] = issues
        if not {"BiomeSurfD", "BiomeSurfN", "BiomeSurfORM"} <= roles.keys():
            defects[f"#{stage} binding"] = ["incomplete ground texture set"]
        stages[stage] = roles
    assets = sorted(path for path in loaded if path.startswith(ART))
    # A loaded plant can be outside the view. Report its highest observed
    # resident mip without making unrelated background LODs a game error.
    leaf_mips = {p: best[p] for p in sorted(ROSETTES & loaded)}
    return dict(stages=stages, loaded=len(loaded), rosettes=leaf_mips, selected=len(selected), art_loaded=len(assets),
                art_reached_native=sum(best[p] == sizes[p] for p in assets),
                selected_at_native=sorted(p for p in selected if p not in defects),
                defects=defects)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--generated", type=Path, default=GENERATED)
    parser.add_argument("--require-river", action="store_true")
    parser.add_argument("--require-foundation", action="store_true")
    parser.add_argument("--require-rosettes", action="store_true")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    result = inspect(args.review, sources(args.generated, args.editor), args.require_river,
                     args.require_foundation, args.require_rosettes)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n")
    print(f"{len(result['stages'])} views, {result['loaded']} known textures. "
          f"Ground channels at native resolution {len(result['selected_at_native'])}/{result['selected']}. "
          f"Loaded plant and rock maps seen at native resolution {result['art_reached_native']}/{result['art_loaded']}.")
    for path, issues in result["defects"].items():
        print(path, *issues)
    return int(bool(result["defects"]))


if __name__ == "__main__":
    raise SystemExit(main())
