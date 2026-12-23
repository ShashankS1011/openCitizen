"""Shared seven-host slot and footprint contract. No editor dependencies."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
from typing import NamedTuple


class Host(NamedTuple):
    id: str
    kit: str
    folder: str
    wood: int | None
    crowns: tuple[int, ...]
    count: int

    def file(self, source):
        return Path(source) / ("micro_kit_" + self.kit) / (self.id + ".glb")

    @property
    def package(self):
        return f"/Game/Art/Modular/{self.folder}/SM_{self.id}"

    def name(self, i):
        return f"{self.id}_graft{i}"


KINDS = {
    "olive": Host("mkhs_sculpted_olive_tree_planter_3m", "high_society", "MicroKitHighSociety", 7, (6,), 3),
    "grate": Host(
        "mkst_tree_grate_planter_bed_4m", "urban_streetscape", "MicroKitUrbanStreetscape", 12, (10, 11), 3
    ),
    "bonsai": Host("mkf_sculpted_planter_tree", "frontier", "MicroKitFrontier", 5, (6, 7), 3),
    "palm": Host("mkl_potted_palm_planter", "living_civic", "MicroKitLivingCivic", 8, (6, 7), 3),
    "civic": Host("mkf_civic_planter_bench_4m", "frontier", "MicroKitFrontier", 11, (12, 13), 2),
    "atrium": Host("mkl_atrium_planter_bench_4m", "living_civic", "MicroKitLivingCivic", None, (8, 9), 2),
    "divider": Host(
        "mkst_terraced_flowerbed_divider_6m",
        "urban_streetscape",
        "MicroKitUrbanStreetscape",
        None,
        (11, 12, 13),
        2,
    ),
}
MANIFEST = "meridian_topiary.json"
SCHEMA = "meridian_topiary_v1"
FOLDER = "/Game/Art/Modular/MeridianTopiary"
LEAF = "/Game/Art/Modular/MeridianNursery/MI_MeridianFoliage"
BARK = "/Game/Art/Modular/MeridianBark/MI_MeridianBark"


def read(path):
    raw = path.read_bytes()
    magic, version, size, length, typ = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, typ) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError(f"Invalid GLB header in {path}")
    doc = json.loads(raw[20 : 20 + length])
    data = memoryview(raw)[28 + length :]
    if struct.unpack_from("<I4s", raw, 20 + length) != (len(data), b"BIN\0"):
        raise ValueError(f"Malformed GLB binary in {path}")
    if len(doc["meshes"]) != 1 or len(doc["nodes"]) != 1 or set(doc["nodes"][0]) - {"mesh", "name"}:
        raise ValueError("Expected one identity node")
    return doc, data


def material_names(doc, host, path):
    # Two older single-node Blender files used PLACEHOLDER. The normal
    # micro-kit importer injects names in manifest order for these.
    prims = doc["meshes"][0]["primitives"]
    if doc.get("materials"):
        names = [doc["materials"][p["material"]]["name"] for p in prims]
    else:
        manifest = path.parent / (path.parent.name + "_manifest.json")
        items = json.loads(manifest.read_bytes())["parts"]
        names = next(r["materials"] for r in items if r["id"] == host.id)
    if (
        len(names) != len(prims)
        or len(set(names)) != len(names)
        or any(not any(t in names[i].lower() for t in ("foliage", "blossom")) for i in host.crowns)
        or (host.wood is not None and "bark" not in names[host.wood])
    ):
        raise ValueError("Tree primitive assignment changed for " + host.id)
    return names


def block(doc, data, index):
    a = doc["accessors"][index]
    v = doc["bufferViews"][a["bufferView"]]
    if v.get("buffer", 0) or v.get("byteStride") or a.get("sparse") or a.get("byteOffset"):
        raise ValueError("Expected tight, independent GLB streams")
    start = v.get("byteOffset", 0)
    size = v["byteLength"]
    if not size or start < 0 or start + size > len(data):
        raise ValueError("Missing GLB bytes")
    return data[start : start + size]


def streams(doc, data, i):
    p = doc["meshes"][0]["primitives"][i]
    for channel, k in [*sorted(p["attributes"].items()), ("indices", p["indices"])]:
        attrs = doc["accessors"][k]
        yield channel, attrs, block(doc, data, k)


def signature(doc, data, i):
    stamp = sha256()
    for name, attrs, values in streams(doc, data, i):
        stamp.update(name.encode())
        stamp.update(
            json.dumps({k: v for k, v in attrs.items() if k != "bufferView"}, sort_keys=True).encode()
        )
        stamp.update(values)
    return stamp.hexdigest()


def asset(host, variant):
    return f"{FOLDER}/Graft{variant}/SM_{host.id}"


def envelope(doc, data):
    """Exact, aggregate, Y-up metre AABB, not accessor hints."""
    low = [float("inf")] * 3
    high = [float("-inf")] * 3
    for prim in doc["meshes"][0]["primitives"]:
        i = prim["attributes"]["POSITION"]
        for x, y, z in struct.iter_unpack("<fff", block(doc, data, i)):
            if x < low[0]:
                low[0] = x
            if x > high[0]:
                high[0] = x
            if y < low[1]:
                low[1] = y
            if y > high[1]:
                high[1] = y
            if z < low[2]:
                low[2] = z
            if z > high[2]:
                high[2] = z
    return low, high


def fixed(doc, data, names, host):
    """Pin shape, ordered material slots and every non-plant stream."""
    stamp = sha256(json.dumps(names, separators=(",", ":")).encode())
    for extent in envelope(doc, data):
        stamp.update(struct.pack("<fff", *extent))
    for i in range(len(names)):
        if i not in host.crowns and i != host.wood:
            stamp.update(signature(doc, data, i).encode())
    return stamp.hexdigest()


# Original GLB, and fixed() for that GLB. The former verifies the
# generator's input. The latter can also be checked on a lean GPU host
# with no source Blender kit or NumPy installation.
SOURCES = {
    "olive": (
        "32158a6895f07f81e0c4e340ca4fcf6299f6779e113a7c0837776b4234ee0e86",
        "26386121b39902536ac07bd5c953e3adaddda607ba42afeec2c56d2f21146bd6",
    ),
    "grate": (
        "44263a114013c220a215a256866c429964acef7eba13351cb37c1ce66386f3bd",
        "113d7e53bf765eec668949b898fd6b7baa43c0ffc20e2f82564f7b8b94f88535",
    ),
    "bonsai": (
        "eca1a6bafc321083025ceefe747cbfcf922de75b5e9921f7ef98c353d4930bf9",
        "ec28977025b6f877e0b79b9e794248b8b7b4be714acb1549c6d1e19e8f1a3ad0",
    ),
    "palm": (
        "8ad13ab477f4d3645e7bcd44f8e8a99c71e45cf7f2daa3010a32f3cf95f9b633",
        "31b0d762242bf24fe88cbe853946c47f870b3a7f804d326793caf0db69017b94",
    ),
    "civic": (
        "6e46f20493a3784ca6518191d1c81b1a80e974b56bb9b867343df8080e390630",
        "b76f4b3d85f31f106921c26a0f2608d50ab807d6771a40229075c592db6515a6",
    ),
    "atrium": (
        "c55e14f6e960db70f8086c957b7d211fe5e3e1db7f86b383d14ed1b352f174b4",
        "0d493013a349cdbf308a3a2afbbbd08036c5f409aec495bdf93421dee1b945c5",
    ),
    "divider": (
        "1e2a232563d4052a3fc0e38d98374e04f964bc3a3b4b02f737ea99ebd6f526ea",
        "956f0bb862132eaac166253ebee644f9c95d41d115142d7522918ff2509bad68",
    ),
}


SCANS = "9f975e17dd0464ada9377dfa95fe664d768d9c212717c2d6f937931ad75ccc38"
ATLAS = "f16b631798d3ff58d9ab2c528d3c59730646f30f9a50979c74be5f07eca33da1"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check_sources(source):
    for kind, host in KINDS.items():
        path = host.file(source)
        if sha(path) != SOURCES[kind][0]:
            raise ValueError("Unexpected source geometry " + host.id)
        doc, data = read(path)
        if fixed(doc, data, material_names(doc, host, path), host) != SOURCES[kind][1]:
            raise ValueError("Unrecognised pot or manifest " + host.id)


def check_nursery(directory):
    doc = json.loads((directory / "meridian_nursery.json").read_bytes())
    if (
        doc["schema"] != "meridian_nursery_v1"
        or digest(doc["sources"]) != SCANS
        or digest(doc["textures"]) != ATLAS
        or any(sha(directory / f"T_Nursery_{k}.png") != v for k, v in doc["textures"].items())
    ):
        raise ValueError("Meridian Nursery scan page or recipe has changed")


def check_plant(host, i, doc, data):
    prim = doc["meshes"][0]["primitives"][i]
    attrs = prim["attributes"]
    indices = doc["accessors"][prim["indices"]]
    size = doc["accessors"][attrs["POSITION"]]["count"]
    if (
        not size
        or set(attrs) != {"POSITION", "NORMAL", "TEXCOORD_0"}
        or not indices["count"]
        or indices["count"] % 3
        or indices["type"] != "SCALAR"
        or indices["componentType"] not in (5123, 5125)
    ):
        raise ValueError("Invalid plant primitive " + host.id)
    for k, idx in attrs.items():
        meta = doc["accessors"][idx]
        width = 2 if k == "TEXCOORD_0" else 3
        values = block(doc, data, idx)
        if (
            meta["count"] != size
            or meta["type"] != f"VEC{width}"
            or meta["componentType"] != 5126
            or len(values) != size * width * 4
        ):
            raise ValueError("Malformed plant stream " + host.id)
        if k == "TEXCOORD_0" and i in host.crowns:
            if not all(0.0 < u < 1.0 and 0.0 < v < 1.0 for u, v in struct.iter_unpack("<ff", values)):
                raise ValueError("Leaves outside the Nursery atlas " + host.id)
        elif k == "NORMAL":
            if not all(
                0.997 < x * x + y * y + z * z < 1.003 for x, y, z in struct.iter_unpack("<fff", values)
            ):
                raise ValueError("Invalid normals " + host.id)
        elif not all(-100.0 < v < 100.0 for (v,) in struct.iter_unpack("<f", values)):
            raise ValueError("Invalid plant coordinates " + host.id)
    fmt = "<H" if indices["componentType"] == 5123 else "<I"
    raw = block(doc, data, prim["indices"])
    if len(raw) != indices["count"] * struct.calcsize(fmt) or max(struct.iter_unpack(fmt, raw))[0] >= size:
        raise ValueError("Index out of range " + host.id)


def validate(source, hosts=None, nursery=None):
    """Check the exact stand-alone delivery before loading any UE asset."""
    source = Path(source)
    if hosts is not None:
        check_sources(Path(hosts))
    if nursery is not None:
        check_nursery(Path(nursery))
    doc = json.loads((source / MANIFEST).read_bytes())
    expected = [(k, i) for k, h in KINDS.items() for i in range(h.count)]
    rows = doc["parts"]
    if (
        doc["schema"] != SCHEMA
        or doc["atlas"] != ATLAS
        or doc["scans"] != SCANS
        or [(p["kind"], p["variant"]) for p in rows] != expected
        or {p.stem for p in source.glob("*.glb")} != {KINDS[k].name(i) for k, i in expected}
    ):
        raise ValueError("Incomplete or stale Meridian topiary bundle")
    changes = set()
    for row in rows:
        kind, i = row["kind"], row["variant"]
        host = KINDS[kind]
        name = host.name(i)
        path = source / (name + ".glb")
        if (
            row["id"] != name
            or row["host"] != host.package
            or row["source_sha256"] != SOURCES[kind][0]
            or row["signature"] != sha(path)
        ):
            raise ValueError("Unexpected graft " + name)
        mesh, data = read(path)
        names = material_names(mesh, host, path)
        prims = mesh["meshes"][0]["primitives"]
        if (
            names != row["materials"]
            or len(names) != len(mesh["materials"])
            or any(p["material"] != ix or p.get("mode", 4) != 4 for ix, p in enumerate(prims))
            or fixed(mesh, data, names, host) != SOURCES[kind][1]
        ):
            raise ValueError("Changed vessel, bounds or material slots " + name)
        for ix in host.crowns:
            mat = mesh["materials"][ix]
            if mat.get("alphaMode") != "OPAQUE" or not mat.get("doubleSided"):
                raise ValueError("Expected an opaque, two-sided leaf " + name)
            check_plant(host, ix, mesh, data)
        if host.wood is not None:
            check_plant(host, host.wood, mesh, data)
        crown = tuple(signature(mesh, data, ix) for ix in host.crowns)
        triangles = sum(mesh["accessors"][p["indices"]]["count"] // 3 for p in prims)
        if crown in changes or triangles != row["triangles"] or triangles < sum(row["details"].values()):
            raise ValueError("Duplicate or incomplete variant " + name)
        changes.add(crown)
    return rows
