"""Raised porcelain labels, copper flowers and fine non-opaque guards."""
from __future__ import annotations

import math


def tile(p,w,d,ink,ground,depth=.057,r=.031):
    u=p.elevation()
    u.box(.0,.0,.0,w,d,depth,ink,cut=min(r,d*.38),segments=2)
    u.box(.0,.0,depth*.498,w-.029,d-.029,.017,ground,cut=min(r,d*.34),segments=2)


def plaque(p,text,w,h,back=None,lit=False,second=""):
    """A porcelain fascia read from the -Y side of its local frame."""
    tile(p,w,h,p.brass,back if back is not None else p.graphite)
    p.text(text,.0,-.043,h*.107 if second else .0,w*.856,h*(.366 if second else .504),p.warm if lit else p.wall)
    if second:
        p.text(second,.0,-.043,-h*.223,w*.793,h*.131,p.linen)
    for s in (-1.,1.):
        p.elevation().drum(s*(w*.5-.044),.0,.037,.011,.011,.008,p.bronze,6)


def sprig(p,r,ink,centre,leaves=6):
    """Crest of the old seed exchange, a perforated rosette."""
    p.elevation().drum(.0,.0,.007,r*.214,r*.214,.018,centre,12)
    for i in range(leaves):
        q=p.elevation().moved(yaw=360*i/leaves)
        q.face(((.122*r,0.,.008),(.51*r,-.187*r,.008),(.837*r,-.164*r,.008),(r,0.,.008),(.72*r,.219*r,.008)),ink)
        q.box(.574*r,.0,.013,.713*r,.033*r,.005,centre)


def brace(p,x,y,z,h):
    p.drum(x,y,z+h*.5,.056,.056,h,p.steel,8)
    for a in (z+.117,z+h-.189):
        p.drum(x,y,a,.078,.078,.18,p.bronze,8)
        p.drum(x,y,a+.084,.079,.079,.028,p.brass,8)


def guard(p,width=3.,clear=True):
    """Waist-height guard, parallel to X, local foot at Y=0."""
    p.box(.0,.0,.072,width,.088,.144,p.graphite,True)
    p.box(.0,.0,.174,width,.076,.061,p.bronze)
    p.box(.0,.0,1.03,width,.086,.064,p.brass)
    p.box(.0,.0,1.091,width,.109,.064,p.wood)
    if clear:
        p.window(.0,.0,.568,width,.948)
    else:
        p.box(.0,.0,.591,width,.083,.983,-1,True)
        n=math.ceil(width/.245)
        for j in range(n):
            p.box((j+.5-n*.5)*width/n,.0,.591,.036,.047,.93,p.bronze)
    n=math.ceil(width/1.55)
    for i in range(n+1):
        brace(p,(i/n-.5)*(width-.084),.0,.12,.931)


def pendant(p,h=2.,r=.239):
    """Hung growth light with tulip reflector and a toothed cooling collar."""
    p.drum(.0,.0,h*.5,.017,.017,h,p.tire,8)
    p.drum(.0,.0,.31,r*.298,r*.298,.273,p.brass,9)
    p.drum(.0,.0,.455,r*.382,r*.382,.051,p.black,9)
    p.drum(.0,.0,.158,r*.592,r*.592,.081,p.bronze,12)
    p.drum(.0,.0,.026,r,r,.236,p.hull,12)
    p.ring(.0,.0,-.075,r*1.024,r*1.024,.021,.045,p.brass,12)
    p.drum(.0,.0,-.131,r*.883,r*.883,.071,p.warm,12)

