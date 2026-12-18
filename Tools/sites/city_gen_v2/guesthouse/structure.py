"""The street opening, belvedere shell, gallery stair and mechanical pockets.

Every landing is cut into the matching floor mesh. Guardrails, steps, sills and
solid glazing are all in the triangle collision exported beside these meshes.
"""
from __future__ import annotations

import math

from ..capital import motifs
from . import textiles
from .plan import (
    BATH,BACK,DIVIDE,FRONT,Gate,GATES,HALL,HALF,HEIGHT,KITCHEN,LINEN,
    LINTEL,PASSAGE,PILLOW,RISERS,ROOF,SIDE,SLAB,STAIR,STAIR_W,TREAD,
    UP_X,DOWN_X,WELL,WORKSHOP,
)


FLOOR_EXT=9.96
FF=8.963
CLEAR=HEIGHT-SLAB


def bird(p,size,material):
    """Steel tern with swept wings. Front faces -Y."""
    a=p.elevation()
    depth=min(.044,size*.094)
    path=((-1.,.183),(-.768,.163),(-.491,.081),(-.233,-.054),
          (-.073,-.035),(.148,.135),(.359,.232),(.634,.269),(1.,.235))
    for i,((x,z),(u,w)) in enumerate(zip(path,path[1:])):
        a.beam((x*size,z*size,.0),(u*size,w*size,.0),
               size*(.033,.059,.085,.112,.081,.064,.047,.031)[i],material,depth)
    a.beam((-.382*size,-.181*size,.0),(.113*size,.045*size,.0),size*.087,material,depth*1.067)
    a.beam((-.36*size,-.174*size,.0),(-.139*size,.0,.0),size*.057,material,depth*1.114)


def rib(p,x,y,w,d,hi=ROOF):
    """Chamfered structural pier with a foot and a collar."""
    p.box(x,y,hi*.5,w,d,hi,p.stone,True,.056,3)
    for z,h,a,m in ((.369,.738,.022,p.timber),(.736,.045,.04,p.brass),(hi-.111,.215,.023,p.bronze)):
        p.box(x,y,z,w+a,d+a,h,m,cut=.068,segments=3)


def plinth(p):
    # Downstands under the narrow galleries cover all local level changes.
    p.box(.0,.0,-2.046,FLOOR_EXT*2.,FF*2.,3.508,p.slate,True,.18,3)
    p.box(.0,.0,-.164,FLOOR_EXT*2.,FF*2.,.328,p.stone,True,.14,3)
    for side in (-1.,1.):
        q=p.moved(side=side)
        q.box(6.116,0.,-.361,7.728,18.22,.48,p.bronze,True,.165,3)
    p.box(0.,-8.966,-.094,4.734,.386,.172,p.timber,True,.073)
    p.box(0.,-8.978,-.007,4.723,.045,.012,p.brass)


def slab(p):
    """Repeatable upper slab with smoked brass cantilever, light traps and open well."""
    for x1,x2,y1,y2 in ((-FLOOR_EXT,FLOOR_EXT,-FF,STAIR),
                        (-FLOOR_EXT,WELL,STAIR,FF),
                        (WELL,FLOOR_EXT,8.723,FF),
                        (9.671,FLOOR_EXT,STAIR,8.723)):
        x,y=(x1+x2)*.5,(y1+y2)*.5
        p.box(x,y,-SLAB*.5,x2-x1,y2-y1,SLAB,p.stone,True)
        p.box(x,y,-SLAB-.024,x2-x1-.062,y2-y1-.062,.048,p.plaster)
    p.box(0.,FRONT-.205,-.142,19.924,.52,.275,p.bronze,True,.136,3)
    p.box(0.,FRONT-.311,-.07,19.931,.39,.087,p.brass,cut=.115,segments=3)
    p.box(0.,FRONT-.438,-.149,19.756,.089,.018,p.warm,cut=.036)
    p.box(0.,BACK+.12,-.142,19.949,.177,.159,p.bronze,True,.056,2)


