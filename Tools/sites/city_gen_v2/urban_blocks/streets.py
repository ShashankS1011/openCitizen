"""Wear courses at grade, fitted to the occupied ground and vertical shafts.

A market service road follows the real building edges. The heat collector is
part of that pavement, indexed to the raised ring and the four pipe saddles.
"""
from __future__ import annotations
from math import ceil

import shapely as s

from .plans import Axis, edges, clean, union, contour
from .fabrication import CONCRETE, GRATE, at, plate, bands, inlay, mark, runs
from ..quarters.paving import transoms


def collection(f):
    # A sunken shutter, inspection gauges and water slots have no collision
    # above the grade plane. Leave the floor clear of the crucible's shoes.
    for radius,width,coat,z in ((5.95,.922,f.tire,.016),(6.12,.187,f.slate,.016),
                              (6.207,.088,f.orange,.016),(6.78,.575,GRATE,.016),
                              (7.062,.294,f.graphite,.016),(7.42,.36,f.slate,.016),
                              (7.498,.08,f.orange,.016),(7.74,.242,f.graphite,.016),
                              (5.36,.09,f.bronze,.022),(5.47,.045,f.steel,.022),
                              (6.98,.038,f.steel,.022),(7.54,.044,f.tire,.022)):
        f.ring(0,0,z,radius,radius,width,.009,coat,128)
    for n in range(64):
        p=f.moved(yaw=n*360/64)
        p.box(6.477,0,.022,.677,.033,.013,p.steel)
        p.box(5.801,0,.024,.431,.419,.019,p.deck,cut=.066)
        p.box(5.794,0,.036,.073,.261,.012,p.tire,cut=.027)
        if n%4==0:
            p.box(7.222,0,.023,.659,.388,.012,p.graphite,cut=.069)
            p.box(7.227,0,.031,.461,.124,.01,p.tire)
            p.box(7.231,0,.034,.35,.054,.009,p.honey if n%16 else p.arc)
        elif n%2:
            for sgn in (-1,1):
                p.box(7.227,sgn*.142,.022,.308,.043,.018,p.orange)
    for j in range(4):
        p=f.moved(yaw=90*j)
        for side in (-1,1):
            q=p.moved(7.92,.788*side)
            q.box(0,0,.022,1.024,.64,.02,q.tire,cut=.112)
            q.box(0,0,.035,.914,.523,.013,q.slate,cut=.079)
            for i in range(6):
                q.box((i-2.5)*.127,0,.042,.064,.406,.013,q.black)


def race(m,length,seed):
    for y,w,key,z in ((0.,.735,m.tire,.025),(.0,.47,GRATE,.031),
                      (-.258,.041,m.steel,.033),(.258,.041,m.steel,.033),
                      (.324,.065,m.orange,.032)):
        mark(m,y,z,length,w,key)
    n=ceil(length/1.93)
    for i in range(n):
        q=m.moved(((i+.5)/n-.5)*length)
        segment=length/n
        q.box(0,0,.034,.067,.632,.009,q.slate)
        if (i+seed)%4==0 and segment>.96:
            q.box(.253,0,.034,.434,.558,.014,q.deck,cut=.038)
            q.box(.253,0,.041,.344,.422,.008,q.graphite)
            q.box(.243,0,.046,.056,.214,.006,q.bronze)


def grid(m,town,surface):
    # Drainage runs border the buildings and spill into collection chambers
    # at the turns. Each one is interrupted across the mouth of a staircase.
    floor=town.floor(0)
    walls=floor.solids
    open_floor=clean(surface.difference(walls))
    interior=bands(m,open_floor,.016,[(.22,m.slate),(.275,m.tire),(.338,m.steel),(.68,m.graphite)])
    roots=[s.Point(x,y).buffer(.73,quad_segs=8) for x,y,r,j in town.pillars if not j]
    for j,a,depth,gap,name in town.entries:
        if j:continue
        apron=clean(a.box(-gap*.5-.2,-depth*.5-.617,gap*.5+.2,depth*.5+.617).intersection(open_floor))
        inlay(m,apron,.02,m.deck)
        bands(m,apron,.025,[(.168,m.graphite),(.214,m.bronze)])
        p=at(m,a)
        for i in range(ceil(depth/1.87)):
            y=((i+.5)/ceil(depth/1.87)-.5)*depth
            mark(p,y,.024,gap-.33,.042,m.tire)
            for side in (-1,1):
                p.box(side*(gap*.5-.374),y,.027,.235,.075,.011,p.orange)
    shorts=[contour(f.site,.17) for f in town.stairs if f.lower==0]
    for f in town.stairs:
        if f.lower:continue
        p=at(m,f.axis)
        p.box(-.471,0,.018,.614,3.273,.012,m.slate,cut=.084)
        p.box(-.426,0,.029,.323,3.109,.011,m.tire)
        for i in range(18):
            p.box(-.428,(i-8.5)*.169,.037,.217,.062,.012,m.orange)
    intrusions=union([*roots,*shorts])
    fields=clean(interior.difference(intrusions))
    # Distinct floor courses for an undercroft and a lane open to rain.
    low=clean(town.floor(1).plate.intersection(fields))
    inlay(m,low,.017,m.deck)
    bands(m,low,.021,[(.131,m.tire),(.196,m.bronze)])
    covered=clean(contour(low,-.215))
    for region,span,across in ((covered,2.761,1.83),(clean(fields.difference(low)),4.114,2.906)):
        if region.is_empty:continue
        seam=union([transoms(surface,region,0.,span,.037,.637),transoms(surface,region,90.,across,.041,.237)])
        inlay(m,clean(region.intersection(seam)),.022,m.tire)
    # A trench is continuous down a rank of bays. Corner mitres and the
    # offsets in the paving plan keep it away from the nearest post.
    withheld=contour(intrusions,.36)
    for i,(a,w) in enumerate(edges(walls)):
        if w<3.:continue
        drain=a.line(-w*.5+.056,-1.173,w*.5-.056,-1.173)
        for t,length in runs(drain.intersection(fields).difference(withheld)):
            if length<1.016:continue
            race(at(m,t),length,i)
    for x,y,r,j in town.pillars:
        if j:continue
        p=m.moved(x,y)
        p.ring(0,0,.021,.899,.899,.45,.019,p.graphite,8)
        p.ring(0,0,.035,.787,.787,.055,.02,p.orange,8)


def grade(m,town):
    # Tie the entire assembly to the existing surveyed terrace. Grade is
    # structural in the ground chunk. This is its 12mm wearing course.
    base=town.site
    if base is None:return
    surface=clean(base.difference(town.floor(0).solids))
    plate(m,surface,-.034,.012,CONCRETE,m.graphite,m.tire)
    grid(m,town,surface)
    for key,a in town.landmarks:
        if key=='fe48_corona':collection(at(m,a,.017))

