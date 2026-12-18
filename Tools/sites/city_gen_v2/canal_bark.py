"""Optional linden stem for Meridian NEXT.

Retain the installed foliage, branch sockets and original collision provider.
A single closed trunk replaces the low open root tubes in the visual mesh.
The two-slot surface keeps the exact leaf atlas and one opaque bark map.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import struct

import numpy as np

from . import canopy as crowns
from .chunk_mesh import _GLB

SOURCE = crowns.OUT / "cy01_linden.glb"
KIT = crowns.OUT.parent / "meridian_bark"
COLLISION = crowns.OUT.parent / "meridian_next_chunks_kit/meridian_next_linden_c.glb"
SCHEMA = "meridian_bark_v1"
FOLDER = "/Game/Art/Modular/MeridianBark"
MANIFEST = "meridian_bark.json"
PART = "cy02_linden"
HOST = "meridian_next_linden"
MI = "MI_MeridianBark"
LEAF = crowns.LEAF
BASE = "777c7fc2cbba7fdac176e8f63b66761cbab416d5344ea865888f278f4b552a5a"
STEM = 188
# Eleven sweeps, each four spans of eight quads.
GRAFT = STEM + 11 * 4 * 8 * 2
RINGS = 66
BOUGHS = 19
LANDINGS = BOUGHS * 5


def read(path):
    """Read the two primitives in a packed canopy GLB from this generator."""
    data = path.read_bytes()
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:end])

    def array(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        off = end + 8 + v["byteOffset"]
        dtype = {5121: "u1", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        width = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1}[a["type"]]
        count = a["count"]
        values = np.frombuffer(data, dtype=dtype, count=count * width, offset=off)
        return values.reshape(count, width) if width > 1 else values

    surfaces = []
    for p in doc["meshes"][0]["primitives"]:
        attrs = {k: array(i) for k, i in p["attributes"].items()}
        surfaces.append((doc["materials"][p["material"]], attrs, array(p["indices"])))
    return surfaces


def trunk(stem):
    """Trace the original eight girths, with sinuous buttresses at the foot."""
    raw = np.unique(stem.reshape(-1, 3), axis=0).astype(float)
    raw = raw[:, (0, 2, 1)] * (1.0, -1.0, 1.0)
    stations = np.unique(raw[:, 2])
    if len(stations) != 8:
        raise ValueError("Unexpected linden scaffold")
    rings = np.stack([raw[raw[:, 2] == h] for h in stations])
    core = rings.mean(axis=1)
    radii = rings[:, :, :2].std(axis=1) * math.sqrt(2.0)
    # Extra rings turn the roots back to the local trunk. The upper axis
    # stays on the original centreline and carries the same boughs.
    z = np.array(
        sorted(
            [
                *stations,
                -0.029,
                0.021,
                0.087,
                0.173,
                0.279,
                0.539,
                0.72,
                0.927,
                1.143,
                1.278,
                1.545,
                1.788,
                2.061,
                2.245,
                2.505,
                2.845,
                3.369,
                3.827,
                4.924,
                5.17,
            ]
        )
    )
    h = np.maximum(z, 0.0)[:, None]

    def trace(values):
        # Round each short elbow without overshooting a branch connection.
        # Integrate a linear transition from incoming to outgoing slope.
        base = np.interp(z, stations, values)
        slope = np.diff(values) / np.diff(stations)
        for knot, change in zip(stations[1:-1], np.diff(slope)):
            d = np.maximum(0.0, 0.216 - np.abs(z - knot))
            base += change * d * d / (4.0 * 0.216)
        return base

    axis = np.stack([trace(a) for a in core.T], axis=-1)
    r = np.stack([trace(a) for a in radii.T], axis=-1)[:, None]
    a = ((np.arange(RINGS) + 0.5) * math.tau / RINGS)[None, :]
    # Eleven distinct flares. Follow the grain around the cleft between
    # roots. The curvature of each lobe eases as the shaft narrows.
    amps = np.array([0.86, 0.42, 1.0, 0.58, 0.34, 0.71, 0.96, 0.66, 0.81, 0.38, 0.72])
    strength = amps[((np.arange(RINGS) + 3) // 6) % len(amps)][None, :]
    arc = a + (0.037 * np.sin(3 * a + 0.12) + 0.051 * np.cos(5 * a - 0.45) + 0.032 * np.sin(2 * a + 0.91)) * (
        1.0 - 0.58 * np.exp(-h * 4.0)
    )
    lean = (0.045 * np.sin(4 * a + 0.52) + 0.026 * np.cos(3 * a - 1.78)) * np.exp(-h * 2.78)
    theta = arc + lean + 0.032 * np.sin(2.6 * h + 2 * a)
    crest = np.clip((0.5 + 0.5 * np.cos(11.0 * a)) ** 0.79 * 1.06 - 0.048, 0.0, 1.0)
    limb = (0.125 + 0.197 * strength) * crest * np.exp(-h * (8.6 - 2.58 * strength))
    rib = (0.012 + 0.031 * strength) * crest * np.maximum(0.0, 1.0 - h / (0.84 + strength * 0.53)) ** 1.65
    taper = 0.015 * np.exp(-h * 4.0) + 0.019 * np.sin(7.0 * a + 0.11) * np.exp(-2.9 * h)
    swell = (limb + rib + taper) * np.clip(1.25 - h, 0.0, 1.0)
    swell += r[:, :, 0] * (0.013 * np.sin(7.0 * a + 0.337 * h) + 0.012 * np.cos(3.0 * a - 1.117 * h))
    # Enclose the starts of the two largest upper forks, which are
    # wider than the old taper. Return to the same tip above them.
    swell += 0.023 * np.clip((h - 3.6) / 1.33, 0.0, 1.0) * np.clip((5.74 - h) / 0.57, 0.0, 1.0)
    p = np.broadcast_to(axis[:, None, :], (len(axis), RINGS, 3)).copy()
    p[:, :, :2] += (r + swell[:, :, None]) * np.stack((np.cos(theta), np.sin(theta)), axis=-1)

    # One texture cycle around the trunk. Extra distance over broad roots
    # is paid for in V. The only UV split is an exact integer wrap.
    # Quantise the start of the turn so the two seam edges still
    # address exactly the same texels after 16-bit UV storage.
    phase = 0.478 + 0.021 * np.sin(1.55 * h + 0.76)
    u = np.arange(RINGS + 1)[None, :] / RINGS + np.rint(phase * 1024.0) / 1024.0
    v = 0.314 - 0.509 * z[:, None] + 0.311 * swell
    # Cut on the gently curved flank of a root rather than a ridge.
    # Blend arc length with bearing to reduce stretch at wide flares.
    seam = (np.arange(RINGS + 1) + 22) % RINGS
    run = np.linalg.norm(np.diff(p[:, seam], axis=1), axis=-1)
    across = np.cumsum(run, axis=1)
    arcfrac = np.c_[np.zeros(len(p)), across / across[:, -1:]]
    u += 0.55 * (arcfrac - np.arange(RINGS + 1)[None, :] / RINGS)
    uv = np.stack((u, v[:, seam]), axis=-1)
    faces = []
    charts = []
    for src, dest in ((p[:, seam], faces), (uv, charts)):
        q, r1, s, t = src[:-1, :-1], src[:-1, 1:], src[1:, 1:], src[1:, :-1]
        dest.extend(np.stack([q, r1, s, q, s, t], axis=2).reshape(-1, 3, src.shape[-1]))
    # End disks lie inside the soil and crown. Keep their normals
    # independent of the growth rings on the sides.
    for row, sign in ((0, -1), (-1, 1)):
        disk = p[row]
        cap = np.stack([np.broadcast_to(axis[row], disk.shape), disk, np.roll(disk, -sign, axis=0)], axis=1)
        faces.extend(cap)
        charts.extend((cap[:, :, :2] - axis[row, :2]) * 0.57)
    t = crowns.xyz(np.array(faces)).reshape(-1, 3, 3)
    chart = np.array(charts, dtype="<f4")
    normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    corner = _GLB._corner_normals(t.astype(float), normals.astype(float), 0.44)
    return t, corner.astype("<f4").reshape(-1, 3, 3), chart


def connections(old):
    """Seat each five-sided terminal fork on the end of its parent.

    The smaller end of the parent and larger branch share a centre, but
    two open swept edges can miss. A recessed collar on the larger end
    laps onto the parent. Keep the exported limb surfaces unchanged.
    """
    limbs = old[GRAFT : GRAFT + BOUGHS * 204].reshape(BOUGHS, 204, 3, 3)
    # Six heptagonal spans precede the four five-sided shoots.
    fork = limbs[:, 84:94:2, 0].astype(float)
    shaft = limbs[:, 70:84:2, 2].mean(axis=1)
    center = fork.mean(axis=1)
    if not np.allclose(shaft, center, atol=1.0e-5):
        raise ValueError("Fork and shaft centres changed")
    shoulder = limbs[:, 70:84:2, 0].mean(axis=1)
    axis = shoulder - center
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    seat = center + 0.017 * axis
    cap = np.stack([fork, np.roll(fork, -1, axis=1), np.broadcast_to(seat[:, None, :], fork.shape)], axis=2)
    cap = cap[:, :, ::-1].reshape(-1, 3, 3)
    normal = np.cross(cap[:, 1] - cap[:, 0], cap[:, 2] - cap[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    axes = np.array([[2, 1], [0, 2], [0, 1]])[np.abs(normal).argmax(axis=1)]
    chart = np.take_along_axis(cap, axes[:, None, :], axis=2) * (0.36, -0.36)
    return (
        cap.astype("<f4"),
        np.broadcast_to(normal[:, None, :], cap.shape).astype("<f4"),
        chart.astype("<f4"),
    )


def replacement(path=SOURCE):
    if sha256(path.read_bytes()).hexdigest() != BASE:
        raise ValueError("Linden changed. Survey the bark and branch attachment again")
    leaf, (_, wood, index) = read(path)
    if not np.array_equal(index, np.arange(len(index))) or len(index) != 62184:
        raise ValueError("Expected the released bark topology")
    old = wood["POSITION"].reshape(-1, 3, 3)
    body, normal, uv = trunk(old[:STEM])
    unions = connections(old)
    body, normal, uv = (np.concatenate([t, cap]) for t, cap in zip((body, normal, uv), unions))
    attrs = {}
    for key, new in (
        ("POSITION", body),
        ("NORMAL", normal),
        ("TEXCOORD_0", uv),
        ("COLOR_0", np.broadcast_to(wood["COLOR_0"][0], (*body.shape[:2], 4))),
    ):
        attrs[key] = np.concatenate([new.reshape(-1, new.shape[-1]), wood[key][3 * GRAFT :]])
    surface = {
        "name": MI,
        "pbrMetallicRoughness": {
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 0.86,
        },
    }
    return leaf, (surface, attrs, np.arange(len(attrs["POSITION"]), dtype="<u4"))


def publish(directory=KIT):
    directory.mkdir(parents=True, exist_ok=True)
    g = _GLB(PART)
    g.doc["materials"] = []
    count = 0
    for j, (surface, attr, index) in enumerate(replacement()):
        attributes = {k: g.add(q, position=k == "POSITION") for k, q in attr.items()}
        g.doc["materials"].append(surface)
        g.doc["meshes"][0]["primitives"].append(dict(attributes=attributes, indices=g.add(index), material=j))
        count += len(index) // 3
    path = directory / (PART + ".glb")
    g.write(path)
    record = dict(
        id=PART,
        materials=[LEAF, MI],
        triangles=count,
        glass=False,
        moving=False,
        host=HOST,
        source_sha256=BASE,
        collision_sha256=sha256(COLLISION.read_bytes()).hexdigest(),
        signature=sha256(path.read_bytes()).hexdigest(),
    )
    out = dict(schema=SCHEMA, folder=FOLDER, parts=[record])
    (directory / MANIFEST).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(PART, count, record["signature"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=KIT)
    publish(parser.parse_args().out)
