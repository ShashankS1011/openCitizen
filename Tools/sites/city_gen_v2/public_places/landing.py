"""Crescent Bay's boarding bridges, tide gates and passenger sightlines.

Each landing's model origin is the vessel's nominal waterline at the berth.
The passenger deck at FREEBOARD follows the existing coastal launch model.
"""
from __future__ import annotations

import math

from .loop import (CAB_Y, EAST, FREEBOARD, GATE_Y, MALL_Y, QUAY, height_over_market, heights)
from ..market_arcade import BAYS


def rail(p,start,end,height=1.112):
    """A kick plate and top cap surround the three slender guard wires."""
    def at(a,dz):
        return (*a[:2],a[2]+dz)
    for z,w,h,material,solid in ((.083,.17,.178,p.graphite,True),
                                 (.349,.03,.026,p.steel,False),
                                 (.591,.034,.029,p.steel,False),
                                 (.817,.063,.066,p.slate,True),
                                 (height,.127,.108,p.timber,True),
                                 (height-.077,.067,.039,p.lit,False)):
        p.beam(at(start,z),at(end,z),w,material,h,solid)
    count=max(1,round(math.dist(start,end)/2.16))
    for i in range(count+1):
        x,y,z=(a+(b-a)*i/count for a,b in zip(start,end))
        p.box(x,y,z+height*.5,.116,.116,height,p.steel,True,cut=.02)
        p.box(x,y,z+.131,.162,.162,.27,p.slate,cut=.028)
        p.box(x,y,z+.933,.142,.142,.093,p.brass,cut=.017)


def strut(p,x,y,z,diameter=1.):
    d=diameter
    p.box(x,y,z-9.6,d,d,18.,p.slate,True,.15)
    for off,a,h,m in ((1.45,1.16,.38,p.graphite),(1.207,1.121,.154,p.brass),
                      (.96,1.29,.246,p.slate),(.683,1.523,.334,p.steel)):
        p.box(x,y,z-off,d*a,d*a,h,m,cut=.21)


def walk(p,x,y,z,w,d):
    """A broad fixed lower bridge with inset brass and timber traction pads."""
    p.box(x,y,z-.284,w,d,.568,p.hull,True,cut=.038)
    for side in (-1.,1.):
        xx=x+side*(w*.5-.284)
        p.box(xx,y,z+.005,.151,d-.037,.019,p.steel)
        p.box(xx,y,z+.015,.047,d-.114,.014,p.amber)
    count=max(1,round(d/.282))
    for i in range(count):
        yy=y+((i+.5)/count-.5)*d
        p.box(x,yy,z+.006,w-.887,d/count-.021,.016,p.timber,cut=.009)
    for k in (-1.,1.):
        p.box(x+k*(w*.5-.69),y,z+.017,.052,d-.081,.01,p.brass)


def flight(p,x,start,z0,direction,width,count,depth,rise):
    """The top and bottom landings remain level with the adjacent floor."""
    z=z0
    y=start
    for i in range(count):
        end=y+direction*depth
        z=z0+rise*(i+1)/count
        p.box(x,(y+end)*.5,z-.26,width,depth+.003,.52,p.stone,True)
        lip=y if rise>0. else end
        sign=(1. if rise>0. else -1.)*direction
        p.box(x,lip+sign*.031,z+.004,width-.062,.065,.01,p.steel)
        p.box(x,lip+sign*.153,z+.006,width-.084,.026,.011,p.brass)
        p.box(x,lip-sign*.007,z-.072,width-.48,.021,.026,p.lit)
        y=end
    for s in (-1.,1.):
        a=x+s*width*.5
        p.beam((a,start,z0-.14),(a,y,z-.14),.232,p.slate,.592,True)
        rail(p,(a,start,z0+.109),(a,y,z+.109))
    return y,z


