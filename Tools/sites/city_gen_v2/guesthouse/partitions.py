"""Practical private rooms, door linings, glazed arches and public counters."""
from __future__ import annotations

from ..capital import motifs
from .plan import (
    BATH,DIVIDE,FRONT,GATES,HEIGHT,HALL,KITCHEN,LINTEL,LINEN,PASSAGE,
    PILLOW,ROOF,STAIR,WELL,WORKSHOP
)
from .structure import CLEAR,bird,rib


def wall(p,left,right,material=None,depth=.341):
    if material is None:
        material=p.plaster
    x=(left+right)*.5
    w=right-left
    p.box(x,.0,CLEAR*.5,w,depth,CLEAR,material,True)
    for side in (-1.,1.):
        y=side*depth*.5
        p.box(x,y,.166,w,.042,.332,p.wood)
        p.box(x,y+side*.024,.337,w,.024,.039,p.brass)
        p.box(x,y,3.536,w,.046,.078,p.bronze)
        p.box(x,y+side*.017,3.674,w,.097,.169,p.wood)


def liner(p,width):
    half=width*.5
    for side in (-1.,1.):
        x=(half+.069)*side
        p.box(x,.0,LINTEL*.5,.153,.425,LINTEL,p.wood,True,.037,2)
        for y in (-.214,.214):
            p.box(x,y,LINTEL*.5,.061,.025,LINTEL,p.brass)
    p.box(.0,.0,LINTEL+.126,width+.478,.445,.263,p.wood,True,.042)
    p.box(.0,.0,LINTEL+.249,width+.589,.481,.053,p.brass,cut=.024)
    p.box(.0,.0,LINTEL-.027,width,.408,.071,p.bronze)
    p.box(.0,.0,.017,width,.379,.034,p.brass,True,.016)
    for side in (-1.,1.):
        p.box(.0,side*.221,LINTEL+.128,width-.152,.039,.074,p.warm,cut=.017)


def partition(p,left,right,openings,base):
    """The Tier 3 door retracts as a single leaf. Leave a pier as wide as the
    leaf on at least the slide side. The fixed 34cm pocket hides its whole depth.
    """
    cur=left
    for x,width in sorted(openings):
        wall(p,cur,x-width*.5)
        p.box(x,.0,(LINTEL+CLEAR)*.5,width,.342,CLEAR-LINTEL,p.plaster,True)
        liner(p.moved(x=x),width)
        cur=x+width*.5
    wall(p,cur,right)


def accent(p,w=1.793,h=2.571,mat=None):
    if mat is None:
        mat=p.wood
    q=p.elevation()
    q.box(.0,.0,.0,w,h,.067,mat,cut=.078,segments=4)
    q.rim(.0,.0,.039,w-.097,h-.113,.019,.095,.016,p.brass,4)
    q.rim(.0,.0,.039,w-.283,h-.313,.012,.129,.013,p.brass,4)


def portico(p):
    """Tall glazed bays give the two public salons a view of the lobby.
    Through-circulation is at y -4.81 and y +.156."""
    for a,b in ((FRONT,-6.589),(-3.106,-.951)):
        w=b-a
        u=(a+b)*.5
        p.box(u,.0,.421,w,.237,.842,p.wood,True)
        p.box(u,.0,3.509,w,.238,.62,p.wood,True)
        p.window(u,.0,2.003,w,2.425)
        p.box(u,.0,3.264,w,.275,.071,p.brass)
        p.box(u,.0,.861,w,.291,.076,p.brass)
        for j in range(3):
            p.box(u+(j-1)*.44,.0,2.058,.057,.087,2.469,p.brass)
    for x in (-6.592,-3.102,-.968,1.196):
        rib(p,x,.0,.369,.338,CLEAR)
        p.box(x,-.168,2.124,.114,.175,.971,p.wood,cut=.052)
        p.box(x,-.231,2.118,.087,.106,.852,p.lit,cut=.043)
    for x,w in ((-4.842,3.459),(.114,2.166)):
        p.box(x,.0,3.489,w,.246,.682,p.wood,True)
        p.box(x,.0,3.148,w,.311,.124,p.brass,True)
        for s in (-1.,1.):
            p.beam((x+s*(w*.5-.063),.0,2.603),(x+s*(w*.5-.657),.0,3.201),
                   .267,p.brass,.103,True)


def commons(p):
    for x in (-3.815,4.198):
        portico(p.moved(x=x,yaw=90.))
    partition(p.moved(y=STAIR),-9.739,5.247,
              ((KITCHEN.x,KITCHEN.width),(LINEN.x,LINEN.width)),0)
    wall(p.moved(x=-4.106,yaw=90.),STAIR,8.776)
    for gate,title in ((KITCHEN,"KITCHEN"),(LINEN,"LAUNDRY")):
        motifs.sign(p.moved(x=gate.x,y=gate.y-.207,z=3.132),title,2.174,.561,p.wood,p.lit)
    for x,title,yaw in ((-3.813,"BREAKFAST",90.),(4.198,"PILOTS CLUB",-90.)):
        motifs.sign(p.moved(x=x+(.149 if x<0. else -.149),y=-4.849,z=3.451,yaw=yaw),
                    title,2.767,.426,p.indigo,p.lit)
    # Two automatic service doors only. A guest can always pass the desk on either side.
    for x in (-9.366,-4.174,4.536,9.344):
        rib(p,x,1.224,.466,.381,CLEAR)
    for x in (-6.696,6.898):
        p.box(x,1.216,3.617,5.194,.314,.395,p.wood,True,.038)
        p.box(x,1.213,3.414,5.228,.327,.062,p.brass)


