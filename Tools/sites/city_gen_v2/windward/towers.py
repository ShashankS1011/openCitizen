"""Four profiles for the exchange, industrial and civic avenues.

Coordinates are measured from the contact surfaces of the shipped MC6
shells. Keep their original antennae, service decks, corner armour and
roofs. Middle sections are irregular grids, broken by floors of differing
height and by full-height external structure.
"""
from __future__ import annotations

import math

from .frames import battered, crest, lobby, office, ribbon, transom
from .sweep import elbow


def arcade(p,rx,ry,h,slope,spanx,spany,tint,*,portal=False,seed=0):
    for side in range(4):
        q=p.moved(yaw=side*90.)
        width=(spanx,spany)[side%2]
        n=round(width/5.42)
        pitch=width/n
        front=portal and side==0
        b=battered(q,(ry,rx)[side%2],slope,h)
        for i in range(n):
            x=(i+.5-n*.5)*pitch
            r=b.moved(x=x)
            k=i+5*side+seed
            if front:
                continue
            if portal and side==2 and 12.<abs(x)<24.:
                # Two actual walk-up counters and their service hardware
                # occupy these bays on the final dressed shell.
                pass
            elif portal and side==2 and 9.<abs(x)<12.:
                lobby(r,pitch-1.828,k,service=True)
            else:
                lobby(r,pitch-.054,k,service=i==0 or i==n-1 or i%7==6)
            transom(r,pitch-.079,k,5.05,8.87)
            if h>=12.:
                office(r,0,(h+8.891)*.5,pitch-.159,h-9.776,k*7,colour=tint)
            x1=pitch*.5-.48
            if i%3==0:
                elbow(r,x1,9.507,1,1.056)
            r.box(0,-.45,9.578,pitch-.025,1.321,.498,tint,cut=.133)
            r.box(0,-1.021,9.537,pitch-.171,.245,.193,p.brass,cut=.056)
        if front:
            # The old landing arcade already has a lintel and five real
            # piers. Stay inside the clear intervals of those original bays.
            d=battered(q,32.75)
            for j in range(4):
                x=(j-1.5)*14.
                for s in (-1,1):
                    z=d.moved(x=x+s*2.81)
                    transom(z,5.564,seed+3*j+(s>0),5.024,10.304)
                    lobby(z,5.596,seed+2*j+(s>0),service=j in (0,3) and abs(x+s*2.81)>21.)
        # Cap the foundation and break the broad spandrel with alternating
        # metallic trim, a perforated light channel and compass bosses.
        if not front:
            b.box(0,-.181,h-.391,width+.371,.833,.591,p.graphite,cut=.141)
            b.box(0,-.32,h-.118,width+.106,1.155,.264,p.hull,cut=.089)
            for j in range(n):
                x=(j+.5-n*.5)*pitch
                b.box(x,-.619,h-.468,pitch*.719,.069,.117,p.lit if j%4==0 else p.brass)
                if j==n//2 and side%2:
                    crest(b,x,-1.216,9.63,1.12)


def tracer(p,points,radius,tint,lit=False):
    """A box-section spar and a separate raised spine on its exposed face."""
    for j,(a,b) in enumerate(zip(points,points[1:])):
        p.beam(a,b,radius,tint,depth=radius*.87)
        qa,qb=[(x,y-radius*.459,z)for x,y,z in (a,b)]
        p.beam(qa,qb,radius*.213,p.warm if lit and j%4==2 else p.brass,depth=radius*.181)


