"""Panoramic Lantern Express lift. Doors and movement belong to ASpaceSite."""
from __future__ import annotations

from .motifs import sign
from .plan import CAR_X, FLOORS, WIDTH


def cabin(p,*,badge="CQ",title="LANTERN",labels=("03  LOUNGE","02  BERTHS","01  PIER"),name="QUAY"):
    # The controller uses a 4.06 × 2.912 × 3.06 m passenger box. Door
    # leaves meet 1.34 m forward of the centre and retract along X.
    p.box(.0,.0,-.137,4.035,2.906,.274,p.graphite,True,cut=.025)
    p.box(.0,.0,.004,3.747,2.826,.015,p.timber,cut=.042)
    p.rim(.0,.0,.015,3.53,2.456,.026,.127,.009,p.brass)
    for i in range(9):
        p.box((i-4)*.381,.0,.015,.011,2.322,.007,p.wood)
    p.label(badge,.0,.0,.021,1.029,.732,p.brass)
    p.box(.0,.0,2.894,4.051,2.906,.265,p.cobalt,True,cut=.036)
    p.box(.0,.0,2.728,3.811,2.761,.136,p.wood,cut=.128,segments=4)
    for i in range(3):
        p.ring(.0,.0,2.633,1.482-.147*i,1.071-.127*i,.055,.036,p.brass if i!=1 else p.white,40)
    p.drum(.0,.0,2.639,.931,.641,.071,p.stone,28)
    p.ring(.0,.0,2.59,.57,.426,.038,.03,p.warm,28)
    # Mesh balconies, a waist rail and a transparent safety panel. Only
    # the impact proxy carries this panel. No moving translucent component.
    for x,y,w,yaw in ((.0,1.39,4.02,.0),(-1.957,.0,2.564,90.),(1.957,.0,2.564,-90.)):
        q=p.moved(x,y,.0,yaw)
        q.box(.0,.0,.399,w,.128,.798,p.graphite,True)
        q.box(.0,-.063,.464,w-.022,.049,.579,p.timber)
        q.box(.0,-.079,.181,w-.05,.055,.048,p.warm)
        q.box(.0,.0,.802,w,.153,.073,p.brass)
        q.box(.0,.0,1.759,w,.048,1.942,-1,True)
        q.box(.0,.0,2.564,w,.128,.338,p.slate,True)
        q.box(.0,-.079,2.406,w-.093,.073,.042,p.brass)
        q.beam((-w*.49,-.143,1.041),(w*.49,-.143,1.041),.061,p.bronze,n=10)
        for s in (-1.,1.):
            q.box(s*(w*.5-.094),.0,1.449,.141,.138,2.426,p.steel,True)
            q.box(s*(w*.5-.094),-.091,1.659,.048,.035,1.514,p.brass)
            q.beam((s*w*.396,.0,.773),(s*w*.396,-.143,1.041),.041,p.steel,n=8)
    for side in (-1.,1.):
        # Leave 2.04 m between the jambs. The doors have a separate rail
        # behind the wood skin, with a full metre of travel on either side.
        x=1.527*side
        p.box(x,-1.171,1.383,.977,.176,2.766,p.slate,True)
        p.box(x,-1.073,1.354,.921,.083,2.612,p.timber,cut=.038)
        p.box(1.082*side,-1.074,1.333,.081,.147,2.664,p.bronze)
        p.box(1.076*side,-.996,1.345,.033,.016,2.316,p.warm)
        p.box(1.839*side,-.591,1.338,.271,.91,2.679,p.cobalt,True,cut=.063)
        display=p.moved(1.694*side,-.642,1.533,-90.*side)
        display.elevation().box(.0,.0,.0,.75,.933,.067,p.steel,cut=.071)
        display.elevation().box(.0,.0,.041,.698,.884,.062,p.black,cut=.054)
        display.text(title,.0,-.078,.293,.607,.092,p.warm)
        for i,text in enumerate(labels):
            display.text(text,.0,-.077,.116-i*.147,.577,.059,p.white)
        display.box(.0,-.077,-.329,.413,.016,.037,p.cyan)
    p.box(.0,-1.184,2.599,3.886,.193,.169,p.bronze,True)
    p.box(.0,-1.073,2.579,1.964,.071,.044,p.white)
    p.box(.0,-1.388,.006,3.927,.117,.016,p.brass)
    for x in (-1.574,1.574):
        sign(p.moved(x,-1.023,1.746,180.),name,.671,.264,lit=p.warm)


