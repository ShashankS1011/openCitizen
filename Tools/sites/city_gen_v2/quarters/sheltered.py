"""Use the strip under the elevated line to make a second, covered frontage.

The road grid and the beam can be oblique. Search both bearings and their
perpendiculars. Give the largest rooms first refusal, then use the short bays
between piers for low shops facing a shared passage with side entrances.
"""
from collections import Counter
from math import atan2, degrees
import random

import shapely as s

from . import network, squares
from .plan import Axis, Parcel
from .ribbons import scan
from .canopies import Fixture
from .passages import CHARACTER, WIDTH


def alignments(b):
    overhead = b.site.overhead
    axes = [a.angle for a in b.frames]
    lines = [overhead.lengths[j] for j in overhead.lines.query(b.plot, predicate='intersects')]
    for rail in sorted(lines,key=lambda q: -q.length):
        (x,y),(u,v) = rail.coords
        angle = round(degrees(atan2(v-y,u-x)),3)
        if all(abs((a-angle+45)%90-45)>6 for a in axes):
            axes.append(angle)
        if len(axes)>=4:
            break
    return [Axis(b.primary.x,b.primary.y,a+k) for a in axes for k in (0,90)]


def seeds(b, land, options, lines, stream, rail, axes):
    """Seat each public room inside one contiguous piece of useable land."""
    minimum = min(v['width_m'] for v in options)
    depths = sorted({v['depth_m']+.025 for v in options})
    cross = {d:[v for v in options if v['depth_m']+.025==d] for d in depths}
    for plot in s.get_parts(land):
        if plot.area < minimum*depths[0]:
            continue
        for a in axes:
            for run in scan(a.local_geometry(plot),a,depths,minimum,.42,5):
                size = max(d for d in depths if d <= run.depth+.011)
                for lot in cross[size]:
                    w,d = lot['width_m'],lot['depth_m']
                    if run.width < w:
                        continue
                    for edge in ([0,-.91,.91] if run.width>w+4 else [0]):
                        seat = run.seat(w,d,edge,stream.random()<.5)
                        centre = s.Point(seat.x,seat.y)
                        dist = lines.distance(centre)
                        merit = w*d*.096 + min(8,b.plot.boundary.distance(centre)) + stream.uniform(0,4)
                        # Gather in the shelter instead of filling the next empty plaza.
                        if rail.intersects(centre):
                            merit+=14
                        merit -= .85*min(dist,25.)
                        yield merit,lot,seat


def corners(p):
    """All four mouths. None can use an adjacent shop as its apron."""
    x,y = p.width/2,p.depth/2
    return s.union_all([p.axis.box(-x-2.26,-1.4,x+2.26,1.4),
                        p.axis.box(-1.4,-y-2.26,1.4,y+2.26)]).difference(p.shape)


def cross_open(p,access):
    wide = p.width*.5
    deep = p.depth*.5
    for dx,dy in ((wide+1.08,0),(-wide-1.08,0),(0,deep+1.08),(0,-deep-1.08)):
        q = s.Point(*p.axis.xy(dx,dy))
        if not any(access.components[j].covers(q) for j in access.active):
            return False
    return True


def four_way(b,access,p):
    row = [*b.parcels,p]
    tests = access.test(row)
    if not all(network.acceptable(r,t) for t,r in zip(row,tests,strict=True)):
        return False
    return all(cross_open(v,access) for v in row if v.key=='bazaar' or v.kind in ('hall','garden'))


def markets():
    # The middle four metres stay clear in both flanks. Either footway
    # may lead to the square without crossing a neighbour's threshold.
    for run in (12,16,20,24,28):
        bay = (run-4)*.5
        for depth in (3.2,4.2,5.2):
            if depth>3.2 and bay<6 or depth>4.2 and bay<8:
                continue
            yield dict(width_m=run,depth_m=WIDTH+2*depth,height_m=6.04,id='bazaar')