def private(p,floor):
    rooms=tuple(g for g in GATES if g.code and g.level==floor)
    rich=p.indigo if floor==1 else p.fabric
    partition(p.moved(y=DIVIDE),-9.799,9.799,((g.x,g.width) for g in rooms),floor)
    wall(p.moved(yaw=90.),FRONT,DIVIDE,depth=.31)
    for side in (-1.,1.):
        q=p.moved(side=side)
        for x,y0,y1 in ((PILLOW,FRONT,DIVIDE-.12),(BATH,-2.86,DIVIDE-.12)):
            openings=tuple((g.y,g.width) for g in GATES
                           if g.x==x and g.level==floor and g.angle==90.)
            partition(q.moved(x=x,yaw=90.),y0,y1,openings,floor)
        wall(q.moved(y=-2.813),BATH-.163,9.775,p.stone,.227)
        # Fluted relief on both sides of a numbered door.
        for x,count in ((.355,6),(8.331,7)):
            for i in range(count):
                q.box(x+i*.194,DIVIDE+.199,1.899,.072,.123,3.226,p.timber,cut=.029)
        for x in (2.396,6.743):
            q.box(x,DIVIDE+.157,1.688,.266,.156,1.538,p.wood,cut=.057)
            q.box(x,DIVIDE+.276,1.678,.142,.167,1.227,p.lit,cut=.065,segments=3)
            for z in (1.115,2.215):
                q.box(x,DIVIDE+.285,z,.194,.214,.063,p.brass,cut=.052)
    for g in rooms:
        f=p.moved(x=g.x,y=DIVIDE+.241,yaw=180.)
        motifs.sign(f.moved(z=3.141),str(g.code),1.673,.608,rich,p.lit)
        title="GUEST" if g.code in (201,302) else "OCCUPIED"
        # Repeat the room number down beside the reader. The header over
        # the lintel is no longer in view when a guest reaches the door.
        h=f.moved(x=-1.534 if g.code%2 else 1.534,z=1.561)
        motifs.sign(h.moved(z=.173),str(g.code),.802,.416,rich,p.lit)
        motifs.sign(h.moved(z=-.203),title,.802,.246,p.wood,p.lit)
        q=h.elevation(.0,-.016,-.519)
        q.box(.0,.0,.0,.393,.195,.108,p.brass,cut=.053,segments=4)
        q.box(.0,.0,.065,.35,.144,.048,p.black,cut=.027,segments=4)
        q.box(.0,.018,.1,.267,.021,.016,p.cyan if title=="GUEST" else p.amber)
        side=-1. if g.code%2 else 1.
        for name,x,y in (("WASH",BATH,-.994),("SLEEP",PILLOW,-4.538)):
            toward=-side if name=="WASH" else side
            q=p.moved(x=x*side+toward*.199,y=y,z=3.135,yaw=90.*toward)
            motifs.sign(q,name,1.334,.472,p.wood,p.lit)
    if floor==1:
        # An open bay to a public library. Leave an unbroken panel for a wall map.
        for x in (-9.547,-5.774,-2.844,.661,4.946):
            rib(p,x,STAIR,.383,.386,CLEAR)
        p.box(-2.332,STAIR,3.519,14.667,.372,.614,p.wood,True)
        p.box(-2.336,STAIR,3.213,14.748,.408,.061,p.brass)
        for x in (-7.604,2.851):
            wall(p.moved(y=STAIR),x-1.821,x+1.826)
        motifs.sign(p.moved(x=-.962,y=STAIR-.231,z=3.484),"READING ROOM",2.971,.473,p.wood,p.lit)
    else:
        # Workshop visible from the corridor. Enamel brass around the clean-room glass.
        q=p.moved(y=STAIR)
        partition(q,-1.715,5.184,((WORKSHOP.x,WORKSHOP.width),),floor)
        for x in (-9.483,-5.646,-1.718):
            rib(q,x,.0,.398,.369,CLEAR)
        for x in (-7.553,-3.677):
            q.box(x,.0,.508,3.876,.253,1.016,p.wood,True)
            q.box(x,.0,3.519,3.876,.242,.612,p.wood,True)
            q.box(x,.0,1.023,3.876,.303,.056,p.brass)
            q.window(x,.0,2.118,3.876,2.224)
            for u in (-.743,.743):
                q.box(x+u,.0,2.12,.059,.125,2.213,p.brass,True)
        motifs.sign(q.moved(x=WORKSHOP.x,y=-.217,z=3.163),"PHOTO LAB",2.683,.487,p.wine,p.lit)


def leaf(p):
    """A solid pocket-door leaf in the native 160 x 240 cm articulation frame.

    The old open-frame collision shape admits a full capsule down its centre
    when shut. These panels carry a single closed, full-width collision solid.
    """
    p.box(.0,.0,1.2,1.6,.132,2.4,p.wood,True,.031,3)
    for k in (0.,180.):
        q=p.moved(yaw=k)
        face=q.elevation(.0,-.069,1.204)
        face.box(.0,.0,.0,1.546,2.346,.026,p.timber,cut=.064,segments=4)
        face.rim(.0,.0,.016,1.443,2.211,.028,.087,.014,p.brass,5)
        face.box(.0,.0,.022,1.246,1.954,.026,p.wood,cut=.126,segments=5)
        face.rim(.0,.0,.039,1.158,1.866,.021,.113,.012,p.brass,4)
        face.drum(.0,.223,.047,.343,.343,.014,p.indigo,31)
        face.ring(.0,.223,.057,.352,.352,.021,.013,p.brass,31)
        bird(q.moved(.0,-.135,1.427),.306,p.brass)
        for side in (-1.,1.):
            for j in range(3):
                q.box(.0,-.102,1.411+side*(.421+j*.087),.756-.111*j,.042,.019,p.brass)
        q.box(.0,-.087,.143,1.336,.054,.119,p.bronze,cut=.026)

