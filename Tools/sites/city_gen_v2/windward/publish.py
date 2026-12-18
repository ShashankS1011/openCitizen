"""Generate Meridian NEXT's additive tower façades in host-local metres.

Run python3 -B -m Tools.sites.city_gen_v2.windward.publish --publish
from the project root. No collision, doors, resident coordinates or site
manifest rows are authored here. The runtime follows the final fitted hosts.
"""
from __future__ import annotations

import argparse
from functools import partial
from tempfile import TemporaryDirectory
import json
from pathlib import Path

from . import atlas, crescent, panes, survey, sweep, towers


BASE=atlas.DEST.parent
KIT=BASE/"loc_kit/meridian_windward"
MANIFEST="meridian_windward.json"
FOLDER="/Game/Art/Modular/MeridianWindward"
HOSTS={
    "wing":("mc6_curved_louver_wing_92m",sweep.wing),
    "cape":("mc6_bevel_hood_monolith_130m",towers.cape),
    "slate":("mc6_hooded_slate_slab_155m",towers.slate),
    "crown":("mc6_cornice_pilaster_tower_175m",towers.crown),
    "garden":("mc6_arcology_biodome_96m",sweep.garden),
    "sister":("mc6_cornice_pilaster_slim_145m",towers.sister),
    **{k:("cdi2_artdeco_residential_crescent_32m",partial(crescent.build,style=i))
       for i,k in enumerate(("crescent","loggia","oriel"))}
}


def host_files(part):
    if part.startswith("mc6_"):
        return [f"loc_kit/megacity_v6/{part}.glb"]
    return [f"loc_kit/city_diversity_interiors_kit_w2/{part}.glb",f"meridian_homes/hosts/{part}.glb"]


def build(output, extra_roots=()):
    with TemporaryDirectory(prefix="windward_") as temp:
        renderer=atlas.compile_renderer(temp)
        return assemble(output, renderer, [BASE,*extra_roots])


def assemble(output, renderer, roots):
    output.mkdir(exist_ok=True,parents=True)
    parts=[]
    uses={}
    for title,(host,generator) in HOSTS.items():
        p=panes.start()
        generator(p)
        uses[title]=survey.verify(renderer,p.mesh.bays,roots,host_files(host))
        row=panes.export(p,"mw37_"+title,output)
        row["host"]=host
        print(row["id"],row["bays"],row["triangles"],row["signature"][:12],flush=True)
        parts.append(row)
    data=dict(schema="meridian_windward_v1",folder=FOLDER,hosts=uses,parts=parts)
    (output/MANIFEST).write_text(json.dumps(data,indent=2)+"\n")
    return parts


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output",type=Path)
    group.add_argument("--publish",action="store_true")
    parser.add_argument("--also-verify",type=Path,action="append",default=[],
                        help="Additional exported SourceAssets/generated tree, e.g. the Linux production revision")
    inputs=parser.parse_args()
    parts=build(KIT if inputs.publish else inputs.output, inputs.also_verify)
    print("Unique geometry",sum(q["triangles"] for q in parts),"triangles")

