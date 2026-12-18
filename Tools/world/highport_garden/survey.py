"""Clearance on both visual GLBs and the cooked collision companions."""
from __future__ import annotations
from collections import Counter
import math
import numpy as np

from . import plan as a,layout,routes
from ..orbital_decks.deck_survey import MeshDirectory
from ..orbital_decks.clearance import intersects
from ...sites.city_gen_v2.arcades import access
from ...sites.city_gen_v2.winter_garden.survey import Volume


def cases():
    for name,path in routes.public():
        yield name,path,.402
    yield "clerk_exit",routes.crew(),.389
    for name,_,pos,_,_,visits in routes.residents():
        path=[pos,*[stop for stop,_,_ in visits]]
        if len(path)>1:
            yield name,path+[pos],.371
        else:
            yield name,[(pos[0]-.198,*pos[1:]),(pos[0]+.198,*pos[1:])],.327
    for name,approach,hip in routes.seats():
        ax,ay,h=approach
        dx,dy=hip[0]-ax,hip[1]-ay
        f=.222/math.hypot(dx,dy)
        yield name,[(ax+f*dx,ay+f*dy,h),approach,(ax-f*dx,ay-f*dy,h)],.375


def walk(directory=a.KIT,verbose=False):
    src=MeshDirectory(directory)
    site=layout.scene(directory,car=True,bloom=True)
    result={}
    for solid in (True,False):
        vol=Volume(src,site,(-15.,-38.,-.46),(15.,10.11,a.LAND+2.554),solid)
        key="solid" if solid else "visual"
        samples=0
        worst=.0
        failed=[]
        count=0
        for name,path,offset in cases():
            count+=1
            ok,stats=access.station(vol,site,path,solid,pitch=.073,offset=offset)
            if not ok:
                failed.append((name,stats))
                if verbose:
                    print(key,name,stats)
                continue
            samples+=stats[0]
            worst=max(worst,stats[1])
        if failed and not verbose:
            raise ValueError((key,failed[:5]))
        result[key]=dict(samples=samples,trips=count,failures=len(failed),max_step_m=worst)
    return result


def service_space(directory=a.KIT):
    """Verify the entire garden cavity excluding the upper skin of the host truss."""
    src=MeshDirectory(directory)
    original=a.source()
    lo,hi=np.array(a.add((-18.,-39.,-4.07))),np.array(a.add((18.,-1.71,18.81)))
    for solid in (True,False):
        for i,t in src.query(original,lo,hi,solid):
            if intersects(t,lo,hi):
                key=original["block_part_ids"][original["instances"][i][0]]
                raise ValueError((key,i,solid))
    return True


if __name__=="__main__":
    from pathlib import Path
    import argparse
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--from-dir",type=Path,default=a.KIT)
    args.add_argument("--verbose",action="store_true")
    flags=args.parse_args()
    print(walk(flags.from_dir,flags.verbose))
    print(service_space(flags.from_dir))

