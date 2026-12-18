"""The bay skyline. Buildings share a podium footprint with the planned lot.

Every appearance is an instance, including the high-detail cornices, canopy
supports, shadowed galleries and vertical fins. Collision follows the primary
shell, with an open colonnade at pavement level. Wall modules use opaque
photovoltaic spandrels so the Nanite kit does not require glass draw calls.
"""
from __future__ import annotations

import math
from random import Random

if __package__:
    from .waterfront_mesh import Model, oval, rect
    from .wayfinding import lettering
else:
    from waterfront_mesh import Model, oval, rect
    from wayfinding import lettering


KIT = "meridian_next_ground_kit"
SLIM = "mc6_cornice_pilaster_slim_145m"
BLADE = "mc6_airfoil_blade_310m"
# Top elevations include rooftop aerials. Deep foundations meet the
# lowest street of a terraced parcel without extra runtime support meshes.
PLANS = {
    "consulate": (42.,44.,143.), "laguna": (42.,44.,103.),
    "mistral": (42.,44.,162.), "solarium": (42.,44.,82.),
    "confluence": (42.,44.,126.), "observatory": (42.,44.,154.),
    "gatehouse": (85.,41.,263.), "aerostat": (85.,41.,226.),
}
NAMES = {
    "consulate":"CONSULATE", "laguna":"LAGUNA HOUSE", "mistral":"MISTRAL",
    "solarium":"SOLARIUM", "confluence":"CONFLUENCE", "observatory":"LUMEN",
    "gatehouse":"THE GATES", "aerostat":"SKY COURT",
}


def part(style):
    return "meridian_next_tower_"+style


def object_path(pid):
    return f"/Game/Art/Modular/{KIT}/SM_{pid}.SM_{pid}"


def _corners(kind,x,y,z,w,d,corner):
    if kind=="ellipse":
        return oval(x,y,z,w*.5,d*.5,24,power=.76)
    if kind=="capsule":
        return rect(x,y,z,w,d,corner,4)
    return rect(x,y,z,w,d,corner)


def _wall(m,lower,upper,tier,seed,mat):
    """Recessed window bays with their own opaque reveals and light catches."""
    rng = Random(seed)
    for k in range(len(lower)):
        a,b,c,d = lower[k-1],lower[k],upper[k],upper[k-1]
        span = math.dist(a,b)
        n = max(1,round(span/3.06))
        dx = (b[1]-a[1])/span
        dy = (a[0]-b[0])/span
        def panel(s,t,depth):
            return ((a[0]+(b[0]-a[0])*s)*(1.-t)+(d[0]+(c[0]-d[0])*s)*t+dx*depth,
                    (a[1]+(b[1]-a[1])*s)*(1.-t)+(d[1]+(c[1]-d[1])*s)*t+dy*depth,
                    a[2]+(d[2]-a[2])*t)
        def quad(left,right,low,high,out,slot):
            m.face((panel(left,low,out),panel(right,low,out),panel(right,high,out),panel(left,high,out)),slot)

        # A continuous flash above the upper window seal catches the sun.
        quad(.005,.995,.821,.852,.033,mat)
        occupied = rng.random()<.52
        for i in range(n):
            gap = min(.16/n,.082/span)
            s,t = i/n+gap,(i+1)/n-gap
            lit = occupied and rng.random()<.31
            tint = m.slate if rng.random()<.22 else m.ink
            if tier%9==0:
                tint = m.dark
            quad(s,t,.19,.808,.019,tint)
            if lit:
                # Short strips behind the transom, not an entire glowing wall.
                quad(s+.06/n,t-.06/n,.71,.767,.054,m.window)
                if rng.random()<.3:
                    quad(s+.14/n,t-.14/n,.212,.243,.054,m.amber)
            if span>4.:
                quad(s-gap,s,.163,.876,.091,mat)
                # Return the seam in depth where it meets the recessed pane.
                m.face((panel(s,.163,.091),panel(s,.163,0.),
                        panel(s,.876,0.),panel(s,.876,.091)),m.steel)
            if tier%8==0:
                quad(s,t,.396,.422,.041,m.titanium)


