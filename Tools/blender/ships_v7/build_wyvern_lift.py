"""Build the Wyvern's four swivelling lift drives and ventral heat shield.

Uses the same PBR palette and metre-scale airframe coordinates as build_wyvern_refit.
All station pivots are in the hull frame. The two sliding shutters are each a
single four-station part. One compact drive mesh is repeated at every pivot.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_refit import PALETTE, YARD, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
    from . import wyvern_prow as prow
else:
    import wyvern_panelwork as pw
    from build_wyvern_refit import PALETTE, YARD, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
    import wyvern_prow as prow


OUTPUT = YARD / "wyvern_lift"
X, Y, Z = np.eye(3)
STATIONS = ((1.035, 4.062, .383), (1.035, -4.062, .383),
            (-5.812, 4.062, .331), (-5.812, -4.062, .331))
DOOR_TRAVEL = .573
JET_EXIT_Z = -.204


def _pad(m, p, w, h, depth, paint, cut=.012, edge=.003):
    m.plate(ring(p, X, Y, w, h, cut), -Z, depth, paint, edge)


def _collar(m, c, profiles, paint, cavity="Carbon", count=36):
    outer = [disc(c+Z*d, -Z, r, count) for d, r, _ in profiles]
    inner = [disc(c+Z*d, -Z, r, count) for d, _, r in profiles]
    m.sleeve(outer, inner, paint, cavity)


def bell():
    """One two-axis elbow. A twin-wall ceramic lip surrounds the tilted foils."""
    m = Mesh()
    c = np.zeros(3)
    _collar(m,c,[(.179,.268,.214),(.114,.326,.274),(.011,.366,.325),
                 (-.093,.367,.332),(-.154,.365,.339),(-.182,.379,.337)], "Keel")
    _collar(m,c,[(-.146,.365,.34),(-.166,.383,.344),(-.194,.382,.351),
                 (JET_EXIT_Z,.373,.353)], "Steel", "Bronze")
    _collar(m,c,[(-.081,.371,.363),(-.117,.38,.363),(-.133,.371,.363)],"Bronze")
    _collar(m,c,[(.014,.336,.293),(-.056,.334,.302),(-.071,.322,.312)], "Slate")
    m.pipe(Z*.034,Z*.010,.322,"Drive",32)
    # Raised vanes occlude different bands of the blue core as the ship
    # passes overhead. Leave a dark channel around the central bearing.
    for j in range(18):
        a = j*math.tau/18.
        r = X*math.cos(a)+Y*math.sin(a)
        t = np.cross(Z,r)
        fan = [r*.105-t*.03-Z*.091, r*.297-t*.057-Z*.073,
               r*.307+t*.013-Z*.034, r*.109+t*.007-Z*.058]
        m.plate(fan, -.87*Z+.49*t,.012, "Steel" if j%3==0 else "Keel", .002)
        outer = ring(r*.369-Z*.046, t, Z, .089, .107,.009)
        m.plate(outer,r,.014, "Keel" if j%3 else "Slate", .004)
    m.loft([disc(-Z*d,-Z,r,24) for d,r in [(.011,.117),(.1,.109),(.153,.077),(.166,.041)]],"Slate")
    _collar(m,c,[(-.111,.105,.091),(-.128,.099,.082)],"Drive","Drive",24)
    m.pipe(-Z*.161,-Z*.17,.036,"Carbon")
    m.pipe(-Z*.168,-Z*.172,.019,"Bronze")
    # Four recessed bridge fingers interrupt the bright, circular rim.
    for j in range(4):
        a=(j+.5)*math.pi*.5
        r=X*math.cos(a)+Y*math.sin(a)
        t=np.cross(Z,r)
        p=r*.36-Z*.208
        m.plate(ring(p,r,t,.063,.063,.009),-Z,.036,"Keel",.006)
        m.keeper(p,-Z,.011,"Steel",6)
    return m


def _well(m, index, point):
    c=np.array(point)
    s=1 if c[1]>0. else -1
    forward = index < 2

    def outer(width, height, cut, z, shift=0.):
        return ring(c+Z*z+X*shift,X,Y,width,height,cut)

    # Arched inlet fairing with a chamfered bottom edge. Leave the centre
    # hollow. Stationary sleeves carry the pivot bearings under the skin.
    ext = [outer(2.05,1.278,.17,.413),outer(2.23,1.273,.18,.179),
           outer(2.244,1.253,.175,.061),outer(2.053,1.211,.142,-.147),
           outer(1.95,1.152,.126,-.188)]
    interior = [outer(1.02,1.007,.244,z) for z in (.407,.177,.07,-.147,-.188)]
    m.sleeve(ext,interior,"Keel","Seal")
    _collar(m,c,[(.263,.513,.445),(.126,.524,.43),(-.093,.534,.46),(-.194,.537,.472)],
            "Carbon","Seal")
    _collar(m,c,[(-.147,.548,.49),(-.193,.546,.48),(-.215,.526,.49)], "Slate","Steel")
    _collar(m,c,[(-.199,.499,.477),(-.215,.499,.49),(-.219,.495,.487)], "Bronze")
    for d in (-1,1):
        ax=Y*d
        m.pipe(c+.431*ax,c+.374*ax,.062,"Steel",16)
        m.pipe(c+.477*ax,c+.415*ax,.103,"Bronze",16)
        p=c+Y*(.618*d)-Z*.022
        m.plate(ring(p,X,Z,1.849,.179,.062),ax,.03,"Slate",.007)
        m.plate(ring(p+ax*.007,X,Z,1.709,.132,.041),ax,.009,"Wave",.003)
        m.pipe(p+ax*.004,p+ax*.025,.133,"Keel",24)
        m.pipe(p+ax*.026,p+ax*.038,.097,"Steel",16)
        m.pipe(p+ax*.035,p+ax*.039,.076,"Seal",16)
        m.pipe(p+ax*.039,p+ax*.044,.049,"Bronze",8)
        for j in (-1,1):
            m.keeper(p+X*(.727*j)+ax*.011,ax,.024,"Steel")
            a=p+X*(.465*j)+ax*.009
            m.face(ring(a,X,Z,.315,.033,.007),"Copper" if d==s else "Steel",ax)
            for k in range(3):
                a=p+X*j*(.216+k*.035)+ax*.01
                m.face(ring(a,X,Z,.014,.088,.003),"Ceramic",ax)
    # Long collar fins and high-temperature bars frame the open lift doors.
    for d in (-1,1):
        for x in (-1,1):
            m.keeper(c+X*x*.52+Y*d*.369-Z*.191,-Z,.019)
            p=c+X*.737*x+Y*d*.523-Z*.224
            _pad(m,p,.413,.088,.087,"Seal",.016,.005)
            _pad(m,p-Z*.009,.335,.032,.014,"Bronze",.007)
        p=c+Y*(d*.56)-Z*.243
        m.beam(p-X*1.062,p+X*1.062,.075,.089,"Keel",cut=.016)
        m.beam(p-X*.971-Z*.047,p+X*.971-Z*.047,.034,.013,"Steel",cut=.003)
        for j in (-1,0,1):
            a=p+X*(j*.909)-Z*.059
            _pad(m,a,.117,.092,.035,"Slate",.022)
            m.keeper(a,-Z,.017,"Bronze")
        # Segmented interlock strips sit in individual sealed wells
        # outside the door run. Their colours follow the actual shutter.
        for j in (-1,1):
            a=p+X*(j*.459)-Z*.061
            _pad(m,a,.626,.078,.037,"Keel",.018,.003)
            _pad(m,a-Z*.003,.585,.059,.012,"Steel",.014)
            _pad(m,a-Z*.005,.545,.045,.007,"Seal",.010)
            for k in (-1,0,1):
                lens=a+X*(k*.174)-Z*.006
                m.face(ring(lens,X,Y,.142,.022,.006),"Lamp",-Z)
    # Leading and trailing nibs carry the runners out to the door stops.
    for d in (-1,1):
        p=c+X*(.94*d)
        yz=Y*d
        m.loft([ring(p+X*(d*u)+Z*z,yz,Z,width,h,.052) for u,z,width,h in
                ((-.086,.025,1.02,.322),(.121,.029,1.051,.409),(.237,.131,.91,.179))],"Slate")
        # Dust-proof labyrinth with a dark gasket and nested aluminium slats.
        p=c+X*(.763*d)-Z*.195
        _pad(m,p,.372,.87,.079,"Seal",.036)
        _pad(m,p-Z*.009,.331,.81,.022,"Carbon",.025)
        for j in range(-2,3):
            a=p+X*(.057*j)-Z*.018
            _pad(m,a,.025,.68,.031,"Steel" if not j else "Slate",.009)
        p=c+X*(1.197*d)-Z*.276
        _pad(m,p,.163,1.095,.179,"Keel",.024,.009)
        for r in (-1,1):
            a=p+Y*(r*.39)
            _pad(m,a,.127,.249,.085,"Copper",.013,.005)
            m.keeper(a-Z*.002,-Z,.016,"Steel")
        pw.latch(m, p-Z*.001, Y, X, .19)


def doors(direction):
    m=Mesh()
    d=direction
    for i,pt in enumerate(STATIONS):
        c=np.array(pt)
        p=c+X*(d*.274)-Z*.266
        _pad(m,p,.543,1.035,.039,"Seal",.038,.003)
        _pad(m,p-Z*.006,.535,1.015,.014,"Slate",.032,.005)
        _pad(m,p-X*(d*.038)-Z*.011,.368,.922,.011,"Keel",.027,.003)
        for j in (-1,1):
            a=p+Y*(.459*j)+X*(d*.213)-Z*.009
            m.keeper(a,-Z,.019,"Steel")
        a=p+X*(d*.202)-Z*.013
        m.face(ring(a,X,Y,.045,.743,.011),"Copper",-Z)
        # Thin inset spring clips on the meeting edges.
        for j in (-1,1):
            a=p+Y*(j*.335)-X*(d*.235)-Z*.017
            _pad(m,a,.071,.109,.026,"Steel",.012)
            _pad(m,a-Z*.005,.059,.044,.009,"Seal",.009)
            m.face(ring(a-Z*.006,X,Y,.042,.019,.004),"Lamp",-Z)
        # Fine witness marks meet at the seam only when both leaves
        # are fully home. The short copper bars remain with power off.
        for j in (-1,1):
            a=p+Y*(j*.208)-X*(d*.216)-Z*.012
            m.face(ring(a,X,Y,.079,.018,.003),"Copper",-Z)
            m.face(ring(a-Y*(j*.029),X,Y,.056,.008,.002),"Ceramic",-Z)
        # Pressed ribs stiffen the leaf between the clips and the hinge.
        for j in (-1.5,-.5,.5,1.5):
            _pad(m,p-Z*.008-X*(d*.030)+Y*(j*.196),.205,.052,.014,"Slate",.022,.005)
    return m

def _duct(m, s):
    """Taper the drive wells into the nacelle and bridge the rear strut bay."""
    def station(x, y, z, w, h, cut):
        return ring([x,s*y,z+h*.5],Y,Z,w,h,cut)

    for front in (True,False):
        d = 1. if front else -1.
        x = 2.233 if front else -7.011
        z = .163 if front else .111
        tilt = .81 if front else .592
        width = 1.082 if front else 1.119
        top = 1.248 if front else .842
        sections=((-.162,.032),(.002,.012),(.283,.088),(.486,.276),(.771,.667),(.833,.74))
        m.loft([station(x+dx*d,4.062,z+dz*tilt,width-.357*dz,top-z-dz*tilt,.103)
                for dx,dz in sections],"Keel")
        # Three separate thermal shoes turn round each fairing. A narrow
        # unpainted channel between shoes follows the installation contour.
        for i in range(1,len(sections)-1):
            ax,az=sections[i]
            bx,bz=sections[i+1]
            ax+=.008
            bx-=.008
            for j in range(-1,2):
                corners=[]
                for dx,dz,edge in ((ax,az,-1),(bx,bz,-1),(bx,bz,1),(ax,az,1)):
                    a=(width-.357*dz-.189)/6.
                    y=4.062+j*2*a+edge*(a-.008)
                    corners.append([x+dx*d,s*y,z+dz*tilt-.012])
                m.plate(corners,-Z,.046,
                        "Copper" if i==1 and j==s else "Slate" if not j else "Carbon",.004)

    # Short deflectors give the trunnion a shoulder on the outer facet.
    for x,z in ((-5.812,.331),(1.035,.383)):
        p=X*x+Y*s*4.693+Z*z
        m.loft([ring(p+Z*dz+Y*dy*s,X,Y,w,h,.047) for dz,dy,w,h in
                ((.017,-.092,1.933,.154),(.206,-.019,2.548,.207),
                 (.441,.044,2.735,.252),(.493,.044,2.669,.208))],"Keel")
        for j in range(-1,2):
            q=p+X*(.797*j)+Y*s*.131+Z*.333
            m.plate(ring(q,X,Z,.778,.189,.051),s*Y,.091,"Slate" if j else "Wave",.009)
            a=q+Y*s*.006-Z*.008
            m.face(ring(a,X,Z,.564,.033,.012),"Copper" if not j else "Seal",s*Y)
            if not j:
                for k in (-1,0,1):
                    m.face(ring(a+X*(k*.173)+Y*(s*.001),X,Z,.132,.017,.004),"Lamp",s*Y)
            for u in (-1,1):
                m.keeper(a+X*u*.325,s*Y,.021)

    # Centre oil cooler, narrow enough to clear the folding gear doors.
    rib=((-4.731,.111,1.107,4.06),(-4.508,.131,1.16,4.06),(-3.923,.384,.872,4.23),
         (-3.481,.481,.795,4.282),(-1.079,.493,.794,4.284),(-.653,.392,.86,4.245),
         (-.225,.183,1.134,4.076),(-.04,.166,1.057,4.065))
    m.loft([station(x,y,z,w,.789-z,.07) for x,z,w,y in rib],"Keel")
    for j in (1,2,4,5):
        a,b=rib[j],rib[j+1]
        m.plate([[p[0]-n*.01,(p[3]+e*(p[2]*.5-.131))*s,p[1]-.015]
                 for p,n,e in ((a,-1,-1),(b,1,-1),(b,1,1),(a,-1,1))],-Z,.036,"Slate",.006)
    p=np.array([-2.274,s*4.286,.466])
    _pad(m,p,2.35,.686,.098,"Slate",.078,.006)
    _pad(m,p-Z*.018,2.29,.549,.039,"Seal",.057,.006)
    for j in range(-12,13):
        a=p+X*(j*.082)-Z*.036
        m.beam(a-Y*.222,a+Y*.222,.039,.051,"Bronze" if j%3 else "Steel",cut=.009)
    for j in range(-1,2):
        a=p+X*(j*.782)-Z*.059
        _pad(m,a,.061,.602,.051,"Keel",.024)
        for d in (-1,1):
            m.keeper(a+Y*(d*.245),-Z,.014)
    for j in (-1,1):
        a=p+Y*.299*j-Z*.026
        m.pipe(a-X*1.095,a+X*1.095,.029,"Steel",8)

def _keel(m):
    """Tile the measured lower skin, leaving clear apertures for gear and ramp."""
    def floor(x):
        return np.interp(x,[-6.6,-5.,-3.,.0,3.5,4.9,6.5,8.,9.,10.,11.,12.,12.8],
                        [-.504,-.536,-.54,-.537,-.52,-.479,-.444,-.382,-.322,-.221,-.113,-.009,.074])
    def tile(pt, length, width, z, finish, depth=.056, cut=.036):
        a=ring(pt,X,Y,length,width,cut)
        a[:,2]=floor(a[:,0])-z
        m.plate(a,-Z,depth,finish,.008)
    # Centre spine. Deep seals and service runners break up the silvery tiles.
    limits=(-6.53,-5.669,-4.736,-3.182,-1.921,-.702,1.15,2.076,3.466,4.249,5.642,6.659)
    for j,(a,b) in enumerate(zip(limits,limits[1:])):
        centre=.5*(a+b)
        length=b-a
        tile(X*centre,length-.012,1.638,.024,"Seal",cut=.063)
        tile(X*centre,length-.054,1.575,.039,"Slate" if j in (0,3,4,8,10) else "Keel",cut=.058)
        for s in (-1,1):
            p=X*centre+Y*(s*.602)
            if j in (0,3,4,10):
                tile(p,.15,.167,.05,"Keel",cut=.034)
                m.keeper(p+Z*(floor(centre)-.051),-Z,.029,"Steel")
            else:
                for d in (-1,1):
                    x=centre+d*(length*.5-.127)
                    m.keeper(p+Z*(floor(x)-.047)+X*(x-centre),-Z,.019)
        if j in (2,7,9):
            length*=.648
            tile(X*centre,length,1.073,.062,"Carbon",cut=.113)
            tile(X*centre,length-.067,1.006,.076,"Slate",cut=.106)
            tile(X*centre,length-.125,.941,.084,"Keel",cut=.096)
            for x in (-1,1):
                for y in (-1,1):
                    a=centre+x*(length*.5-.165)
                    m.keeper(X*a+Y*y*.342+Z*(floor(a)-.085),-Z,.021)
            p=X*centre+Z*(floor(centre)-.089)
            tangent=norm([1.,0.,floor(centre+.5)-floor(centre-.5)])
            if j==7:
                pw.port(m,p,Y,tangent,.115)
            else:
                pw.slats(m,p,Y,tangent,.58,min(.34,length-.30),9,"Slate",lean=.18)
        elif j==5:
            # The way into the keel, with the maker's wings small beside it for a low pass.
            p=X*centre+Z*(floor(centre)-.054)
            tangent=norm([1.,0.,floor(centre+.5)-floor(centre-.5)])
            tile(X*centre,1.568,1.186,.048,"Wave",cut=.116)
            crest(m,p+tangent*.555,Y,tangent,.42,"Ceramic","Copper")
            pw.hatch(m,p-tangent*.140,Y,tangent,.86,.92,"Slate",cut=.12,screw=.015,pitch=.24,latches=2)
        elif j in (1,8):
            tile(X*centre,.48,.914,.061,"Carbon")
            for k in range(-3,4):
                tile(X*(centre+k*.06),.03,.817,.073,"Steel",cut=.008)
        else:
            for s in (-1,1):
                tile(X*centre+Y*(s*.418),length*.72,.059,.045,"Keel",cut=.013)

    # Longitudinal heat exchangers. The same bronze conduit emerges through
    # multiple separated panels along each side of the heat shield.
    for s in (-1,1):
        for j,(a,b) in enumerate(zip(limits,limits[1:])):
            centre=.5*(a+b)
            length=b-a
            p=X*centre+Y*(s*(1.132 if j<9 else 1.037))
            w=.526 if j<9 else .334
            tile(p,length-.023,w,.032,"Carbon",cut=.04)
            tile(p,length-.044,w-.035,.054,"Keel",cut=.043)
            if j in (0,3,6,10):
                tile(p,length-.061,w-.054,.069,"Wave" if j else "Slate")
                tile(p+Y*s*(w*.5-.081),length-.084,.042,.073,"Copper",cut=.01)
                for d in (-1,1):
                    x=centre+d*(length*.5-.133)
                    m.keeper(p+X*(x-centre)+Z*(floor(x)-.07),-Z,.026)
                continue
            tile(p,length-.127,w-.164,.065,"Seal",cut=.034)
            for q in (-1,1):
                y=p[1]+q*(w-.231)*.23
                m.pipe([a+.063,y,floor(a)-.074],[b-.063,y,floor(b)-.074],
                       .031 if j<9 else .017,"Bronze" if q==s else "Steel",10)
            for d in (-1,1):
                tile(p+X*(d*(length*.5-.136)),.061,w-.079,.119 if j<9 else .104,"Slate",depth=.066,cut=.018)
        # Fore perimeter winds round the nose wheel doors.
        for j,x in enumerate((7.061,7.847,8.586)):
            p=X*x+Y*(s*.865)
            tile(p,.731,.328,.049,"Keel")
            tile(p,.702,.244,.063,"Slate" if j!=1 else "Wave")
            for u in (-1,1):
                m.keeper(X*(x+u*.249)+Z*(floor(x+u*.249)-.064)+Y*(s*.865),-Z,.019)
    for j,x in enumerate((8.712,9.552,10.392,11.232,12.072)):
        w=1.211 if j<3 else 1.142 if j==3 else .983
        tile(X*x,.812,w,.039,"Carbon")
        tile(X*x,.783,w-.05,.063,"Slate" if j in (0,2) else "Keel")
        for s in (-1,1):
            p=X*x+Y*(s*(w*.5-.146))
            tile(p,.599,.042,.07,"Copper" if j in (1,2,3) else "Ceramic",cut=.009)


def shell():
    m=Mesh()
    for index, point in enumerate(STATIONS):
        _well(m,index,point)
    for s in (-1,1):
        _duct(m,s)
    _keel(m)
    return m


def build(output=OUTPUT):
    report={"palette":PALETTE,"pivots_bl_m":STATIONS,"shutter_travel_m":DOOR_TRAVEL,
            "exit_z_m":JET_EXIT_Z,"meshes":{}}
    output.mkdir(exist_ok=True,parents=True)
    for suffix,model in (("lift",shell()),("lift_bell",bell()),("lift_fore",doors(1)),("lift_aft",doors(-1))):
        doc=Glb()
        name="wyvern_"+suffix
        stats=model.add_to(doc,name,PALETTE)
        if suffix=="lift":
            prow.cut(doc)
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

