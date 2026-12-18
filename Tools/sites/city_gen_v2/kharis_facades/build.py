"""Rebuild fitted exterior masonry, shop counters and metalwork for the occupied halls of Mos Karris."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from functools import partial
from hashlib import sha1
from pathlib import Path

from ....unreal.import_kharis_facades import (
    DOC,
    FOLDER,
    NAMES,
    PARTS,
    SCHEMA,
    SOLIDS,
    validate,
)
from ....unreal.import_kharis_facades import SOURCE as KIT
from ..kharis_craft import build as craft
from ..kharis_medina import MANIFEST, SIDECARS
from ..kharis_windworks.build import packed
from . import (
    arcade,
    archive,
    bead,
    clerestory,
    corners,
    gallery,
    hoods,
    ironwork,
    looms,
    porch,
    return_air,
    screens,
    skirting,
    struts,
    textiles,
    trays,
    vessel,
)
from .bench import Piece
from .clearance import Field
from .halls import SOURCES
from .layout import layout
from .survey import Survey

OUT = SIDECARS / (SCHEMA + ".json")
PIECES = {
    **{key: partial(porch.entry, name=key) for key in porch.ENTRIES},
    "track": porch.track,
    "reed": struts.riddle,
    "salt": partial(struts.riddle, salt=True),
    "pier": struts.shaft,
    "channel": partial(struts.shaft, lined=True),
    "foot": partial(struts.shaft, height=4.71),
    "sill": partial(struts.shaft, height=4.71, lined=True),
    "hydria": vessel.hydria,
    "tea": trays.tea,
    "cups": trays.cups,
    "distiller": trays.distiller,
    "spools": trays.spools,
    "arcade": arcade.arcade,
    "samovar": arcade.samovar,
    "cooler": return_air.cooler,
    "still": return_air.still,
    "looms": looms.looms,
    "bolts": partial(looms.looms, sailcloth=True),
    **{key: partial(corners.quoin, name=key) for key in corners.QUOINS},
    "grate": trays.grate,
    "comb": archive.comb,
    "ochre": partial(archive.comb, warm=True),
    "fan": archive.extractor,
    "pantry": archive.pantry,
    "throat": clerestory.throat,
    "oriel": gallery.gallery,
    "lapis": partial(gallery.gallery, indigo=True),
    "madder": partial(textiles.fringe, saffron=True),
    "indigo": textiles.fringe,
    "flaps": textiles.canopy,
    "sailing": partial(textiles.canopy, wind=True),
    "filterbank": screens.filterbank,
    "lattice": screens.lattice,
    "splint": screens.splint,
    "windpots": screens.windpots,
    "stave": partial(screens.splint, tall=True),
    "shroud": hoods.shroud,
    "coping": skirting.coping,
    "drain": skirting.drain,
    "fin_left": bead.bead,
    "fin_right": partial(bead.bead, right=True),
    "crest": clerestory.crest,
    "long_crest": partial(clerestory.crest, broad=True),
    "bypass": ironwork.bypass,
    "shoe": ironwork.shoe,
}


def compile_kit(directory):
    if set(PIECES) != set(NAMES):
        raise ValueError("Geometry and importer inventories disagree")
    records = []
    for key in NAMES:
        p = Piece(key)
        PIECES[key](p)
        records.append(p.export(directory))
    data = dict(schema=SCHEMA, folder=FOLDER, parts=records)
    (directory / DOC).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def installed(directory):
    prior = json.loads((craft.KIT / craft.DOC).read_text())
    materials = {key for p in prior["parts"] for key in p["materials"]}
    return validate(directory, materials)


def layer(directory, report=None):
    city = Survey()
    field = Field(city, directory, NAMES)
    layout(field)
    fitted = field.draws
    totals = Counter(s.name for _, s, _ in fitted)
    if set(totals) != set(NAMES):
        raise ValueError("An entire class of fittings lost its seats")
    surveyed = {b.index: b for b in city.buildings}
    if len(surveyed) != 140 or set(surveyed) != {b.index for b, _, _ in fitted}:
        raise ValueError("Changed occupied hall inventory")
    if set(field.rejected) - {"reservation", "route", "other fitting", "neighbour", "streamed step or structure"}:
        raise ValueError("A premeasured elevation failed to fit its shell")
    owners = sorted(surveyed.values(), key=lambda b: b.index)
    anchors = [[b.index, b.part, *b.row[2:]] for b in owners]
    addresses = {b.index: i for i, b in enumerate(owners)}
    required = [FOLDER + "/SM_" + pid for pid in PARTS]
    blocks = [pkg + ".SM_" + pid for pkg, pid in zip(required, PARTS)]
    if report is not None:
        report.update(
            shell_counts=Counter(SOURCES[b.part][0] for b in owners),
            shell_faces=len({(b.index, s.face) for b, s, _ in fitted}),
            tested_rows=len(city.rows),
            tested_envelopes=len(city.routes),
            light_points=city.bulbs,
            reserved_areas=len(city.reserved),
            streamed_structures=len(city.bearing),
            shop_slots=len(city.shop_slots),
            accepted=len(fitted),
            paired=sum(totals[k] for k in SOLIDS),
            layouts_tested=len(field.book.results),
            by_module=totals,
            rejected=field.rejected,
            obstacles=field.obstacles,
        )
    return dict(
        schema=SCHEMA,
        site="mos_karran_v2",
        base_seed=202612,
        interiors_sha1=sha1((SIDECARS / MANIFEST).read_bytes()).hexdigest(),
        required=required,
        blocks=blocks,
        block_part_ids=list(PARTS),
        anchors=anchors,
        mounts=[[addresses[b.index], s.face, s.x, s.lift, s.stand] for b, s, _ in fitted],
        instances=[[NAMES.index(s.name), 0, *pose] for _, s, pose in fitted],
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, default=KIT)
    cli.add_argument("--output", type=Path, default=OUT)
    cli.add_argument("--report", type=Path, help="write optional survey statistics")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="validate installed mesh hashes and replay the complete survey"
    )
    mode.add_argument("--layout-only", action="store_true", help="use existing verified meshes")
    args = cli.parse_args()
    if not args.check and not args.layout_only:
        compile_kit(args.kit)
    records = installed(args.kit)
    print(
        "Verified",
        len(records),
        "modules,",
        sum(p["triangles"] for p in records),
        "visible triangles,",
        sum(p.get("collision_triangles", 0) for p in records),
        "collision triangles",
        flush=True,
    )
    report = {}
    data = packed(layer(args.kit, report))
    if args.check:
        if args.output.read_text() != data:
            raise ValueError("Stale facade survey")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(report["accepted"], "fittings,", report["shell_faces"], "faces,", report["paired"], "with collision")


if __name__ == "__main__":
    main()
