"""Generate the isolated OrbitalDecks editor import kit from site-local geometry."""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path

from . import berth, carriage, galleria, outside, passage, practicals, reclaim, salon, service, wayfinding
from .dispatch import concessions, layout, portal, tender
from .parts import BAR, FOLDER, KIT, Part

RECIPE = {
    "od01_galleria":galleria.terminal,
    "od01_highport":partial(outside.viewport,foundry=False),
    "od01_anchorage":partial(outside.viewport,foundry=True),
    "od01_hotel":outside.hotel,
    "od01_cabins":outside.lodging,
    "od01_bracket":outside.bracket,
    "od01_link":passage.elevated_link,
    "od01_gallery":passage.gallery,
    "od01_window":passage.window_wall,
    "od01_hatch":passage.threshold,
    "od01_shutter":passage.shutter,
    "od01_end":passage.endcap,
    "od01_transfer":berth.airlock,
    "od01_berth":berth.dock,
    "od01_stop":carriage.stop,
    "od01_car":carriage.carriage,
    "od01_leaf":carriage.leaf,
    "od01_sundial":salon.panorama,
    BAR:salon.cocktail_bar,
    service.NOODLE:service.noodle_bar,
    "od01_desk":service.reception,
    "od01_works":service.workshop,
    "od01_insulation":service.insulation,
    "od01_orrery":practicals.orrery,
    "od01_ward":practicals.clinic,
    "od01_assay":practicals.assay,
    "od01_lounge":partial(reclaim.open_room,industrial=False),
    "od01_drydock":partial(reclaim.open_room,industrial=True),
    "od01_direction":partial(wayfinding.west,foundry=False),
    "od01_refinery":partial(wayfinding.west,foundry=True),
    "od01_sign":wayfinding.guide,
    "od01_directory":wayfinding.totem,
    "od01_exchange":layout.exchange_hall,
    "od01_cradle":tender.cradle,
    "od01_tender":tender.build,
    "od01_tea":partial(concessions.kiosk,tea=True),
    "od01_post":partial(concessions.kiosk,tea=False),
    "od01_gatewest":partial(portal.build,west=True),
    "od01_gateeast":partial(portal.build,west=False),
    "od01_mapwest":partial(portal.backdrop,west=True),
    "od01_mapeast":partial(portal.backdrop,west=False),
}
MANIFEST = "orbital_decks.json"
MOVING = ("od01_car","od01_leaf","od01_tender")


def compile_kit(directory: Path):
    sections = []
    for name,fn in RECIPE.items():
        p = Part()
        fn(p)
        batch = p.export(name,directory)
        for part in batch:
            names = [part["id"]+".glb"]
            if "collision_triangles" in part:
                names.append(part["id"]+"_c.glb")
            signature = hashlib.sha256()
            for item in names:
                signature.update((directory/item).read_bytes())
            part.update(signature=signature.hexdigest(),moving=name in MOVING)
        print(name,sum(p["triangles"] for p in batch),batch[0].get("collision_triangles",0),
              " ".join(map(str,batch[0]["bounds_min"]+batch[0]["bounds_max"])),flush=True)
        sections.extend(batch)
    payload = {"schema":"orbital_decks_v1","folder":FOLDER,"parts":sections}
    (directory/MANIFEST).write_text(json.dumps(payload,indent=2,allow_nan=False)+"\n")
    print(len(sections),"modules,",sum(p["triangles"] for p in sections),"triangles,",
          sum(p.get("collision_triangles",0) for p in sections),"collision triangles")
    return sections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    args = parser.parse_args()
    compile_kit(args.out_dir)


if __name__=="__main__":
    main()

