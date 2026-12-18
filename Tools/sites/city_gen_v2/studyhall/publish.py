"""Author the optional fitted lighting and dioramas in the working library.

Run with python3 -m Tools.sites.city_gen_v2.studyhall.publish at the project root.
Only a new six-part kit and its independent placement document are written.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from ..conservation import detail, publish as finishes
from ..reading import publish as archive
from ..streets import plan as p, terraces
from . import chairs, crossing, fittings, launch, makers, returns

SITE = archive.SITE
SCHEMA = "meridian_reading_v1"
FOLDER = "/Game/Art/Modular/MeridianFinishes/Reading"
MANIFEST = "meridian_reading_manifest.json"
KIT = p.ROOT/"SourceAssets/generated/loc_kit/meridian_reading"
PLACES = p.ROOT/"Content/Places/meridian_next_reading_v1.json"
PIECES = (fittings, crossing, launch, chairs, makers, returns)
IDS = ("mr38_fittings", "mr38_crossing", "mr38_launch", "mr38_chairs",
       "mr38_makers", "mr38_returns")


# Keep the six parent scans for every fabric and the original palette.
# Only this study kit refers to the fine-scale child instances.
WEAVES = ("LinenCream", "VelvetCrimson", "VelvetEmerald", "OfficeCarpet", "VelvetNavy")


def slot_name(name):
    suffix = name.removeprefix("MI_PBR_")
    return "MI_MR38_" + suffix if suffix in WEAVES else name


def host_info():
    """Use the placed furniture poses, including the high gallery pair."""
    base, fitted = archive.host_info()
    prior = json.loads(archive.PLACES.read_text(encoding="utf8"))
    if prior != json.loads(json.dumps(archive.layer())):
        raise ValueError("Missing, changed or misplaced archival hall")
    i = base["block_part_ids"].index(terraces.CHAIR)
    name = "SM_" + terraces.CHAIR
    if base["blocks"][i] != f"/Game/Art/Modular/MicroKitHighSociety/{name}.{name}":
        raise ValueError("The six sleeves need the original accent chairs")
    for pose in chairs.PODS:
        row = [i, 2, *(round(t + x, 4) for t, x in zip(p.LIBRARY, pose))]
        if base["instances"].count(row) != 1:
            raise ValueError(f"Missing or repeated chair at {pose}")
    return base, fitted, prior


def layer():
    packages = [FOLDER + "/SM_" + pid for pid in IDS]
    return dict(schema=SCHEMA, site=SITE, required=packages,
                blocks=[pkg + ".SM_" + pid for pkg, pid in zip(packages, IDS)],
                block_part_ids=list(IDS),
                instances=[[k, 0, *p.LIBRARY] for k in range(len(IDS))],
                lights=[detail.place_lamp(lamp, p.LIBRARY) for lamp in fittings.panels()])


def compile_kit(directory: Path, places: Path):
    host_info()
    pieces = []
    for pid, module in zip(IDS, PIECES, strict=True):
        mesh = detail.piece()
        module.build(mesh)
        mesh.mesh.materials = tuple((slot_name(name), rgb) for name, rgb in mesh.mesh.materials)
        # Give the formed lamp, brass fittings and folded cloth continuous
        # normals across UV seams. Planar enamel and sharp rims retain the
        # common exporter's angle cutoff. Physical triangles never change.
        curved = (mesh.bronze, mesh.brass, mesh.graphite, mesh.cobalt, mesh.blue,
                  mesh.hull, mesh.indigo, mesh.wine, mesh.fabric, mesh.linen, mesh.hide)
        row, = mesh.export(pid, directory, curved=curved)
        path = directory/(pid + ".glb")
        if (pid != row["id"] or row["glass"] or row.get("collision_triangles")
                or (directory/(pid + "_c.glb")).exists()):
            raise ValueError(f"Expected one opaque, collision-free shell for {pid}")
        row.update(signature=sha256(path.read_bytes()).hexdigest(), moving=False)
        pieces.append(row)
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=pieces)
    (directory/MANIFEST).write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf8")
    places.parent.mkdir(parents=True, exist_ok=True)
    places.write_text(json.dumps(layer(), indent=2)+"\n", encoding="utf8")
    return pieces


def compose(directory: Path, contents):
    """Expose all four physical layers to the same street clearance checks."""
    host, fitted, prior = host_info()
    extra = ((fitted, finishes.KIT), (prior, archive.KIT), (contents, directory))
    for plan, _ in extra:
        n = len(host["block_part_ids"])
        host["block_part_ids"].extend(plan["block_part_ids"])
        host["instances"].extend([[n+row[0], *row[1:]] for row in plan["instances"]])
    town = p.load(p.KIT, host)
    for plan, folder in extra:
        town.src.sources.update({pid: folder/(pid+".glb") for pid in plan["block_part_ids"]})
    return town


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=KIT)
    cli.add_argument("--plan", type=Path, default=PLACES)
    args = cli.parse_args()
    pieces = compile_kit(args.output, args.plan)
    for part in pieces:
        print(f"{part['id']:<23} {part['triangles']:>7} triangles, {len(part['materials']):>2} slots")
    print(f"{len(pieces)} parts, {sum(p['triangles'] for p in pieces):,} triangles, "
          f"{len(layer()['lights'])} fitted diffusers, no collision")


if __name__ == "__main__":
    main()