def glass(p,x0,x1,lo=.661,hi=3.276,outer=True,panes=3):
    """A full-height bay in wall-local coordinates with a continuous collision pane."""
    width=x1-x0
    x=(x1+x0)*.5
    p.box(x,.0,lo*.5,width,.252,lo,p.stone,True)
    p.box(x,.0,(hi+CLEAR)*.5,width,.262,CLEAR-hi,p.plaster,True)
    p.window(x,-.03,(hi+lo)*.5,width,hi-lo+.026)
    for z in (lo,hi):
        p.box(x,.0,z,width,.32,.097,p.wood,True,.041)
        p.box(x,-.157,z,width-.026,.061,.047,p.brass)
    for j in range(panes+1):
        u=x0+width*j/panes
        p.box(u,.0,(hi+lo)*.5,.069,.146,hi-lo,p.bronze,True)
        p.box(u,-.087,(hi+lo)*.5,.039,.029,hi-lo,p.brass)
    p.box(x,.0,hi-.377,width,.124,.052,p.wood)
    if outer:
        p.box(x,-.231,hi+.049,width+.212,.338,.144,p.bronze,cut=.108,segments=4)
        for j in range(3):
            p.box(x,-.299,hi+.186+j*.134,width+.036,.174,.034,p.brass,cut=.051,segments=2)


def front(p,floor):
    """At z0 preserve the original 4.8 m wide street door at y -8.83."""
    q=p.moved(y=FRONT)
    if floor:
        q.box(.0,.0,CLEAR*.5,.692,.338,CLEAR,p.stone,True,.077)
    for side in (-1.,1.):
        s=q.moved(side=side)
        rib(s,9.587,.0,.728,.324,CLEAR)
        if floor:
            glass(s,.346,3.016,.846,3.251,True,2)
            rib(s,3.224,.0,.416,.343,CLEAR)
            glass(s,3.432,9.227,.587,3.278,True,4)
            # Draw both sets of blinds over rooms occupied by long-term
            # guests. Berths on the other side retain the harbour view.
            shut=(side>0)==(floor==1)
            textiles.berth(s,shut)
            textiles.suite(s,shut,p.indigo if side<0 else p.fabric)
        else:
            rib(s,2.731,.0,.654,.366,CLEAR)
            glass(s,3.055,9.227,.454,3.35,True,5)
            for d in (-.165,.0,.165):
                s.box(2.731+d,-.216,2.206,.071,.19,2.814,p.brass,cut=.03)
            s.box(2.766,-.193,1.654,.226,.223,1.244,p.wood,cut=.09,segments=3)
            s.box(2.766,-.325,1.677,.142,.104,1.021,p.warm,cut=.044,segments=2)


def shell(p):
    front(p,0)
    for i in range(3):
        f=p.moved(z=i*HEIGHT)
        if i:
            front(f,i)
        for side in (-1.,1.):
            s=f.moved(x=SIDE*side,yaw=side*90.,side=side)
            # Bathroom and vestibule are opaque. The living room, breakfast
            # room and reading gallery all enjoy two aspects.
            glass(s,-8.739,-3.284,.912,3.211,False,4)
            if i:
                textiles.side(s,(side>0)==(i==1))
            s.box(-.908,.0,CLEAR*.5,4.752,.242,CLEAR,p.plaster,True)
            glass(s,1.466,3.749,1.082,3.127,False,2)
            if side<0:
                glass(s,3.748,8.722,1.138,3.24,False,3)
            else:
                s.box(6.234,.0,CLEAR*.5,4.978,.235,CLEAR,p.stone,True)
        b=f.moved(y=BACK,yaw=180.)
        for x1,x2,n,lo in ((-9.775,-5.282,4,.391),(-5.282,3.903,6,1.138),(3.903,9.775,3,1.277)):
            glass(b,x1,x2,lo,3.278,False,n)
        for x in (-5.246,3.94):
            rib(b,x,.0,.284,.318,CLEAR)
        # Centre mullions visually continue past the half-landing.
        b.box(-7.504,-.165,CLEAR*.5,.265,.078,CLEAR,p.brass)


