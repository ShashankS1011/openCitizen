"""Bridge the tideway to Parliament and carry the walk up the monumental plinth."""
from __future__ import annotations

import math

if __package__:
    from .waterfront_mesh import Model
    from .port_cart import tug
    from .wayfinding import lettering
else:
    from waterfront_mesh import Model
    from port_cart import tug
    from wayfinding import lettering

# The ceremonial forecourt is integral to the 142 m Capitol building.
# Its two-metre first riser starts at local Y=-56 and world Y=287.28.
EDGE = ((7.65,261.38),(18.26,262.59),(36.,266.72),(53.17,270.24),
        (65.8,270.24),(75.,270.24),(162.,270.24),(173.98,272.3),(181.,283.),(188.1,289.22))
LEVEL = 3.682
BRIDGE = [70.42,270.30,LEVEL]


def schedule(geometry):
    chunk = next(c for c in geometry["chunks"] if c.get("markets"))
    chunk["capitol_walk"] = {"outline":EDGE,"height":LEVEL,"landing":BRIDGE}
    # The broad forecourt replaces this length of narrow parapet. The
    # southern curb coincides with the original ceremonial street edge.
    for block in geometry["chunks"]:
        for wall in block["quay_walls"]:
            x,y = wall["p0"][:2]
            if 7.<x<175. and 255.<y<297.:
                wall["widened"] = True


def _stairs(m,x,width,start,end,low,high,n):
    stride = (end-start)/n
    rise = (high-low)/n
    for i in range(n):
        z = low+rise*(i+1)
        y = start+(i+.5)*stride
        m.box(x,y,z-.46,width,stride+.004,.92,m.ivory,True)
        m.box(x,y-.5*stride+.054,z+.007,width-.16,.085,.014,m.gold)
        if i%3==1:
            m.box(x,y-.5*stride-.008,z-.053,width-.21,.017,.034,m.amber)
    for sign in (-1.,1.):
        a = x+sign*(.5*width+.496)
        m.beam((a,start-.07,low+.15),(a,end+.07,high+.15),1.02,m.pearl,.78,True)
        m.beam((a,start-.12,low+.55),(a,end+.12,high+.55),1.12,m.gold,.075)
        m.beam((a,start,low+.89),(a,end,high+.89),.077,m.gold,n=8)
        for i in range(7):
            y = start+(end-start)*i/6
            z = low+(high-low)*i/6
            m.drum(a,y,z+.7,.042,.042,.43,m.steel,8)
        for y,z in ((start,low),(end,high)):
            m.box(a,y,z+.39,1.16,1.,1.32,m.pearl,True,.14)
            m.box(a,y,z+1.05,1.21,1.06,.116,m.gold,cut=.16)
            m.drum(a,y,z+1.26,.33,.33,.38,m.amber)
            m.drum(a,y,z+1.5,.38,.38,.108,m.steel)


def _quay_segment(m,a,b,level):
    x,y = a
    u,v = b
    # Front wall extends into the water. Deck markup stops before the
    # existing two lane boulevard behind the civic stair.
    low = -10.
    cap = [(x,y,level),(u,v,level),(u,291.12,level),(x,291.12,level)]
    m.face(cap,m.pearl,True)
    m.band([(p,q,low) for p,q,h in cap],cap,m.stone,True)
    if 66.<(x+u)*.5<75.:
        return
    length = math.dist(a,b)
    yaw = math.degrees(math.atan2(v-y,u-x))
    q = m.moved(x,y,level,yaw)
    q.box(length*.5,0.,-.31,length+.03,.54,.91,q.slate,True)
    q.box(length*.5,-.29,-.45,length,.06,.127,q.gold)
    q.box(length*.5,-.301,-.565,length,.089,.076,q.amber)
    q.box(length*.5,.04,.425,length,.205,.93,q.steel,True)
    q.box(length*.5,.04,.91,length,.29,.12,q.gold)
    count = max(1,round(length/4.))
    for i in range(count):
        p = length*(i+.5)/count
        q.box(p,.04,.55,.46,.47,1.14,q.ivory,True,.068)
        q.box(p,.04,1.14,.5,.53,.083,q.gold,cut=.08)
        q.box(p,.04,1.238,.335,.355,.125,q.amber,cut=.05)
        q.box(p,-.13,-2.51,.58,.91,5.,q.stone,True,.095)
        for h in (-.7,-1.12,-2.52):
            q.box(p,-.24,h,.72,.84,.14,q.steel)
    # A longitudinal drain at the protected edge.
    q.box(length*.5,1.52,.008,length,.33,.016,q.steel)
    for i in range(int(length*1.4)):
        q.box((i+.5)/1.4,1.52,.021,.063,.356,.017,q.titanium)


