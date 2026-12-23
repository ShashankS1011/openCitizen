"""Exposure locations and physical route samples for the packaged survey.

The set is district stratified. Existing cameras point at the same locations
with the extension disabled. The route catalogue covers the entire addition.
"""
from collections import defaultdict
import math

from .plan import Axis
from .terrain import leads
from .street_rooms import PLAZA, CAPITOL


def rounded(p):
    return [round(float(x),4) for x in p]


def walk_catalog(city):
    rows = []
    city.counters = []
    # [block id, group, x, y, floor z, ...], in site metres.
    def add(block, group, points):
        if len(points) < 2:
            raise ValueError(('Short survey', block, group))
        rows.append([block, group] + [v for point in points for v in rounded(point)])

    for p in [*city.plots, *city.extra]:
        if p.kind == 'passage':
            for group, line in leads(p):
                add(p.block,group,[(*xy,p.z+.04) for xy in line])
            continue
        if p.kind not in ('court','garden','booth','wing','workshop','climb','front','hall'):
            continue
        group = {'court':2,'garden':3,'booth':4,'wing':5,'workshop':5,'climb':6,'front':8,'hall':9}[p.kind]
        meta = (city.lib.nl if p.key in city.lib.nl else city.lib.arts)[p.key]
        x, y, z, a = p.origin()
        frame = Axis(x,y,a)
        for r in meta['routes']:
            points = [(*frame.xy(u,v),z+h) for u,v,h in r['points']]
            if r['role']=='arcade' and p.kind in ('court','wing'):
                # The side of a row may meet a party wall. These are not
                # exits. All the actual doors get their own checks.
                continue
            # Shop plans specify the extent of open floor, which often
            # continues to the lip of a counter. Preserve every floor sample.
            # The runtime uses a separate, full-radius stop and contact test.
            if meta.get('family')=='workshop' and p.key.startswith('nl41_') and not meta.get('through'):
                city.counters.append([len(rows),p.key])
            add(p.block,group,points)
    return rows