def identity(p,variant):
    """Integral front awning, inset flutes, gilded wings, three rooflines."""
    accent=(p.fabric,p.indigo,p.wine)[variant]
    f=p.moved(y=FRONT)
    f.taper(.0,-.226,3.43,7.682,1.397,.612,
            ((.0,.116),(.13,.013),(.289,.0),(.36,.061)),p.bronze,True,7)
    f.rim(.0,-.224,3.584,7.7,1.424,.082,.631,.06,p.brass,6)
    f.rim(.0,-.224,3.448,7.571,1.299,.067,.56,.041,p.warm,6)
    for x in (-2.404,-1.209,.0,1.209,2.404):
        f.drum(x,-.343,3.443,.163,.163,.042,p.lit,17)
    q=f.moved(y=-.681,z=4.039)
    q.elevation().box(.0,.0,.0,6.616,.982,.204,accent,True,.178,5)
    q.elevation().rim(.0,.0,.102,6.436,.902,.032,.124,.025,p.brass,4)
    q.text("TERN HOUSE",.0,-.133,.0,5.937,.58,p.lit)
    for side in (-1.,1.):
        s=f.moved(side=side)
        textiles.awning(s.moved(x=6.183),variant,accent)
        for x in (3.222,9.549):
            w=.487 if x<6. else .708
            s.box(x,-.265,8.113,w,.292,8.677,accent,True,.082,3)
            for j in range(3):
                h=8.68+(1.536 if x>6. else .473)*(variant==2)-abs(j-1)*.399
                s.box(x+(j-1)*w*.344,-.464,3.936+h*.5,.056,.161,h,p.brass,cut=.027)
            for h in (4.672,7.676,8.791,11.755,12.304):
                s.box(x,-.38,h,w+.082,.316,.083,p.brass,cut=.034)
            s.box(x,-.455,6.134,.089,.122,2.157,p.lit)
    # Monogram against the central sleep-room partition.
    f.box(.0,-.283,8.398,.672,.454,8.169,accent,True,.102,4)
    q=f.moved(y=-.536,z=8.1)
    q.elevation().drum(.0,.0,.0,1.226,1.226,.169,accent,48,True)
    q.elevation().ring(.0,.0,.089,1.20,1.2,.058,.063,p.brass,48)
    q.elevation().ring(.0,.0,.124,1.066,1.066,.018,.028,p.warm,48)
    bird(q.moved(y=-.193),.968,p.lit)
    for x in (-.16,.0,.16):
        q.box(x,-.017,-2.122,.068,.128,1.975-abs(x)*3.,p.brass)
        q.box(x,-.017,2.633,.068,.128,2.62-abs(x)*3.,p.brass)
    # Side elevation louvers in the solid bathroom bays.
    for side in (-1.,1.):
        r=p.moved(x=SIDE*side,yaw=90.*side,side=side)
        for j in range(8):
            r.box(-2.956+j*.529,-.148,6.261,.142,.079,11.718,p.bronze,cut=.031)
            for z in (1.721,5.816,9.917):
                r.box(-2.956+j*.529,-.199,z,.049,.038,2.346,accent)


