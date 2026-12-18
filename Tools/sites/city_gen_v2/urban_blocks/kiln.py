"""Collector and machine rooms on the feed floor of the furnace."""
from __future__ import annotations

from math import ceil, cos, sin, pi

from .fabrication import at
from .plans import CLEAR
from .arches import vault


def sector(p,radius,width,height,thick,start,end,material,step=4.):
    # Negative R then +Z give a tangent normal in this radial section.
    n=ceil(abs(end-start)/step)
    rows=[]
    for i in range(n+1):
        t=(start+(end-start)*i/n)*pi/180.
        c,u=cos(t),sin(t)
        rows.append([((radius-x)*c,(radius-x)*u,height+y)
                     for x,y in ((-width*.5,-thick*.5),(width*.5,-thick*.5),
                                 (width*.5,thick*.5),(-width*.5,thick*.5))])
    p.loft(rows,material)


def collar(m):
    # The inner curve of the gallery returns below its steel distributor.
    # Terminate in pairs of baffles on either side of the northern stair.
    for r,w,z,h,k in ((12.474,.842,-1.427,1.089,m.graphite),(12.092,.284,-1.063,.317,m.slate),
                      (12.197,.69,-1.967,.207,m.tire),(12.223,.604,-2.086,.11,m.armour),
                      (12.663,.696,-1.029,.447,m.slate),(12.001,.277,-1.737,.117,m.bronze),
                      (12.036,.49,-1.303,.114,m.tire),(11.872,.24,-1.526,.182,m.tire),
                      (11.784,.131,-1.536,.086,m.honey),(12.604,.105,-2.186,.17,m.bronze)):
        sector(m,r,w,z,h,101,405,k)
    for i in range(25):
        a=101+i*304/25
        b=101+(i+1)*304/25
        sector(m,12.413,.341,-2.11,.161,a+.27,b-.24,m.slate)
        sector(m,12.368,.082,-2.191,.041,a+.96,b-1.01,m.warm if i%4 else m.orange)
        sector(m,12.01,.19,-1.307,.151,a+.29,b-.26,m.armour)
        q=m.moved(yaw=a+.028)
        q.box(12.191,0,-1.531,.914,.198,1.234,q.graphite,cut=.079)
        q.box(11.766,0,-1.432,.174,.308,.911,q.slate,cut=.071)
        q.box(11.683,0,-1.174,.066,.211,.295,q.orange)
        for y in (-.211,.211):
            q.beam((11.996,y,-2.032),(13.461,y,-.886),.185,m.slate,.354)
            q.beam((12.623,y,-1.997),(13.985,y,-.899),.134,m.steel,.17)
        if i%3==2:
            d=q.moved(12.032,0.,-2.004)
            d.drum(0,0,-.115,.419,.419,.345,d.graphite,16)
            d.drum(0,0,-.284,.337,.337,.11,d.steel,16)
            d.drum(0,0,-.324,.283,.283,.105,d.warm,16)
            d.fixture('fill',(0.,0.,-.457),(0.,0.,-1.),(.423,.423),1586,11.,(1.,.523,.26))
    for i in (101.,405.):
        q=m.moved(yaw=i)
        q.box(12.51,0.,-1.563,1.43,.416,1.565,q.slate,cut=.11)
        q.box(12.223,0.,-2.287,1.303,.621,.294,q.graphite,cut=.127)


def overhang(m,w,d,h):
    # Form the parapet and rolled lip from the whole width between party
    # walls. The back return keys into the tower. The front shades the stalls.
    m.box(0,d*.5,CLEAR+.152,w+.113,d+.29,.326,m.graphite)
    m.box(0,.5*d-.533,CLEAR+.471,w+.536,d+1.773,.323,m.slate,cut=.271)
    m.box(0,.5*d-.463,CLEAR+.676,w+.641,d+1.99,.126,m.tire,cut=.326)
    m.box(0.,-.745,CLEAR+.197,w+.437,1.411,.321,m.graphite,cut=.232)
    m.box(0.,-1.426,CLEAR+.411,w-.132,.152,.385,m.armour,cut=.067)
    m.box(0.,-1.441,CLEAR+.191,w-.899,.142,.108,m.bronze)
    m.box(0.,-1.439,CLEAR+.717,w-.041,.122,.089,m.orange)
    n=ceil(w/2.68)
    span=w/n
    base=CLEAR+.697
    roof=base+h
    m.box(0.,.46*d,base+h*.5,w,.94*d,h,m.darkport,cut=.294)
    for i in range(n):
        q=m.moved((i-(n-1)*.5)*span)
        q.box(0.,-.079,base+h*.51,span-.086,.156,h*.747,q.black)
        q.box(0.,-.144,base+h*.545,span-.319,.127,h*.585,q.slate)
        for k in range(5):
            q.box(0,-.237,base+h*(.338+.106*k),span-.431,.162,h*.065,
                  q.lit if (i+3*k)%8<2 else q.darkport)
        for k in range(6):
            q.moved(0,-.381,base+h*(.274+.106*k)).pitched(17).box(
                0.,0.,0.,span-.177,.481,.094,q.armour if k==0 else q.graphite)
        q.box(0,-.262,base+.238,span-.058,.652,.495,q.slate,cut=.073)
        q.box(0,-.519,base+.428,span-.171,.193,.077,q.bronze)
        q.box(0,-.904,CLEAR-.006,span-.309,.439,.154,q.tire,cut=.029)
        q.box(0,-.934,CLEAR-.089,span-.461,.199,.052,q.warm)
        for side in (-1,1):
            p=q.moved(side*(span*.5-.064),0.)
            p.beam((0.,-1.238,base-.086),(0.,-.227,roof+.083),.136,p.graphite,.257)
            p.beam((0.,-1.376,base+.031),(0.,-.381,roof+.142),.069,p.bronze,.109)
            p.box(0.,-.137,base+h*.5,.113,.311,h,p.steel)
        if (i+1)%3==0:
            q.fixture('bay',(0.,-1.013,4.073),(0.,-.298,-.955),(span-.612,.27),1334,5.62,(.488,.756,1.))
    m.box(0.,d*.5-.43,roof,w+.385,d+1.83,.55,m.graphite,cut=.441,segments=3)
    m.box(0.,d*.5-.44,roof+.271,w+.228,d+1.671,.132,m.steel,cut=.489,segments=3)
    m.box(0.,d*.5-.22,roof+.42,w-.127,d+.916,.264,m.slate,cut=.437)
    for side in (-1,1):
        p=m.moved(side*(w*.5-.64),.051)
        p.box(0.,.417,roof+.522,1.083,2.794,.891,p.graphite,cut=.251)
        p.box(0.,.47,roof+.682,.921,2.623,.852,p.slate,cut=.195)
        p.box(0.,-.826,roof+.659,.417,.091,.254,p.orange)
        p.drum(0.,.426,roof+1.003,.392,.392,.494,p.tire,16)
        p.drum(0.,.426,roof+1.238,.352,.352,.174,p.bronze,16)
        p.ring(0.,.426,roof+1.344,.383,.383,.16,.063,p.slate,16)


def plant(m,town):
    for a,w,d,level,name in town.wings:
        if level==3:
            face=a.subframe(0.,-d*.5)
            overhang(at(m,face),w,d,{'assay':3.72,'brass':2.83,'control':3.03}[name])
    collar(m.moved(141.,40.))
    vault(m)