def arrange(b, access, stock, attachments=()):
    if not access.entries or b.plot.area < 1090:
        return []
    line = b.site.protected['rail']
    spans = line.overlap(b.plot)
    if not len(spans):
        return []
    rail = s.union_all(spans).intersection(b.plot)
    if rail.area<108.:
        return []
    basis = alignments(b)
    limit = rail.buffer(12.5)
    rng = random.Random(39175+b.id*558409)
    locked = [p.shape.buffer(1.62,join_style='mitre') for p in b.parcels]
    locked.extend(p.path for p in b.parcels)
    locked.extend(q.buffer(.51) for q in attachments)
    # The Capitol procession must still see through to the clock and spire.
    if b.id == 729:
        locked.append(s.box(31.,411.,49.,627.))
        locked.append(s.box(17.35,551.88,60.65,619.13))
    cut = s.union_all(locked)
    accepted = []
    origin = rail.centroid
    lines = b.site.overhead.closest(origin)
    quota = 1+int(rail.area>1420)+int(rail.area>2800)+int(rail.area>4200)
    passes = [[q] for q in sorted(stock, key=lambda q:-q['width_m'])]
    passes.append(list(markets()))
    for group in passes:
        ceiling = group[0]['height_m']
        hall = group[0]['id']!='bazaar'
        if hall and accepted:
            continue
        space = squares.low_space(b,ceiling).intersection(limit).difference(cut)
        smallest = min(q['depth_m'] for q in group)
        if space.is_empty or space.buffer(-smallest*.48).is_empty:
            continue
        s.prepare(space)
        options = list(seeds(b,space,group,lines,rng,rail,basis))
        for score,lot,a in sorted(options,key=lambda r:-r[0]):
            w,d = lot['width_m'],lot['depth_m']
            p = Parcel(b.id,lot['id'],a,b.z,w,d,ceiling,kind='hall' if hall else 'passage',
                       address=300000+10*b.id+len(accepted),zone=b.zone,through=True,
                       route=() if hall else ((-w*.5,0),(w*.5,0)))
            if not space.covers(p.shape) or cut.intersects(p.shape):
                continue
            if p.shape.intersection(rail).area < .13*w*d:
                continue
            landing = corners(p)
            if cut.intersects(landing) or not access.open.covers(landing):
                continue
            if not four_way(b,access,p):
                continue
            b.add([p],gap=1.56)
            accepted.append(p)
            cut = cut.union(p.shape.buffer(6.15,join_style='mitre')).union(landing)
            if len(accepted)>=quota:
                return accepted
            if hall:
                break
    return accepted


def counters(b, stock):
    for p in b.parcels:
        if p.key!='bazaar':
            continue
        rng = random.Random(p.address*7589+442)
        theme = CHARACTER[b.zone]
        paving = rng.choice(theme[0])
        assert abs(p.width%4)<.001
        for i in range(2,int(p.width),4):
            x = i-p.width*.5
            frame = p.axis.subframe(x,0,rng.choice((0,180)))
            yield Fixture(b.id,'mp42_'+paving+'04',frame,p.z,p.address,'trench')
        used = Counter()
        bay = round((p.width-4)*.5)
        limit = (p.depth-WIDTH)*.5
        for flank in (-1,1):
            for start in (-p.width*.5,2):
                left = bay
                while left > 0:
                    options = []
                    for v in stock.values():
                        if v['family'] not in ('workshop','service') or v['through']:
                            continue
                        width = v['width_m']
                        if v['depth_m']+.19>limit or width>left or left-width==2:
                            continue
                        score = rng.random()+v['depth_m']*.57-.65*used[v['id']]
                        score += .64*(v['id'][5:] in theme[2])+.84*(v['family']=='workshop')
                        options.append((score,v))
                    _,q = max(options,key=lambda t:t[0])
                    used[q['id']]+=1
                    x = start+bay-left+.5*q['width_m']
                    a = p.axis.subframe(x,flank*(WIDTH*.5+.19),180 if flank<0 else 0)
                    yield Fixture(b.id,q['id'],a,p.z,p.address,q['family'])
                    if rng.random() < .72:
                        yield Fixture(b.id,q['canopy'],a,p.z,p.address,'awning')
                    left-=q['width_m']


# Catchments for a few major institutions. A 32 metre winter hall cannot be
# treated as a spare shop, and two neighbouring districts do not both need a
# fermentation exchange. Other blocks retain their independent market lanes.
FERMENT = frozenset((113,298,527,579,602,689,729,788,823,906,968,989))
ORANGERIES = {
    506: Axis(-2069.3625,218.837,90.),
    640: Axis(-862.0145,474.9972,0.),
    765: Axis(309.6273,1216.7444,90.),
    886: Axis(1441.72,1527.1568,90.),
}


def institution(b,access,stock,land):
    if b.id not in ORANGERIES or not stock:
        return land
    q,=[v for v in stock if v['id']=='ex44_aviary']
    frame=ORANGERIES[b.id]
    p=Parcel(b.id,q['id'],frame,b.z,q['width_m'],q['depth_m'],q['height_m'],
             kind='hall',address=350000+b.id,zone=b.zone,through=True)
    if not squares.low_space(b,p.height).covers(p.shape):
        raise ValueError('Aviary headroom or support changed on '+str(b.id))
    if not access.open.covers(corners(p)) or not four_way(b,access,p):
        raise ValueError('Aviary exits changed on '+str(b.id))
    b.add([p],gap=2.1)
    return land.difference(p.shape.buffer(2.1,join_style='mitre').union(p.path))

