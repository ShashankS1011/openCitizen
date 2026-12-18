"""Compare cooked -ReviewTextureData frames with the installed UE scalability tables.

Run from either host with --base /path/to/Engine/Config/BaseScalability.ini.
The reference is the engine actually used to cook the game. This test does
not duplicate a private set of GI parameters or send commands to the game.
"""

import argparse
import json
from pathlib import Path
import re


GROUPS = (
    "ShadowQuality",
    "GlobalIlluminationQuality",
    "ReflectionQuality",
    "AntiAliasingQuality",
    "PostProcessQuality",
)
NATIVE_GROUPS = frozenset(GROUPS[:3])
SAMPLE = re.compile(r"\[lighting\] #(\d+) ([\w.]+)=([-\d.eE+]+) from=(\S+)")
REQUIRED = (
    "r.Lumen.DiffuseIndirect.Allow",
    "r.Lumen.ScreenProbeGather.DownsampleFactor",
    "r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor",
    "r.Lumen.Reflections.Allow",
    "r.Lumen.Reflections.DownsampleFactor",
    "r.LumenScene.SurfaceCache.AtlasSize",
    "r.LumenScene.Radiosity.ProbeSpacing",
    "r.Shadow.Virtual.ResolutionLodBiasDirectional",
    "r.Shadow.Virtual.SMRT.RayCountDirectional",
    "r.Shadow.Virtual.SMRT.SamplesPerRayDirectional",
    "r.VolumetricFog.GridPixelSize",
    "r.VolumetricFog.GridSizeZ",
    "r.TSR.History.ScreenPercentage",
    "r.SSS.HalfRes",
    "r.SceneColorFormat",
    "r.Water.SingleLayer.Reflection",
)


def reference(base):
    """Read numeric entries by group, including inline UE comments and repeated keys."""
    out, section = {}, None
    for raw in base.read_text(encoding="utf-8-sig").splitlines():
        line = raw.partition(";")[0].strip()
        if line.startswith("["):
            section = line.strip("[]")
        elif section and "=" in line:
            key, val = line.split("=", 1)
            try:
                number = float(val.strip())
            except ValueError:
                continue
            out.setdefault(section, {})[key.strip()] = number
    return out


def inspect(log, tables, tier=3):
    views, errors = {}, []
    for stage, key, value, src in SAMPLE.findall(log):
        views.setdefault(stage, {})[key] = (float(value), src)
    if not views:
        errors.append("No [lighting] samples. Enable -ReviewTextureData.")
    for stage in set(re.findall(r"\[texels\] #(\d+) render=", log)) - views.keys():
        errors.append(f"#{stage} lighting sample absent")
    for stage, settings in views.items():
        want = {}
        for group in GROUPS:
            level = settings.get("sg." + group, (-1, ""))[0]
            if level not in range(5) or (group in NATIVE_GROUPS and level != tier):
                errors.append(f"#{stage} {group} level={level}")
                continue
            reference_key = group + "@" + ("Cine" if level == 4 else str(int(level)))
            if reference_key not in tables:
                errors.append(f"#{stage} no reference for {reference_key}")
            want.update(tables.get(reference_key, {}))
        for key in set(REQUIRED) - settings.keys():
            errors.append(f"#{stage} missing {key}")
        for key, (got, priority) in settings.items():
            if key.startswith("sg."):
                continue
            if key in want and abs(want[key] - got) > 1.0e-5:
                errors.append(f"#{stage} {key}={got} expected {want[key]} from Unreal")
            if priority.removeprefix("SetBy") not in ("Scalability", "Constructor", "ScalabilityGroup"):
                errors.append(f"#{stage} {key} overridden by {priority}")
    return {"views": views, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--level", type=int, choices=range(4), default=3)
    parser.add_argument("--json", type=Path)
    opt = parser.parse_args()
    log = opt.capture / "auto_qa.log" if opt.capture.is_dir() else opt.capture
    result = inspect(log.read_text(errors="replace"), reference(opt.base), opt.level)
    if opt.json:
        opt.json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"{len(result['views'])} views, {len(result['errors'])} differences")
    for message in result["errors"]:
        print(message)
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
