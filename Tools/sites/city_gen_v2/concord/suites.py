"""Crown Quay Suites. Solar screens and a ship cut into the stair wall."""
from __future__ import annotations

from .metalwork import lamp


def screens(p):
    """Shade the real glazing without closing the harbour view from a chair."""
    for z in (0.,4.):
        q=p.moved(x=-9.036,y=1.807,z=z,yaw=-90.)
        for x in (-3.256,.0,3.256):
            q.box(x,-.179,2.106,.101,.641,2.442,p.bronze,cut=.021)
        for h in (1.,3.24):
            q.box(0.,-.287,h,6.737,.838,.092,p.timber,cut=.045)
            q.box(0.,-.701,h,6.765,.031,.076,p.brass)
        for j in range(20):
            x=-3.06+j*.322
            q.moved(x=x,y=-.313,yaw=32.).box(.0,.0,2.112,.042,.53,2.23,p.timber,cut=.014)
    # The legacy room shell switches off its shadow pass. Put the new
    # thermal layer *inside the thickness* of wall, slab and the lower
    # lounge's solid ceiling. No phantom ceiling through the open stair.
    p.box(.0,.0,8.789,17.868,15.934,.209,p.hull)
    p.box(.0,7.883,4.432,17.844,.147,8.743,p.hull)
    p.box(-5.57,.0,3.994,6.432,14.971,.139,p.hull)
    for y,d in ((-4.793,6.269),(6.757,2.342)):
        p.box(-8.874,y,4.462,.134,d,8.719,p.hull)
    for z,h in ((.452,.905),(4.102,1.648),(8.009,1.402)):
        p.box(-8.852,1.736,z,.143,8.013,h,p.hull)


def ship(p):
    """Backlit marquetry above the walnut wainscot."""
    q=p.elevation(x=-5.102,y=7.491,z=1.941)
    q.box(0.,.0,.0,5.112,2.771,.173,p.bronze,cut=.364,segments=6)
    q.box(.0,.0,.087,4.931,2.602,.142,p.cobalt,cut=.329,segments=5)
    q.rim(0.,.0,.15,4.789,2.471,.029,.278,.063,p.brass,5)
    for r in (.416,.478,.596):
        q.ring(.566,.361,.214,r,r,.027,.037,p.brass,32)
    for i in range(3):
        z=.071*i
        q.box(-1.546,.638-z,.179,.637-.136*i,.026,.044,p.lit)
    q.face([(-1.608,-.084,.276),(-1.327,-.414,.276),(.938,-.414,.276),
            (1.403,-.229,.276),(1.641,-.084,.276)],p.brass)
    q.face([(-.32,-.017,.296),(-1.336,-.017,.296),(-.32,1.008,.296)][::-1],p.wall)
    q.face([(-.225,-.017,.299),(.993,-.017,.299),(-.225,.877,.299)],p.timber)
    q.box(-.269,.496,.282,.044,1.118,.037,p.brass)
    for i in range(6):
        q.drum(-.943+i*.291,-.239,.297,.039,.039,.071,p.darkport,12)
    q.box(.0,-.478,.182,3.934,.041,.043,p.warm)
    p.text("CROWN QUAY", -5.102,7.231,1.102,3.604,.343,p.wall)


def build(p):
    screens(p)
    for i in range(39):
        x=-7.718+i*.145
        p.box(x,7.589,1.887,.122,.177,3.766,p.wood if i%5 else p.timber,cut=.029)
    p.box(-4.966,7.504,3.641,5.677,.203,.124,p.bronze,cut=.059)
    p.box(-4.966,7.423,3.548,5.618,.068,.067,p.lit)
    for x in (-7.784,-2.211):
        p.box(x,7.477,1.761,.069,.143,3.49,p.brass,cut=.027)
        p.box(x,7.401,1.82,.035,.043,2.779,p.lit)
    ship(p)
    # Clustered pendant shades above the lounge. A generous gap remains
    # below their lowest diffuser even when standing on the settee.
    for i,(x,y) in enumerate(((-4.934,.348),(-4.151,.601),(-4.528,1.151))):
        p.drum(x,y,3.85,.119,.119,.091,p.bronze,16)
        lamp(p,x,y,3.821,.269+.139*i,.803)

