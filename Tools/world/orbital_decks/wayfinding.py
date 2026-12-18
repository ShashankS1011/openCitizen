"""Consistent destination colours, arrows and door legends at decision points."""
from __future__ import annotations


def arrow(p,x,y,z,length,side,tint):
    p.beam((x-side*length*.47,y,z),(x+side*length*.477,y,z),length*.114,tint,length*.119)
    for k in (-1.,1.):
        p.beam((x+side*length*.443,y,z),(x+side*length*.132,y,z+length*.313*k),
               length*.132,tint,length*.123)


def sign(p,title,accent,w=3.29,h=.669,anchor=.504,side=0):
    e=p.elevation()
    e.box(0.,0.,0.,w,h,.212,p.steel,cut=h*.116,segments=3)
    e.box(0.,0.,.109,w-.075,h-.068,.129,p.black,cut=h*.101,segments=3)
    e.rim(0.,0.,.174,w-.14,h-.144,.012,h*.078,.013,p.trim)
    e.box(0.,-h*.478,.127,w*.796,.023,.106,accent)
    if anchor>0.:
        for x in (-w*.313,w*.313):
            p.beam((x,0.,h*.41),(x,0.,h*.5+anchor),.037,p.steel)
            p.box(x,0.,h*.471,.081,.122,.118,p.graphite)
    hw=h*.374
    if side:
        arrow(p,side*(w*.5-h*.517),-.203,.0,h*.508,side,accent)
        p.text(title,-side*h*.34,-.198,.0,w-1.42*h,hw,p.white)
    else:
        p.text(title,0.,-.198,.0,w-.539,hw,accent)


def totem(p):
    # Double-sided route directory with short-range readable line colour,
    # service symbols and distances, beside the main galleria turn.
    p.taper(0.,0.,0.,2.294,.767,.144,[(0.,.012),(.112,.0),(.241,.048)],p.steel,True)
    p.box(0.,0.,1.612,2.082,.446,2.933,p.graphite,True,cut=.186,segments=3)
    p.box(.0,.0,3.096,2.141,.504,.119,p.steel,cut=.173,segments=3)
    for q in (p,p.moved(yaw=180.)):
        q.elevation().box(.0,1.781,.222,1.939,2.436,.103,p.black,cut=.148,segments=3)
        q.elevation().rim(.0,1.781,.28,1.844,2.321,.013,.09,.014,p.bronze)
        q.text("DECK  01",0.,-.303,2.716,1.472,.162,p.white)
        for j,(name,tint) in enumerate((("HANGAR  01",p.amber),("CHECK IN",p.amber),
                                       ("MEDICAL",p.white),("SUNDIAL",p.warm),
                                       ("SHUTTLE",p.cyan),("BERTH  02",p.cyan))):
            z = 2.414-j*.293
            q.box(.0,-.284,z+.136,1.542,.018,.012,p.slate)
            q.elevation().drum(-.639,z,.303,.071,.071,.018,tint,12)
            q.text(name,.111,-.303,z,1.239,.126,p.white)
        q.box(.0,-.268,.433,1.969,.138,.049,p.amber)
        for j in range(9):
            q.box(.0,-.237,.291+j*.014,1.529,.124,.007,p.trim)


