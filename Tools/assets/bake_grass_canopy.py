#!/usr/bin/env python3
"""Project Arden's grouped native grass into periodic linear canopy data.

Run with NumPy, Pillow and Numba. The two input folders contain the GLBs and
manifest from build_arden_grass_patches.py, and the opaque Arden albedo packs.
The offline bake casts parallel rays into a torus of 256 real 50-tuft meshes.
Each output texel is a box-filtered integral of coverage and visible foliage
properties. Linear mip filtering preserves those integrals.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import time

from numba import njit
import numpy as np
from PIL import Image

import build_arden_grass_patches as grass


OUT = grass.ROOT / "SourceAssets/generated/grass_canopy"
PACKS = {"Meadow": ("wild_grass_vlkhcbxia", .45), "Pasture": ("rough_meadow_grass_skfjj", 1.10)}
ACROSS = 16
SIDE_M = ACROSS * grass.PITCH_M
JITTER = .13
SPAN = 1.15
VERTICAL = (.916, 1.084)
SINK_M = .022


def stand(seed):
    """One full-density grass_bed stand. Terrain applies biome masks and growth."""
    rng = np.random.default_rng(seed)
    cells = np.indices((ACROSS, ACROSS)).reshape(2, -1).T
    centres = grass.PITCH_M * (cells + .5 + rng.uniform(-JITTER, JITTER, cells.shape))
    yaw = rng.uniform(0., math.tau, len(cells))
    return np.column_stack((centres, np.cos(yaw), np.sin(yaw), rng.uniform(*VERTICAL, len(cells))))


def linear_luminance(path):
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"))
    v = np.arange(256, dtype=np.float32) / 255.
    linear = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    return (linear[rgb[:, :, 0]] * .2126 + linear[rgb[:, :, 1]] * .7152 + linear[rgb[:, :, 2]] * .0722)


@njit(inline="always")
def bilinear(atlas, u, v):
    # GLB UVs and the matching opaque PNG both start at the top left.
    h, w = atlas.shape
    x, y = u * w - .5, v * h - .5
    i, j = math.floor(x), math.floor(y)
    s, t = x - i, y - j
    a = atlas[j % h, i % w] * (1.-s) + atlas[j % h, (i+1) % w] * s
    b = atlas[(j+1) % h, i % w] * (1.-s) + atlas[(j+1) % h, (i+1) % w] * s
    return a * (1.-t) + b * t


@njit(inline="always")
def store_hit(detail, row, col, inputs, atlas, a, b, c, wb, wc, cos_y, sin_y, scale_y):
    wa = 1. - wb - wc
    nx = wa * inputs[a, 0] + wb * inputs[b, 0] + wc * inputs[c, 0]
    ny = (wa * inputs[a, 1] + wb * inputs[b, 1] + wc * inputs[c, 1]) / scale_y
    nz = wa * inputs[a, 2] + wb * inputs[b, 2] + wc * inputs[c, 2]
    x = (cos_y * nx + sin_y * nz) / SPAN
    z = (cos_y * nz - sin_y * nx) / SPAN
    inv = 127.5 / max(1.e-9, math.sqrt(x*x + ny*ny + z*z))
    detail[row, col, 0] = round(127.5 + x * inv)
    detail[row, col, 1] = round(127.5 + ny * inv)
    detail[row, col, 2] = round(127.5 + z * inv)
    detail[row, col, 3] = round(255. * (wa * inputs[a, 3] + wb * inputs[b, 3] + wc * inputs[c, 3]))
    u = wa * inputs[a, 4] + wb * inputs[b, 4] + wc * inputs[c, 4]
    v = wa * inputs[a, 5] + wb * inputs[b, 5] + wc * inputs[c, 5]
    detail[row, col, 4] = round(255. * bilinear(atlas, u, v))


@njit(nogil=True)
def project(vertices, triangles, inputs, atlas, instances, size, shear_x, shear_z, shade):
    """Top hit per ground ray, clipping submerged geometry at the soil plane.

    All triangles rasterize in unwrapped coordinates. Only the final sample
    address wraps, so a single mesh may straddle a corner or cast a long shadow
    across multiple repetitions. A scanline walk also handles grazing angles
    without traversing the bounding boxes of thousands of long thin stems.
    """
    unit = size / SIDE_M
    depth = np.zeros((size, size), np.float32)
    n = size if shade else 0
    detail = np.empty((n, n, 5), np.uint8)
    xyz = np.empty((len(vertices), 3), np.float64)
    for patch in range(len(instances)):
        cx, cz, co, si, sy = instances[patch]
        for i in range(len(vertices)):
            x, h, z = vertices[i]
            y = h * sy - SINK_M
            xyz[i, 0] = (cx + SPAN * (co*x + si*z) - y * shear_x) * unit - .5
            xyz[i, 1] = (cz + SPAN * (co*z - si*x) - y * shear_z) * unit - .5
            xyz[i, 2] = y
        for k in range(len(triangles)):
            a, b, c = triangles[k]
            if max(xyz[a, 2], xyz[b, 2], xyz[c, 2]) <= 0.:
                continue
            if xyz[b, 1] < xyz[a, 1]:
                a, b = b, a
            if xyz[c, 1] < xyz[b, 1]:
                b, c = c, b
            if xyz[b, 1] < xyz[a, 1]:
                a, b = b, a
            ax, ay, ah = xyz[a]
            bx, by, bh = xyz[b]
            cx0, cy, ch = xyz[c]
            first, last = math.ceil(ay), math.ceil(cy)
            if first == last:
                continue
            for j in range(first, last):
                long = (j - ay) / (cy - ay)
                p = ax + (cx0 - ax) * long
                hp = ah + (ch - ah) * long
                if j < by:
                    wb = (j - ay) / (by - ay)
                    wc = 0.
                    q = ax + (bx - ax) * wb
                    hq = ah + (bh - ah) * wb
                else:
                    wc = (j - by) / (cy - by)
                    wb = 1. - wc
                    q = bx + (cx0 - bx) * wc
                    hq = bh + (ch - bh) * wc
                start, stop = math.ceil(min(p, q)), math.ceil(max(p, q))
                if start == stop:
                    continue
                row = j % size
                delta = 1. / (q - p)
                for i in range(start, stop):
                    t = (i - p) * delta
                    h = hp + (hq-hp) * t
                    col = i % size
                    if h <= depth[row, col]:
                        continue
                    depth[row, col] = h
                    if shade:
                        store_hit(detail, row, col, inputs, atlas, a, b, c,
                                  wb*t, long + (wc-long)*t, co, si, sy)
    return depth, detail


@njit(nogil=True)
def sky_ray(depth, detail, shadow, light, sky):
    """Accumulate a two-sided, normal-weighted visibility integral per texel."""
    scale = shadow.shape[0] / depth.shape[0]
    shadow_size = shadow.shape[0]
    samples = depth.shape[0] // sky.shape[0]
    lx, ly, lz = light
    sx, sz = lx / ly * shadow_size / SIDE_M, lz / ly * shadow_size / SIDE_M
    # Offset about a texel along the ray so the same leaf doesn't occlude itself.
    bias = .002 + ly * SIDE_M / shadow_size
    for y in range(depth.shape[0]):
        for x in range(depth.shape[1]):
            h = depth[y, x]
            if h <= 0.:
                continue
            i = math.floor((x + .5) * scale - sx * h) % shadow_size
            j = math.floor((y + .5) * scale - sz * h) % shadow_size
            dot = ((detail[y, x, 0] - 127.5) * lx + (detail[y, x, 1] - 127.5) * ly +
                   (detail[y, x, 2] - 127.5) * lz)
            weight = abs(dot)
            sky[y // samples, x // samples, 0] += weight
            if shadow[j, i] <= h + bias:
                sky[y // samples, x // samples, 1] += weight


@njit(nogil=True)
def resolve(depth, detail, sky, height_scale):
    """Integrate over all samples including soil. GBA are premultiplied by R."""
    size = sky.shape[0]
    samples = depth.shape[0] // size
    data = np.zeros((size, size, 4), np.float32)
    area = 1. / (samples * samples)
    for y in range(size):
        for x in range(size):
            count = 0
            height = tip = luma = 0.
            for j in range(y * samples, (y+1) * samples):
                for i in range(x * samples, (x+1) * samples):
                    if depth[j, i] > 0.:
                        count += 1
                        height += min(1., depth[j, i] / height_scale)
                        tip += detail[j, i, 3] / 255.
                        luma += detail[j, i, 4] / 255.
            if count == 0:
                continue
            total, visible = sky[y, x]
            visibility = visible / total if total > 0. else 1.
            # Preserve a little of the original root-to-tip vertex gradient
            # in open areas where sky alone misses ground contact darkening.
            data[y, x, 0] = area * count
            data[y, x, 1] = area * height
            data[y, x, 2] = area * (count - visibility * (.8 * count + .2 * tip))
            data[y, x, 3] = area * luma
    return data


def fit_coverage(observations):
    """Fit a single leaf-orientation factor to measured angular extinction."""
    mu, measured = np.array(observations, dtype=np.float64).T
    sec2 = 1. / (mu * mu)
    factors = np.linspace(.01, 3., 2991)
    exponent = np.sqrt(1. + factors[:, None] ** 2 * (sec2 - 1.))
    predicted = 1. - (1. - measured[0]) ** exponent
    error = predicted - measured
    rms = np.sqrt(np.mean(error**2, axis=1))
    k = int(rms.argmin())
    return dict(factor=round(float(factors[k]), 4), rms=float(rms[k]), max_error=float(abs(error[k]).max()))


def project_stand(geometry, instances, size, samples, height_scale):
    start = time.perf_counter()
    depth, detail = project(*geometry, instances, size * samples, 0., 0., True)
    mean_cover = np.count_nonzero(depth) / depth.size
    print(f"  Overhead cover {mean_cover:.5f} at {size*samples}² in {time.perf_counter()-start:.1f}s", flush=True)
    sky = np.zeros((size, size, 2), dtype=np.float32)
    observations = [(1., mean_cover)]
    # Sixteen equal-solid-angle sky samples. Additional low-angle views
    # measure grazing extinction where a single overhead picture fails.
    for ring, mu in enumerate((.875, .625, .375, .125, .70710678, .5, .25881905, .17364818, .08715574, .05233596)):
        covers = []
        sky_pass = ring < 4
        rays = 4 if sky_pass else 1
        shadow_size = size * 4 if sky_pass else size * 2
        for quadrant in range(rays):
            phi = quadrant * math.pi * .5 + ring * math.pi * .381966
            radius = math.sqrt(1. - mu * mu)
            light = (radius * math.cos(phi), mu, radius * math.sin(phi))
            shadow, _ = project(*geometry, instances, shadow_size, light[0] / mu, light[2] / mu, False)
            covers.append(float(np.count_nonzero(shadow) / shadow.size))
            if sky_pass:
                sky_ray(depth, detail, shadow, light, sky)
            del shadow
        observations.append((mu, float(np.mean(covers))))
        print(f"  mu {mu:.4f}, projected cover {np.mean(covers):.5f}, {time.perf_counter()-start:.1f}s", flush=True)
    data = resolve(depth, detail, sky, height_scale)
    return data, sorted(observations, reverse=True)


def bake(name, patch_root, albedo_root, out, size, samples):
    pack, height_scale = PACKS[name]
    sources = json.loads((patch_root / "manifest.json").read_text(encoding="utf-8"))
    record = next(p for p in sources["patches"] if p["pack"] == pack)
    path = patch_root / record["file"]
    if (hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]
            or len(record["placements"]) != grass.COUNT or sources["plan"]["pitch_m"] != grass.PITCH_M):
        raise ValueError(f"Check the grass patch manifest for {pack}")
    albedo = albedo_root / pack / f"T_{pack}_Opaque_B.png"
    attrs, indices = grass.read_glb(path)
    geometry = (attrs["POSITION"], indices.reshape(-1, 3),
                np.column_stack((attrs["NORMAL"], attrs["COLOR_0"][:, 3].astype(np.float32) / 65535.,
                                 attrs["TEXCOORD_0"])), linear_luminance(albedo))
    print(f"{name}: {path.name} x {ACROSS**2} patches, {len(indices)//3*ACROSS**2:,} triangles", flush=True)
    data, observations = project_stand(geometry, stand(record["seed"]), size, samples, height_scale)
    encoded = np.rint(np.clip(data, 0., 1.) * 255.).astype(np.uint8)
    png = out / f"T_ArdenGrassCanopy_{name}.png"
    Image.fromarray(encoded).save(png)
    mean = encoded.mean(axis=(0, 1)) / 255.
    fit = fit_coverage(observations)
    report = dict(file=png.name, patch=path.name, patch_sha256=record["sha256"], seed=record["seed"],
                  albedo=albedo.name, albedo_sha256=hashlib.sha256(albedo.read_bytes()).hexdigest(),
                  max_height_m=height_scale, coverage=float(mean[0]),
                  visible_height_m=float(height_scale * mean[1] / mean[0]),
                  occlusion=float(mean[2] / mean[0]), luma=float(mean[3] / mean[0]),
                  angular_fit=fit, mu_coverage=observations)
    print(json.dumps(report), flush=True)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--patch-root", type=Path, default=grass.OUTPUT)
    cli.add_argument("--albedo-root", type=Path, default=grass.SOURCE)
    cli.add_argument("--out-dir", type=Path, default=OUT)
    cli.add_argument("--size", type=int, choices=(512, 1024), default=1024)
    cli.add_argument("--samples", type=int, choices=(2, 4, 8), default=8, help="Top-down samples per axis")
    args = cli.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    report = dict(period_m=SIDE_M, pitch_m=grass.PITCH_M, patches=ACROSS**2, clumps=ACROSS**2 * grass.COUNT,
                  jitter=JITTER, horizontal_scale=SPAN, vertical_scale=VERTICAL, sink_m=SINK_M,
                  pixels=args.size, samples_per_pixel=args.samples**2, sky_rays=16)
    for name in PACKS:
        report[name] = bake(name, args.patch_root, args.albedo_root, args.out_dir, args.size, args.samples)
    (args.out_dir / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