def cape(p,*,street=True):
    """The northern headland. An arched brace cradles three hanging floors."""
    if street:
        arcade(p,44.,31.,14.,3./34.,69.6,43.43,p.cobalt,portal=True,seed=11)
    for j in (0,1):
        f=p.moved(yaw=j*180.)
        q=battered(f,25.5,2.25/82.5,14.)
        for it,(lo,hi) in enumerate(((14.881,38.774),(41.819,66.88),(69.193,96.129))):
            if j:
                for i,x in enumerate((-18.75,-6.25,6.25,18.75)):
                    ribbon(q.moved(x=x),3,6,11.915,lo,hi,59*j+37*it+7+31*i)
            else:
                for x,length,n in ((-22.221,5.117,1),(-12.65,11.428,3),(0.,11.344,3),
                                   (12.65,11.428,3),(22.221,5.117,1)):
                    ribbon(q.moved(x=x),n,6,length,lo,hi,abs(round(x))+37*it+7,contrast=True)
        if j:
            # A deeper return, on the side seen from the library. Bracing
            # picks up the projecting shoulders and divides the old void.
            for z in (40.05,68.04,95.99):
                q.box(0,-1.241,z,54.132,3.174,1.23,p.cobalt,cut=.487,segments=3)
                q.box(0,-2.631,z+.513,49.11,.829,.394,p.hull,cut=.204)
                q.box(0,-2.843,z-.257,51.932,.073,.198,p.warm)
            for s in (-1,1):
                pts=[]
                for i in range(15):
                    t=i/14.
                    x=25.056-17.612*math.sin(math.pi*t)**1.77
                    pts.append((s*x,-1.171-1.46*math.sin(math.pi*t),15.243+79.913*t))
                tracer(q,pts,.858,p.hull,True)
                for x,y,z in pts[2:-1:3]:
                    q.beam((x,y+.262,z),(s*25.31,.271,z-1.118),.539,p.bronze)
            crest(q,0,-3.027,68.04,2.711)
        else:
            for s in (-1,1):
                for x in (6.3,19.):
                    for z in (15.1,30.7,47.18,67.4,94.122):
                        q.beam((s*x,-1.241,z),(s*x,.19,z-1.186),.273,p.bronze)
                    tracer(q,[(s*x,-1.241,z)for z in (14.92,39.1,41.1,66.9,69.4,95.)],
                           .512,p.bronze,True)

        # Upper crest wraps over the unglazed mechanical shoulder.
        head=f.moved(y=-27.989 if j else -28.234)
        if j:
            for i in range(-5,6):
                z=105.951+.703*math.cos(i*.652)
                high=8.122+4.851*math.cos(i*.373)
                head.box(i*4.17,.843,z,3.954,2.026,high,p.slate,cut=.39)
                for k in (-1,0,1):
                    head.box(i*4.17+k*.847,-.21,z,.448,.557,high*.731,p.bronze,cut=.143)
        else:
            # A folded bronze vaned crown, seated into the slanting hood.
            # The fitted frontage uses the hood's actual outer skin. The
            # older shoulder angle buries the centre vanes below the roof.
            r=(battered(f,29.5,10./32.,92.) if street else
               battered(f,29.8,10./28.8,96.))
            for k in range(-13,14):
                z=113.232+3.551*math.cos(k*.212)
                h=5.07+6.424*math.cos(k*.316)**2
                r.box(k*1.77,-.139,z,1.316,.592,h,p.graphite,cut=.19)
                r.box(k*1.77,-.467,z,1.062,.438,h-.856,p.bronze,cut=.128)
                r.box(k*1.77,-.703,z,.341,.109,h*.619,p.steel)
            crest(r,0,-1.09,111.117,3.579)
        # Sloping shoulders, aligned floor by floor to the two hood profiles.
        for s in (-1,1):
            shapes=((32.,112.,29.,27.5),) if j else ((32.,92.,31.5,29.5),(92.,124.,29.5,19.5))
            for a,b,bottom,top in shapes:
                h=b-a
                side=battered(f.moved(x=36.5*s),bottom,(bottom-top)/h,a)
                for l in (-1,1):
                    side.box(l*5.68,-.166,(a+b)/2.,.784,.911,h,p.graphite,cut=.161)
                    side.box(l*5.68,-.653,(a+b)/2.,.24,.161,h-.612,p.brass)
                for k in range(round(h/7.91)):
                    z=a+(k+.5)*h/round(h/7.91)
                    side.box(0,-.106,z,8.653,.482,3.472,p.slate,cut=.159)
                    for slit in (-1,0,1):
                        side.box(0,-.407,z+.703*slit,8.433,.321,.422,p.cobalt,cut=.103)

    for s in (-1,1):
        t=p.moved(x=44.*s,yaw=s*90.)
        # Keep the original central turbine grille. Two independent stacks
        # of windows close the sides, including the higher arrival balcony.
        for u in (-1,1):
            # A cast ring at each change in the cross-section. Its level
            # falls between window rows on both sides of the hood.
            for a,b,n in ((30.914,45.614,4),(46.547,61.63,4),(62.528,77.727,4),(78.638,93.615,4),(94.663,99.747,1)):
                for c,x,w in ((0,13.977,3.371),(1,19.357,5.846)):
                    ribbon(t.moved(x=x*u),1,n,w,a,b,30+u*5+c*3,contrast=True)
        for u in (-1,1):
            pts=[(u*(13.21+9.48*math.sin(math.pi*n/16.)**.81),-.616,16.4+n*5.902) for n in range(17)]
            tracer(t,pts,1.082,p.bronze,True)