def _ensign(m,x,y,z):
    # A cloth field furled around the side clips. The double-sided
    # astrolabe motif stays legible from both stairs and from the pier.
    def point(u,v,off=0.):
        wave = math.sin(u*5.6-.39*v)
        return (x+u,y+.172*wave*u+.049*math.sin(3.1*v)+off,z+v-.119*u+.057*wave)
    for i in range(9):
        for j in range(14):
            a,b = 1.98*i/9,1.98*(i+1)/9
            c,d = 4.76*j/14,4.76*(j+1)/14
            plate = (point(a,c),point(b,c),point(b,d),point(a,d))
            mat = m.gold if j in (0,13) else (m.teal if i!=8 else m.slate)
            m.face(plate,mat)
            m.face(plate[::-1],mat)
    for j in range(18):
        def arc(i,r):
            a = math.tau*i/18.
            return point(.989+r*math.cos(a),2.47+r*math.sin(a))
        m.beam(arc(j,.67),arc(j+1,.67),.069,m.gold)
        a,b = math.tau*j/18.,math.tau*(j+1)/18.
        def ellipse(a):
            return point(.989+.78*math.cos(a),2.47+.243*math.sin(a)+.37*math.cos(a))
        m.beam(ellipse(a),ellipse(b),.062,m.ivory)
    m.beam(point(.989,1.19),point(.989,3.76),.067,m.gold)
    m.drum(*point(.989,2.47),.192,.19,.316,m.gold,10)


def capitol_walk(mesh,slots,data,tile):
    m = Model(mesh,slots,lambda x,y,z:(x-tile[0],y-tile[1],z-tile[2]))
    level = data["height"]
    for a,b in zip(data["outline"],data["outline"][1:]):
        _quay_segment(m,a,b,level)
    # Two clear flights up to the pools and the orrery. These are distinct
    # from the stairs between the raised streets elsewhere in the district.
    for x,w,end in ((32.32,18.2,5.712),(75.4,12.6,5.52)):
        _stairs(m,x,w,279.53,287.52,level,end,12)
    # Side medallions set into the pavement flank an unobstructed procession.
    for x in (16.,48.3,61.,91.):
        m.ring(x,278.8,level+.013,1.91,1.91,.067,.02,m.gold,32)
        m.ring(x,278.8,level+.017,1.78,1.78,.25,.011,m.slate,32)
        m.ring(x,278.8,level+.021,1.36,1.36,.076,.013,m.gold,32)
    for x in (13.,23.22,41.42,51.65,69.1,81.7,96.):
        a = 272.22 if x>43. else 269.57
        m.box(x,(a+279.6)*.5,level+.012,.18,279.6-a,.018,m.gold)
    for x in (14.23,50.6,94.44):
        # Edge plinths support shade trees and low bronze seats. The
        # round light on the base is visible on approach from both piers.
        for y in (282.,285.2):
            m.drum(x,y,level+.38,1.42,1.42,.8,m.ivory,20,True)
            m.drum(x,y,level+.483,1.883,1.883,.202,m.wood,24,True)
            m.ring(x,y,level+.281,1.445,1.445,.1,.062,m.amber)
            m.drum(x,y,level+.782,1.475,1.475,.102,m.gold)
            m.drum(x,y,level+.837,1.337,1.337,.093,m.soil)
    for x in (19.62,45.02,65.2,85.6):
        m.box(x,285.3,level+.55,1.12,1.12,1.58,m.steel,True,.17)
        m.box(x,285.3,level+1.35,1.17,1.17,.14,m.gold,cut=.185)
        m.drum(x,285.3,level+5.61,.142,.142,8.61,m.gold,12)
        m.drum(x,285.3,level+9.89,.202,.202,.41,m.amber,12)
        _ensign(m,x,285.3,level+4.79)
        for h in (4.83,6.28,8.17,9.35):
            m.drum(x,285.3,level+h,.21,.21,.098,m.slate,12)
    for x,y,angle in ((116.4,280.72,184.),(161.49,281.98,-6.)):
        tug(m.moved(x,y,level,angle))
    # The return route from the Crown side arcade meets the first landing.
    m.box(54.76,281.1,level+.92,5.22,.81,1.94,m.steel,True,.24)
    m.box(54.76,281.1,level+1.91,5.32,.91,.083,m.gold,cut=.26)
    lettering(mesh,lambda u,v:m.pt(54.76+u,280.67,level+1.23+v),"PARLIAMENT",4.69,.513,m.ivory)
    lettering(mesh,lambda u,v:m.pt(54.76+u,280.67,level+.65+v),"CIVIC STEPS",3.03,.27,m.amber)
