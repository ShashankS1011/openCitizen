"""Additional airframe and flight deck for the Tessel Wyvern.

Run after build_wyvern_refit. The wing and drive assembly wraps the
original outline, preserving its wing joints, moving spoilers and lifts.
All coordinates are metres, X forward and positive Y to port in GLB.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from . import wyvern_bridge as deck
    from .build_wyvern_refit import PALETTE, X, Y, Z, _latch, _wing, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    import wyvern_panelwork as pw
    import wyvern_bridge as deck
    from build_wyvern_refit import PALETTE, X, Y, Z, _latch, _wing, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "SourceAssets/generated/ships_v7/wyvern_aero"
# Reuse one pivoted half of the exhaust on all four hinges.
PIVOT = (-9.977, 4.05, 1.513)
BEARING_M = .658
MAX_ANGLE_DEG = 13.


def _patch(m, surface, u, v, paint, normal):
    """Cut a gridded patch following an arbitrarily curved skin."""
    for y, yy in zip(v,v[1:]):
        for x, xx in zip(u,u[1:]):
            m.face([surface(x,y),surface(xx,y),surface(xx,yy),surface(x,yy)],paint,normal)


def _sweep(m, section, knots, paints):
    """Closed ring loft with different bands of paint along the sweep."""
    for i,(a,b) in enumerate(zip(knots,knots[1:])):
        m.loft([section(a),section(b)],paints[i],cap=False)
    for t,near in ((knots[0],knots[1]),(knots[-1],knots[-2])):
        cap=section(t)
        m.face(cap,paints[0 if t==knots[0] else -1],np.mean(cap,axis=0)-np.mean(section(near),axis=0))


def _edge(m, s):
    """Segmented leading edge with swept mid-chord, polished seam and skid."""
    # Fit over the outer half-span of the original wing. Rising over the
    # front 6% leaves the fuel cap and replacement skin visible aft of it.
    stations = (4.73,5.04,5.38,5.87,6.27,6.73,7.18,7.45,7.9,8.4,8.87,9.27,9.67,10.09,10.39)
    overhang = (.97,.93,.79,.589,.464,.361,.287,.252,.226,.218,.219,.237,.286,.331,.31)
    radius = (.424,.421,.389,.353,.316,.299,.276,.268,.253,.232,.209,.185,.166,.155,.157)
    def shape(y):
        f,b,mid,th=_wing(y)
        bend=np.interp(y,stations,overhang)
        h=np.interp(y,stations,radius)
        front=np.array((f+bend,s*y,mid))
        # x from leading edge, upper and lower z from the chord plane.
        length=bend+.064*(f-b)
        return front,h,length,th
    # Half of a cambered section. The reverse half wraps the belly into
    # the spar. Broad changes in radius give several different glints.
    profile=((.0,0.),(.009,.179),(.032,.329),(.081,.493),(.16,.655),(.286,.812),
             (.457,.942),(.609,.986),(.771,.99),(.914,.96),(1.,.91))
    def point(y,u,v):
        p,h,length,th=shape(y)
        cap=th*.49+.046
        flat=max(0.,(u-.41)/.59)
        half=h*(1.-flat)+cap*flat
        reach=length*u if v>=0. else length*u*(1.+.81*u)
        return p-X*reach+Z*half*v
    def section(y):
        return np.array([point(y,u,v) for u,v in profile]+
                        [point(y,u,-v) for u,v in reversed(profile[1:])])
    def skin(y,u,v,depth):
        n=norm((.34,.33*s,v))
        return point(y,u,v)+n*depth
    _sweep(m,section,stations,["Keel"]*(len(stations)-1))
    # Removable swept covers. Metal at the tip and root and a cooler
    # mid-span. Each plate has an independent row of captive screws.
    spans=(4.753,5.226,6.209,7.34,8.314,9.293,10.298)
    for i,(start,end) in enumerate(zip(spans,spans[1:])):
        near=start+.019
        far=end-.022
        knots=[near,*[t for t in stations if near+.001<t<far-.001],far]
        coat=("Carbon","Slate","Keel","Slate","Keel","Copper")[i]
        def armoured(y):
            outer=[skin(y,u,v,.018) for u,v in profile[1:-1]]
            inner=[skin(y,u,v,-.015) for u,v in reversed(profile[1:-1])]
            return np.vstack((outer,inner))
        # Rims follow the arched profile, with the seam faces capped in
        # strips so that the concave underside never fills in.
        m.loft([armoured(y) for y in knots],coat,cap=False)
        for y,axis in ((near,-s*Y),(far,s*Y)):
            loop=armoured(y)
            for n in range(len(profile)-3):
                m.face([loop[n],loop[n+1],loop[-2-n],loop[-1-n]],"Steel",axis)
        def band(y,v):
            return skin(y,v,np.interp(v,*zip(*profile)),.023)
        _patch(m,band,knots,(.081,.16,.19),"Steel",X+s*Y+Z)
        if i in (1,3,4):
            _patch(m,band,knots,(.771,.814),"Wave" if i==1 else "Carbon",Z)
        for y in (near+.091,far-.091):
            centre=band(y,.771)
            normal=norm(np.cross(band(y+.01,.771)-centre,band(y,.781)-centre)*s)
            m.keeper(centre,normal,.021 if y<7.4 else .017,"Steel")
        # A dark seam along the lower fairing and a machined wear strip.
        for a,b in zip(knots,knots[1:]):
            m.beam(skin(a,.081,-.493,.001),skin(b,.081,-.493,.001),.094,.03,"Carbon",cut=.01)
            m.beam(skin(a,.16,-.655,.008),skin(b,.16,-.655,.008),.047,.021,"Bronze",cut=.006)
    # Blade root bridge. Offset corners let the curved spar key into
    # the twin nacelle instead of ending in a blunt butt joint.
    for f in (-1.,1.):
        def gasket(u):
            return point(4.82+.465*u,.263+.386*u,f*(.814+.201*u))
        m.beam(gasket(0),gasket(1),.186,.096,"Keel",cut=.025)
        m.beam(gasket(.13)+Z*.053*f,gasket(.93)+Z*.053*f,.089,.034,"Copper",cut=.014)


# Outer plate profile in a plane along the local chord. It gives both tips
# a blunt leading radius, a crown over the spar and a thin trailing edge.
FOIL = ((0.,.0),(.007,.19),(.021,.39),(.053,.662),(.112,.846),(.214,.958),
        (.353,1.),(.548,.961),(.715,.817),(.878,.598),(.969,.336),(1.,.108))


def _winglet(m, s, upper):
    """Replace the silhouette of the flat split blades with a forked scimitar."""
    # Each series contains the original edge, hiding the old blade and
    # leaving no sliver exposed in rear-quarter and overhead views.
    side=s*Y
    if upper:
        rows=((.82,10.617,-3.481,-7.406,.192),
              (.977,10.746,-3.57,-7.535,.19),
              (1.29,10.887,-3.856,-7.762,.127),
              (1.564,10.989,-4.141,-8.021,.086),
              (1.77,11.037,-4.471,-8.264,.065),
              (1.90,11.067,-4.79,-8.426,.043),
              (1.926,11.07,-4.878,-8.461,.029))
        dim=1.
        finish="Wave"
    else:
        rows=((.852,10.341,-3.148,-7.12,.205),
              (.691,10.459,-3.241,-7.244,.168),
              (.476,10.622,-3.46,-7.39,.132),
              (.261,10.761,-3.734,-7.543,.108),
              (.127,10.85,-4.144,-7.627,.061),
              (.091,10.87,-4.41,-7.65,.033))
        dim=-1.
        finish="Slate"
    props=np.array(rows)
    low,high=rows[0][0],rows[-1][0]
    values=(props[:,0]-low)/(high-low)
    def point(u,t,d=0.,face=1.):
        z,span,front,back,width=(np.interp(t,values,c) for c in props.T)
        profile=np.interp(u,*zip(*FOIL))
        return np.array((front+u*(back-front),s*(span+face*(width*profile+d)),z))
    def foil(t):
        return [point(u,t) for u,_ in FOIL]+[point(u,t,face=-1.) for u,_ in reversed(FOIL[1:])]
    _sweep(m,foil,values,["Keel"]*(len(values)-1))
    def strip(t0,t1,u0,u1,d,paint,face=1.):
        grid_u=[u0,*[x for x,_ in FOIL if u0+.001<x<u1-.001],u1]
        grid_t=[t0,*[a for a in values if t0+.001<a<t1-.001],t1]
        _patch(m,lambda u,t:point(u,t,d,face),grid_u,grid_t,paint,side*face)
    for face in (-1.,1.):
        strip(.0,.966,.007,.071,.006,"Steel",face)
        strip(.071,.957,.071,.124,.005,"Seal",face)
        strip(.41 if upper else .119,.926,.124,.20,.006,"Copper" if upper else "Keel",face)
        strip(.415 if upper else .183,.891,.209,.70,.007,finish,face)
        strip(.432 if upper else .173,.9,.709,.948,.005,"Carbon",face)
        strip(.112,.936,.956,.999,.005,"Steel",face)
        strip(.917,.989,.114,.859,.01,"Copper" if upper else "Steel",face)
        if upper:
            strip(.428,.875,.243,.263,.012,"Ceramic",face)
            strip(.624,.715,.286,.563,.011,"Keel",face)
        else:
            strip(.219,.848,.521,.549,.012,"Carbon",face)
    # The vents and shear keys follow the normal of the curved skin.
    def at(u,t):
        p=point(u,t,.01)
        leading=norm(point(u-.01,t,.01)-p)
        normal=norm(np.cross(point(u,t+.01,.01)-p,leading))*(s*dim)
        return p,normal,leading
    for t in ((.49,.82) if upper else (.283,.793)):
        for u in (.157,.337,.604,.86):
            p,n,_=at(u,t)
            m.keeper(p,n,.022 if u==.157 else .017)
    if upper:
        for i in range(6):
            u=.733+i*.029
            p,n,tangent=at(u,.661-.011*i)
            up=norm(np.cross(tangent,n)*s)
            line=norm(up-tangent*.46)
            across=np.cross(line,n)
            R=np.array((across,line,n))
            m.box(p+n*.004,(.079,.259,.041),"Seal",.021,.009,R)
            m.box(p+n*.019+across*.016,(.03,.233,.043),"Steel",.011,.007,R)
        # Port and starboard yard labels use the same bridge stencil as
        # the service hatch. On this strip they face away from the hull.
        p,n,q=at(.422,.665)
        up=norm(np.cross(q,n)*s)
        p+=n*.017
        pw.port(m,p-n*.004,-q*s,up,.052)
        pw.port(m,p-.31*q-n*.004,-q*s,up,.036)
    else:
        for i in range(4):
            p,n,q=at(.762+.047*i,.542+i*.035)
            up=norm(np.cross(q,n)*s)
            m.beam(p-up*.112,p+up*.109,.041,.054,"Seal",n,.013)
            m.beam(p-up*.088+n*.022,p+up*.088+n*.022,.034,.019,"Bronze",n,.006)
    # Skin folds over the far tip and exposes a small ceramic rubbing pad.
    for sign in (1.,-1.):
        for u1,u2 in ((.183,.259),(.693,.834)):
            a,b=point(u1,.993,.0,sign),point(u2,.993,.0,sign)
            m.beam(a,b,.073,.029,"Keel",cut=.011)


def _position_lamp(m, s):
    """Flush optical slit, serviceable side cheek and trailing cooling rake."""
    lamp = "Port" if s>0. else "Stbd"
    axis = s*Y
    def section(x,y,z,w,h):
        return ring((x,s*y,z),Y,Z,w,h,min(w,h)*.32)
    sections=(
        (-3.151,10.346,.824,.104,.121),
        (-3.325,10.456,.863,.267,.232),
        (-3.67,10.682,.934,.449,.366),
        (-4.27,10.762,1.016,.559,.473),
        (-5.10,10.79,1.062,.57,.532),
        (-6.61,10.818,1.081,.536,.49),
        (-7.41,10.883,1.125,.346,.371),
        (-8.11,10.974,1.216,.141,.151))
    m.loft([section(*row) for row in sections],"Keel")
    # Long cassette buried in the cheek; the old lens is fully enclosed.
    upper=norm(Z+X*.037)
    fwd=norm(X-Z*.037)
    basis=np.array([fwd,upper,axis])
    p=np.array((-5.79,s*11.062,1.066))
    def case(du,dv,dn,w,h,d,paint,cut=.04):
        m.box(p+fwd*du+upper*dv+axis*dn,(w,h,d),paint,cut,.013,basis)
    case(0.,0.,-.02,3.01,.333,.159,"Slate",.136)
    case(0.,0.,.044,2.943,.258,.086,"Seal",.121)
    case(.083,.0,.085,2.55,.127,.047,"Carbon",.063)
    # Separate glass slivers with a narrow filament and reflecting sill.
    for a,b in ((-.983,-.21),(-.173,.496),(.531,.927)):
        case((a+b)*.5,.005,.111,b-a,.059,.022,lamp,.021)
        case((a+b)*.5,.056,.101,b-a,.027,.043,"Steel",.009)
        case((a+b)*.5,-.039,.107,b-a,.021,.031,"Bronze",.009)
    for i in (-1.,1.):
        m.keeper(p+1.36*i*fwd+.088*axis,axis,.035)
    for x in (.998,1.068,1.138):
        case(x,.012,.114,.032,.073,.014,"Copper",.009)
    # Extend the root sweep to a small faired nose and landing marker.
    for index in range(4):
        q=np.array((-3.69-.132*index,s*(10.893+.036*index),.971+.018*index))
        m.beam(q-.064*Z,q+.105*Z-.052*X,.062,.06,"Steel" if index==0 else "Seal",axis,.018)
    # Cooling vanes trail the main position lens.
    for i in range(3):
        a=np.array((-7.308,s*11.003,1.024+.103*i))
        b=np.array((-7.964-.164*i,s*11.021,1.135+.089*i))
        m.beam(a,b,.106-.018*i,.054,"Steel" if i==1 else "Carbon",cut=.019)



def _saddle(m, s):
    """Power distributor and glazed service strip bridging the engine hood."""
    c=np.array((-8.40,s*4.018,2.224))
    B=np.array((X,Y,Z))
    # Fit to the dorsal plate between the rudder root and the exit tiles.
    m.box(c-Z*.027,(1.612,1.084,.156),"Keel",.186,.042,B)
    m.box(c+Z*.05,(1.532,.937,.103),"Carbon",.147,.021,B)
    m.box(c+Z*.092,(1.424,.873,.056),"Slate",.131,.017,B)
    m.box(c+Z*.125-X*.027,(.795,.641,.042),"Seal",.079,.012,B)
    for i in range(7):
        fans=c+X*(i*.098-.318)+Z*.157
        up=norm(Z+.438*X)
        top=norm(np.cross(Y,up))
        m.box(fans,(.088,.568,.041),"Steel" if i in (0,6) else "Keel",.014,.008,(top,Y,up))
    for u in (-1.,1.):
        p=c+.536*X*u+Z*.124
        _latch(m,p,s*Y,Z,"Steel",.61)
        for v in (-1.,1.):
            m.keeper(p+v*Y*.261,Z,.025)
        r=c+u*Y*.398+Z*.127
        m.box(r,(.99,.045,.021),"Copper" if u==s else "Steel",.009,.006)
        for v in (-1.,1.):
            a=r+X*(v*.396)+u*Y*.066
            b=r+X*(v*.414)+u*Y*.135-Z*.089
            m.beam(a,b,.093,.052,"Keel",cut=.012)
            m.keeper(a+Z*.026,Z,.015)


def _collar(m, s):
    """Stationary cheek plates and bearings for the two opposed exhaust doors."""
    centre=np.array((PIVOT[0],s*PIVOT[1],PIVOT[2]))
    for sign in (-1.,1.):
        across=Y*sign
        # Three overlapping side segments over the hot inner tiles. The
        # outer skirt covers the exposed pivot at idle and at full stroke.
        def side(u,y,w,h):
            return ring(centre+X*u+across*y,across,Z,w,2.*h,min(.053,w*.29))
        inner=[(.705,.816,.128,.412),(.225,.851,.131,.514),(-.104,.809,.22,.615),
               (-.415,.756,.16,.587),(-.838,.708,.081,.54)]
        m.loft([side(*row) for row in inner],"Seal")
        outer=[(.691,.922,.095,.243),(.573,.944,.162,.435),(.254,.928,.187,.596),
               (-.063,.922,.219,.668),(-.399,.856,.191,.567),
               (-.812,.787,.134,.471),(-1.064,.747,.088,.349)]
        m.loft([side(*row) for row in outer],"Keel")
        def guard(u,v,d=0.):
            uaxis,yaxis,w,h=np.asarray(outer)[::-1].T
            return centre+X*u+Z*v+across*(np.interp(u,uaxis,yaxis+.5*w)+d)
        for y in (-1.,1.):
            a=centre+Z*(y*BEARING_M)
            # The trim bearing and fixed housing leave a black kerf.
            for dist,deep,r,coat in ((.545,.311,.128,"Carbon"),(.787,.247,.157,"Keel"),
                                      (1.019,.052,.137,"Seal"),(1.066,.031,.123,"Steel"),
                                      (1.09,.028,.074,"Bronze")):
                m.pipe(a+across*dist,a+across*(dist+deep),r,coat,24)
            m.keeper(a+across*1.118,across,.043)
            for i in range(5):
                twist=(i/5.)*math.tau
                p=a+.1003*(math.sin(twist)*Z+math.cos(twist)*X)
                m.keeper(p+1.097*across,across,.012,"Keel",6)
            # Scalloped cheeks open to expose the ribs of the inner ring.
            for j in range(5):
                u=-.173-j*.158
                v=(.394-.023*j)*y
                scale=1.-.075*j
                shape=[guard(u+dx,v+dz*y*scale,.038) for dx,dz in
                       ((-.034,-.187),(.061,-.154),(.068,.062),(-.071,.191),(-.118,.087))]
                m.plate(shape,across,.079,"Slate" if j==0 else "Keel",.012)
                m.beam(guard(u+.022,v-.132*y*scale,.046),guard(u-.039,v+.108*y*scale,.042),.061,.036,
                       "Steel" if j not in (1,4) else "Bronze",across,.009)
            p=guard(.22,.35*y,.022)
            _latch(m,p,Z,across,"Steel",.704)
            for k in (-1.,1.):
                m.beam(guard(.583,.257*y+.041*k,.022),guard(.342,.433*y+.041*k,.022),
                       .049,.055,"Steel" if k*y<0. else "Carbon",across,.015)
        m.plate([guard(u,v,.04) for u,v in ((.41,-.081),(.496,.034),(.127,.138),(-.62,.094),
                (-.885,.049),(-.913,-.041),(-.541,-.123),(-.019,-.188))],across,.112,"Carbon",.021)
        for u,v in ((.362,-.076),(-.082,-.423),(-.433,-.824)):
            m.beam(guard(u,.015,.055),guard(v,0.,.061),.089,.047,
                   "Bronze" if u<-.37 else "Steel",across,.014)
        for x in (.177,.084,-.011):
            m.beam(guard(x,.037,.089),guard(x-.024,-.074,.089),.044,.059,"Copper",across,.009)
        # Small aft ribs break the round rim and pick up the blue spill.
        for i in range(7):
            k=(i-3.)*.118
            a=centre+across*.705+Z*k-X*.397
            b=centre+across*.719+Z*k-X*(.96-.053*abs(i-3))
            m.beam(a,b,.106,.076,"Carbon",cut=.023)
            m.beam(b+Z*.023,b-Z*.023,.057,.059,"Bronze" if i==3 else "Steel",X,.012)


def petal():
    """One complete moving shutter. The lower copy rolls 180 degrees.

    Local origin on the hinge axis. The rim translates fore/aft under
    rotation, while the centre of the cylindrical hinge stays stationary.
    """
    m=Mesh()
    def edge(u,dy,y,z,w,h):
        return ring((-u,dy+y,z),Y,Z,w,h,min(w,h)*.31)
    # The bronze pin runs the width of the five independent ceramic leaves.
    m.pipe(-Y*.827,Y*.827,.079,"Bronze",24)
    for i in range(-2,3):
        f=abs(i)/2.
        y=i*.221
        def seam(u,scale,z,width,h):
            return edge(u,y,y*(scale-1.),z-f**3*.042,width,h)
        lead=1.066-.129*f
        shell=[(.042,1.016,.016,.199,.106),
               (.174,1.041,.021,.221,.159),
               (.423,1.071,-.046,.232,.174),
               (.715,1.089,-.138,.236,.129),
               (lead,1.068,-.192,.217,.061)]
        m.loft([seam(*row) for row in shell],"Carbon")
        m.pipe(Y*(y-.089),Y*(y+.089),.103,"Steel" if i%2 else "Keel",18)
        # Separate hot-side layers have a narrow bronze reveal behind
        # each free edge. Overlap the next layer along the airflow.
        for j,(a,b) in enumerate(((.145,.498),(.463,.775),(.746,lead+.018))):
            def bottom(u):
                return -.042-.285*u+.087*max(0.,u-.622)
            m.loft([seam(a,1.066,bottom(a),.209,.072),
                    seam(b-.038,1.067,bottom(b-.038),.221,.071),
                    seam(b,1.065,bottom(b),.218,.038)],"Bronze" if j==0 else "Keel")
        # A smooth shingle on top, flush socket, and a compliant spine
        # from the pivot fairing to its trailing lip.
        m.loft([seam(.116,1.025,.083,.211,.075),
                seam(.236,1.042,.093,.215,.066),
                seam(.648,1.058,-.039,.206,.074),
                seam(.881,1.055,-.130,.197,.049),
                seam(lead,1.046,-.149,.156,.032)],"Steel" if i%2==0 else "Slate")
        m.loft([seam(.145,1.021,.122,.136,.055),
                seam(.278,1.042,.099,.107,.046),
                seam(.791,1.055,-.075,.088,.041)],"Keel")
        m.loft([seam(.178,1.022,.144,.043,.026),
                seam(.336,1.044,.095,.042,.021),
                seam(.64,1.055,-.009,.041,.024)],"Steel")
        p=np.array((-.202,y*1.024,.151-f**3*.042))
        m.keeper(p,norm((-.17,0.,1.)),.029)
        # Flush inlays along the cold side and cross-cut vents through
        # the heel. The vane's aerofoil still reads as one broad surface.
        up=norm(-.34*X+Z)
        forward=norm(np.cross(Y,up))
        frame=(forward,Y,up)
        for side in (-1.,1.):
            a=np.array((-.302,y*1.044+side*.079,.106-f**3*.042))
            b=np.array((-.604,y*1.057+side*.075,.012-f**3*.042))
            m.beam(a,b,.027,.007,"Carbon",up,.003)
            m.beam(a+up*.0043,b+up*.0043,.010,.004,"Bronze" if i%2 else "Steel",up,.001)
        c=np.array((-.739,y*1.057,-.036-f**3*.042))
        for j in range(3):
            base=c-forward*.033*j
            m.box(base,(.021,.150,.012),"Keel",.006,.002,frame)
            m.box(base+up*.006,(.012,.139,.008),"Seal",.004,.0015,frame)
            m.beam(base-Y*.064+up*.010,base+Y*.064+up*.010,.004,.005,"Steel",up,.001)
        if i==0:
            crest(m,c-forward*.147+up*.006,Y,-forward,.094,"Bronze","Steel")
        for j,finish in enumerate(("Bronze","Steel")):
            m.loft([seam(lead-.092+j*.048,1.06,-.191-j*.014,.219,.109),
                    seam(lead-.056+j*.048,1.055,-.207-j*.014,.219,.104)],finish)
        for j in (-1.,1.):
            m.keeper(np.array((-lead+.003,y*1.059+.064*j,-.207-f**3*.042)),-X,.013,"Keel",6)
        # A slotted tongue gives a warm return in the dark throat.
        a=np.array((-lead-.003,y*1.06,-.211-f**3*.042))
        m.box(a,(.080,.036,.019),"Seal",.01,.003,(Y,Z,-X))
        m.box(a-X*.01,(.057,.013,.008),"Bronze",.005,.001,(Y,Z,-X))
    # Paired dog-leg drive links with exposed sleeves and trunnions.
    for s in (-1.,1.):
        m.loft([edge(.01,.618*s,0.,-.042,.115,.118),
                edge(.377,.625*s,0.,-.097,.101,.173),
                edge(.849,.62*s,0.,-.271,.077,.15),
                edge(1.069,.597*s,0.,-.286,.063,.088)],"Keel")
        p=-X*.047+Y*(s*.629)+Z*.035
        q=-X*.814+Y*(s*.621)-Z*.187
        m.pipe(p,q,.037,"Steel")
        m.pipe(p,p+(q-p)*.63,.048,"Bronze")
        m.keeper(q+Z*.017,Z,.022)
    return m



def _lower(m,s):
    """Wing inspection panels, an enclosed rear spar and balanced flap links."""
    def skin(y,u,rise=0.):
        le,te,z,h=_wing(y)
        low=np.interp(u,(0.,.24,.74,1.),(.0,.46,.42,.08))
        return np.array((le+(te-le)*u,s*y,z-low*h-rise))
    def axes(y,u):
        p=skin(y,u)
        side=skin(y+.004,u)-p
        fwd=norm(skin(y,u-.001)-p)
        low=s*norm(np.cross(side,fwd))
        return np.array((fwd,np.cross(low,fwd),low))
    for index,(a,b) in enumerate(((5.09,6.10),(6.148,7.36),(7.508,8.422),(8.47,9.34),(9.411,10.189))):
        # The covers straddle the beam line so it stays visible between
        # them. The inboard pair are darker to match the nacelle fairings.
        top=axes((a+b)*.5,.651)[2]
        paint=("Keel","Slate","Keel","Slate","Wave")[index]
        for fore,aft in ((.157,.291),(.643,.799)):
            outer=np.asarray([skin(y,u,.051) for y,u in (
                (a,fore+.027),(a+.106,fore),(b-.092,fore),(b,fore+.036),
                (b,aft-.023),(b-.084,aft),(a+.115,aft),(a,aft-.028))])
            m.plate(outer,top,.094,"Carbon",.014)
            centre=outer.mean(axis=0)
            m.plate(outer*.923+centre*.077+top*.012,top,.035,paint,.009)
            for y in (a+.142,b-.148):
                point=skin(y,(fore+aft)*.5,.018)
                # Register the socket against the actual chamfered plane.
                height=(centre-point)@top
                m.keeper(point+top*(height+.019),top,.024)
        # The thinner service skin is flush to the mid-chord shelf.
        for u0,u1 in ((.314,.335),(.584,.602)):
            _patch(m,lambda v,u:skin(v,u,.012),(a,b),(u0,u1),"Steel" if u1<.4 else "Slate",top)
        if index in (0,2,4):
            u=.414
            outer=np.asarray([skin(y,r,.019) for y,r in (
                (a+.076,u+.082),(a+.133,u-.061),(b-.195,u-.061),(b-.079,u+.078),
                (b-.151,u+.141),(a+.231,u+.141))])
            m.plate(outer,top,.066,"Keel",.011)
            # Something to turn for the technician standing below.
            p=skin((a+b)*.5,u+.023,.041)
            frame=axes((a+b)*.5,u+.023)
            if index==2:
                pw.port(m,p-top*.012,frame[0]*s,frame[1]*s,.072,"Slate")
            else:
                pw.latch(m,p-top*.008,frame[0]*s,frame[1]*s,.19)
    # The lower edge of the original moving spoiler has its own flap
    # hinge. Keep the links under the hinge axis at maximum deployment.
    for y in (5.63,7.667,9.418):
        pivot=skin(y,.933)
        axis=axes(y,.814)
        down=axis[2]
        guide=norm(X-.27*s*Y)
        q=pivot-.368*X-.134*Z
        p=skin(y,.782,.091)
        m.beam(q,p,.165,.135,"Carbon",down,.04)
        m.beam(q-.022*Z,p-.063*Z,.083,.117,"Slate",down,.022)
        for sign in (-1.,1.):
            c=q+sign*Y*.098
            m.pipe(c,c+sign*Y*.047,.076,"Steel",14)
            m.keeper(c+sign*Y*.048,sign*Y,.042,"Keel",8)
        m.box(p,(.304,.233,.133),"Keel",.035,.012,axis)
        _latch(m,p+down*.063,guide,down,"Steel",.716)
    # Long belly fairing under each outboard engine. It sweeps gently
    # into the lower cheek of the metal collar at the rear.
    def shoe(x,h,w,depth):
        return ring((x,s*4.05,h),Y,Z,w,depth,min(.19,depth*.31))
    m.loft([shoe(-6.118,.791,1.36,.307),shoe(-7.52,.687,1.442,.462),
            shoe(-8.14,.583,1.326,.372),shoe(-9.229,.772,1.061,.224)],"Keel")
    low=norm(Z*-1.+.157*X)
    base=np.array((-7.846,s*4.05,.401))
    xf=norm(np.cross(low,Y))
    slab=np.array([xf,-Y,low])
    m.box(base,(1.14,.952,.124),"Seal",.193,.036,slab)
    m.box(base+low*.059,(1.036,.83,.064),"Slate",.156,.018,slab)
    for d in (-1.,1.):
        p=base+Y*(d*.328)+low*.088
        m.box(p,(.52,.04,.026),"Copper",.01,.005,slab)
        for u in (-.298,.298):
            m.keeper(p+xf*u,low,.033)
    for i in (-2,-1,0,1,2):
        v=base+xf*(i*.133)+low*.102
        m.box(v,(.092,.507,.041),"Carbon",.022,.009,slab)
        m.box(v+xf*.036+low*.016,(.032,.451,.041),"Steel",.011,.009,slab)


def shell():
    m=Mesh()
    for sign in (1.,-1.):
        _edge(m,sign)
        _winglet(m,sign,True)
        _winglet(m,sign,False)
        _position_lamp(m,sign)
        _saddle(m,sign)
        _collar(m,sign)
        _lower(m,sign)
    return m


def build(output=OUTPUT):
    report={"palette":PALETTE,"pivot_bl_m":PIVOT,"bearing_m":BEARING_M,
            "flow_origin_bl_m":np.round(deck.RAIL,7).tolist(),"flow_inner_m":deck.HOME,"flow_stroke_m":deck.TRAVEL,
            "angle_deg":MAX_ANGLE_DEG,"meshes":{}}
    output.mkdir(exist_ok=True,parents=True)
    for suffix,model in (("aero",shell()),("petal",petal()),("bridge",deck.bridge()),("cursor",deck.cursor())):
        doc=Glb()
        name="wyvern_"+suffix
        stats=model.add_to(doc,name,PALETTE)
        filename=name+".glb"
        if len(doc.slots)>12:
            raise ValueError(f"{filename} exceeds the material budget")
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][suffix]=stats
        print(f"{filename}  {stats['triangles']:,} triangles  {len(doc.slots)} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    build(parser.parse_args().output)



