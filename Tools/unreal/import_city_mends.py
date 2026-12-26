"""The city's parts without faces that lie in one plane, in the place of the ones in the game.

  import_city_mends.py LIST [first] [last]     LIST: json rows {"asset", "glb", "triangles", "source": md5 of the model it was cut from,
                                               "boxes": {paint: [least corner, greatest corner] in that model, metres}}

The swap itself is import_mended.py's. Before it: the mesh in the game must come from the very model the cut was made from, and its paints
must stand in the same order (the city's palettes go by their number). A hall whose clear glass is a mesh of its own (import_hall_glass.py)
gets only its room. The size is compared from model to model, paint by paint: the game's own box of a Nanite mesh goes round the bounding
spheres of its clusters, up to metres wider than the mesh, and moves with every new cut. What fails keeps its old file; the caller has copies of all of them. (The cutting: Tools/sites/city_gen_v2/uncover.py.)
"""
from __future__ import annotations

import array
import json
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import import_mended as im  # noqa: E402

imk, unreal = im.imk, im.unreal


def installed_from(asset: str, md5: str) -> bool:
    raw = (imk.PROJECT/"Content"/asset[6:]).with_suffix(".uasset").read_bytes()
    return md5.encode() in raw or md5.encode("utf-16le") in raw


def paints(asset: str) -> list[str]:
    mesh = unreal.EditorAssetLibrary.load_asset(asset)
    return [im.plain(str(s.get_editor_property("material_slot_name"))) for s in mesh.get_editor_property("static_materials")]


def only(glb: Path, wanted: list[str], target: Path) -> int:
    """The primitives with these paints as a model of their own."""
    raw = glb.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+size])
    data = memoryview(raw)[28+size:28+size+struct.unpack_from("<I", raw, 20+size)[0]]
    kept = [p for m in doc["meshes"] for p in m["primitives"] if im.plain(doc["materials"][p["material"]]["name"]) in wanted]
    target.parent.mkdir(parents=True, exist_ok=True)
    return imk._write_compacted_glb_subset(doc, data, kept, target, mesh_name=target.stem)["triangles"]


def boxes(glb: Path) -> dict[str, list]:
    """Least and greatest corner of each paint, in metres, of what its triangles really use (a cut leaves old corners behind in the file)."""
    raw = glb.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+size])
    found: dict[str, list] = {}

    def values(index: int, code: str, count: int) -> array.array:
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        start = 28+size+view.get("byteOffset", 0)+a.get("byteOffset", 0)
        got = array.array(code)
        if view.get("byteStride", got.itemsize*count) != got.itemsize*count:
            raise ValueError(f"{glb.name} has its corners mixed with other values")
        got.frombytes(raw[start:start+a["count"]*count*got.itemsize])
        return got

    for primitive in (p for m in doc["meshes"] for p in m["primitives"]):
        code = {5121: "B", 5123: "H", 5125: "I"}[doc["accessors"][primitive["indices"]]["componentType"]]
        used = set(values(primitive["indices"], code, 1))
        at = values(primitive["attributes"]["POSITION"], "f", 3)
        axes = [[at[3*i+k] for i in used] for k in range(3)]
        name = im.plain(doc["materials"][primitive["material"]]["name"])
        low, high = found.get(name, ([1e9]*3, [-1e9]*3))
        found[name] = [[min(a, min(v)) for a, v in zip(low, axes)], [max(a, max(v)) for a, v in zip(high, axes)]]
    return found


def whole(some: list) -> list:
    return [[min(c) for c in zip(*(b[0] for b in some))], [max(c) for c in zip(*(b[1] for b in some))]]


def moved(was: dict, now: dict, paints_: list[str]) -> float:
    """How far the outside of the mesh, of these paints only, has gone, in metres."""
    a, b = whole([was[k] for k in paints_]), whole([now[k] for k in paints_])
    return max(abs(x-y) for p, q in zip(a, b) for x, y in zip(p, q))


def one(row: dict) -> str:
    asset = row["asset"]
    if not unreal.EditorAssetLibrary.does_asset_exist(asset):
        return "is not in the game"
    if not installed_from(asset, row["source"]):
        return "comes from another model"
    before = paints(asset)
    if (gone := moved(row["boxes"], boxes(imk.PROJECT/row["glb"]), before)) > .02:
        return f"is {gone*100:.1f} cm off"
    flat = imk.prepare_multimat_glb(imk.PROJECT/row["glb"], "mended_"+asset.rsplit("/", 1)[1], None)
    if im.triangles(flat) != row["triangles"]:
        return f"has {im.triangles(flat)} triangles, {row['triangles']} are listed"
    if asset.endswith("_room"):
        full, flat = flat, imk.PROJECT/"Intermediate/CityMends"/(asset.rsplit("/", 1)[1]+".glb")
        only(full, before, flat)
    slots = imk.read_glb_material_slots(flat)
    if [im.plain(s) for s in slots] != before:
        return f"has its paints in another order: {before} there, {slots} new"
    fault = im.swap(dict(asset=asset, flat=flat, slots=slots))
    return fault or ("CAME IN with its paints in another order" if paints(asset) != before else "")


def main() -> None:
    listed = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if len(sys.argv) > 3:
        listed = listed[int(sys.argv[2]):int(sys.argv[3])]
    if unreal is None:
        for row in listed:
            if im.triangles(imk.PROJECT/row["glb"]) != row["triangles"]:
                raise SystemExit(f"{row['glb']} is not the listed model")
            if (gone := moved(row["boxes"], boxes(imk.PROJECT/row["glb"]), list(row["boxes"]))) > .02:
                print(f"{row['glb']}: {gone*100:.1f} cm off")
        print(f"{len(listed)} models are whole")
        return
    wrong, began = [], time.time()
    for row in listed:
        start = time.time()
        try:
            fault = one(row)
        except Exception as problem:  # noqa: BLE001
            fault = f"FAILED: {problem}"
        if fault:
            wrong.append(row["asset"])
            unreal.log_error(f"[city mends] BACK {row['asset']} {fault}")
        else:
            unreal.log(f"[city mends] in {row['asset']} {row['triangles']:,} triangles {time.time()-start:.0f} s")
        imk.gc.collect()
        unreal.SystemLibrary.collect_garbage()
    unreal.log(f"[city mends] {len(listed)-len(wrong)} of {len(listed)} changed in {time.time()-began:.0f} s")


if __name__ == "__main__":
    main()