def stair(p):
    riser=HEIGHT*.5/RISERS
    for k,(x,y,direction) in enumerate(((UP_X,STAIR,1.),(DOWN_X,HALF,-1.))):
        base=k*HEIGHT*.5
        for i in range(RISERS):
            high=base+(i+1)*riser
            v=y+(i+.5)*direction*TREAD
            p.box(x,v,high-.148,STAIR_W,TREAD,.296,p.wood,True)
            p.box(x,v,high-.018,STAIR_W+.022,TREAD-.009,.049,p.timber)
            p.box(x,v-direction*TREAD*.389,high-.004,STAIR_W-.071,.042,.029,p.brass)
            for u in (x-.856,x+.856):
                p.box(u,v-direction*TREAD*.51,high-.065,.225,.014,.035,p.warm)
        y1=y+RISERS*TREAD*direction
        for side in (-1.,1.):
            a=x+side*1.028
            motifs.balustrade(p,(a,y,base+.1),(a,y1,base+HEIGHT*.5+.1),True,steps=True)
            p.beam((a,y,base-.266),(a,y1,base+HEIGHT*.5-.266),.112,p.wood,.409,True)
    p.box(7.482,(HALF+8.741)*.5,HEIGHT*.5-.148,4.367,8.741-HALF,.296,p.wood,True)
    p.box(7.482,7.929,HEIGHT*.5-.012,4.292,1.262,.039,p.timber)
    p.box(7.482,7.929,HEIGHT*.5+.009,3.982,1.021,.021,p.carpet,cut=.124,segments=4)
    # Guard the gap between the lower flight and the open gallery.
    p.box(WELL-.056,6.142,HEIGHT*.5,.198,5.079,HEIGHT,p.plaster,True)
    p.box(7.487,5.421,HEIGHT*.5,.111,3.661,HEIGHT,p.wood,True)
    for x in (WELL+.059,7.433,7.541,9.638):
        p.box(x,5.243,HEIGHT*.5,.067,3.197,.087,p.brass)
    p.box(7.488,3.655,HEIGHT*.5,.185,.212,HEIGHT,p.bronze,True,.051)
    p.box(7.488,3.542,HEIGHT*.5,.074,.049,2.879,p.lit)


def landing(p,floor):
    """Floor-number indicators, the public stair and the room directory."""
    mat=(p.fabric,p.indigo,p.wine,p.fabric)[floor]
    if floor!=3:
        p.box(.0,HALL,.009,18.978,1.41,.018,mat,cut=.28,segments=5)
        p.rim(.0,HALL,.018,18.777,1.299,.018,.246,.006,p.brass,4)
    if floor:
        # The west half of this cut is an open descending void at roof level only.
        if floor==3:
            motifs.balustrade(p,(WELL+.01,STAIR,0.),(7.48,STAIR,0.),True)
        t=p.moved(x=8.572,y=3.626,z=2.984)
        motifs.sign(t,"DOWN",1.416,.405,p.wood,p.lit)
        if floor==3:
            for x in (7.481,9.607):
                p.box(x,3.677,1.422,.141,.138,3.302,p.wood,True)
            p.box(8.554,3.713,3.126,2.252,.284,.283,p.wood,True)
    if floor<3:
        t=p.moved(x=6.377,y=3.626,z=2.984)
        motifs.sign(t,"UP",1.416,.405,p.wood,p.lit)
        # Face the arriving player on the east side of the far half-landing.
        t=p.moved(x=9.599,y=7.726,z=3.554,yaw=-90.)
        motifs.sign(t,("02","03","04")[floor],1.417,.741,mat,p.lit)
        for x in (-7.931,-3.621,.0,3.621,7.931):
            p.box(x,HALL,CLEAR-.144,1.136,.272,.159,p.wood,cut=.075)
            p.box(x,HALL,CLEAR-.227,1.023,.198,.054,p.warm,cut=.049)
        # Run a brass ceiling tie across both heads of the stair.
        p.box(7.483,3.623,3.261,4.215,.212,.167,p.wood,True)
        for x in (5.527,7.483,9.449):
            p.box(x,3.623,3.446,.142,.143,.822,p.wood,True)
    if floor in (1,2):
        q=p.moved(y=DIVIDE+.158,yaw=180.)
        motifs.sign(q.moved(x=-7.606,z=2.108),"LIBRARY" if floor==1 else "PHOTO LAB",2.241,.439,mat,p.lit)
        motifs.sign(q.moved(z=1.805),"02    ROOMS" if floor==1 else "03    ROOMS",2.717,.544,p.wood,p.lit)
    if floor==0:
        q=p.moved(x=4.758,y=STAIR-.19)
        for j,title in enumerate(("04   GARDEN","03   PHOTO LAB","02   LIBRARY","01   RECEPTION")):
            motifs.sign(q.moved(z=2.31-j*.371),title,1.575,.319,p.wood,p.lit)