def west(p,foundry=False):
    """Low-cost single batch in the common west interior datum."""
    def banner(x,y,z,title,back,yaw=-90.,h=.706,width=4.161,suspend=.632):
        q=p.moved(x,y,z,yaw)
        sign(q,title,p.cyan,width,h,suspend)
        if back:
            u=q.moved(yaw=180.)
            u.text(back,0.,-.196,0.,width-.497,h*.374,p.amber)
            u.elevation().box(.0,.0,.102,width-.064,h-.075,.121,p.black,cut=h*.093)
            u.box(.0,-.136,-h*.483,width*.71,.094,.034,p.warm)
    title = "ANCHORAGE" if foundry else "HIGHPORT"
    home = "BRANNOCH" if foundry else "ARDEN"
    label = "ORE  EXCHANGE" if foundry else "ARRIVALS"
    light = p.amber if foundry else p.cyan
    accent = p.orange if foundry else p.cobalt
    sign(p.moved(-217.51,0.,7.831,-90.),title+"    01",light,12.052,1.573,0.)
    # Identity and location stay visible on both sides of each checkpoint.
    for x,yaw in ((-169.874,-90.),(-214.123,90.)):
        a = p.moved(x,0.,9.117,yaw)
        r = a.elevation()
        r.box(0.,0.,.091,8.518,4.669,.483,p.steel,cut=.746,segments=4)
        r.box(0.,0.,.398,8.248,4.437,.182,p.darkport,cut=.674,segments=4)
        r.rim(0.,0.,.479,8.056,4.193,.049,.559,.038,accent,3)
        r.ring(-2.187,0.,.511,1.564,1.564,.053,.034,light,48)
        r.ring(-2.187,0.,.514,1.441,1.441,.023,.034,p.slate,48)
        r.drum(-2.187,0.,.517,.907,.907,.048,accent,42)
        r.ring(-2.187,0.,.537,.967,.967,.037,.058,p.brass,48)
        if foundry:
            for i in range(3):
                u=i*.426-.481
                r.box(-2.171+u,-.1,.554,.209,.67+.227*i,.076,p.white)
        else:
            r.drum(-2.16,.07,.548,.84,.84,.018,p.lit,42)
            r.drum(-1.946,.242,.57,.866,.866,.032,accent,42)
            r.drum(-2.06,.32,.622,.134,.134,.047,p.white,16)
        a.text(home,.98,-.551,.859,3.898,.346,light)
        a.text(title,1.548,-.554,-.019,3.853,.631,p.white)
        a.text(label,1.291,-.554,-.869,4.024,.24,p.stone)
        a.box(1.407,-.538,.573,4.36,.076,.027,accent)
        a.box(1.407,-.537,-.592,4.36,.076,.031,light)
    # Counter staff work beneath an easily read, close-range sign.
    q=p.moved(-206.157,.0,3.19,-90.)
    sign(q,"CHECK  IN",light,3.493,.557,8.797)
    q.moved(yaw=180.).text("HANGAR    01",.0,-.121,.0,2.683,.189,p.white)
    for y,j in ((8.516,1),(-8.516,-1)):
        q=p.moved(-192.,y,.0,0. if j>0 else 180.)
        for x,txt in ((-16.161,"NOODLES" if j>0 else "CHECK  IN"),
                      (14.053,"SUNDIAL" if j>0 else "SUPPLY")):
            sign(q.moved(x,-2.559,4.087),txt,light,3.483,.492,.658)
    banner(-210.756,.0,5.823,"GALLERIA","HANGAR  01",h=.711,width=5.58,suspend=6.302)
    banner(-170.711,.0,4.478,"GATES   02","CONCOURSE",h=.959,width=6.816,suspend=1.822)
    p.box(-170.711,0.,6.74,.159,6.274,.244,p.steel)
    for y in (-2.178,2.178):
        p.beam((-170.711,y,6.75),(-169.32,y,6.75),.149,p.steel)
    # Fixed portal bands. Northward travel and eastbound travel have
    # different colour temperatures to make the main turn legible.
    for y,t in ((6.247,"SERVICES"),(-6.247,"SERVICES")):
        sign(p.moved(-186.777,y,4.038,-90.),t,p.warm,3.88,.571,1.043)
    for x,y,title,side in ((-132.,-3.737,"FLIGHT OPS",-1),(-124.,3.738,"STARGAZER",1),
                            (-108.,-3.738,"TRIAGE",-1),(-100.,3.738,"CANTINA",1)):
        q=p.moved(x,y,3.346,0. if side>0 else 180.)
        sign(q,title,p.amber if side<0 else p.warm,2.976,.471,.356)
    banner(-144.946,.0,3.125,"OPS   MEDICAL","GALLERIA",h=.571,width=3.563,suspend=.759)
    banner(-118.738,.0,2.913,"MED    SKYWAY","GALLERIA",h=.473,width=3.364,suspend=1.02)
    sign(p.moved(-80.333,0.,3.282,-90.),"QUARTERS",p.warm,2.891,.466,.463)
    sign(p.moved(-84.,3.631,3.282),"SHUTTLE",p.cyan,2.891,.476,.463)
    sign(p.moved(-87.458,.0,2.915,-90.),"BERTH   02",p.cyan,3.353,.457,.747,-1)
    banner(-84.,15.452,3.056,"RIM SHUTTLE","GALLERIA",yaw=0.,h=.632,width=4.432)
    banner(-84.,58.731,3.066,"RIM SHUTTLE","GALLERIA",yaw=0.,h=.632,width=4.432)
    rooms = ((24.,"ASSAY"),(40.,"WORKSHOP")) if foundry else ((24.,"CREW"),(40.,"OPERATIONS"))
    for y,t in rooms:
        sign(p.moved(-80.234,y,3.438,-90.),t,p.amber,3.008,.433,.349)
    for x,title in ((-84.,"GALLERIA"),(-48.,"SUNDIAL"),(72.,"LOUNGE"),(120.,"DRYDOCK")):
        sign(p.moved(x,68.419,3.483,180.),title,p.warm,3.443,.576,.411)
    sign(p.moved(-84.,73.777,3.041),"RIM   SHUTTLE",p.cyan,4.963,.756,1.284,1)
    sign(p.moved(-89.379,71.28,2.983,90.),"HANGAR   01",p.amber,4.193,.657,1.954,1)
    for x in (-40.,-20.,0.,20.,40.,60.):
        # Confirmation arrows show the walking route between the two stops.
        arrow(p.moved(x,73.131,.049).elevation(),0.,.0,0.,.41,1,p.stone)


def guide(p):
    """Double-sided confirmation along the walking alternative."""
    q=p.moved(yaw=-90.)
    sign(q,"BERTH   02",p.cyan,w=3.927,h=.774,anchor=.993)
    q=p.moved(yaw=90.)
    q.elevation().box(.0,.0,.106,3.823,.712,.136,p.black,cut=.084)
    q.text("GALLERIA",0.,-.192,.0,3.442,.285,p.warm)
    q.box(.0,-.165,-.359,3.072,.1,.026,p.warm)

