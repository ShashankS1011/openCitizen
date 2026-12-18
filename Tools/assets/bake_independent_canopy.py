#!/usr/bin/env python3
"""CPU-only projection of three independently scattered Arden grass layers.

Run from repo root with Python 3, Pillow, NumPy and Numba. Only the primary
opaque GLBs, opaque albedo, and scan ORT atlases are used. No engine context.
The periodic 28.8 m sample represents an open, flat stand at nominal growth.
Angular measurements include exact independent survival probabilities.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import struct
import time

from numba import njit
import numpy as np
from PIL import Image

SOURCE = Path("/mnt/ue58/nanite_foliage_batch_out/arden")
PLANTS = Path("SourceAssets/megascans_downloaded/plants/arden")
OUT = Path("Intermediate/ArdenIndependentCover")
PERIOD = SIDE_M = 28.8
JITTER, SINK_M = .40, .020
# Plant key, source scan suffix (case matters), dry-free chlorophyll multiplier.
SCANS = {
    "wild_grass_vlkhcbxia": ("vlkhcbxia", (.620, .605, .720)),
    "rough_meadow_grass_skfjj": ("skFjJ", (.840, .758, .680)),
    "wild_grass_vczndjqja": ("vczndjqja", (.730, .720, .720)),
}
MEADOW, ROUGH, WILD = SCANS
# Name -> scene pack(s), mask height in metres, deterministic tile seed.
TYPES = {"Meadow": ((MEADOW,), .45, 6638980187558441125),
         "Pasture": ((ROUGH, WILD), 1.10, 16663488949770132193)}
# PlanetActor MakeCoverKindsForArchetype and bIsGrass scaling.
BANDS = (
    dict(name="near", layer=10, pitch=.30, scale=(.78, 1.18), Meadow=(.38, 1.38), Pasture=(.78, 1.12)),
    dict(name="mid", layer=11, pitch=.48, scale=(.72, 1.12), Meadow=(.42, 1.68), Pasture=(.84, 1.24)),
    dict(name="far", layer=12, pitch=.85, scale=(.75, 1.15), Meadow=(.46, 2.35), Pasture=(.90, 1.38)),
)
NORMALIZATION = {"Meadow": (.30, .75, 1.08), "Pasture": (.35, .65, 1.12)}
PROBABILITIES = (.10, .25, .45, .6, .75, .9, 1.)
RINGS = (.875, .625, .375, .125, .70710678, .5, .25881905, .17364818, .08715574, .05233596)


LAYOUT = {
    "POSITION": ("VEC3", 5126, False),
    "NORMAL": ("VEC3", 5126, False),
    "TEXCOORD_0": ("VEC2", 5126, False),
    "COLOR_0": ("VEC4", 5123, True),
}
DTYPES = {5126: "<f4", 5123: "<u2", 5125: "<u4"}


def read_glb(path):
    """Read one untransformed opaque LOD0. Preserve normalized U16 colour bits."""
    data = path.read_bytes()
    magic, version, size, n, tag = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, tag) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError(f"{path}: expected glTF 2.0 binary")
    doc = json.loads(data[20:20+n])
    length, chunk = struct.unpack_from("<I4s", data, 20+n)
    binary = memoryview(data)[28+n:]
    if chunk != b"BIN\0" or length != len(binary):
        raise ValueError(f"{path}: bad binary chunk")
    if (len(doc["nodes"]) != 1 or doc["nodes"][0].get("mesh") != 0
            or set(doc["nodes"][0]) - {"name", "mesh"}
            or len(doc["meshes"]) != 1 or len(doc["meshes"][0]["primitives"]) != 1):
        raise ValueError(f"{path}: expected a single mesh with transforms applied")
    prim = doc["meshes"][0]["primitives"][0]
    if prim.get("mode", 4) != 4 or prim["attributes"].keys() != LAYOUT.keys() or "targets" in prim:
        raise ValueError(f"{path}: unsupported primitive or vertex attributes")
    material = doc["materials"][prim["material"]]
    if material.get("alphaMode", "OPAQUE") != "OPAQUE" or doc.get("textures"):
        raise ValueError(f"{path}: expected an untextured opaque slot for the source material")

    def unpack(index, name):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        kind = a["componentType"]
        schema = (a["type"], kind, a.get("normalized", False))
        if name == "indices":
            if schema not in (("SCALAR", 5123, False), ("SCALAR", 5125, False)):
                raise ValueError(f"{path}: unsupported index array")
        elif schema != LAYOUT[name]:
            raise ValueError(f"{path}: unsupported {name} layout {schema}")
        dtype = np.dtype(DTYPES[kind])
        width = 1 if name == "indices" else int(a["type"][-1])
        stride = view.get("byteStride", dtype.itemsize * width)
        offset = a.get("byteOffset", 0)
        last = offset + (a["count"] - 1) * stride + dtype.itemsize * width
        if ("sparse" in a or view["buffer"] != 0 or a["count"] <= 0 or last > view["byteLength"]
                or stride < dtype.itemsize * width):
            raise ValueError(f"{path}: invalid {name} accessor")
        return np.ndarray((a["count"], width), dtype, binary, view.get("byteOffset", 0) + offset,
                          strides=(stride, dtype.itemsize))

    arrays = {k: unpack(i, k) for k, i in prim["attributes"].items()}
    indices = unpack(prim["indices"], "indices").ravel()
    count = len(arrays["POSITION"])
    if (len(indices) % 3 or indices.max() >= count or
            any(len(v) != count or not np.isfinite(v).all() for v in arrays.values())):
        raise ValueError(f"{path}: invalid triangles or attributes")
    return arrays, indices


def mix64(x):
    # PlanetNoise::mix64 / ScatterRandom::next(). Unsigned arrays wrap.
    z = x + np.uint64(0x9E3779B97F4A7C15)
    z = (z ^ (z >> 30)) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> 27)) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> 31)


def placements(band, seed):
    """Periodic layer with the original independent ±40% cell jitter."""
    count = round((PERIOD / band["pitch"]) ** 2)
    n = math.isqrt(count)
    if n * n == count:
        cells = np.indices((n, n))[::-1].reshape(2, -1).T / n
        step = np.eye(2) / n
    else:
        # 28.8/.85 is nonintegral. This closed lattice has det=1148,
        # axes 0.857 and 0.844 m, and angle 92.2 degrees. No seam, missing
        # tufts, or bias from rounding up to a 34-by-34 square.
        assert count == 1148
        basis = np.array(((32, 12), (-13, 31)))
        step = basis / count
        cells = (np.arange(count)[:, None] * basis[1] % count) / count
    states = np.arange(count, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)
    states += mix64(np.array([seed ^ band["layer"]], dtype=np.uint64))[0]
    draws = []
    for _ in range(6):
        states = mix64(states)
        draws.append((states >> 11).astype(np.float64) * 2.0**-53)
    u, v, _keep, yaw, size, variant = draws
    jitter = .5 + 2. * JITTER * (np.column_stack((u, v)) - .5)
    roots = ((cells + jitter @ step) % 1.) * PERIOD
    yaw = (math.tau * yaw).astype(np.float32).astype(np.float64)
    small, large = band["scale"]
    size = (small + (large - small) * size).astype(np.float32).astype(np.float64)
    return roots, yaw, size, variant


def stand(name, heights):
    """Full density, no wind or cover multipliers. Tall species share each layer."""
    scans, _, seed = TYPES[name]
    groups = {pack: [] for pack in scans}
    distribution = []
    for band in BANDS:
        roots, yaw, scale, variant = placements(band, seed)
        selected = np.floor(variant * len(scans)).astype(np.int32)
        target, width = band[name]
        minimum, lo, hi = NORMALIZATION[name]
        counts = {}
        for i, pack in enumerate(scans):
            use = selected == i
            # Registration stores max(.35, 2 * MeshBounds.BoxExtent.Z / 100).
            norm = np.clip(target / max(.35, minimum, heights[pack]), lo, hi)
            groups[pack].append(np.column_stack((roots[use], np.cos(yaw[use]), np.sin(yaw[use]),
                                                 width * scale[use], norm * scale[use])))
            counts[pack] = dict(count=int(use.sum()), height_norm=float(norm))
        distribution.append(dict(band=band["name"], pitch_m=band["pitch"], count=len(roots),
                                 target_height_m=target, width=width, scale=band["scale"], species=counts))
    return {k: np.vstack(v) for k, v in groups.items()}, distribution


def atlas_data(albedo, ort, chlorophyll):
    """Precompute linear Rec.709 luminance + green-season base colour bounds.

    Luma is raw linear atlas luminance. The separate measured RGB diagnostic
    applies the living, fresh sap and AO parts of LEAF_CODE before root shading.
    Quantize the linear atlas to U16 to bound memory. Sample with wrap bilinear.
    """
    with Image.open(albedo) as image:
        rgb = np.asarray(image.convert("RGB"))
    with Image.open(ort) as image:
        channel = image.getchannel("R")
        if channel.size != (rgb.shape[1], rgb.shape[0]):
            if channel.width * rgb.shape[0] != channel.height * rgb.shape[1]:
                raise ValueError(f"{albedo} and {ort} have mismatched aspect ratios")
            channel = channel.resize((rgb.shape[1], rgb.shape[0]), getattr(Image, "Resampling", Image).BILINEAR)
        ao = np.asarray(channel)
    v = np.arange(256, dtype=np.float32) / 255.
    decode = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    packed = np.empty((*ao.shape, 4), dtype=np.uint16)
    for first in range(0, ao.shape[0], 256):
        rows = slice(first, first+256)
        linear = decode[rgb[rows]]
        luma = linear[:, :, 0] * .2126 + linear[:, :, 1] * .7152 + linear[:, :, 2] * .0722
        packed[rows, :, 0] = np.rint(luma * 65535.)
        light = .72 + (.28 / 255.) * ao[rows]
        for c, sap in enumerate((.85, .975, 1.09)):
            packed[rows, :, c+1] = np.rint(linear[:, :, c] * chlorophyll[c] * sap * light * 65535.)
    return packed


def pack_paths(root, plants, pack):
    suffix = SCANS[pack][0]
    return (root / pack / "variants" / f"SM_{suffix}_VarA_OpaqueNanite.glb",
            root / pack / f"T_{pack}_Opaque_B.png",
            plants / pack / "Textures" / f"T_{suffix}_4K_ORT.png")


def load(pack, root, plants):
    paths = pack_paths(root, plants, pack)
    glb, albedo, ort = paths
    attrs, indices = read_glb(glb)
    p = np.ascontiguousarray(attrs["POSITION"])
    z0, z1 = float(p[:, 1].min()), float(p[:, 1].max())
    if z1 - z0 < .01:
        raise ValueError(f"Unexpected Y span in {glb}")
    stem = max(0., z0)  # build_groundcover Profile excludes buried roots.
    life = np.clip((p[:, 1] - stem) / max(.05, z1 - stem), 0., 1.)
    inputs = np.column_stack((attrs["NORMAL"], life, attrs["TEXCOORD_0"]))
    atlas = atlas_data(albedo, ort, SCANS[pack][1])
    sha = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    info = dict(sha256=sha, base_y_m=z0, top_y_m=z1, raw_height_m=z1-z0,
                triangles=len(indices)//3, pixels=atlas.shape[:2])
    return (p, indices.reshape(-1, 3).astype(np.int32), inputs, atlas), info



@njit(inline="always")
def store_hit(detail, row, col, inputs, atlas, a, b, c, wb, wc, co, si, sx, sy):
    wa = 1. - wb - wc
    nx = wa * inputs[a, 0] + wb * inputs[b, 0] + wc * inputs[c, 0]
    ny = (wa * inputs[a, 1] + wb * inputs[b, 1] + wc * inputs[c, 1]) / sy
    nz = wa * inputs[a, 2] + wb * inputs[b, 2] + wc * inputs[c, 2]
    x, z = (co * nx + si * nz) / sx, (co * nz - si * nx) / sx
    inv = 127.5 / max(1.e-9, math.sqrt(x*x + ny*ny + z*z))
    detail[row, col, 0] = round(127.5 + x * inv)
    detail[row, col, 1] = round(127.5 + ny * inv)
    detail[row, col, 2] = round(127.5 + z * inv)
    height = wa * inputs[a, 3] + wb * inputs[b, 3] + wc * inputs[c, 3]
    r = min(1., max(0., (height - .015) / (.66 - .015)))
    root = r*r * (3. - 2.*r)
    detail[row, col, 3] = round(255. * root)
    u = wa * inputs[a, 4] + wb * inputs[b, 4] + wc * inputs[c, 4]
    v = wa * inputs[a, 5] + wb * inputs[b, 5] + wc * inputs[c, 5]
    h, w = atlas.shape[:2]
    x, y = u * w - .5, v * h - .5
    i, j = math.floor(x), math.floor(y)
    s, t = x - i, y - j
    j0, j1, i0, i1 = j % h, (j+1) % h, i % w, (i+1) % w
    for q in range(4):
        a0 = atlas[j0, i0, q] * (1.-s) + atlas[j0, i1, q] * s
        b0 = atlas[j1, i0, q] * (1.-s) + atlas[j1, i1, q] * s
        value = ((1.-t)*a0 + t*b0) * (255./65535.)
        detail[row, col, q+4] = round(value if q == 0 else value * (.30+.70*root))


@njit(nogil=True)
def project(vertices, triangles, inputs, atlas, instances, base_id, shear_x, shear_z,
            depth, detail, hits):
    """Top hit per ground ray, clipping submerged geometry at the soil plane.

    All triangles rasterize in unwrapped coordinates. Only the final sample
    address wraps, so a single mesh may straddle a corner or cast a long shadow
    across multiple repetitions. A scanline walk also handles grazing angles
    without traversing the bounding boxes of thousands of long thin stems.
    """
    size = depth.shape[0]
    unit = size / SIDE_M
    # An identity per independent tuft, never per blade or triangle. One
    # U32 stores last intersected plant ID and total distinct tuft count.
    # All its triangles are visited together, including toroidal repeats.
    xyz = np.empty((len(vertices), 3), np.float64)
    for k_plant in range(len(instances)):
        key = base_id + k_plant + 1
        cx, cz, co, si, sx, sy = instances[k_plant]
        for i in range(len(vertices)):
            x, h, z = vertices[i]
            y = h * sy - SINK_M
            xyz[i, 0] = (cx + sx * (co*x + si*z) - y * shear_x) * unit - .5
            xyz[i, 1] = (cz + sx * (co*z - si*x) - y * shear_z) * unit - .5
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
                    if h <= 0.:
                        continue
                    col = i % size
                    hit = hits[row, col]
                    if (hit >> 16) != key:
                        hits[row, col] = (key << 16) + (hit & 65535) + 1
                    if h <= depth[row, col]:
                        continue
                    depth[row, col] = h
                    store_hit(detail, row, col, inputs, atlas, a, b, c,
                              wb*t, long + (wc-long)*t, co, si, sx, sy)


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
            # Preserve a little of the LEAF_CODE root gradient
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



@njit(nogil=True)
def statistics(depth, detail, hits, height_scale):
    """Every positive depth must contribute exactly one visible leaf sample."""
    histogram = np.zeros(65536, np.int64)
    visible = 0
    total_h = sq_h = luma = sq_luma = root = r = g = b = over = 0.
    for j in range(depth.shape[0]):
        for i in range(depth.shape[1]):
            d = depth[j, i]
            n = hits[j, i] & 65535
            histogram[n] += 1
            if d > 0.:
                visible += 1
                total_h += d
                sq_h += d*d
                over += max(0., d - height_scale)
                root += detail[j, i, 3] / 255.
                light = detail[j, i, 4] / 255.
                luma += light
                sq_luma += light * light
                r += detail[j, i, 5] / 255.
                g += detail[j, i, 6] / 255.
                b += detail[j, i, 7] / 255.
    if visible != depth.size - histogram[0] or visible == 0:
        raise ValueError("No visible plants or fragment bookkeeping mismatch")
    count = float(visible)
    return histogram, (total_h/count, math.sqrt(max(0., sq_h/count - (total_h/count)**2)), over/count,
                       luma/count, math.sqrt(max(0., sq_luma/count - (luma/count)**2)), root/count,
                       r/count, g/count, b/count)


def projection(groups, n, light, height_scale):
    lx, mu, lz = light
    depth = np.zeros((n, n), np.float32)
    detail = np.empty((n, n, 8), np.uint8)
    hits = np.zeros((n, n), np.uint32)
    base_id = 0
    for geometry, instances in groups:
        if base_id+len(instances) >= 65536:
            raise ValueError("Too many plant IDs")
        project(*geometry, instances, base_id, lx/mu, lz/mu, depth, detail, hits)
        base_id += len(instances)
    counts, moments = statistics(depth, detail, hits, height_scale)
    bins = np.trim_zeros(counts, "b")
    p = bins / float(n*n)
    return depth, detail, dict(mu=mu, rays=n*n, azimuth_deg=math.degrees(math.atan2(lz, lx)) % 360.,
        coverage=float(1.-p[0]), height_m=moments[0], height_std_m=moments[1],
        height_clip_loss_m=moments[2], luma=moments[3], luma_std=moments[4], root_response=moments[5],
        fresh_rgb=moments[6:], intersections_per_ray=float(np.dot(np.arange(len(p)), p)), counts=bins.tolist())


def render(groups, size, samples, height_scale, workers, azimuths):
    start = time.perf_counter()
    depth, detail, top = projection(groups, size * samples, (0., 1., 0.), height_scale)
    print(f"  Top cover {top['coverage']:.6f}, height {top['height_m']:.4f} m, "
          f"luma {top['luma']:.5f}, time {time.perf_counter()-start:.1f}s", flush=True)
    views = [top]
    sky = np.zeros((size, size, 2), dtype=np.float32)

    def view(task):
        ring, mu, phi = task
        radius = math.sqrt(1. - mu * mu)
        light = (radius * math.cos(phi), mu, radius * math.sin(phi))
        sky_pass = ring < 4
        shadow, shade, measured = projection(groups, size * (4 if sky_pass else 2), light, height_scale)
        del shade
        integral = None
        if sky_pass:
            integral = np.zeros_like(sky)
            sky_ray(depth, detail, shadow, light, integral)
        return measured, integral

    # One projection per worker, deterministic accumulation order. The four
    # equal-solid-angle rings and azimuths supply the 16 sky samples. Other
    # oblique views additionally resolve the 3–45 degree silhouette.
    tasks = []
    for ring, mu in enumerate(RINGS):
        nphi = 4 if ring < 4 else azimuths
        for q in range(nphi):
            tasks.append((ring, mu, q * math.tau / nphi + ring * math.pi * .381966))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (observation, integral) in enumerate(pool.map(view, tasks), start=1):
            if integral is not None:
                sky += integral
            views.append(observation)
            if i == len(tasks) or tasks[i][0] != tasks[i-1][0]:
                print(f"  Views {i}/{len(tasks)}  mu {observation['mu']:.4f}  "
                      f"cover {observation['coverage']:.5f}  {time.perf_counter()-start:.1f}s", flush=True)
    return resolve(depth, detail, sky, height_scale), views


def extinction(views):
    """Exact expectation under independent thinning of whole plants.

    A ray crossing n DISTINCT tufts stays empty iff all n are dropped. Averages
    use hit frequencies before quantization. Fit K for each growth probability,
    then one inexpensive global response constrained at p=0 and p=1.
    """
    mus = sorted({v["mu"] for v in views}, reverse=True)
    table = []
    for prob in PROBABILITIES:
        rings = []
        for mu in mus:
            values = []
            for v in views:
                if v["mu"] == mu:
                    hist = np.array(v["counts"], dtype=np.float64) / v["rays"]
                    values.append(1. - np.dot(hist, (1.-prob)**np.arange(len(hist))))
            rings.append((mu, float(np.mean(values)), float(np.ptp(values))))
        pairs = [r[:2] for r in rings]
        table.append(dict(p=prob, coverage=pairs[0][1], angular_fit=fit_coverage(pairs),
                          mu_coverage=pairs, max_azimuth_spread=max(row[2] for row in rings)))
    p = np.array([row["p"] for row in table])
    c = np.array([row["coverage"] for row in table])
    k = np.array([row["angular_fit"]["factor"] for row in table])
    # Fast overhead fit = p * (C_full + (1 - p) * lift). Fits overlap.
    basis = p * (1. - p)
    lift = float(np.dot(basis, c - p*c[-1]) / np.dot(basis, basis))
    adj = float(np.dot(1.-p, k-k[-1]) / np.dot(1.-p, 1.-p))
    kfit = (k[-1] + (1.-p)*adj)[:, None]
    cfit = p*c[-1] + basis*lift
    sec = 1. / np.square(mus)
    predicted = 1. - (1.-cfit[:, None]) ** np.sqrt(1.+kfit*kfit*(sec-1.))
    exact = np.array([[a[1] for a in row["mu_coverage"]] for row in table])
    err = predicted - exact
    calibration = dict(cover_lift=lift, k_adjust=adj, max_top_error=float(abs(err[:, 0]).max()),
                       rms=float(np.sqrt(np.mean(err**2))), max_error=float(abs(err).max()))
    return table, calibration



def bake(name, args):
    scans, height, seed = TYPES[name]
    geometry, sources = {}, {}
    for pack in scans:
        geometry[pack], sources[pack] = load(pack, args.source_root, args.plants)
    instances, distribution = stand(name, {k:r["raw_height_m"] for k, r in sources.items()})
    triangles = sum(len(instances[k]) * sources[k]["triangles"] for k in scans)
    groups = [(geometry[k], instances[k]) for k in scans]
    for key in scans:
        sources[key]["tufts"] = len(instances[key])
    print(f"{name}: {sum(map(len, instances.values())):,} individual plants, "
          f"{triangles:,} triangles/view, {args.workers} workers", flush=True)
    data, views = render(groups, args.size, args.samples, height, args.workers, args.azimuths)
    table, fit = extinction(views)
    if not np.isfinite(data).all() or data.min() < -1.e-5 or data.max() > 1.00001:
        raise ValueError("Invalid canopy channels")
    encoded = np.rint(np.clip(data, 0., 1.) * 255.).astype(np.uint8)
    if np.any(encoded[:, :, 1:] > encoded[:, :, :1]):
        raise ValueError("Unbounded premultiplied texel")
    png = args.out_dir / f"T_ArdenGrassCanopy_{name}.png"
    Image.fromarray(encoded).save(png)
    with Image.open(png) as saved:
        if not np.array_equal(np.asarray(saved), encoded):
            raise ValueError("Canopy PNG round trip failed")
    mean = encoded.mean(axis=(0, 1)) / 255.
    h, ao, light = mean[1:] / mean[0]
    body = dict(file=png.name, sha256=hashlib.sha256(png.read_bytes()).hexdigest(), seed=seed,
                max_height_m=height, coverage=float(mean[0]), visible_height_m=float(h*height),
                occlusion=float(ao), luma=float(light), angular_fit=table[-1]["angular_fit"],
                mu_coverage=table[-1]["mu_coverage"], survival_fit=fit, fresh_rgb=views[0]["fresh_rgb"])
    print(json.dumps(shader_inputs(body), indent=2), flush=True)
    print(f"  At p=.45 top coverage {table[2]['coverage']:.6f}, full fit K={table[-1]['angular_fit']['factor']}"
          f", survival fit max error {fit['max_error']:.6f}", flush=True)
    body.update(distribution=distribution, sources=sources, survival=table, views=views)
    return body


def shader_inputs(body):
    return dict(file=body["file"], mean=body["coverage"], k=body["angular_fit"]["factor"],
                average=[body["visible_height_m"]/body["max_height_m"], body["occlusion"], body["luma"]],
                visible_height_m=body["visible_height_m"], fresh_rgb=body["fresh_rgb"],
                cover_lift=body["survival_fit"]["cover_lift"], k_adjust=body["survival_fit"]["k_adjust"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, default=SOURCE)
    cli.add_argument("--plants", type=Path, default=PLANTS)
    cli.add_argument("--out-dir", type=Path, default=OUT)
    cli.add_argument("--size", type=int, choices=(512, 1024), default=1024)
    cli.add_argument("--samples", type=int, choices=(4, 8), default=8)
    cli.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    cli.add_argument("--azimuths", type=int, choices=(2, 4), default=4,
                     help="Additional 3–45 degree rings. Sky illumination always takes 16 rays.")
    args = cli.parse_args()
    for pack in SCANS:
        for path in pack_paths(args.source_root, args.plants, pack):
            if not path.is_file():
                raise FileNotFoundError(path)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    targets = ["manifest.json", "shader_inputs.json", *(f"T_ArdenGrassCanopy_{t}.png" for t in TYPES)]
    for target in targets:
        if (args.out_dir / target).exists():
            raise FileExistsError(f"{target} already exists, choose a fresh --out-dir")
    report = dict(version="independent-1", period_m=PERIOD, sink_m=SINK_M, jitter=JITTER,
                  pixels=args.size, samples_per_pixel=args.samples**2, sky_rays=16,
                  fields="R=visible area G=normalized height B=sky/root occlusion A=linear Rec709. GBA premultiplied.",
                  assumptions="Open soil, height and width growth=1, static, no pressure. Independent survival.",
                  fresh_rgb_model="Fresh sap, ORT.r, Chlorophyll and normalized root, no film, ice, shade or dryness.")
    summary = {}
    for name in TYPES:
        body = bake(name, args)
        report[name] = body
        summary[name] = shader_inputs(body)
        for path, data in [("manifest.json", report), ("shader_inputs.json", summary)]:
            (args.out_dir / path).write_text(json.dumps(data, allow_nan=False, indent=2)+"\n", encoding="utf-8")
    print("Complete:", args.out_dir, flush=True)


if __name__ == "__main__":
    main()
