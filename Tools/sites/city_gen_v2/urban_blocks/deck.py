"""Cast floor-plates built to the actual courts and openings in a whole block."""
from __future__ import annotations

from math import ceil, floor
import shapely as s

from .plans import BEAM, PITCH, clean, contour, union, edges
from .fabrication import (CONCRETE, GRATE, at, bands, inlay, mark, plate,
                          runs, tube)
from ..quarters.paving import transoms


def skin(m,town,level):
    """Slot panels into one walking surface with a marked edge and drip course."""
    sheet=level.plate
    # Roof-top streets borrow their slab from the room below. The visible
    # perimeter and paving are continuous, the concrete does not cut into it.
    slab=clean(sheet.difference(union(town.caps[level.level]))) if town.caps[level.level] else sheet
    if not slab.is_empty:
        plate(m,slab,-BEAM,0.,CONCRETE,m.graphite,m.tire,True)
    walls=level.solids
    open_floor=clean(sheet.difference(walls))
    inset=bands(m,open_floor,.003,[(.157,m.slate),(.212,m.tire),(.254,m.steel),(.33,m.graphite)])
    # A continuous outer sill. Follow the lip of each shaft and stair.
    inner=contour(sheet,-.4)
    inlay(m,clean(inner.difference(contour(sheet,-.474)).difference(walls)),.006,m.orange)
    inner=contour(inset,-.277)
    if inner.is_empty:
        return
    seams=union([transoms(sheet,inner,bearing,spacing,.039,angle) for bearing,spacing,angle in
                 [(0.,4.,.18),(90.,2.45,.418)]])
    inlay(m,clean(inner.intersection(seams)),.004,m.tire)
    # The breathing edge of a market floor takes water away from shops.
    for a,width in edges(walls):
        if width<1.255:
            continue
        p=at(m,a)
        if not sheet.covers(a.box(-width*.449,-.956,width*.449,-.001)):
            continue
        half=width*.45
        p.box(0,-.718,.003,half*2,.249,.012,m.tire)
        p.box(0,-.718,.009,half*2-.02,.188,.01,GRATE)
        mark(p,-.875,.007,half*2,.019,m.steel)
        if width>3:
            n=ceil(width/2.77)
            for j in range(1,n):
                p.box((j/n-.5)*half*2,-.718,.014,.078,.31,.016,m.steel)


def edge(m,length,at_high,i):
    """The optical edge is recessed into a deep load-bearing apron."""
    l=length-.016
    if l<.11:
        return
    m.box(0,-.043,-.737,l,.138,.184,m.slate)
    m.box(0,-.012,-.112,l,.163,.192,m.slate)
    if l<.882:
        return
    m.box(0,-.057,-.446,l,.079,.421,m.tire)
    m.box(0,-.095,-.563,l,.036,.109,m.bronze)
    m.box(0,-.019,-.847,l,.236,.07,m.graphite)
    n=ceil(l/4.85)
    step=l/n
    for j in range(n):
        q=m.moved((j-(n-1)*.5)*step)
        q.box(0,-.126,-.357,step-.055,.095,.227,m.armour)
        q.box(0,-.162,-.568,step*.84,.044,.054,m.tire)
        for side in (-1,1):
            q.box(side*(step*.5-.074),-.076,-.431,.121,.272,.656,m.graphite)
        if j%4!=2 and step>1.88:
            q.box(.071*step,-.181,-.397,step*.5,.044,.113,m.black)
            q.box(.071*step,-.209,-.403,.46*step,.027,.043,
                  m.arc if at_high and (j+i)%4!=0 else m.honey)
            q.box(-.304*step,-.186,-.38,.252,.046,.163,m.orange)
        if step>2.7:
            q.box(.015,.094,-.934,step*.685,.142,.093,m.tire)
            q.box(.015,.094,-.986,step*.619,.093,.025,m.warm)


def barrier(m,width,high,i):
    """Continuous fender collision behind cast stanchions. Stop at doors."""
    if width<=.014:
        return
    m.solid(0,.106,.55,width,.149,1.108)
    # Thin section of the walking surface is retained outboard of each guard.
    m.box(0,.106,.085,width,.208,.18,m.graphite)
    m.box(0,.106,.191,width,.166,.036,m.steel)
    if width<.28:
        m.box(0,.106,.58,width,.162,.968,m.slate)
        return
    m.box(0,.106,1.097,width,.108,.079,m.steel)
    m.box(0,.106,1.039,width,.076,.071,m.bronze)
    for z in (.408,.642,.864):
        m.box(0,.1,z,width,.041,.047,m.slate if high else m.steel)
    n=ceil(width/(2.37 if high else 2.02))
    bay=width/n
    for k in range(n+1):
        x=.049+(width-.098)*k/n-width*.5
        q=m.moved(x,.105)
        q.box(0,0,.606,.081,.117,.964,m.graphite)
        q.box(0,0,.262,.161,.189,.196,m.slate)
        if k%3==0 or k==n:
            q.box(0,.008,.924,.141,.174,.228,m.tire)
            q.box(0,.1,.946,.102,.024,.043,m.honey if not high else m.arc)
    if (i%4==1 or high) and bay>1.51:
        for j in range(n):
            x=(j-(n-1)*.5)*bay
            m.beam((x-.39*bay,.047,.249),(x+.39*bay,.047,.96),.023,m.steel)
            if j%3==2:
                m.box(x,.154,.417,.72*bay,.076,.445,m.graphite)
                m.box(x,.192,.454,.706*bay,.042,.293,m.oxide)
                m.box(x,.22,.519,.679*bay,.012,.047,m.tire)


def deck(m,town,n):
    level=town.floor(n)
    skin(m,town,level)
    for i,(a,width) in enumerate(edges(level.plate)):
        # A stair shoe and a bridge threshold get a flush fascia. Preserve
        # the inherited orientation even after boolean clipping at an entry.
        outline=a.line(-width*.5,0,width*.5,0)
        for along,w in runs(outline.difference(level.openings)):
            p=at(m,along)
            edge(p,w,n>1,i)
            barrier(p,w,n>1,i)
    # Cast under-beams span the shop corridors and support each upper bridge.
    below=town.floor(n-1)
    bearing=contour(level.plate,-.122).difference(contour(below.solids.union(below.stairs),.36))
    for a,length,width,j in town.bridges:
        if j!=n:continue
        for sign in (-1,1):
            q=a.subframe(0,sign*(width*.5-.448))
            bar=q.line(.012,0,length-.012,0)
            for mid,w in runs(bar.intersection(bearing)):
                if w<.54:continue
                p=at(m,mid)
                p.box(0,0,-BEAM-.201,w,.273,.443,m.graphite)
                p.box(0,0,-BEAM-.426,w,.389,.081,m.slate)
                p.box(0,-sign*.142,-BEAM-.275,w-.106,.047,.075,m.bronze)
                for t in range(1,ceil(w/1.65)):
                    p.box((t/ceil(w/1.65)-.5)*w,0,-BEAM-.184,.086,.384,.436,m.armour)

