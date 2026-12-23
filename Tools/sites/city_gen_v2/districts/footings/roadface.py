"""Return the retaining treatment onto the inside of a lower parcel.

The sloping 3.5 m apron belongs to the road, not the opposite terrace.
Read paired triangles from the actual loaded terrain. Exclude gaps,
corners and stairs before submitting to the shared pedestrian survey.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import atan2, degrees

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings, tidelocks
from Tools.sites.city_gen_v2.districts.formation import LIFT
from Tools.sites.city_gen_v2.quarters.wards import unit
from Tools.sites.city_gen_v2.urban_blocks import kit
from . import faces, clearance


@dataclass(frozen=True)
class Panel(faces.Bay):
    @property
    def depth(self):
        return .19


def aprons(t):
    """Recognize both triangles of street_surface's joint-to-joint fascia."""
    if len(t)<2:
        return
    a,b,c = t[:-1].transpose(1,0,2)
    # (left top, right top, right foot), (left top, right foot, left foot)
    u,v,w = t[1:].transpose(1,0,2)
    ok = (np.linalg.norm((a-b)[:,:2],axis=1)>3.05)
    ok &= np.max(abs(b-c-[0.,0.,3.5]),1)<.001
    ok &= np.max(abs(a-w-[0.,0.,3.5]),1)<.001
    ok &= np.max(abs(a-u),1)<.001
    ok &= np.max(abs(c-v),1)<.001
    for i in np.flatnonzero(ok):
        yield b[i],a[i]


def lots(assets, hosts, plans):
    if not plans:
        return
    plots = [s.geometry.shape(row['layers']['plot']) for row in plans]
    tree = s.STRtree(plots)
    for key,r,label in hosts:
        if not label.startswith('ground[') or len(r)!=6 or r[5]:
            continue
        k = int(label[7:-1])
        origin = np.array(r[2:5])
        visual,proxy = (assets.files.get(n) for n in (key,key+'_c'))
        if not visual or not proxy:
            continue
        extent = assets.bounds(proxy)+origin
        if not len(tree.query(s.box(*extent[:,:2].flat))):
            continue
        shell = casings.Shell(k,key,tuple(r[2:]))
        collision = {np.round([a,b],4).tobytes() for a,b in aprons(assets.proxy(proxy))}
        for i,(a,b) in enumerate(aprons(assets.proxy(visual))):
            if np.round([a,b],4).tobytes() not in collision:
                continue
            length = np.linalg.norm((b-a)[:2])
            tangent = (b-a)[:2]/length
            normal = np.array([tangent[1],-tangent[0],0.])
            plane = faces.Plane(tuple(normal),float(normal@a))
            x = plane.local(a)[0]
            # Keep the centre and both ends inside the same surveyed lot.
            front = s.Point(((a+b)*.5+.5*normal+origin)[:2])
            pick = tree.query(front,predicate='within')
            if len(pick)!=1:
                continue
            idx = int(pick[0])
            row = plans[idx]
            datum = row['z']+LIFT-origin[2]
            if max(a[2],b[2])<datum+1.74:
                continue
            n = max(1,round((length-.26)/3.96))
            step = (length-.26)/n
            pitch = (b[2]-a[2])/length
            for j in range(n):
                left = .13+j*step
                ends = a[2]+pitch*np.array([left,left+step])
                high = float(min(ends)-.072)
                low = float(max(datum+.181,max(ends)-3.436))
                if high-low<1.48 or low>datum+.66:
                    continue
                mid = x+left+.5*step
                inside = plane.host(np.array([[mid+u,low,.39] for u in (-.5*step,.5*step)]))+origin
                if not plots[idx].covers(s.LineString(inside[:,:2])):
                    continue
                bay = Panel(plane,float(mid),low,float(step-.026),high-low,'return',j)
                yield clearance.Slot.at(shell,row['bid'],i,bay)


def draw(m,slot,origin,zone):
    b = slot.bay
    p = slot.origin-origin
    v = slot.axes[0]
    q = m.moved(p[0],p[1],p[2]+b.rise,degrees(atan2(v[1],v[0])))
    if zone=='maritime_harbor':
        colour,trim,signal = q.hull,q.cobalt,q.arc
    elif zone=='neon_underworld':
        colour,trim,signal = q.slate,q.bronze,q.rose
    else:
        colour,trim,signal = q.armour,q.bronze,q.honey
    seed = unit(slot.bid,slot.ordinal,b.phase,'valve')
    rhythm = ('rib','fan','vent','hoses','rib','vent','seal','hoses','fan','rib','seal')
    index = b.phase+int(unit(slot.bid,slot.ordinal,'apron')*len(rhythm))
    kind = rhythm[index%len(rhythm)]
    tidelocks.bay(q,b.span,b.rise,b.rise,kind,colour,trim,signal,seed,index)
    if kind=='hoses' and b.rise>1.70:
        # Return all three lines to an anchored pressure header opposite
        # the valve, independent of which side the housing occupies.
        x = min(b.span-.24,3.53)*.49-.02
        header = q.elevation(z=-(b.rise+.061)*.5).moved(-x if seed>.43 else x,-.13)
        header.box(0.,0.,.089,.162,.581,.166,q.graphite,cut=.024)
        for side in (-1.,1.):
            header.box(0.,side*.229,.171,.106,.049,.03,trim)


def export(folder,plans,slots):
    grouped = defaultdict(list)
    for slot in slots:
        grouped[slot.bid].append(slot)
    for row in plans:
        bid = row['bid']
        if bid not in grouped:
            continue
        m = kit.studio()
        origin = np.array(row['centre'])
        for slot in grouped[bid]:
            draw(m,slot,origin,row['zone'])
        name = 'ub49_foot_return_'+str(bid)
        part = kit.export(m,name,folder)
        yield bid,part,[name,[*map(float,origin),0.]]
