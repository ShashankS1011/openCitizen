"""Publish the outdoor furniture and weather protection of Meridian's public spaces."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from ..civic.finish import finish
from ..harbour.metal import start
from . import rain_calendar, rain_market, rain_walk
from .fittings import limits


DEST = Path(__file__).resolve().parents[4]/'SourceAssets/generated/loc_kit/meridian_rain_court'
SPEC = 'meridian_rain_court_v1'
OUT = 'rain_court.json'
FOLDER = '/Game/Art/Modular/MeridianRainCourt'
BUILDERS = dict(calendar=rain_calendar.calendar,loggia=rain_walk.loggia,
                treewell=rain_walk.treewell,bed=rain_walk.bed,quay=rain_walk.quay,
                awning=rain_market.awning,ocean=rain_market.ocean)


def lamps(short):
    if short=='calendar':
        return rain_calendar.lamps()
    if short=='loggia':
        return list(rain_walk.lights())
    if short in ('awning','ocean'):
        return rain_market.lights(short=='ocean')
    return []


def compile_kit(output=DEST):
    output.mkdir(parents=True,exist_ok=True)
    parts = []
    for short, build in BUILDERS.items():
        key='mr45_'+short
        m=start()
        build(m)
        doc=finish(m,key,output)
        stamp=hashlib.sha256()
        for pattern in ('.glb','_c.glb'):
            stamp.update((output/(key+pattern)).read_bytes())
        triangles=m.mesh.triangles()
        lo,hi=limits(np.concatenate([t for (mat,_),t in triangles.items() if mat>=0]))
        a,b=limits(np.concatenate([t for (_,collides),t in triangles.items() if collides]))
        doc.update(bounds_min=lo,bounds_max=hi,collision_bounds_min=a,collision_bounds_max=b,
                   moving=False,lights=lamps(short),signature=stamp.hexdigest(),
                   path=f'{FOLDER}/SM_{key}.SM_{key}')
        parts.append(doc)
    manifest=dict(schema=SPEC,folder=FOLDER,parts=parts)
    (output/OUT).write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--dest',type=Path,default=DEST)
    args=cli.parse_args()
    for row in compile_kit(args.dest)['parts']:
        print(row['id'],row['triangles'],row['collision_triangles'],row['bounds_min'],row['bounds_max'])