def shaft(p,*,origin=(CAR_X,.0,.0,90.),floors=FLOORS,title="LANTERN"):
    """Outer skin and jamb pockets, in terminal coordinates."""
    z0=floors[0]-.714
    z1=floors[-1]+4.064
    q=p.moved(*origin)
    # Continuous clear leaves at the ocean side and in each side wall.
    for angle,x,y,w in ((.0,.0,1.967,4.469),(90.,-2.185,.149,3.632),(-90.,2.185,.149,3.632)):
        f=q.moved(x,y,.0,angle)
        f.window(.0,.0,(z0+z1)*.5,w,z1-z0)
        for s in (-1.,1.):
            f.box(s*(w*.5-.061),.0,.5*(z0+z1),.118,.122,z1-z0,p.graphite,True)
            f.box(s*(w*.5-.071),-.069,.5*(z0+z1),.027,.016,z1-z0-.159,p.brass)
        for z in floors:
            f.box(.0,.0,z-.211,w,.129,.422,p.graphite,True)
            f.box(.0,-.026,z-.137,w-.057,.216,.053,p.white)
            f.box(.0,.0,z+3.419,w,.127,.148,p.steel)
            for s in (-1.,1.):
                f.beam((.0,.018,z+3.419),(s*(w*.5-.082),.018,z+4.016),.081,p.steel)
    # Guide and counterweight rails are visible on the ride.
    for s in (-1.,1.):
        q.box(s*1.914,1.728,(z0+z1)*.5,.149,.113,z1-z0,p.bronze)
        q.box(s*1.523,1.702,(z0+z1)*.5,.033,.039,z1-z0,p.steel)
    q.box(.0,.016,z1,2.*WIDTH,3.664,.416,p.graphite,True,cut=.094)
    q.box(.0,.016,z0,2.*WIDTH,3.664,.524,p.slate,True)
    # Landings use the generic controller's steel 204 × 250 open aperture.
    for index,z in enumerate(floors):
        top=floors[index+1] if index+1<len(floors) else z1
        gap=top-z-2.529
        q.box(.0,-1.719,z+2.529+gap*.5,4.55,.204,gap,p.steel,True)
        q.box(.0,-1.826,z+2.529+gap*.5,4.419,.084,gap,p.cobalt)
        if index+1<len(floors):
            for i in range(max(6,int((top-z-4.8)/.503))):
                h=z+3.772+i*.503
                q.box(.0,-1.892,h,4.369,.092,.243,p.slate)
                q.box(.0,-1.954,h+.092,4.327,.041,.024,p.brass)
        for side in (-1.,1.):
            q.box(side*1.638,-1.739,z+1.289,1.214,.183,2.578,p.steel,True)
            q.box(side*1.654,-1.849,z+1.257,1.115,.124,2.514,p.timber)
            q.box(side*1.053,-1.813,z+1.25,.076,.226,2.5,p.bronze)
            q.box(side*1.001,-1.87,z+1.248,.043,.111,2.431,p.white)
            q.box(side*2.218,-1.781,z+(top-z)*.5,.128,.379,top-z,p.bronze)
            q.box(side*2.219,-1.989,z+(top-z)*.5,.036,.06,top-z-.136,p.warm)
            q.box(side*1.261,-1.918,z+1.426,.261,.067,.528,p.graphite,True,cut=.023)
            q.elevation(side*1.261,-1.961,z+1.43).ring(.0,.0,.0,.103,.103,.014,.012,p.cyan,20)
            q.box(side*1.261,-1.962,z+1.435,.061,.019,.058,p.steel)
        q.box(.0,-1.897,z+2.564,1.923,.112,.101,p.warm)
        sign(q.moved(y=-1.931,z=z+3.048),title+"   0"+str(index+1),3.862,.657)
        # Awning protects the full door travel but does not obstruct calls.
        q.box(.0,-1.957,z+3.522,4.884,.816,.132,p.bronze,cut=.085)
        q.box(.0,-2.211,z+3.443,4.276,.147,.067,p.white)

