#!/usr/bin/env python3
"""Unit tests for Phase P1B / P2A Blender-to-UE 5.8 Parity Pipeline:
  1. `Tools/assets/flatten_glb.py`: lossless preservation of COLOR_0, COLOR_1, TANGENT
     (with rotated xyz + preserved w handedness), and TEXCOORD_1+ across multi-node merges.
  2. `Tools/blender/loc_kit/geom.py`: deterministic `bake_vertex_ao_pointiness()`,
     `ensure_vertex_ao_pointiness_color_attribute()`, and `export_objs_glb()` wiring
     (`COLOR_0` auto-bake + `export_tangents=True` + `export_vertex_color="ACTIVE"`).
  3. `Tools/verify_blender_ue_parity.py`: `--static` (all 5 parity audits + failure detection)
     and `--visual` (luminance delta, p10/p95 contrast ratio, RGB/HSV histogram L1, patch SSIM).
"""

from __future__ import annotations

import array
import importlib
import json
import math
import os
import py_compile
import struct
import sys
import tempfile
import time
import types
import unittest
import zlib
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "Tools"
ASSETS_DIR = TOOLS_DIR / "assets"
BLENDER_DIR = TOOLS_DIR / "blender"
for _p in (str(TOOLS_DIR), str(ASSETS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import flatten_glb  # noqa: E402
import verify_blender_ue_parity as parity  # noqa: E402


# ---------------------------------------------------------------------------
# Pure-Stdlib Test Helpers (Synthetic GLB Builder & Synthetic PNG Writer)
# ---------------------------------------------------------------------------


def _pack_glb(gltf_doc: dict[str, Any], bin_data: bytes) -> bytes:
    jbytes = json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    bdata = bytearray(bin_data)
    while len(bdata) % 4 != 0:
        bdata.append(0)
    total = 12 + 8 + len(jbytes) + 8 + len(bdata)
    return (
        struct.pack("<4sIIII", b"glTF", 2, total, len(jbytes), 0x4E4F534A)
        + jbytes
        + struct.pack("<II", len(bdata), 0x004E4942)
        + bytes(bdata)
    )


def _read_glb_full(path: Path) -> tuple[dict[str, Any], memoryview]:
    raw = path.read_bytes()
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A
    doc = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    boff = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, boff)
    assert btype == 0x004E4942
    return doc, memoryview(raw)[boff + 8 : boff + 8 + blen]


def _read_f32_accessor(doc: dict[str, Any], bin_mv: memoryview, acc_idx: int) -> list[float]:
    raw, _cnt, comp, _nc, _ = flatten_glb._read_accessor_bytes(doc, bin_mv, acc_idx)
    assert comp == 5126
    a = array.array("f")
    a.frombytes(raw)
    return list(a)


def _write_rgb_png(path: Path, width: int, height: int, rgb_bytes: bytes) -> None:
    """Writes a minimal valid 8-bit RGB PNG using Python stdlib only."""
    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)  # filter type 0 (None)
        raw_rows.extend(rgb_bytes[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw_rows), 6))
        + _chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _make_pattern_rgb(
    width: int,
    height: int,
    *,
    luma_scale: float = 1.0,
    luma_bias: float = 0.0,
    r_mult: float = 1.0,
    b_mult: float = 1.0,
    invert: bool = False,
) -> bytes:
    buf = bytearray(width * height * 3)
    idx = 0
    for y in range(height):
        fy = y / max(height - 1, 1)
        for x in range(width):
            fx = x / max(width - 1, 1)
            checker = 0.18 if ((x // 8 + y // 8) % 2 == 0) else -0.14
            base = 0.25 + 0.50 * fx + 0.15 * fy + checker
            if invert:
                base = 1.0 - base
            r = max(0.0, min(1.0, (base * r_mult) * luma_scale + luma_bias))
            g = max(0.0, min(1.0, (base * 0.92 + 0.04) * luma_scale + luma_bias))
            b = max(0.0, min(1.0, ((base * 0.78 + 0.08) * b_mult) * luma_scale + luma_bias))
            buf[idx] = int(round(r * 255.0))
            buf[idx + 1] = int(round(g * 255.0))
            buf[idx + 2] = int(round(b * 255.0))
            idx += 3
    return bytes(buf)


# ---------------------------------------------------------------------------
# 1. flatten_glb.py Attribute Preservation Tests
# ---------------------------------------------------------------------------


class TestFlattenGlbAttributePreservation(unittest.TestCase):
    def test_preserves_color0_color1_tangent_and_texcoord1_plus(self) -> None:
        """Verifies multi-node GLB flattening preserves COLOR_0 (USHORT/UBYTE/VEC3/VEC4),
        COLOR_1, rotated TANGENT.xyz + preserved TANGENT.w handedness, TEXCOORD_1+, and mixed backfills."""
        bin_buf = bytearray()
        bvs: list[dict[str, Any]] = []
        accs: list[dict[str, Any]] = []

        def _push(data: bytes, comp: int, typ: str, count: int, target: int, mn=None, mx=None, normalized=False) -> int:
            while len(bin_buf) % 4 != 0:
                bin_buf.append(0)
            off = len(bin_buf)
            bin_buf.extend(data)
            bv_i = len(bvs)
            bvs.append({"buffer": 0, "byteOffset": off, "byteLength": len(data), "target": target})
            acc: dict[str, Any] = {
                "bufferView": bv_i,
                "componentType": comp,
                "count": count,
                "type": typ,
            }
            if mn is not None and mx is not None:
                acc["min"] = mn
                acc["max"] = mx
            if normalized:
                acc["normalized"] = True
            accs.append(acc)
            return len(accs) - 1

        # Mesh 0 (Node A): 1 triangle on mat 0 with COLOR_0 (UNSIGNED_SHORT VEC4), COLOR_1 (FLOAT VEC4),
        # TANGENT (VEC4 with w=-1.0 & w=+1.0), TEXCOORD_0, TEXCOORD_1, TEXCOORD_2
        pos0 = struct.pack("<9f", 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
        nor0 = struct.pack("<9f", 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0)
        uv0_0 = struct.pack("<6f", 0.0, 0.0, 1.0, 0.0, 0.0, 1.0)
        uv1_0 = struct.pack("<6f", 0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
        uv2_0 = struct.pack("<6f", 0.7, 0.8, 0.2, 0.9, 0.4, 0.1)
        tan0 = struct.pack(
            "<12f",
            1.0, 0.0, 0.0, -1.0,
            1.0, 0.0, 0.0, 1.0,
            0.0, 0.0, 1.0, -1.0,
        )
        col0_0 = struct.pack(
            "<12H",
            65535, 32768, 0, 65535,
            0, 65535, 32768, 65535,
            32768, 0, 65535, 65535,
        )
        col1_0 = struct.pack(
            "<12f",
            0.25, 0.50, 0.75, 1.0,
            0.10, 0.20, 0.30, 0.9,
            0.80, 0.60, 0.40, 0.8,
        )
        idx0 = struct.pack("<3H", 0, 1, 2)

        m0_prim = {
            "attributes": {
                "POSITION": _push(pos0, 5126, "VEC3", 3, 34962, [0.0, 0.0, 0.0], [1.0, 1.0, 0.0]),
                "NORMAL": _push(nor0, 5126, "VEC3", 3, 34962),
                "TEXCOORD_0": _push(uv0_0, 5126, "VEC2", 3, 34962),
                "TEXCOORD_1": _push(uv1_0, 5126, "VEC2", 3, 34962),
                "TEXCOORD_2": _push(uv2_0, 5126, "VEC2", 3, 34962),
                "TANGENT": _push(tan0, 5126, "VEC4", 3, 34962),
                "COLOR_0": _push(col0_0, 5123, "VEC4", 3, 34962, normalized=True),
                "COLOR_1": _push(col1_0, 5126, "VEC4", 3, 34962),
            },
            "indices": _push(idx0, 5123, "SCALAR", 3, 34963),
            "material": 0,
            "mode": 4,
        }

        # Mesh 1 (Node B): same material 0, has COLOR_0 as UNSIGNED_BYTE VEC3, NO TANGENT/COLOR_1/TEXCOORD_2!
        pos1 = struct.pack("<9f", 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 2.0, 0.0)
        nor1 = struct.pack("<9f", 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)
        uv0_1 = struct.pack("<6f", 0.0, 0.0, 0.5, 0.5, 1.0, 1.0)
        col0_1 = struct.pack("<9B", 255, 0, 128, 0, 255, 0, 128, 128, 255)
        idx1 = struct.pack("<3H", 0, 1, 2)
        m1_prim = {
            "attributes": {
                "POSITION": _push(pos1, 5126, "VEC3", 3, 34962, [0.0, 0.0, 0.0], [2.0, 2.0, 0.0]),
                "NORMAL": _push(nor1, 5126, "VEC3", 3, 34962),
                "TEXCOORD_0": _push(uv0_1, 5126, "VEC2", 3, 34962),
                "COLOR_0": _push(col0_1, 5121, "VEC3", 3, 34962, normalized=True),
            },
            "indices": _push(idx1, 5123, "SCALAR", 3, 34963),
            "material": 0,
            "mode": 4,
        }

        # Mesh 2 (Node C1 -> mat 1, NO COLOR_0) + Mesh 3 (Node C2 -> mat 1, HAS COLOR_0)
        # Tests reverse-order backfill when voff > 0!
        m2_prim = {
            "attributes": {
                "POSITION": _push(pos1, 5126, "VEC3", 3, 34962, [0.0, 0.0, 0.0], [2.0, 2.0, 0.0]),
                "NORMAL": _push(nor1, 5126, "VEC3", 3, 34962),
                "TEXCOORD_0": _push(uv0_1, 5126, "VEC2", 3, 34962),
            },
            "indices": _push(idx1, 5123, "SCALAR", 3, 34963),
            "material": 1,
            "mode": 4,
        }
        col0_3 = struct.pack("<12f", 0.4, 0.5, 0.6, 1.0, 0.4, 0.5, 0.6, 1.0, 0.4, 0.5, 0.6, 1.0)
        m3_prim = {
            "attributes": {
                "POSITION": _push(pos1, 5126, "VEC3", 3, 34962, [0.0, 0.0, 0.0], [2.0, 2.0, 0.0]),
                "NORMAL": _push(nor1, 5126, "VEC3", 3, 34962),
                "TEXCOORD_0": _push(uv0_1, 5126, "VEC2", 3, 34962),
                "COLOR_0": _push(col0_3, 5126, "VEC4", 3, 34962),
            },
            "indices": _push(idx1, 5123, "SCALAR", 3, 34963),
            "material": 1,
            "mode": 4,
        }

        # +90 deg rotation around +Y: q = (0, sin(45), 0, cos(45)) -> maps +X to -Z and +Z to +X
        s45 = math.sin(math.pi / 4.0)
        c45 = math.cos(math.pi / 4.0)
        gltf_in = {
            "asset": {"version": "2.0"},
            "scene": 0,
            "scenes": [{"nodes": [0, 1, 2, 3]}],
            "nodes": [
                {"name": "node_a", "mesh": 0, "translation": [10.0, 0.0, 0.0], "rotation": [0.0, s45, 0.0, c45]},
                {"name": "node_b", "mesh": 1, "translation": [-5.0, 0.0, 0.0]},
                {"name": "node_c1", "mesh": 2},
                {"name": "node_c2", "mesh": 3, "translation": [0.0, 3.0, 0.0]},
            ],
            "meshes": [
                {"name": "m0", "primitives": [m0_prim]},
                {"name": "m1", "primitives": [m1_prim]},
                {"name": "m2", "primitives": [m2_prim]},
                {"name": "m3", "primitives": [m3_prim]},
            ],
            "materials": [{"name": "HullMetal"}, {"name": "TrimPanel"}],
            "buffers": [{"byteLength": len(bin_buf)}],
            "bufferViews": bvs,
            "accessors": accs,
        }

        with tempfile.TemporaryDirectory() as tmpd:
            src = Path(tmpd) / "multi.glb"
            dst = Path(tmpd) / "flat.glb"
            src.write_bytes(_pack_glb(gltf_in, bytes(bin_buf)))
            self.assertTrue(flatten_glb.is_multinode_glb(src))

            summary = flatten_glb.flatten_multinode_glb(src, dst)
            self.assertFalse(flatten_glb.is_multinode_glb(dst))
            self.assertEqual(summary["materials"], 2)
            self.assertEqual(summary["primitives_in"], 4)
            self.assertEqual(summary["primitives_out"], 2)
            self.assertEqual(summary["vertices"], 12)
            for attr in ("POSITION", "NORMAL", "TEXCOORD_0", "TEXCOORD_1", "TEXCOORD_2", "TANGENT", "COLOR_0", "COLOR_1"):
                self.assertIn(attr, summary["preserved_attributes"])

            doc_out, bin_out = _read_glb_full(dst)
            self.assertEqual([m["name"] for m in doc_out["materials"]], ["HullMetal", "TrimPanel"])

            # Primitive 0 (material 0, 6 vertices: 3 from node_a + 3 from node_b)
            p0 = doc_out["meshes"][0]["primitives"][0]["attributes"]
            for req in ("POSITION", "NORMAL", "TEXCOORD_0", "TEXCOORD_1", "TEXCOORD_2", "TANGENT", "COLOR_0", "COLOR_1"):
                self.assertIn(req, p0, f"Primitive 0 missing {req}")
                self.assertEqual(doc_out["accessors"][p0[req]]["count"], 6)

            # Check TANGENT rotation (+90 deg Y: (1,0,0) -> (0,0,-1); (0,0,1) -> (1,0,0)) & preserved w handedness
            tans = _read_f32_accessor(doc_out, bin_out, p0["TANGENT"])
            # v0: (1,0,0,-1) -> (0,0,-1,-1)
            self.assertAlmostEqual(tans[0], 0.0, places=4)
            self.assertAlmostEqual(tans[1], 0.0, places=4)
            self.assertAlmostEqual(tans[2], -1.0, places=4)
            self.assertAlmostEqual(tans[3], -1.0, places=5)
            # v1: (1,0,0,+1) -> (0,0,-1,+1)
            self.assertAlmostEqual(tans[6], -1.0, places=4)
            self.assertAlmostEqual(tans[7], 1.0, places=5)
            # v2: (0,0,1,-1) -> (1,0,0,-1)
            self.assertAlmostEqual(tans[8], 1.0, places=4)
            self.assertAlmostEqual(tans[10], 0.0, places=4)
            self.assertAlmostEqual(tans[11], -1.0, places=5)
            # v3 (backfilled default for node_b): (1, 0, 0, 1)
            self.assertEqual(tans[12:16], [1.0, 0.0, 0.0, 1.0])

            # Check COLOR_0 decoded cleanly from USHORT VEC4 (v0..2) and UBYTE VEC3->VEC4 (v3..5)
            c0 = _read_f32_accessor(doc_out, bin_out, p0["COLOR_0"])
            self.assertAlmostEqual(c0[0], 1.0, places=3)
            self.assertAlmostEqual(c0[1], 32768.0 / 65535.0, places=3)
            self.assertAlmostEqual(c0[2], 0.0, places=3)
            self.assertAlmostEqual(c0[3], 1.0, places=3)
            # v3 from node_b (255, 0, 128) -> (1.0, 0.0, 128/255, 1.0)
            self.assertAlmostEqual(c0[12], 1.0, places=3)
            self.assertAlmostEqual(c0[13], 0.0, places=3)
            self.assertAlmostEqual(c0[14], 128.0 / 255.0, places=3)
            self.assertAlmostEqual(c0[15], 1.0, places=4)

            # Check COLOR_1 preserved on v0..2 and neutral-white backfilled on v3..5
            c1 = _read_f32_accessor(doc_out, bin_out, p0["COLOR_1"])
            self.assertAlmostEqual(c1[0], 0.25, places=4)
            self.assertAlmostEqual(c1[1], 0.50, places=4)
            self.assertAlmostEqual(c1[2], 0.75, places=4)
            self.assertEqual(c1[12:16], [1.0, 1.0, 1.0, 1.0])

            # Check TEXCOORD_1 & TEXCOORD_2 preserved + zero-backfilled on node_b
            uv1 = _read_f32_accessor(doc_out, bin_out, p0["TEXCOORD_1"])
            self.assertAlmostEqual(uv1[0], 0.1, places=4)
            self.assertAlmostEqual(uv1[1], 0.2, places=4)
            self.assertEqual(uv1[6:8], [0.0, 0.0])
            uv2 = _read_f32_accessor(doc_out, bin_out, p0["TEXCOORD_2"])
            self.assertAlmostEqual(uv2[0], 0.7, places=4)
            self.assertAlmostEqual(uv2[1], 0.8, places=4)
            self.assertEqual(uv2[6:8], [0.0, 0.0])

            # Primitive 1 (material 1, reverse-order COLOR_0 backfill: v0..2 white, v3..5 (0.4, 0.5, 0.6, 1.0))
            p1 = doc_out["meshes"][0]["primitives"][1]["attributes"]
            self.assertIn("COLOR_0", p1)
            self.assertNotIn("TANGENT", p1)
            c0_p1 = _read_f32_accessor(doc_out, bin_out, p1["COLOR_0"])
            self.assertEqual(c0_p1[0:4], [1.0, 1.0, 1.0, 1.0])
            self.assertAlmostEqual(c0_p1[12], 0.4, places=4)
            self.assertAlmostEqual(c0_p1[13], 0.5, places=4)
            self.assertAlmostEqual(c0_p1[14], 0.6, places=4)


# ---------------------------------------------------------------------------
# 2. Tools/blender/loc_kit/geom.py Vertex AO/Pointiness & Export Tests
# ---------------------------------------------------------------------------


class _FakeVec3:
    def __init__(self, xyz):
        self.x = float(xyz[0])
        self.y = float(xyz[1])
        self.z = float(xyz[2])

    def __add__(self, o):
        return _FakeVec3((self.x + o.x, self.y + o.y, self.z + o.z))

    def __sub__(self, o):
        return _FakeVec3((self.x - o.x, self.y - o.y, self.z - o.z))

    def __truediv__(self, s):
        return _FakeVec3((self.x / s, self.y / s, self.z / s))

    def dot(self, o):
        return self.x * o.x + self.y * o.y + self.z * o.z

    def cross(self, o):
        return _FakeVec3((
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        ))

    @property
    def length(self):
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self):
        l = self.length
        return self / l if l > 1e-12 else _FakeVec3((0.0, 0.0, 1.0))


class _FakeArray:
    """Minimal NumPy array stand-in for testing geom.py in pure stdlib Python."""

    def __init__(self, data, shape=None):
        self.data = list(data)
        self.shape = shape or (len(self.data),)

    def __len__(self):
        return self.shape[0]

    def __getitem__(self, key):
        if isinstance(key, _FakeArray):
            return _FakeArray([self.data[int(i)] for i in key.data])
        if isinstance(key, tuple) and key[0] == slice(None):
            col = key[1]
            rows, cols = self.shape
            return _FakeArray([self.data[r * cols + col] for r in range(rows)])
        return self.data[key]

    def __setitem__(self, key, val):
        if isinstance(key, tuple) and key[0] == slice(None):
            col = key[1]
            rows, cols = self.shape
            src = val.data if isinstance(val, _FakeArray) else list(val)
            for r in range(rows):
                self.data[r * cols + col] = float(src[r])
            return
        self.data[key] = val

    def reshape(self, *dims):
        if dims == (-1,):
            return list(self.data)
        return _FakeArray(self.data, dims)


class _FakeNP:
    float32 = float
    int32 = int

    @staticmethod
    def zeros(n, dtype=float):
        if isinstance(n, tuple):
            return _FakeArray([0.0] * (n[0] * n[1]), n)
        return _FakeArray([0.0] * n, (n,))

    @staticmethod
    def empty(n, dtype=int):
        return _FakeArray([0] * n, (n,))

    @staticmethod
    def ones(shape, dtype=float):
        return _FakeArray([1.0] * (shape[0] * shape[1]), shape)


class _FakeColorAttr:
    def __init__(self, name: str):
        self.name = name
        self.colors: list[float] = []
        self.data = self

    def foreach_set(self, field: str, values) -> None:
        assert field == "color"
        self.colors = [float(v) for v in values]


class _FakeColorAttrs(list):
    def __init__(self):
        super().__init__()
        self.active_color = None
        self.active_color_index = 0
        self.render_color_index = 0

    def get(self, name: str):
        for a in self:
            if a.name == name:
                return a
        return None

    def new(self, name: str, dtype: str, domain: str):
        a = _FakeColorAttr(name)
        self.append(a)
        return a


class _FakeLoops(list):
    def foreach_get(self, field: str, arr: _FakeArray) -> None:
        assert field == "vertex_index"
        for i, vidx in enumerate(self):
            arr.data[i] = vidx


class _FakeMesh:
    def __init__(self, name: str, verts: list[tuple[float, float, float]], faces: list[tuple[int, ...]]):
        self.name = name
        self.verts_raw = verts
        self.faces_raw = faces
        self.loops = _FakeLoops([vi for f in faces for vi in f])
        self.color_attributes = _FakeColorAttrs()
        self.materials: list[Any] = []


class _FakeBMVert:
    def __init__(self, idx: int, co: tuple[float, float, float]):
        self.index = idx
        self.co = _FakeVec3(co)
        self.normal = _FakeVec3((0.0, 0.0, 1.0))
        self.link_edges: list[Any] = []
        self.link_faces: list[Any] = []


class _FakeBMEdge:
    def __init__(self, v0: _FakeBMVert, v1: _FakeBMVert):
        self.verts = (v0, v1)
        self.link_faces: list[Any] = []

    def other_vert(self, v: _FakeBMVert) -> _FakeBMVert:
        return self.verts[1] if v is self.verts[0] else self.verts[0]


class _FakeBMFace:
    def __init__(self, verts: list[_FakeBMVert]):
        self.verts = verts
        e1 = verts[1].co - verts[0].co
        e2 = verts[2].co - verts[0].co
        self.normal = e1.cross(e2).normalized()

    def calc_center_median(self) -> _FakeVec3:
        s = _FakeVec3((0.0, 0.0, 0.0))
        for v in self.verts:
            s = s + v.co
        return s / float(len(self.verts))


class _FakeBMList(list):
    def ensure_lookup_table(self) -> None:
        pass


class _FakeBMesh:
    def __init__(self):
        self.verts = _FakeBMList()
        self.faces = _FakeBMList()

    def from_mesh(self, mesh: _FakeMesh) -> None:
        self.verts = _FakeBMList(_FakeBMVert(i, co) for i, co in enumerate(mesh.verts_raw))
        edge_map: dict[tuple[int, int], _FakeBMEdge] = {}
        self.faces = _FakeBMList()
        for fidxs in mesh.faces_raw:
            fverts = [self.verts[i] for i in fidxs]
            face = _FakeBMFace(fverts)
            self.faces.append(face)
            for v in fverts:
                v.link_faces.append(face)
            n = len(fidxs)
            for k in range(n):
                a, b = fidxs[k], fidxs[(k + 1) % n]
                ek = (min(a, b), max(a, b))
                e = edge_map.get(ek)
                if e is None:
                    e = _FakeBMEdge(self.verts[ek[0]], self.verts[ek[1]])
                    edge_map[ek] = e
                    self.verts[ek[0]].link_edges.append(e)
                    self.verts[ek[1]].link_edges.append(e)
                e.link_faces.append(face)
        self.normal_update()

    def normal_update(self) -> None:
        for v in self.verts:
            ns = _FakeVec3((0.0, 0.0, 0.0))
            for f in v.link_faces:
                ns = ns + f.normal
            v.normal = ns.normalized()

    def free(self) -> None:
        pass


def _make_l_step_mesh() -> _FakeMesh:
    """Closed L-shaped architectural step solid (Z in [0..2]) with BOTH convex outer edges and a 90-deg concave crease."""
    # 2D L-profile in XZ: (0,0)->(2,0)->(2,1)->(1,1)->(1,2)->(0,2), extruded along Y in [0..2]
    poly = [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (1.0, 1.0), (1.0, 2.0), (0.0, 2.0)]
    n = len(poly)
    verts = [(x, 0.0, z) for (x, z) in poly] + [(x, 2.0, z) for (x, z) in poly]
    # Outward normals: front (-Y) is CCW looking from -Y, i.e. (0,1,2,3,4,5) -> cross((2,0,0),(0,0,1)) = (0,-2,0) = -Y!
    faces: list[tuple[int, ...]] = [
        (0, 1, 2, 3),  # front lower
        (0, 3, 4, 5),  # front upper
        (n + 3, n + 2, n + 1, n + 0),  # back lower (+Y)
        (n + 5, n + 4, n + 3, n + 0),  # back upper (+Y)
    ]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    return _FakeMesh("LStep", verts, faces)


class TestGeomVertexAOPointiness(unittest.TestCase):
    def test_geom_py_compiles_and_vertex_ao_pointiness_contract(self) -> None:
        geom_path = BLENDER_DIR / "loc_kit" / "geom.py"
        py_compile.compile(str(geom_path), doraise=True)

        recorded_gltf_calls: list[dict[str, Any]] = []

        class _FakeRnaProp:
            def __init__(self, identifier: str):
                self.identifier = identifier

        class _FakeGltfOp:
            def __call__(self, **kwargs):
                recorded_gltf_calls.append(kwargs)

            @staticmethod
            def get_rna_type():
                return types.SimpleNamespace(
                    properties=[
                        _FakeRnaProp("filepath"),
                        _FakeRnaProp("export_format"),
                        _FakeRnaProp("export_tangents"),
                        _FakeRnaProp("export_vertex_color"),
                        _FakeRnaProp("export_active_vertex_color_when_no_material"),
                    ]
                )

        fake_bpy = types.ModuleType("bpy")
        fake_bpy.ops = types.SimpleNamespace(
            export_scene=types.SimpleNamespace(gltf=_FakeGltfOp()),
            object=types.SimpleNamespace(select_all=lambda **kw: None),
        )
        fake_bpy.context = types.SimpleNamespace(view_layer=types.SimpleNamespace(objects=types.SimpleNamespace(active=None)))
        fake_bpy.data = types.SimpleNamespace(materials=types.SimpleNamespace(remove=lambda m: None))

        fake_bmesh = types.ModuleType("bmesh")
        fake_bmesh.new = lambda: _FakeBMesh()

        fake_mathutils = types.ModuleType("mathutils")
        fake_mathutils.Vector = _FakeVec3
        fake_mathutils.Matrix = types.SimpleNamespace(Identity=lambda n: None)

        fake_np = types.ModuleType("numpy")
        fake_np.zeros = _FakeNP.zeros
        fake_np.empty = _FakeNP.empty
        fake_np.ones = _FakeNP.ones
        fake_np.float32 = float
        fake_np.int32 = int

        saved_mods = {k: sys.modules.get(k) for k in ("bpy", "bmesh", "mathutils", "numpy", "loc_kit.geom")}
        sys.modules["bpy"] = fake_bpy
        sys.modules["bmesh"] = fake_bmesh
        sys.modules["mathutils"] = fake_mathutils
        if saved_mods["numpy"] is None:
            sys.modules["numpy"] = fake_np
        if str(BLENDER_DIR) not in sys.path:
            sys.path.insert(0, str(BLENDER_DIR))

        try:
            sys.modules.pop("loc_kit.geom", None)
            geom = importlib.import_module("loc_kit.geom")

            mesh = _make_l_step_mesh()
            attr = geom.bake_vertex_ao_pointiness(mesh)
            self.assertIsNotNone(attr)
            self.assertEqual(attr.name, "COLOR_0")
            self.assertIs(mesh.color_attributes.active_color, attr)

            # Map loop colors back to per-vertex RGBA
            rgba_by_v: dict[int, tuple[float, float, float, float]] = {}
            for li, vi in enumerate(mesh.loops):
                rgba_by_v[vi] = tuple(attr.colors[li * 4 : (li + 1) * 4])

            # Check every vertex stays in [0..1] and satisfies TieredMaster hasBakedVCol (min(R,G,B) < 0.95)
            for vi, (r, g, b, a) in rgba_by_v.items():
                self.assertTrue(0.0 <= r <= 1.0, f"v{vi} R out of range: {r}")
                self.assertTrue(0.0 <= g <= 1.0, f"v{vi} G out of range: {g}")
                self.assertTrue(0.0 <= b <= 1.0, f"v{vi} B out of range: {b}")
                self.assertEqual(a, 1.0)
                self.assertLess(min(r, g, b), 0.95, f"v{vi} triggers UE5 unbaked-white guard: {(r,g,b)}")

            # Convex top-outer corner v4 = (1, 0, 2): high Pointiness (R > 0.6), low AO (G < 0.25), HeightMask B == 1.0
            r_top, g_top, b_top, _ = rgba_by_v[4]
            self.assertGreater(r_top, 0.60, f"Convex top corner must have strong Pointiness R: {r_top}")
            self.assertLess(g_top, 0.25, f"Convex top corner should have low cavity AO G: {g_top}")
            self.assertAlmostEqual(b_top, 1.0, places=4)

            # Bottom corner v0 = (0, 0, 0): HeightMask B == 0.0
            self.assertAlmostEqual(rgba_by_v[0][2], 0.0, places=4)

            # Inner concave crease v3 = (1, 0, 1): strong VertexAO (G > 0.6), HeightMask B == 0.5
            r_in, g_in, b_in, _ = rgba_by_v[3]
            self.assertGreater(g_in, 0.60, f"Concave inner crease must have strong VertexAO G: {g_in}")
            self.assertAlmostEqual(b_in, 0.5, places=4)

            # Deterministic repeat check
            mesh2 = _make_l_step_mesh()
            attr2 = geom.bake_vertex_ao_pointiness(mesh2)
            self.assertEqual(attr.colors, attr2.colors)

            # ensure_vertex_ao_pointiness_color_attribute skips meshes that already have Wear, bakes bare ones
            mesh_existing = _make_l_step_mesh()
            wear_attr = mesh_existing.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
            wear_attr.colors = [0.1, 0.2, 0.0, 1.0] * len(mesh_existing.loops)
            mesh_bare = _make_l_step_mesh()
            obj_existing = types.SimpleNamespace(type="MESH", data=mesh_existing, select_set=lambda v: None)
            obj_bare = types.SimpleNamespace(type="MESH", data=mesh_bare, select_set=lambda v: None)
            obj_shared = types.SimpleNamespace(type="MESH", data=mesh_bare, select_set=lambda v: None)

            baked_count = geom.ensure_vertex_ao_pointiness_color_attribute([obj_existing, obj_bare, obj_shared])
            self.assertEqual(baked_count, 1)
            self.assertEqual(len(mesh_existing.color_attributes), 1)
            self.assertIs(mesh_existing.color_attributes.active_color, wear_attr)
            self.assertIsNotNone(mesh_bare.color_attributes.get("COLOR_0"))

            # export_objs_glb wires COLOR_0 bake + export_tangents=True + export_vertex_color="ACTIVE"
            mesh_exp = _make_l_step_mesh()
            obj_exp = types.SimpleNamespace(type="MESH", data=mesh_exp, select_set=lambda v: None)
            with tempfile.TemporaryDirectory() as tmpd:
                geom.export_objs_glb([obj_exp], os.path.join(tmpd, "test_piece.glb"))
            self.assertIsNotNone(mesh_exp.color_attributes.get("COLOR_0"))
            self.assertEqual(len(recorded_gltf_calls), 1)
            call_kw = recorded_gltf_calls[0]
            self.assertTrue(call_kw.get("export_tangents"))
            self.assertEqual(call_kw.get("export_vertex_color"), "ACTIVE")
            self.assertTrue(call_kw.get("export_active_vertex_color_when_no_material"))
        finally:
            for k, orig in saved_mods.items():
                if orig is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = orig


# ---------------------------------------------------------------------------
# 3. verify_blender_ue_parity.py --static Tests (Live Repo + Synthetic Failures)
# ---------------------------------------------------------------------------


class TestVerifyBlenderUEParityStatic(unittest.TestCase):
    def test_live_repo_static_gate_passes_and_emits_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmpd:
            out_json = Path(tmpd) / "parity_gate_static.json"
            rep = parity.run_static_gate(REPO_ROOT, out_path=out_json, strict_assets=False, quiet=True)
            self.assertTrue(out_json.is_file())
            loaded = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(loaded["schema"], "spacegame_parity_gate_static_v1")
            self.assertTrue(rep["passed"], f"Live static gate failed: {rep}")
            self.assertEqual(rep["gates"]["material_spec"]["status"], "PASS")
            self.assertEqual(rep["gates"]["orbital_v6_manifests"]["status"], "PASS")
            self.assertEqual(rep["gates"]["orbital_v6_manifests"]["stations_audited"], 4)
            self.assertEqual(rep["gates"]["orbital_v6_manifests"]["total_overlaps"], 0)
            self.assertEqual(rep["gates"]["city_interior_envelopes"]["status"], "PASS")
            self.assertEqual(rep["gates"]["city_interior_envelopes"]["buildings_audited"], 350)
            self.assertEqual(rep["gates"]["city_interior_envelopes"]["roof_clips"], 0)
            self.assertEqual(rep["gates"]["city_interior_envelopes"]["bad_slab_thickness"], 0)
            self.assertEqual(rep["gates"]["city_interior_envelopes"]["unverified_doors"], 0)
            self.assertEqual(rep["gates"]["city_interior_envelopes"]["party_wall_windows"], 0)
            self.assertEqual(rep["gates"]["engine_quality_config"]["status"], "PASS")
            glb_gate = rep["gates"]["glb_uasset_freshness_and_attributes"]
            self.assertTrue(glb_gate["passed"])
            self.assertGreater(glb_gate["valid_glbs"], 1000)
            self.assertEqual(glb_gate["texcoord0_pct"], 100.0)

    def test_material_spec_catches_metallic_rug_and_halved_metal(self) -> None:
        spec = json.loads((REPO_ROOT / "Content" / "Data" / "material_spec.json").read_text(encoding="utf-8"))
        # Break 1: metallic rug; Break 2: halved titanium metallic; Break 3: harsh plaster normal
        for rec in spec["semantic_interior_pbr"]:
            if rec["name"] == "MI_PBR_KilimRug":
                rec["metallic"] = 0.25
        spec["base_pbr_calibration"]["brushed_titanium"]["metallic"] = 0.42
        spec["base_pbr_calibration"]["adobe_plaster"]["normal_str"] = 0.85

        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            p = root / "Content" / "Data" / "material_spec.json"
            p.parent.mkdir(parents=True)
            p.write_text(json.dumps(spec), encoding="utf-8")
            res = parity.audit_material_spec(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("MI_PBR_KilimRug", joined)
            self.assertIn("brushed_titanium", joined)
            self.assertIn("adobe_plaster", joined)

    def test_orbital_v6_catches_legacy_pad_point_and_light_intensity(self) -> None:
        sample = json.loads(
            (REPO_ROOT / "Content" / "Places" / "v6_mega_baijini_megascale_twin_spire.json").read_text(encoding="utf-8")
        )
        sample["pads"][0]["point"] = sample["pads"][0].pop("centre")
        sample["lights"][0]["intensity"] = sample["lights"][0].pop("lumens_suggested")
        sample["lamps"] = sample["lights"]

        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            for rel in ("Content/Places", "Content/Data/World/Stations"):
                d = root / rel
                d.mkdir(parents=True)
                (d / "v6_mega_test.json").write_text(json.dumps(sample), encoding="utf-8")
            res = parity.audit_orbital_v6_manifests(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("legacy 'point'", joined)
            self.assertIn("legacy 'intensity'", joined)

    def test_city_envelope_catches_roof_clip_thin_slab_and_party_window(self) -> None:
        bad_manifest = {
            "full_shells": [
                {
                    "unit_id": "bad_bldg_01",
                    "envelope": {
                        "slab_thickness_m": 0.10,
                        "roof_z_m": 6.0,
                        "max_interior_ceiling_z_m": 5.95,
                        "party_wall_sides": ["east"],
                        "street_door_anchors": [{"wall_side": "east", "verified_open": False}],
                        "exterior_window_bays": [{"wall_side": "east", "floor_idx": 0}],
                    },
                }
            ]
        }
        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            p = root / "Content" / "Places" / "CityInteriors" / "fake_v1_interior_manifest_v2.json"
            p.parent.mkdir(parents=True)
            p.write_text(json.dumps(bad_manifest), encoding="utf-8")
            res = parity.audit_city_interior_envelopes(root)
            self.assertFalse(res["passed"])
            self.assertEqual(res["roof_clips"], 1)
            self.assertEqual(res["bad_slab_thickness"], 1)
            self.assertEqual(res["unverified_doors"], 1)
            self.assertEqual(res["party_wall_windows"], 1)

    def test_engine_config_catches_m1_mac_nerfs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            (root / "Source" / "SpaceGame" / "Public").mkdir(parents=True)
            (root / "Source" / "SpaceGame" / "Private").mkdir(parents=True)
            (root / "Config" / "Linux").mkdir(parents=True)

            (root / "Source" / "SpaceGame" / "Public" / "SpaceOptions.h").write_text(
                "struct FSpaceOptions { int32 Detail = 1; int32 RenderScale = 75; };\n", encoding="utf-8"
            )
            (root / "Source" / "SpaceGame" / "Private" / "SpaceOptions.cpp").write_text(
                'Set(TEXT("r.ScreenPercentage"), static_cast<float>(RenderScale));\n'
                'Set(TEXT("r.Lumen.Reflections.Allow"), 1.f);\n'
                'Set(TEXT("r.Lumen.Reflections.DownsampleFactor"), Detail >= 2 ? 2.f : 4.f);\n'
                'Set(TEXT("r.Lumen.Reflections.MaxRoughnessToTrace"), Detail >= 2 ? 0.35f : 0.20f);\n'
                'Set(TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"), Detail >= 2 ? 12.f : 24.f);\n'
                'Set(TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor"), Detail >= 2 ? 1.f : 2.f);\n'
                'Set(TEXT("r.AmbientOcclusionLevels"), -1.f);\n'
                'Set(TEXT("r.Shadow.RadiusThreshold"), Detail >= 2 ? 0.045f : 0.06f);\n',
                encoding="utf-8",
            )
            (root / "Config" / "Linux" / "LinuxEngine.ini").write_text(
                "[SystemSettings]\n"
                "r.Lumen.Reflections.Allow=1\n"
                "r.Lumen.Reflections.DownsampleFactor=2\n"
                "r.Lumen.Reflections.MaxRoughnessToTrace=0.35\n"
                "r.Lumen.TraceMeshSDFs=1\n"
                "r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor=1\n"
                "r.AmbientOcclusionLevels=1\n",
                encoding="utf-8",
            )
            res = parity.audit_engine_quality_config(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("Detail=1", joined)
            self.assertIn("RenderScale=75", joined)
            self.assertIn("r.Lumen.Reflections.DownsampleFactor", joined)
            self.assertIn("r.Lumen.Reflections.MaxRoughnessToTrace", joined)
            self.assertIn("r.AmbientOcclusionLevels", joined)

    def test_glb_uasset_freshness_detects_stale_and_missing_color0(self) -> None:
        minimal_doc = {
            "asset": {"version": "2.0"},
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}}]}],
            "materials": [{"name": "MatA"}],
        }
        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            glb = root / "SourceAssets" / "generated" / "prop_box.glb"
            uasset = root / "Content" / "Art" / "SM_prop_box.uasset"
            glb.parent.mkdir(parents=True)
            uasset.parent.mkdir(parents=True)
            uasset.write_bytes(b"FAKE_UASSET")
            glb.write_bytes(_pack_glb(minimal_doc, b"\x00" * 16))
            # Force uasset to be 120s older than glb
            now = time.time()
            os.utime(uasset, (now - 120, now - 120))
            os.utime(glb, (now, now))

            res_warn = parity.audit_glb_uasset_freshness(root, strict_assets=False)
            self.assertEqual(res_warn["status"], "WARN")
            self.assertTrue(res_warn["passed"])
            self.assertEqual(res_warn["stale_uasset_count"], 1)
            self.assertEqual(res_warn["missing_color0_count"], 1)

            res_strict = parity.audit_glb_uasset_freshness(root, strict_assets=True)
            self.assertEqual(res_strict["status"], "FAIL")
            self.assertFalse(res_strict["passed"])


# ---------------------------------------------------------------------------
# 4. verify_blender_ue_parity.py --visual Tests
# ---------------------------------------------------------------------------


class TestVerifyBlenderUEParityVisual(unittest.TestCase):
    def test_visual_metrics_and_cli_pass_fail_behavior(self) -> None:
        w, h = 64, 48
        ref = _make_pattern_rgb(w, h)
        close_ue = _make_pattern_rgb(w, h, luma_scale=0.96, luma_bias=0.02, r_mult=1.02)
        dark_ue = _make_pattern_rgb(w, h, luma_scale=0.25, luma_bias=0.0)
        inv_ue = _make_pattern_rgb(w, h, invert=True)

        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            b_pass = root / "b_pass"
            u_pass = root / "u_pass"
            out_pass = root / "visual_pass.json"

            _write_rgb_png(b_pass / "shot_identical.png", w, h, ref)
            _write_rgb_png(u_pass / "shot_identical.png", w, h, ref)
            _write_rgb_png(b_pass / "blender_hero_close.png", w, h, ref)
            _write_rgb_png(u_pass / "ue_hero_close.png", w, h, close_ue)

            rc = parity.main([
                "--visual",
                "--blender-dir", str(b_pass),
                "--ue-dir", str(u_pass),
                "--out", str(out_pass),
                "--quiet",
            ])
            self.assertEqual(rc, 0)
            rep = json.loads(out_pass.read_text(encoding="utf-8"))
            self.assertEqual(rep["schema"], "spacegame_parity_gate_visual_v1")
            self.assertTrue(rep["passed"])
            self.assertEqual(rep["matched_shots"], 2)
            by_shot = {s["shot"]: s for s in rep["shots"]}

            ident = by_shot["shot_identical"]
            self.assertEqual(ident["mean_luminance_delta"], 0.0)
            self.assertEqual(ident["contrast_ratio_factor"], 1.0)
            self.assertEqual(ident["rgb_hist_l1"], 0.0)
            self.assertEqual(ident["hsv_hist_l1"], 0.0)
            self.assertAlmostEqual(ident["patch_ssim"], 1.0, places=4)

            close = by_shot["blender_hero_close"]
            self.assertTrue(close["passed"])
            self.assertGreater(close["patch_ssim"], 0.90)

            # Now test failing cases (crushed dark exposure & inverted structure)
            b_fail = root / "b_fail"
            u_fail = root / "u_fail"
            out_fail = root / "visual_fail.json"
            _write_rgb_png(b_fail / "shot_dark.png", w, h, ref)
            _write_rgb_png(u_fail / "shot_dark.png", w, h, dark_ue)
            _write_rgb_png(b_fail / "shot_inverted.png", w, h, ref)
            _write_rgb_png(u_fail / "shot_inverted.png", w, h, inv_ue)

            rc_fail = parity.main([
                "--visual",
                "--blender-dir", str(b_fail),
                "--ue-dir", str(u_fail),
                "--out", str(out_fail),
                "--quiet",
            ])
            self.assertEqual(rc_fail, 1)
            rep_f = json.loads(out_fail.read_text(encoding="utf-8"))
            self.assertFalse(rep_f["passed"])
            self.assertEqual(rep_f["failed_shots"], 2)
            by_f = {s["shot"]: s for s in rep_f["shots"]}
            self.assertFalse(by_f["shot_dark"]["passed"])
            self.assertGreater(by_f["shot_dark"]["mean_luminance_delta"], 0.14)
            self.assertFalse(by_f["shot_inverted"]["passed"])
            self.assertLess(by_f["shot_inverted"]["patch_ssim"], 0.2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