def gate(p):
    """One sliding leaf. The open leaves stow outside the clear width."""
    p.box(0.,0.,.719,2.19,.09,1.374,-1,True)
    p.window(.0,.0,1.879,2.132,.87)
    p.box(.0,.0,2.315,2.199,.141,.078,p.steel,True,.028)
    for x in (-1.039,1.039):
        p.box(x,0.,1.862,.089,.102,.913,p.graphite,True)
        p.box(x,0.,2.247,.113,.129,.085,p.brass)
    p.box(0.,0.,.357,2.186,.113,.565,p.blue,cut=.041)
    for h in (.108,.613,1.403):
        p.box(0.,0.,h,2.203,.147,.108,p.steel,cut=.049)
    for s in (-1.,1.):
        x=s*1.04
        p.box(x,0.,.745,.122,.139,1.395,p.graphite,cut=.019)
        p.box(x,.0,1.413,.133,.147,.108,p.orange,cut=.024)
        p.box(.0,s*.06,.366,1.897,.022,.264,p.darkport)
        p.box(.0,s*.061,.451,1.67,.021,.023,p.cyan)
        p.box(1.039,s*.073,.942,.074,.021,.792,p.amber)
    for i in range(8):
        x=i*.235-.887
        p.beam((x,0.,.663),(x+.16,0.,1.347),.052,p.brass)
    p.box(0.,0.,1.328,2.091,.107,.037,p.lit)
    for yaw in (0.,180.):
        p.moved(yaw=yaw).text("STAND  CLEAR",0.,-.082,.325,1.661,.119,p.lit)


def gatehouse(p,east):
    """One moving gate on the landing and a separate pair aboard."""
    walk(p,0.,5.801,.0,4.328,3.974)
    # Pack the last 19 cm with a thin sill. Its nose overhangs the boat
    # by 3 cm at rest but leaves the fender strip below the rub rail clear.
    p.box(0.,3.788,.016,4.277,.318,.031,p.steel,True,.024)
    p.box(0.,3.751,.035,3.846,.058,.013,p.amber)
    for s in (-1.,1.):
        x=2.226*s
        rail(p,(x,5.11,.006),(x,7.784,.006))
        p.box(x,4.619,1.533,.268,.381,3.184,p.darkport,True,cut=.048)
        p.box(x,4.592,.36,.426,.474,.72,p.steel,True,cut=.056)
        p.box(x,4.823,1.922,.098,.031,1.782,p.cyan)
        p.box(x,4.66,2.688,.492,.53,.183,p.brass,cut=.025)
        p.beam((x,4.67,2.089),(s*1.433,4.67,2.714),.147,p.brass,.22)
        p.box(x,4.734,1.423,.508,.353,.625,p.slate,True,.087)
        p.box(x,4.924,1.423,.446,.034,.537,p.black)
        p.moved(x,4.954,1.58,180.).text("CALL",.0,0.,.0,.381,.089,p.white)
        for k in (0,1,2):
            p.box(x,4.946,1.255+k*.074,.247-k*.064,.017,.034,p.cyan)
        # Extended pockets support the leaves when fully open.
        p.box(3.344*s,4.515,.747,2.294,.189,1.46,p.hull,True,.033)
        p.box(3.317*s,4.615,.877,1.723,.052,.659,p.blue)
        p.box(3.285*s,4.635,.73,1.513,.054,.051,p.cyan)
        p.box(3.306*s,4.298,.021,2.26,.572,.103,p.slate)
        p.box(3.318*s,4.242,2.495,2.229,.647,.181,p.timber,cut=.074)
        p.box(4.463*s,4.304,1.209,.112,.614,2.418,p.steel,cut=.029)
        p.beam((s*2.067,4.984,-.532),(s*4.07,4.392,-.025),.213,p.slate)
    p.box(0.,4.612,2.944,4.781,.417,.878,p.graphite,True,.064)
    p.box(0.,4.843,2.91,4.637,.092,.733,p.black,cut=.033)
    p.box(0.,4.61,3.411,5.062,.801,.092,p.brass,cut=.057)
    p.box(0.,4.592,3.462,4.461,.824,.051,p.cyan,cut=.033)
    p.moved(yaw=180.).text("CRESCENT   BAY",0.,-4.92,3.13,2.791,.178,p.lit)
    p.text("EAST  MARKET" if east else "CROWN  QUAY",0.,4.392,2.966,3.55,.268,p.white)
    # Reserved screen centre (0, 4.92, 2.78), facing +Y.
    for x in (-2.002,2.002):
        p.box(x,4.899,3.13,.327,.041,.052,p.cyan)


