"""Read two sets of native UE texture-source PNGs and maps.json from bake_crowd_head.py.

This is a read-only screen for channel compatibility, spatial registration and
coarse colour preservation. The pass result is a candidate for a controlled
in-game test, never an instruction to replace character content.
Requires numpy + Pillow. No files are written.
"""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def pools(channel, n):
    h, w = channel.shape
    if h % n or w % n:
        raise ValueError(f"Incompatible {h}x{w} at {n}")
    return channel.reshape(n, h // n, n, w // n).mean(axis=(1, 3), dtype=np.float32)


def channel_metrics(a, b):
    # Box-integrated source pixels, 8-bit code values. Both are compared
    # in identical colour space. A 1/2-texel seam affects very few cells.
    n = min(256, a.shape[0] // 2, b.shape[0] // 2)
    x = pools(a, n)[2:-2, 2:-2]
    y = pools(b, n)[2:-2, 2:-2]
    delta = y - x
    stdev = float(x.std())
    stats = {
        "mean": float(x.mean()),
        "delta": float(delta.mean()),
        "mean_abs": float(np.abs(delta).mean()),
        "p95_abs": float(np.percentile(np.abs(delta), 95)),
    }
    # Constant source channels such as fully opaque alpha have no
    # meaningful correlation. Verify their absolute values regardless.
    if stdev >= 1.0:
        stats["corr"] = float(np.corrcoef(x.ravel(), y.ravel())[0, 1]) if y.std() > 0.001 else 0.0
    # Interior edges reveal an incorrect face or UV offset even when a
    # high-contrast island boundary would inflate whole-atlas correlation.
    dx = np.diff(x, axis=0)
    dy = np.diff(y, axis=0)
    mask = (np.abs(dx) > 0.50) & (np.abs(dx) < min(20.0, np.percentile(np.abs(dx), 95)))
    if mask.sum() > 512 and dx[mask].std() > 0.7:
        stats["edge"] = float(np.corrcoef(dx[mask], dy[mask])[0, 1]) if dy[mask].std() > 0.01 else 0.0
    if b.shape[0] > a.shape[0]:
        # Sub-original-texel energy per channel, excluding the largest
        # discontinuities. Zero is a nearest-neighbour copy with no extra detail.
        size = a.shape[0]
        chunks = b.reshape(size, b.shape[0] // size, size, b.shape[1] // size)
        fine = chunks.std(axis=(1, 3), dtype=np.float32)
        stats["fine_p80"] = float(np.percentile(fine, 80))
    return {k: round(v, 4) for k, v in stats.items()}


def problems(channel, stats, kind):
    issues = []

    def add(test, reason):
        if test:
            issues.append(channel + ": " + reason)

    if kind == "BC":
        add(abs(stats["delta"]) > 3.0, "colour shift")
        add(stats["mean_abs"] > 5.0 or stats["p95_abs"] > 13.0, "different local colour")
        add(stats.get("corr", 1.0) < 0.96, "coarse UV or colour mismatch")
        add(stats.get("edge", 1.0) < 0.75, "different fine anatomy")
    else:
        add(abs(stats["delta"]) > 4.0, "channel mean shifted")
        add(stats["mean_abs"] > 6.0 or stats["p95_abs"] > 16.0, "channel mismatch")
        add(stats.get("corr", 1.0) < 0.86, "weak or inverted channel")
        add(stats.get("edge", 1.0) < 0.50, "spatial mismatch")
    return issues


def load(folder, tier, key, report):
    records = report[tier]["maps"]
    data = records[key]
    path = folder / tier / (key + ".png")
    if path.name != data["file"] or hashlib.sha256(path.read_bytes()).hexdigest() != data["sha256"]:
        raise ValueError(f"Export changed or mislabeled at {path}")
    with Image.open(path) as im:
        if (
            list(im.size) != data["size"]
            or im.width != im.height
            or im.width not in (256, 512, 1024, 2048, 4096)
        ):
            raise ValueError(f"Actual source {im.size} differs from {data['size']} at {path}")
        if im.mode not in ("RGB", "RGBA", "L", "LA"):
            raise ValueError(f"Unexpected image mode {im.mode}")
        return np.asarray(im.convert("RGBA"))


def compare(folder):
    manifest = json.loads((folder / "maps.json").read_text())
    head = manifest["head"]
    if manifest["quality"] != "High":
        raise ValueError("Wrong quality level")
    if manifest["assembly"] != f"/Game/FaceStudy21/{head}/MHC_{head}":
        raise ValueError("Mismatched assembly")
    if (
        manifest["author"].casefold()
        != ("/MetaHumanCrowdContent/Characters/Heads/MHC_" + head).casefold()
    ):
        raise ValueError("Mismatched source")
    result = {
        "head": head,
        "source_sha256": manifest["source_sha256"],
        "maps": {},
        "manifest_sha256": hashlib.sha256((folder / "maps.json").read_bytes()).hexdigest(),
    }
    for key in ("BC", "N", "SRMF", "Scatter"):
        standard = manifest["shipped"]["maps"][key]
        donor = manifest["high"]["maps"][key]
        current = load(folder, "shipped", key, manifest)
        high = load(folder, "high", key, manifest)
        errors = []
        if not standard["package"].startswith(
            f"/MetaHumanCrowdContent/Characters/Assembled/{head}/Face/"
        ):
            raise ValueError("Mismatched shipped head")
        if not donor["package"].startswith(manifest["assembly"] + "/Face/"):
            raise ValueError("Mismatched donor head")
        for attr in ("compression_settings", "srgb", "virtual_texture_streaming", "flip_green_channel"):
            if standard[attr] is None or standard[attr] != donor[attr]:
                errors.append(f"{attr} unknown or changed")
        if standard["parameter"].casefold() != donor["parameter"].casefold():
            errors.append("bake parameter changed")
        if high.shape[0] <= current.shape[0]:
            errors.append("no resolution upgrade")
        if (
            donor["lod_bias"] != 0
            or donor["max_texture_size"] is None
            or 0 < donor["max_texture_size"] < high.shape[0]
        ):
            errors.append("resolution cap")
        metrics = {}
        for j, channel in enumerate("RGBA"):
            stats = channel_metrics(current[:, :, j], high[:, :, j])
            errors.extend(problems(channel, stats, key))
            metrics[channel] = stats
        if max([s.get("fine_p80", 0.0) for s in metrics.values()]) <= 0.05:
            errors.append("no extra fine signal")
        result["maps"][key] = {
            "from": standard["size"][0],
            "to": donor["size"][0],
            "channels": metrics,
            "problems": errors,
            "candidate": not errors,
        }
    return result


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2, sort_keys=True))