def slate(p,*,street=True):
    """Shipyard host with a bluff brow and folded diagonal sun guards."""
    if street:
        arcade(p,37.,26.,16.,2./36.,57.653,35.673,p.bronze,seed=23)
    for j in range(2):
        wall=p.moved(yaw=j*180.)
        face=battered(wall,23.7,2./102.,22.)
        ribbon(face,10,24,43.353,22.239,123.832,36+j*3)
        for s in (-1,1):
            for a in range(4):
                pts=[]
                z=22.3+a*25.396
                for k in range(7):
                    w=(k/6.)**1.443
                    pts.append((s*(20.81-9.216*w),-.671-.65*math.sin(math.pi*k/6),z+k*3.963))
                tracer(face,pts,1.061,p.cobalt,True)
                for n in (2,4):
                    x,y,h=pts[n]
                    face.beam((x,y,h),(s*22.538,.21,h),.294,p.steel)
        for k in range(6):
            z=31.191+k*16.92
            face.box(0,-.452,z,6.224,1.309,.762,p.hull,cut=.18)
            face.box(0,-1.131,z-.084,5.701,.083,.174,p.cyan)
        brow=battered(wall,21.,6./26.,126.)
        for i in range(-8,9):
            h=3.774+10.233*(1.-abs(i/9.))**.831
            brow.box(i*2.12,-.027,139.31,1.94,.492,h,p.cobalt,cut=.188)
            brow.box(i*2.12,-.356,139.31,.969,.412,h*.772,p.steel,cut=.183)
            if not i%4:
                brow.box(i*2.12,-.591,139.31,.207,.084,h*.737,p.warm)
        side=battered(p.moved(yaw=90.+180.*j),35.,2./110.,16.)
        for s in (-1,1):
            # Keep the louvre banks clear at z=56 and 96. A raised grille
            # replaces the short unused return to either side of a bank.
            for level,(low,high) in enumerate(((18.11,45.91),(66.17,86.11),(105.96,120.271))):
                ribbon(side.moved(x=s*10.567),2,round((high-low)/4.3),6.12,low,high,49+j*7+s*3+level*41)
            for z in (56.,96.):
                side.box(s*12.7,-.169,z,1.705,.593,17.41,p.cobalt,cut=.131)
                for i in range(6):
                    side.box(s*12.7,-.473,z+(i-2.5)*2.481,1.346,.486,1.911,p.bronze,cut=.163)
            side.box(s*14.061,-.217,72.122,.631,.912,105.503,p.bronze,cut=.173)


def grande(p,phase):
    """Fit the pairs of panes between the tapered original limestone pilasters."""
    lo,hi=22.933,141.65
    dz=(hi-lo)/29
    for j in range(29):
        z=lo+(j+.5)*dz
        # The outer pilasters converge as they rise, at different rates.
        inner=8.107-.00432*z
        outer=16.157-.00894*z
        for s in (-1,1):
            for i,(a,b) in enumerate(((.465,inner-.551),(inner+.549,outer-.582))):
                w=(b-a)*.5
                rail=1 if j%4==3 or j==28 else 0
                for k in (0,1):
                    seed=38+phase*49+((s+1)*2+2*i+k)*17+j*7
                    office(p,s*(a+(k+.5)*w),z,w,dz,seed,rail,p.cobalt)
                mid=s*(a+b)*.5
                p.box(mid,-.226,z,.195,.581,dz-.021,p.hull,cut=.051)
                if j%5==2:
                    p.box(mid,-.521,z,.094,.034,dz*.632,p.brass)