def crown(p,dock):
    """The short stair bridge clears the fixed rail on the Crown landing."""
    p=p.moved(z=FREEBOARD)
    gatehouse(p,False)
    low=round(dock["centre"][2]-dock["ferry"]["drop"]-heights(dock)[0],3)
    crest=1.285
    # Ascend from either direction. Both flights end at the top tread.
    y,_=flight(p,.0,15.22,low,-1.,3.86,7,.364,crest-low)
    z,_=flight(p,.0,8.44,0.,1.,3.86,7,.364,crest)
    walk(p,.0,(z+y)*.5,crest,3.9,y-z+.024)
    walk(p,.0,8.114,0.,4.328,.672)
    for s in (-1.,1.):
        x=s*1.93
        rail(p,(x,z,crest+.109),(x,y,crest+.109))
        rail(p,(x,7.785,0.),(x,8.441,.109))
        strut(p,x,8.19,.026,.571)
        p.beam((x,8.22,-1.542),(x,10.94,.856),.206,p.steel)
        p.beam((x,8.22,-1.878),(x,4.88,-.346),.257,p.slate)
        p.box(x,12.696,2.497,.114,.127,3.114,p.graphite,True)
        p.box(x,12.769,3.21,.054,.033,1.316,p.amber)
    p.box(0.,12.715,4.102,4.483,.247,.729,p.blue,True,.093)
    p.box(0.,12.845,4.121,4.321,.063,.632,p.darkport)
    p.box(0.,12.812,4.49,4.676,.433,.094,p.brass,cut=.081)
    q=p.moved(yaw=180.)
    q.text("BAY  CRUISE",0.,-12.887,4.258,3.894,.185,p.white)
    q.text("VIA  EAST  MARKET",0.,-12.887,3.977,3.791,.142,p.amber)
    p.text("STAIRS  TO  BERTH  01",0.,12.58,4.122,3.936,.214,p.lit)


def cabin(p):
    """Clear glazing, a route diagram and an illuminated upper information bar.
    Both the seated and standing eye lines remain below the status readout.
    """
    p=p.moved(z=FREEBOARD)
    # Windows are rendered translucently with a solid collision counterpart.
    for y,lo,hi in ((-3.14,-9.1,7.36),(3.14,-9.1,-2.24),(3.14,2.24,7.36)):
        p.window((lo+hi)*.5,y,1.716,hi-lo,1.372)
        p.beam((lo,y,1.281),(hi,y,1.281),.032,p.steel,n=8)
    p.box(.0,-2.95,2.377,3.952,.171,.472,p.darkport,True,cut=.064)
    p.box(.0,-2.846,2.377,3.817,.058,.381,p.black,cut=.03)
    for x in (-1.76,1.76):
        p.box(x,-2.805,2.377,.062,.014,.27,p.cyan)
        p.beam((x,-3.13,2.623),(x,-2.87,2.5),.092,p.steel)
    # The cabin readout faces +Y and follows the cabin during a turn.
    q=p.moved(x=7.193,yaw=-90.)
    q.box(0.,0.,1.57,3.712,.125,1.785,p.blue,True,cut=.046)
    q.box(0.,-.075,1.57,3.609,.051,1.687,p.darkport)
    q.text("THE  TIDE  LINE",0.,-.12,2.107,3.157,.226,p.white)
    q.box(0.,-.12,1.67,2.73,.023,.025,p.cyan)
    for s in (-1.,1.):
        q.elevation().drum(s*1.357,1.67,.143,.094,.094,.023,p.amber)
        q.text("EAST  MARKET" if s>0. else "CROWN  QUAY",s*1.141,-.117,1.374,1.134,.11,p.lit)
    q.text("STAY  ABOARD  TO  RETURN",0.,-.12,.981,2.876,.124,p.lit)
    p.box(.0,CAB_Y,2.689,8.964,.284,.111,p.graphite,cut=.036)
    p.box(.0,CAB_Y-.132,2.624,4.2,.101,.055,p.lit)
    for s in (-1.,1.):
        p.box(s*4.482,CAB_Y,.797,.104,.183,1.581,p.slate)
        p.box(s*3.358,CAB_Y,.057,2.338,.185,.063,p.steel)
        p.box(s*4.473,CAB_Y,1.857,.087,.102,1.637,p.brass)


def arcade(p,chunk):
    """Thin raised ivory enamel letters on both sides of the 10 existing
    suspended signs. Use luminous inlays to keep the names legible at dusk.
    """
    for market in chunk["markets"]:
        side=market["side"]
        for i,x in enumerate(BAYS):
            for travel in (-1,1):
                q=p.moved(side*(x-.094*travel),25.,0.,-travel*side*90.)
                j=i if travel>0 else i-1
                if j<0 or j==len(BAYS)-1:
                    line="CROWN QUAY     BERTH 01" if j<0 else "COAST LINE     CITY WALK"
                    q.text(line,0.,-.055,4.68,4.91,.251,p.lit)
                else:
                    for hand in (-1,1):
                        shop=market["shops"][j+(4 if hand*side*travel<0 else 0)]
                        q.text(shop["label"],hand*1.20,-.055,4.56,1.94,.204,p.lit)