def views(city):
    groups, cuts = defaultdict(list), {}
    for p in city.plots:
        groups[p.block].append(p)
        if p.route:
            cuts[p.address-200000] = p
    result = []
    def camera(id, bid, eye, aim, fov, travel, step=None, floor=-1):
        assert bid in city.site.by_id and 55 <= fov <= 100
        result.append([id, bid, *rounded(eye), *rounded(aim), *rounded(travel),
                       *rounded(step if step is not None else travel), fov, round(float(floor), 4)])

    for i, (bid, shift, angle, rise, reach) in enumerate([
            (113, (.12,-.37), -.08, .89, .17), (729, (.15,-.33), .04, .88, .21),
            (689, (-.22,-.36), .054, 1.13, .22), (782, (.39,-.6), .085, 1.18, .25)]):
        j = city.site.by_id[bid]
        shape = city.site.poly[j]
        x, y = shape.centroid.coords[0]
        a, b, u, v = shape.bounds
        size = max(u-a,v-b)
        z = city.site.blocks[j]['z']
        camera(496+i, bid, (x+shift[0]*size,y+shift[1]*size,z+rise*size),
               (x+angle*size,y,z+size*.084), 75,
               (reach*size,.085*size,-.15*size), (.07*size,.08*size,.02*size))

    used = set()
    def cut(address, district, form, span):
        p = cuts.get(address)
        if p is None or p.key != form or (p.width < span and form!='hook'):
            options = sorted([q for q in cuts.values() if (q.zone==district and q.key==form)
                              and q.address not in used], key=lambda q:(-q.width,abs(q.block-address//10)))
            if not options:
                options = sorted([q for q in cuts.values() if q.zone==district],
                                 key=lambda q:(q.key=='hook',-q.width,-q.depth))
            p = options[0]
        used.add(p.address)
        return p

    for j, (addr, zone, form, end, pos, side) in enumerate([
        (640,'east_foundry','hook',0,.31,.36), (470,'east_foundry','turn',1,1.2,-.48),
        (2230,'maritime_harbor','close',0,1.22,.34), (6890,'neon_underworld','close',0,.68,-.26),
        (430,'capitol_civic','turn',0,.34,.33), (1130,'east_foundry','turn',0,.58,.38),
        (7520,'hillside_oldtown','turn',1,1.17,.32), (4260,'midtown_residential','turn',0,.67,.26)
    ]):
        if not cuts:continue
        p = cut(addr,zone,form,25 if form=='turn' else 16)
        start = p.mouth(end).subframe(-pos, side, 180)
        x, y = start.xy(0,0)
        a, d = start.xy(10, .13)
        c, s = start.rotation
        camera(504+j, p.block, (x,y,p.z+1.732), (a,d,p.z+2.71), 82, (c*6.25,s*6.25,0),floor=p.z+.04)
    for j, (bid, idx) in enumerate(((729,0),(113,0),(689,0),(729,2))):
        group = [p for p in groups[bid] if p.kind=='garden']
        if not group:
            zone = city.site.blocks[city.site.by_id[bid]]['district']
            group = [p for p in city.plots if p.kind=='garden' and p.zone==zone]
        if not group:
            # A district can hand all of its old pocket gardens over to
            # the new street builder. Sample the closest remaining garden
            # in the original layer, never the site of a removed one.
            at = city.site.poly[city.site.by_id[bid]].centroid
            group = sorted((p for p in city.plots if p.kind=='garden'),
                           key=lambda p: (math.hypot(p.axis.x-at.x, p.axis.y-at.y), p.address))
        if not group:
            continue
        p = group[idx % len(group)]
        face = p.axis.subframe(0,0,90*(j%2))
        d = [p.width,p.depth][j%2]
        c, s = face.rotation
        camera(512+j,p.block,(*face.xy(-d*.5-1.37,.17),p.z+1.75),
               (*face.xy(0,0),p.z+2.6),85,(c*5.25,s*5.25,0.),floor=p.z+.04)
    options = [p for p in [*city.plots,*city.extra] if p.kind in ('court','workshop','booth','wing')]
    for j, (bid, key) in enumerate(((729,'cc41_cove_22'),(680,'nl41_broth'),
                                      (113,'cc41_forge_14'), (223,'nl41_garden'))):
        p = min((q for q in options if q.key==key),
                key=lambda q: (abs(q.block-bid),q.kind=='booth'), default=None)
        if p is None:
            continue
        info = (city.lib.nl if key in city.lib.nl else city.lib.arts)[key]
        choices = [r for r in info['routes'] if r['role'] not in ('arcade','passage')]
        r = (choices or info['routes'])[-1]['points']
        x, y, z, a = p.origin()
        axis = Axis(x,y,a)
        x0, y0, _ = r[0]
        x1, y1, _ = r[-1]
        c, s = axis.rotation
        run = min(y1-y0-.74, 3.9)
        camera(516+j,p.block,(*axis.xy(x0,y0+.07),z+1.682),
               (*axis.xy(x1,y1+1.),z+1.33),86,(-s*run,c*run,0),(-s*.69,c*.69,0),floor=p.z+.04)
    stairs = [q for q in city.extra if q.kind=='climb']
    if stairs:
        for j,(kind, level) in enumerate((('works','mouth'),('works','bridge'),('bath','stair'),('bath','room'))):
            hosts = [q for q in stairs if q.key=='sc42_'+kind]
            if not hosts:continue
            p = min(hosts,key=lambda q: abs(q.block-689) if kind=='bath' else abs(q.block-113))
            h = city.lib.arts[p.key]['bridge_z_m']
            sign = -1 if kind=='works' else 1
            x, y, z, a = p.origin()
            frame = Axis(x,y,a)
            if level=='mouth':
                origin,target = (-8.67,.42,1.705),(2.6,-.28,3.11)
                move, step = (6.2,0.,0.),(4.5,0.,.2)
            elif level=='bridge':
                origin,target = (.16,2.984*sign,h+1.648),(.04,-3.78*sign,h+1.425)
                move, step = (0.,-5.41*sign,0.),(.88,-.3*sign,-.03)
            elif level=='stair':
                origin,target = (-7.38,3.2*sign,1.721),(-.61,3.2*sign,h+1.013)
                move, step = (5.77,0.,(h-.04)*5.77/6.25),(2.82,-.54*sign,.52)
            else:
                origin,target = (.18,3.16*sign,h+1.691),(5.34,3.12*sign,h+1.298)
                move,step=(3.32,0.,0),(.3,0,.05)
            def loc(v):
                return (*frame.xy(*v[:2]),v[2]+z)
            def offset(v):
                i,t,k = loc(v)
                return (i-x,t-y,k-z)
            camera(520+j,p.block,loc(origin),loc(target),83,offset(move),offset(step),
                   floor=z+(h if level in ('bridge','room') else .04))

    def local(tag, bid, frame, z, eye, aim, fov, run, pan):
        def loc(q):
            return (*frame.xy(*q[:2]), z+q[2])
        def delta(q):
            x,y=frame.xy(*q[:2])
            return x-frame.x, y-frame.y, q[2]
        camera(tag, bid, loc(eye), loc(aim), fov, delta(run), delta(pan),
               floor=z+.04 if eye[2]<2. else -1.)

    z=city.site.blocks[city.site.by_id[CAPITOL]]['z']
    for tag,eye,aim,fov,run,pan in (
        (524,(-2.,-22.,1.72),(0,0,3.47),75.,(.52,6.1,0),(.2,.3,.75)),
        (525,(-9.2,-5.41,1.73),(.7,.71,3.54),90.,(3.12,-.07,0),(.2,.1,1.02)),
        (526,(14.31,-15.52,1.71),(13.24,2.,2.09),75.,(-.41,5.85,0.),(-1.,.3,.53)),
        (527,(-2.,-27.,18.),(0,0,2.1),83.,(7.,1.,2.),(.34,0,1.05)),
        (539,(34.,-48.,53.),(0,0,2.53),71.,(-16.,-3.,-9.),(0,.6,0))
    ):
        local(tag,CAPITOL,PLAZA,z,eye,aim,fov,run,pan)

    for j,(bid,short) in enumerate(((113,'crucible'),(223,'sound'),(CAPITOL,'orchard'))):
        hosts=[q for q in groups[bid] if q.key=='mb43_'+short]
        if not hosts:continue
        p,=hosts
        h=p.height
        local(532+j,bid,p.axis,p.z,(1.02,-5.01,1.74),(-4.75,.4,1.65),86,
              (-2.91,.31,0.),(-.45,1.12,.82))
        local(536+j,bid,p.axis,p.z,(h*.44,-h*.63,h*1.235),(0,0,h*.813),61,
              (h*-.25,-h*.09,h*-.18),(0,0,-1.9))

    for tag,bid,side in ((528,CAPITOL,0),(529,CAPITOL,1),(530,113,0),(531,689,1),(535,113,2)):
        terminals=[q for q in groups[bid] if q.key=='bazaar']
        if not terminals:continue
        p=max(terminals,key=lambda q:(q.width,q.depth,-q.address))
        if side==0:
            shot=((-p.width*.5-.39,.41,1.79),(1.56,-.66,2.13),86,(6.25,0,0),(3.25,.22,.32))
        elif side==1:
            shot=((.21,-p.depth*.5-1.11,1.73),(.23,.37,2.7),84,(-.35,5.56,0),(-2.31,4.73,-.38))
        else:
            shot=((.56*p.width,.79*p.depth,6.37),(1.07,1.9,2.28),73,
                  (-.19*p.width,.02*p.depth,3.83),(-2.1,.46,1.4))
        local(tag,bid,p.axis,p.z,*shot)
    return sorted(result,key=lambda r:r[0])