def stack(m,z,n,shape,kind,primary,trim,seed,*,height=3.85,ledge=.32,period=5,fins=0):
    """Stack occupied storeys with real undercuts between successive eaves."""
    def section(t,extra=0.):
        cx,cy,w,d,r = shape(t)
        return _corners(kind,cx,cy,z+t*n*height,w+extra*2.,d+extra*2.,r+extra)
    first = section(0.)
    m.face(first[::-1],m.dark,True)
    for level in range(n):
        a,b = level/n,(level+1)/n
        lower,upper = section(a),section(b)
        m.band(lower,upper,m.dark,True)
        _wall(m,lower,upper,level,seed+level,trim)
        broad = ((level+seed)%period==0 or level in (0,n-1))
        rim = ledge*(2.22 if broad else 1.)
        t = a+(.155 if broad else .069)/n
        out0,out1 = section(a,rim),section(t,rim)
        m.band(lower,out0,m.steel)
        m.band(out0,out1,primary if broad or period<=3 else trim)
        m.band(out1,section(t),m.slate)
        if broad:
            m.band(section(a+.052/n,rim+.018),section(a+.077/n,rim+.018),trim)
        if fins:
            for i,(u,v) in enumerate(zip(lower,upper)):
                if i%fins:
                    continue
                x,y,*_ = shape(a)
                length = math.hypot(u[0]-x,u[1]-y)
                p = (u[0]-x)/length
                q = (u[1]-y)/length
                def corner(r,dist,w):
                    return (r[0]+p*dist-w*q,r[1]+q*dist+w*p,r[2])
                base = [corner(u,f,w) for f,w in ((-.3,-.32),(1.03,-.25),(1.03,.25),(-.3,.32))]
                cap = [corner(v,f,w) for f,w in ((-.3,-.32),(1.03,-.25),(1.03,.25),(-.3,.32))]
                m.band(base,cap,primary)
                if level==n-1:
                    m.face(cap,trim)
    m.face(upper,primary,True)
    return z+n*height