def spire(p,small,*,street=True):
    """Delicate ribs with flared, scalloped tips between the main pilasters."""
    if small:
        if street:
            arcade(p,20.5,22.5,12.,1.5/32.,25.581,29.581,p.cobalt,seed=5)
        rear,taper,a,b,span,nx,nz=19.5,1.25/120.,12.,132.,21.846,6,27
    else:
        if street:
            arcade(p,32.,25.,14.,2./34.,44.343,30.596,p.bronze,seed=2)
        rear,taper,a,b,span,nx,nz=21.,1.75/144.,14.,158.,30.351,8,30
    h=b-a
    for i in range(2):
        front=battered(p.moved(yaw=i*180.),rear,taper,a)
        if small:
            # The horizontal ceramic bands remain readable between floors.
            for k in range(6):
                z=32.+18*k
                # The high service deck has its own 3 m return.
                # Reserve a full floor above the skyway when street fittings
                # are separate. Keep all remaining room heights and IDs.
                lo,hi=z-17.21,z-(2.423 if k==5 else .86)
                skip=int(not street and k==0)
                ribbon(front,nx,4-skip,span,lo+skip*(hi-lo)/4.,hi,
                       38+i*49+k*13+7*skip,contrast=True)
        else:
            grande(front,i)
        ridge=battered(p.moved(yaw=i*180.),20.34 if small else 21.41)
        z=129.12 if small else 149.
        ridge.box(0,.093,z,24.322,.982,6.838,p.cobalt,cut=.223)
        for k in range(-10,11):
            length=4.988-1.577*math.cos(k*.682)
            ridge.box(1.105*k,-.608,z,.732,.794,length,p.bronze,cut=.169)
            ridge.box(1.105*k,-1.023,z,.188,.083,length*.718,p.brass)
        crest(ridge,0,-1.267,z,3.273)
        for s in (-1,1):
            for k in ((1,2) if small else (1,2,3)):
                pts=[]
                for j in range(17):
                    t=j/16.
                    x=span*(.391-.112*(k-1))+min(4.,span*.126)*math.cos(2.*math.pi*t+k*.184)
                    y=-.98-.631*math.sin(math.pi*t)
                    pts.append((s*x,y,a+4.+t*(h-18.-(k-1)*3.233)))
                tracer(front,pts,.412 if small else .514,p.bronze,k==2)
                for jj in range(2,17,4):
                    x,y,z=pts[jj]
                    front.beam((x,y,z),(x,.224,z-.331),.196,p.steel)
        # A pair of recessed light wells on the narrow sides.
        axis=p.moved(yaw=90.+180.*i)
        depth,slope=(21.75,1.5/122.) if small else (31.6,2.6/144.)
        side=battered(axis,depth,slope,a)
        for s in (-1,1):
            xx=11.151 if small else 7.527
            runs=((a+5.807,b-11.663,nz-4),) if small else ((a+5.807,83.342,13),(84.711,107.66,5),(108.35,b-11.663,8))
            for lo,hi,rows in runs:
                ribbon(side.moved(x=xx*s),2,rows,6.55 if small else 6.82,lo,hi,17+7*i+3*s)
            # Terminate the outer trim at the first occupied bay above a
            # fitted bridge bearing. Its end cap must clear the landing.
            foot = a+2. if street else runs[0][0]-.26
            tracer(side,[(s*(xx+3.51),-.377,z)for z in (foot,a+h*.266,a+h*.5,a+h*.711,b-6.)],
                   .551,p.cobalt,True)


def crown(p,*,street=True):
    spire(p,False,street=street)


def sister(p,*,street=True):
    spire(p,True,street=street)

