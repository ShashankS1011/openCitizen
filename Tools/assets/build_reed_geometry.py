"""Resample the five authored Y-up Arden bank-plant GLBs in metres.

Use the authored silhouettes as cubic guides. Never redraw a stand or change
its pivot. The only extra geometry below soil is a hidden anchoring collar.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "SourceAssets").is_dir())
SOURCE = ROOT / "SourceAssets/generated/bank_plants"
NAMES = ("rush_01", "rush_02", "sedge_01", "sedge_02", "sedge_03")
SHAPES = {4: (9, 8), 5: (8, 11), 6: (5, 9)}
LANES = {0: (0, 2, 3, 4, 5), 1: (1, 3, 4, 6), 2: (6, 7, 8, 9),
         3: (8, 9, 10, 11), 4: (12, 13), 5: (14,), 6: (15,), 7: (10, 11)}
SLOPE = np.sqrt(.29)  # PlanetRushes.cpp, dx*dx+dy*dy <= .29
RIB = np.array([-1., -.84, -.36, 0., .36, .84, 1.])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-14)


def read_glb(path: Path):
    raw = path.read_bytes()
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError(f"{path}: expected uncompressed glTF 2.0")
    doc = json.loads(raw[20:20+n])
    blob = memoryview(raw)[28+n:]
    if len(doc["nodes"]) != 1 or set(doc["nodes"][0]) - {"name", "mesh"}:
        raise ValueError("Expected untransformed guide")
    primitive, = doc["meshes"][0]["primitives"]

    def attrib(k):
        a = doc["accessors"][k]
        b = doc["bufferViews"][a["bufferView"]]
        if "byteStride" in b or "sparse" in a:
            raise ValueError("Unexpected strided or sparse guide")
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        dim = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        pos = b.get("byteOffset", 0)+a.get("byteOffset", 0)
        return np.frombuffer(blob, dtype, a["count"]*dim, offset=pos).reshape(-1, dim)

    return ({name: attrib(k) for name, k in primitive["attributes"].items()},
            attrib(primitive["indices"]).reshape(-1, 3), doc)


def grid(rows, cols):
    k = (np.arange(rows-1)[:, None]*cols+np.arange(cols-1)).reshape(-1, 1)
    return (k + [0, 1, cols, cols, 1, cols+1]).reshape(-1, 3)


def guide_strips(path):
    attrs, faces, _ = read_glb(path)
    xyz, uv = attrs["POSITION"], attrs["TEXCOORD_0"]
    cursor = tri = 0
    while cursor < len(xyz):
        slot = int(uv[cursor, 0]*8)
        rows, cols = SHAPES.get(slot, (10, 3))
        end = cursor + rows*cols
        expected = grid(rows, cols)+cursor
        coords = uv[cursor:end].reshape(rows, cols, 2)
        if (not np.array_equal(faces[tri:tri+len(expected)], expected)
                or not np.allclose(coords[..., 0], (slot+.051+.898*np.linspace(0, 1, cols))/8)
                or not np.allclose(coords[..., 1], (.017+.966*np.linspace(0, 1, rows))[:, None])):
            raise ValueError(f"{path.name}: changed guide topology near {cursor}")
        yield slot, xyz[cursor:end].astype(np.float64).reshape(rows, cols, 3)
        cursor = end
        tri += len(expected)
    if tri != len(faces):
        raise ValueError("Unconsumed faces")


def steps(points):
    """Adaptive subdivisions preserve bends, including the steepest tip."""
    ds = np.diff(points, axis=0)
    d = np.linalg.norm(ds, axis=1)
    angle = np.arccos((unit(ds[:-1])*unit(ds[1:])).sum(1).clip(-1, 1))
    shoulder = np.maximum(np.r_[0., angle], np.r_[angle, 0.])
    return np.maximum.reduce([np.full_like(d, 2.), np.ceil(d/.038),
                              np.ceil(shoulder/np.deg2rad(4.8))]).astype(int)


def hermite(data, counts, distance=None, monotone=False):
    """C1 interpolation returning a row map back to every guide station."""
    if distance is None:
        distance = np.ones(len(data)-1)
    h = distance[:, None, None]
    d = np.diff(data, axis=0)/h
    if monotone:
        # Limit derivatives at the shoulders of the head to prevent lobes
        # or negative radii between very unevenly spaced source stations.
        w1, w2 = 2*h[1:]+h[:-1], h[1:]+2*h[:-1]
        a, b = d[:-1], d[1:]
        m = np.divide((w1+w2)*a*b, w1*b+w2*a,
                      out=np.zeros_like(a), where=(a*b > 1.e-20))
    else:
        m = (d[:-1]*h[1:]+d[1:]*h[:-1])/(h[1:]+h[:-1])
    m = np.concatenate((d[:1], m, d[-1:]))
    ids = np.repeat(np.arange(len(counts)), counts)
    rows = np.r_[0, np.cumsum(counts)]
    t = ((np.arange(len(ids))-rows[ids])/counts[ids])[:, None, None]
    p = ((1+2*t)*(1-t)**2*data[ids] + t*(1-t)**2*h[ids]*m[ids]
         + t*t*(3-2*t)*data[ids+1] + t*t*(t-1)*h[ids]*m[ids+1])
    return np.concatenate((p, data[-1:])), rows


def blade(old):
    counts = steps(old[:, 1, :])
    r, rows = hermite(old, counts)
    centre = (r[:, :1]+r[:, -1:])*.5
    span = (r[:, -1:]-r[:, :1])*.5
    fold = r[:, 1:2]-centre
    # A rounded keel with the measured width, ridge and rolled edges.
    q = RIB[None, :, None]
    p = centre + span*q + fold*(1-np.abs(q)**1.48)
    return p, rows, np.array([0, 3, 6])


def ring_interp(p, factor):
    """Closed Catmull-Rom around each source ring. Exact original anchors."""
    p = p[:, :-1]
    a, c, d = (np.roll(p, s, axis=1)[:, :, None, :] for s in (1, -1, -2))
    b = p[:, :, None, :]
    t = np.arange(factor)[None, None, :, None]/factor
    r = (b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))).reshape(len(p), -1, 3)
    return np.concatenate((r, r[:, :1]), axis=1)


def tube(old, slot, rng):
    centre = old[:, :-1].mean(axis=1, keepdims=True)
    distance = np.linalg.norm(np.diff(centre[:, 0], axis=0), axis=-1)
    pitch = {4: .034, 5: .0052, 6: .0035}[slot]
    count = np.maximum(2, np.ceil(distance/pitch).astype(int))
    c, rows = hermite(centre, count, distance)
    residual, _ = hermite(old-centre, count, distance, monotone=True)
    factor = {4: 2, 5: 3, 6: 3}[slot]
    v = ring_interp(residual, factor)
    if slot != 4:
        # Tiny uneven flocks, never displacing an authored station. Keep
        # the seam coincident in both geometry and differential normals.
        noise = rng.uniform(-1., 1., size=v[:, :-1, :1].shape)
        noise = .62*noise+.19*(np.roll(noise, 1, 1)+np.roll(noise, -1, 1))
        noise[rows] = 0.
        v *= 1. + np.concatenate((noise, noise[:, :1]), axis=1)*(.043 if slot == 5 else .075)
    return c+v, rows, np.arange(old.shape[1])*factor


def distances(p, tube):
    axis = p[:, :-1].mean(1) if tube else p[:, p.shape[1]//2]
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(axis, axis=0), axis=1))]


def surface_normals(p, round_surface):
    # Unit segment directions limit bias at irregularly spaced samples.
    def derivative(axis):
        d = unit(np.diff(p, axis=axis))
        return np.concatenate((np.take(d, [0], axis=axis),
                               np.take(d, range(d.shape[axis]-1), axis=axis)
                               + np.take(d, range(1, d.shape[axis]), axis=axis),
                               np.take(d, [-1], axis=axis)), axis=axis)
    du, dv = derivative(1), derivative(0)
    if round_surface:
        du[:, 0] = du[:, -1] = unit(du[:, 0])+unit(du[:, -1])
    return unit(np.cross(du, dv))


@dataclass
class Section:
    pos: np.ndarray
    norm: np.ndarray
    uv: np.ndarray
    colors: np.ndarray
    faces: np.ndarray
    oldrows: np.ndarray
    oldcols: np.ndarray
    stats: dict


def refine(slot, old, variant, ordinal):
    rng = np.random.Generator(np.random.PCG64([6173, variant, ordinal]))
    lane = int(rng.choice(LANES[slot]))
    rgb = rng.uniform(.08, .92, 3)
    colour = np.round(np.r_[rgb, (lane+.5)/16]*255).astype("u1")
    round_surface = slot in SHAPES
    if round_surface:
        p, oldrows, oldcols = tube(old, slot, rng)
    else:
        p, oldrows, oldcols = blade(old)
    lengths = distances(p, round_surface)
    along = .017+.966*lengths/lengths[-1]
    cols = p.shape[1]
    across = np.linspace(0., 1., cols) if round_surface else (RIB+1.)*.5
    if slot not in (5, 6):
        # Extend the base vertically. Preserve the guide's root and all
        # above-soil shape. Same slope bound in every rotation and scale.
        base = p[:1].copy()
        radius = np.max(np.linalg.norm(base[..., [0, 2]], axis=-1))
        base[..., 1] = min(base[..., 1].min()-.012, -SLOPE*radius-.018)
        p = np.concatenate((base, p))
        along = np.r_[.002, along]
        oldrows = oldrows+1
    n = surface_normals(p, round_surface)
    uv = np.empty((*p.shape[:2], 2))
    uv[..., 0] = (slot+.051+.898*across)/8.
    uv[..., 1] = along[:, None]
    colour = np.broadcast_to(colour, (*p.shape[:2], 4))
    faces = grid(len(p), cols)
    preserved = p[oldrows[:, None], oldcols]
    if np.max(np.abs(preserved-old)) > 1.e-7:
        raise ValueError("Guide station lost")
    width = np.linalg.norm(p[:, 0]-p[:, -1], axis=1)
    if round_surface:
        width = 2*np.linalg.norm(p[:, :-1]-p[:, :-1].mean(1, keepdims=True), axis=2)
    stats = dict(slot=int(slot), lane=lane, rows=len(p), cols=cols,
                 length_mm=round(1000*lengths[-1], 3),
                 width_mm=round(1000*width.max(), 3),
                 base_y_mm=round(1000*p[0, :, 1].min(), 3),
                 tip_y_mm=round(1000*p[-1, :, 1].mean(), 3))
    return Section(p, n, uv, colour, faces, oldrows, oldcols, stats)


def cap(section, upper):
    """Seal the tiny exposed stem end and spike shoulders with a planar fan.

    Separate rim normals keep the tangent field of the cylindrical swatch
    continuous. The base collar of the stalk is always underground.
    """
    row = -1 if upper else 0
    ring = section.pos[row, :-1]
    centre = ring.mean(0)
    axis = unit(np.cross(ring-centre, np.roll(ring, -1, 0)-centre).sum(0))
    if not upper:
        axis = -axis
    p = np.concatenate((centre[None, :], ring), axis=0)[None, :]
    n = np.broadcast_to(axis, p.shape)
    e = unit(ring[0]-centre)
    f = np.cross(axis, e)
    uv = (p-centre) @ np.stack((e, f), axis=1)
    uv /= np.max(np.linalg.norm(uv, axis=-1))
    uv = uv * [.035, .034] + [(section.stats["slot"]+.5)/8., .926 if upper else .074]
    colors = np.broadcast_to(section.colors[0, 0], (1, p.shape[1], 4))
    ids = np.arange(1, len(ring)+1)
    faces = np.column_stack((np.zeros_like(ids), ids, np.roll(ids, -1)))
    if not upper:
        faces = faces[:, [0, 2, 1]]
    return Section(p, n, uv, colors, faces, None, None,
                   dict(slot=section.stats["slot"], end="tip" if upper else "base"))


def encode(tag, attrs, indices):
    doc = dict(asset=dict(version="2.0", generator="Arden emergent leaves"),
               scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=tag, mesh=0)],
               materials=[dict(name="WaterMargin", doubleSided=True,
                               pbrMetallicRoughness=dict(metallicFactor=0., roughnessFactor=.68))],
               meshes=[], bufferViews=[], accessors=[])
    blob = bytearray()

    def add(key, arr):
        colour, index = key == "COLOR_0", key == "indices"
        dtype = "u1" if colour else "<u4" if index else "<f4"
        data = np.ascontiguousarray(arr, dtype=dtype)
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob),
                                       byteLength=data.nbytes, target=34963 if index else 34962))
        blob.extend(data.tobytes())
        a = dict(bufferView=len(doc["bufferViews"])-1, count=data.size if index else len(data),
                 componentType=5121 if colour else 5125 if index else 5126,
                 type="SCALAR" if index else f"VEC{data.shape[1]}")
        if colour:
            a["normalized"] = True
        if key == "POSITION":
            a.update(min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist())
        doc["accessors"].append(a)
        return len(doc["accessors"])-1

    attrs = {k: add(k, v) for k, v in attrs.items()}
    primitive = dict(attributes=attrs, indices=add("indices", indices), material=0)
    doc["meshes"] = [dict(name=tag, primitives=[primitive])]
    doc["buffers"] = [dict(byteLength=len(blob))]
    js = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    js += b" "*(-len(js) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28+len(js)+len(blob), len(js), b"JSON")+
            js+struct.pack("<I4s", len(blob), b"BIN\0")+blob)


def model(source, tag):
    path = source / f"{tag}.glb"
    index = NAMES.index(tag)
    guides = [refine(slot, old, index, i) for i, (slot, old) in enumerate(guide_strips(path))]
    caps = [cap(s, upper) for s in guides if s.stats["slot"] in SHAPES
            for upper in ((True,) if s.stats["slot"] == 4 else (False, True))]
    sections = guides+caps
    offsets = np.r_[0, np.cumsum([s.pos.size//3 for s in sections])]
    faces = np.concatenate([s.faces+start for s, start in zip(sections, offsets)])

    def flatten(key):
        return np.concatenate([getattr(s, key).reshape(-1, getattr(s, key).shape[-1]) for s in sections])

    attrs = {k: flatten(v) for k, v in (("POSITION", "pos"), ("NORMAL", "norm"),
                                        ("TEXCOORD_0", "uv"), ("COLOR_0", "colors"))}
    xyz = attrs["POSITION"].astype(np.float32)
    tri = xyz[faces]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    facing = (unit(normals)*unit(attrs["NORMAL"][faces].mean(1))).sum(1)
    if (np.linalg.norm(normals, axis=1).min() < 1.e-10 or not np.isfinite(normals).all()
            or facing.min() <= .0):
        raise ValueError(f"{tag}: invalid triangle or winding, minimum normal agreement {facing.min()}")
    record = dict(item=tag, triangles=len(faces),
                  size_cm=np.round(100*np.ptp(xyz.astype(float), axis=0)[[0, 2, 1]], 3).tolist(),
                  bottom_cm=round(100*float(xyz[:, 1].min()), 3))
    stats = dict(item=tag, guide_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                 min_face_agreement=round(float(facing.min()), 5), vertices=len(xyz),
                 sections=[s.stats for s in guides], caps=[s.stats for s in caps])
    return encode(tag, attrs, faces), record, stats


def build(source, out):
    if source.resolve() == out.resolve():
        raise ValueError("Keep the original guide directory separate")
    out.mkdir(parents=True, exist_ok=True)
    records, items = [], []
    for tag in NAMES:
        raw, record, item = model(source, tag)
        print(record)
        (out / f"{tag}.glb").write_bytes(raw)
        records.append(record)
        items.append(item)
    for file, value in (("manifest.json", records), ("geometry.json", items)):
        (out / file).write_text(json.dumps(value, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--out", required=True, type=Path)
    opts = parser.parse_args()
    build(opts.source, opts.out)