def _podium(m,w,d,style,mat,accent):
    # A shaded pedestrian gallery around the narrower enclosed core. The
    # foundation, piers and canopy all have the same physical footprint.
    m.box(0.,0.,-6.93,w,d,14.,m.stone,True,2.15)
    m.box(0.,0.,3.8,w-7.65,d-7.65,7.63,m.ink,True,1.89)
    for j in range(4):
        span,deep = (w,d) if j%2==0 else (d,w)
        f = m.moved(0.,0.,0.,j*90.)
        front = -.5*deep
        count = 2*int(span/13.)+1
        for i in range(count+1):
            x = (i/count-.5)*(span-5.)
            # Cast stone supports with a bronze shoe and a dark side rebate.
            f.box(x,front+.97,3.548,.88,1.45,7.13,mat,True,.114)
            f.box(x,front+.97,.37,1.34,1.72,.69,f.slate,True,.169)
            f.box(x,front+.97,.796,1.38,1.78,.16,accent,cut=.163)
            f.box(x,front+.22,3.29,.148,.14,4.58,accent)
            f.box(x,front+.145,3.4,.062,.045,2.77,f.amber)
            f.box(x,front+1.49,6.91,1.48,2.66,.59,f.slate,cut=.17)
        for i in range(count):
            x = ((i+.5)/count-.5)*(span-5.)
            length = (span-5.)/count
            f.box(x,front+2.43,6.99,length-.92,.31,.22,f.window)
        for k in range(round(span-10.)//2):
            x = (k+.5-round(span-10.)//4)*2.
            if abs(x)<span*.5-6.35:
                f.box(x,front+3.78,3.43,.095,.23,6.79,f.titanium)
        f.box(0.,front+2.42,5.04,min(15.,span*.62),1.74,.43,f.slate,cut=.18)
        f.box(0.,front+1.535,4.955,12.5,.068,.106,f.cyan if style in ("mistral","aerostat") else f.amber)
        for x in (-2.6,2.6):
            f.box(x,front+3.68,2.17,.32,.45,4.34,accent)
        f.box(0.,front+3.655,4.16,5.42,.426,.32,accent)
        if j%2==0:
            f.box(0.,front+3.66,5.97,14.75,.49,1.55,f.slate)
            lettering(f.mesh,lambda x,h:f.pt(x,front+3.38,5.97+h),NAMES[style],11.2,.91,f.ivory)
    m.box(0.,0.,7.62,w+.64,d+.64,1.04,mat,True,2.75)
    m.box(0.,0.,7.32,w+.81,d+.81,.19,accent,cut=2.81)
    m.box(0.,0.,8.12,w+.23,d+.23,.13,m.steel,cut=2.66)


def _spire(m,x,y,z,h):
    m.drum(x,y,z+h*.15,.41,.41,h*.31,m.steel,10)
    m.drum(x,y,z+h*.59,.149,.149,h*.82,m.titanium,8)
    for t in (.33,.38,.81):
        m.drum(x,y,z+h*t,.27,.27,.29,m.pearl,10)
    m.drum(x,y,z+h,.23,.23,.35,m.beacon,10)


def _roof(m,x,y,z,w,d,mat):
    m.box(x,y,z+.22,w,d,.44,m.slate,True,1.72)
    m.box(x,y,z+.493,w+.18,d+.18,.11,mat,cut=1.75)
    m.box(x,y,z+1.42,.51*w,.51*d,2.24,m.steel,True,.87)
    for i in (-1.,1.):
        m.drum(x+i*w*.13,y,z+2.68,1.45,1.45,.39,m.dark,12)
        m.ring(x+i*w*.13,y,z+2.9,1.54,1.54,.18,.21,m.titanium,12)
    for side in (-1.,1.):
        for i in range(4):
            m.box(x+(i-1.5)*.135*w,y+side*d*.38,z+.925,.125*w,2.4,.68,m.ink,cut=.15)


def _skybridge(m,x,y,z,span,w):
    m.box(x,y,z,span,w,4.93,m.ink,True,.71)
    for dz in (-2.54,2.51):
        m.box(x,y,z+dz,span,w+.67,.55,m.ivory,cut=.64)
        m.box(x,y,z+dz-.36,span,w+.53,.09,m.cyan)
    count = math.ceil(span/2.66)
    for sign in (-1.,1.):
        for i in range(count):
            a,b = x-span*.5+span*i/count,x-span*.5+span*(i+1)/count
            r = 1.-2.*(i%2)
            m.beam((a,y+sign*w*.51,z+2.35*r),(b,y+sign*w*.51,z-2.35*r),.27,m.gold)


def make_tower(mesh,slots,style):
    # The airfoil lot is asymmetric, spanning -32 to +44.965 m.
    # Preserve that offset and the setbacks used in the packing pass.
    w,d,top = PLANS[style]
    m = Model(mesh,slots, (lambda x,y,z:(6.+.868*x,y,z)) if w>50. else None)
    z = 8.15
    pale = style not in ("mistral","gatehouse","confluence")
    trim = m.gold if pale else m.titanium
    stone = m.ivory if pale else m.teal
    _podium(m,w-1.68,d-1.98,style,stone,trim)
    if style=="consulate":
        for i,(count,width,depth,y) in enumerate(((9,36.,39.,0.),(10,30.,34.,1.5),(8,23.,26.,3.),(5,15.,20.,5.))):
            z = stack(m,z,count,lambda t:(0.,y,width,depth,3.3),"cut",m.ivory,m.gold,
                      125+i*17,height=3.73,ledge=.52,period=4,fins=1)
            _roof(m,0.,y,z,width-.18,depth-.18,m.gold)
        for i in range(7):
            m.box(0.,5.,z+.72+1.12*i,13.-1.28*i,18.-1.7*i,1.24,m.pearl,True,.96)
            m.box(0.,5.,z+1.29+1.12*i,13.32-1.28*i,18.32-1.7*i,.154,m.gold,cut=1.15)
        _spire(m,0.,5.,z+7.82,top-z-7.82)
    elif style=="laguna":
        def form(t):
            return (2.42*math.sin(6.3*t),2.63*math.cos(6.3*t),31.-2.*t,32.-6.*t,1.)
        z = stack(m,z,21,form,"ellipse",m.pearl,m.titanium,493,ledge=.93,period=3)
        m.drum(.04,2.56,z+.31,15.,13.8,.78,m.ivory,32,True)
        cupola(m,.04,2.56,z+.63,10.,9.,9.66)
        for i in range(10):
            a = math.tau*i/10
            m.drum(.04+13.2*math.cos(a),2.56+11.6*math.sin(a),z+1.24,.48,.48,1.78,m.gold)
    elif style=="mistral":
        def spine(t):
            return (0.,1.17*t,35.2-11.*t,37.48-7.*t,6.75)
        z = stack(m,z,33,spine,"cut",m.slate,m.titanium,311,height=4.025,ledge=.43,period=7,fins=2)
        _roof(m,0.,1.18,z,24.,30.,m.titanium)
        for x in (-1.,1.):
            for k in range(3):
                u = x*(5.54+1.16*k)
                end = z+8.+k*3.+x*1.65
                m.beam((u,-17.96+.65*k,8.),(u,-13.+.65*k,end),.68,m.teal,2.)
                m.beam((u,-19.04+.65*k,8.),(u,-14.09+.65*k,end),.121,m.cyan)
                m.box(u,-13.+.65*k,end+.15,.74,2.14,.41,m.titanium)
        _spire(m,-3.,2.,z+2.48,top-z-2.48)
    elif style=="solarium":
        for i,n in enumerate((6,5,4)):
            width,depth = 35.6-5.55*i,36.-4.8*i
            z = stack(m,z,n,lambda t:(1.96*i,1.5*i,width,depth,5.4),"capsule",
                      m.pearl,m.gold,51+i*11,height=3.72,ledge=.98,period=2)
        m.box(3.92,3.,z+.16,26.,28.2,.58,m.ivory,True,4.15,4)
        cupola(m,3.92,3.,z+.37,10.,10.,15.45)
    elif style in ("confluence","gatehouse"):
        tall = style=="gatehouse"
        gap = 24. if tall else 10.22
        depth = 34. if tall else 21.6
        width = 29.5 if tall else 15.37
        for j,sign in enumerate((-1.,1.)):
            def form(t):
                return (sign*(gap+(2.5*t if tall else -.22)), (0. if tall else 5.8*sign),
                        width*(1.-t*.24), depth*(1.-t*.24), 3.1)
            floors = ((56,44) if tall else (24,18))[j]
            ht = 4.13 if tall else 4.32
            end = stack(m,z,floors,form,"cut",m.pearl if j else m.teal,
                        m.steel if j else m.gold,330+j*34,height=ht,ledge=.55,period=6,fins=2)
            x,y,u,v,_ = form(1.)
            _roof(m,x,y,end,u,v,m.gold)
            _spire(m,x,y,end+2.55,top-end-2.55 if not j else 12.)
        for height in ((36.,103.,152.,177.) if tall else (41.,79.)):
            _skybridge(m,0.,0.,height,29.9 if tall else 9.2,9.15 if tall else 5.8)
    elif style=="observatory":
        z = stack(m,z,25,lambda t:(0.,0.,32.1-6.1*t,35.-5.*t,6.),"ellipse",
                  m.ivory,m.steel,931,height=4.,ledge=.76,period=4,fins=3)
        m.loft([oval(0.,0.,z+h,r,r,24) for h,r in ((0.,12.6),(5.,18.1),(10.,18.4),(12.,13.6))],
               m.ink,True)
        for h,r,mat in ((5.2,18.4,m.gold),(5.75,18.4,m.amber),(9.7,18.62,m.gold)):
            m.ring(0.,0.,z+h,r,r,.91,.48,mat)
        cupola(m,0.,0.,z+11.8,13.1,13.1,14.64)
        _spire(m,0.,0.,z+26.4,top-z-26.4)
    elif style=="aerostat":
        def wing(t):
            return (2.1*math.sin(math.pi*t),1.,73.-42.*t,32.-13.*t,5.)
        z = stack(m,z,48,wing,"capsule",m.pearl,m.slate,750,height=4.18,ledge=.76,period=6,fins=4)
        _roof(m,0.,1.,z,31.,19.,m.gold)
        for sign in (-1.,1.):
            for j in range(3):
                m.beam((sign*(37.+.95*j),-4.+4.*j,8.),
                       (sign*(12.8+.95*j),-3.+3.*j,z+12.-j*2.),.71,m.gold,2.8)
            _spire(m,sign*5.,.2,z+2.,top-z-4.-sign*2.)
    else:
        raise KeyError(style)


def cupola(m,x,y,z,rx,ry,h,n=24):
    def ring(i,rise=0.):
        theta = i*math.pi*.5/8.
        u = max(.063,math.cos(theta))
        return oval(x,y,z+h*math.sin(theta)+rise,rx*u,ry*u,n)
    m.drum(x,y,z+.1,rx+.362,ry+.362,.53,m.gold,n,True)
    for i in range(1,9):
        a,b = ring(i-1),ring(i)
        m.band(a,b,m.ink,True)
        for j in range(0,n,2):
            m.beam(a[j],b[j],.193,m.gold,n=6)
        if i in (1,3,6):
            m.ring(x,y,b[0][2],b[0][0]-x+.092,ry*(b[0][0]-x)/rx+.092,.27,.17,m.gold,n)
    m.drum(x,y,z+h+.187,.884,.884,.46,m.gold)
    m.drum(x,y,z+h+.67,.394,.394,.74,m.amber)


def fit_skyline(site):
    """Give high-frequency repeated lots distinct silhouettes near the bay."""
    kinds = site["block_part_ids"]
    index = {}
    assignments = []
    for style in PLANS:
        index[style] = len(kinds)
        kinds.append(part(style))
        site["blocks"].append(object_path(part(style)))
    previous = []
    rng = Random(9118)
    for i,row in enumerate(site["instances"]):
        pid = kinds[row[0]]
        if pid not in (SLIM,BLADE):
            continue
        x,y = row[2:4]
        core = abs(x-142.)<1400 and y<1170.
        if not core and rng.random()<.46:
            continue
        if core and rng.random() < (.14 if pid==SLIM else .36):
            continue
        styles = (list(PLANS)[:6] if pid==SLIM else list(PLANS)[6:])
        # Setbacks, linked towers, vertical fins and the old shapes should
        # interrupt one another when looking down a long waterfront avenue.
        def score(style):
            neighbor = min((math.hypot(a-x,b-y) for a,b,name in previous if name==style),default=1850.)
            return min(neighbor,900.)+rng.uniform(0.,144.)
        pick = max(styles,key=score)
        if pid==SLIM and math.dist((x,y),(267.4,440.67))<.25:
            pick = "solarium"
        previous.append((x,y,pick))
        assignments.append([i,pid,part(pick)])
        row[0] = index[pick]
    site["skyline"] = {"lots":assignments,"designs":[part(key) for key in PLANS]}
    site["counts"]["unique_blocks"] = len(kinds)
    site["counts"]["unique_building_parts_used"] += len(PLANS)
