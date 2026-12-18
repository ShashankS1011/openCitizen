"""Generate an offline plan of Mos Karris from the same survey used for its ground.

Entry positions are exterior thresholds. Route lengths are horizontal metres
along the centreline, never a claim of successful door traversal in game.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT / "Tools"))
from sites import karris_caravans as roads


def points(xy, step=1):
    sample = np.asarray(xy)
    indices = np.unique(np.r_[np.arange(0,len(sample),step),len(sample)-1]).astype(int)
    return sample[indices,:2].round(1).tolist()


def legs(routes, gates, farms):
    segments = [xy for xy, _, _ in routes]
    xy = np.vstack(segments)
    tree = cKDTree(xy)
    # The source has knots shared by two tracks. Each centreline is
    # sampled independently at intervals of about one metre.
    links = tree.query_pairs(1.66, output_type="ndarray")
    a,b = links.T
    lengths = np.maximum(.0001,np.linalg.norm(xy[a]-xy[b],axis=1))
    net = coo_matrix((lengths,(a,b)),shape=(len(xy),len(xy))).tocsr()
    result=[]
    for origin,destination in zip(gates,(3,2,1,0,5,4)):
        dist,(u,v)=tree.query([origin['centre'][:2],farms[destination]['centre'][:2]])
        assert np.max(dist)<1.
        metres,previous=dijkstra(net,directed=False,indices=u,return_predecessors=True)
        assert math.isfinite(metres[v])
        path=[v]
        while path[-1]!=u:
            path.append(previous[path[-1]])
        result.append(dict(end=destination,metres=round(metres[v]),path=points(xy[path[::-1]],3)))
    return result


def survey():
    data=json.loads(roads.INPUT.read_text())
    expansion=json.loads(roads.LAYOUT.read_text())
    assert data['seed']==expansion['seed'] and expansion['site']==roads.INPUT.stem
    gates=data['fortified_perimeter_wall']['gates']
    farms=data['outer_homesteads']
    routes=roads.layout(data)
    # Raster-free, compact roof/structure sample, using a 4 m plotting grid.
    blocks=data['block_part_ids']
    bastion=blocks.index('kwg_wall_corner_bastion_16m')
    structures=set()
    wall=[]
    for index,_,x,y,*_ in data['instances']:
        if index==bastion:
            wall.append([x,y])
        elif any(s in blocks[index] for s in ('foundation','roof','tower','dome','cistern','walkable','shack','shutter','wall_adobe')):
            structures.add((round(x/4)*4,round(y/4)*4))
    assert len(wall)==24
    wall.sort(key=lambda p:math.atan2(p[1],p[0]))
    districts={r['id']:r['name'] for r in data['districts']}
    def mark(t,src,extra=''):
        return [src['name'],t,*src['centre'][:2],extra]
    destinations=([mark('Gate',g,str(g['clear_width_m'])+' m opening') for g in gates]
         +[mark('Homestead',a,str(a['buildings'])+' buildings') for a in farms]
         +[mark('Pad',a,str(a['radius_m'])+' m pad radius') for a in data['pads']])
    for identity,d in data['enterable'].items():
        destinations.append([d['display_name'],d['category'].title(),*d['portal'][:2],
                             districts.get(d['district'],d['district']),identity])
    # Keep walls & doors independent from work yards. Props are candidates
    # until the game has rejected excessive slopes and missing art.
    return dict(marks=destinations, routes=[points(xy,5) for xy,_,_ in routes],
                legs=legs(routes,gates,farms), wall=wall, buildings=sorted(structures),
                streets=[[round(p['width_m'],1),points(p['points'])] for p in data['walk_paths']],
                yards=expansion['yards'], props=[a[1:3] for a in expansion['instances']],
                districts=[mark('Quarter',d) for d in data['districts']])


def build(outfile):
    data=survey()
    src=Path(__file__).with_suffix('.html').read_text()
    assert src.count('__SURVEY__')==1
    body=json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('<',r'\u003c')
    outfile.parent.mkdir(parents=True,exist_ok=True)
    outfile.write_text(src.replace('__SURVEY__',body))
    print(outfile,len(data['marks']),'destinations',len(data['buildings']),'structure cells')
    print(*(r['metres'] for r in data['legs']))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'Saved/Review/mos-karris.html')
    build(parser.parse_args().out)

