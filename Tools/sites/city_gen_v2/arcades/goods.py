"""Goods at two scales. Large pieces live in the street window and
the smaller versions occupy the clerk's cabinet and upstairs workroom.
"""
from __future__ import annotations
import math


def chronometer(p,r=.322,dial=0):
    a=p.elevation(0.,0.,r+.021)
    a.drum(0.,0.,0.,r,r,r*.225,p.black,24)
    a.drum(0.,0.,r*.113,r*.926,r*.926,r*.042,(p.linen,p.indigo,p.fabric,p.cobalt)[dial%4],24)
    a.ring(0.,0.,r*.128,r,r,.107*r,r*.161,p.brass,24)
    for i in range(12):
        b=i*math.pi/6
        a.beam((.709*r*math.sin(b),.709*r*math.cos(b),.168*r),
               (.851*r*math.sin(b),.851*r*math.cos(b),.168*r),.044*r,p.wood if dial%4==0 else p.brass,.023*r)
    for b in (.82+.188*dial,4.718-.679*dial):
        a.beam((0.,0.,.175*r),(.714*r*math.sin(b),.714*r*math.cos(b),.191*r),r*.071,p.red,r*.042)
    p.box(.0,.0,r*.066,r*1.27,r*.886,r*.141,p.wood,cut=r*.065)


def scanner(p):
    # Sliding lens shield, backlit readout, thumb pads, leather grip.
    p.box(.0,.042,.183,.209,.127,.365,p.graphite,cut=.022,segments=2)
    p.box(.0,-.029,.197,.191,.036,.309,p.slate,cut=.016)
    p.box(.0,-.051,.16,.138,.016,.069,p.cyan)
    a=p.elevation(0.,-.049,.269)
    a.drum(0.,0.,.019,.058,.058,.058,p.black,16)
    a.ring(0.,0.,.036,.061,.061,.009,.018,p.brass,16)
    a.drum(0.,0.,.052,.036,.036,.014,p.cobalt,16)
    for x in (-.057,.0,.057):
        p.box(x,-.054,.074,.028,.016,.032,p.brass,cut=.005)
    p.box(.103,.018,.106,.022,.105,.191,p.hide,cut=.008)
    p.box(.109,.053,.293,.016,.054,.043,p.orange)


def garment(p,index=0,dummy=True):
    c=(p.hide,p.indigo,p.timber,p.wine,p.fabric)[index%5]
    if dummy:
        p.drum(0.,0.,.043,.277,.277,.086,p.bronze,16)
        p.drum(0.,0.,.504,.047,.047,1.0,p.steel,10)
        p.drum(0.,0.,1.382,.091,.085,.226,p.linen,12)
    from Tools.sites.city_gen_v2.waterfront_mesh import oval
    profile=[oval(0.,0.,z,x,y,14,power=.79) for z,x,y in (
        (.637,.246,.16),(.732,.25,.164),(.791,.217,.135),(.961,.239,.16),
        (1.16,.259,.165),(1.28,.281,.138),(1.391,.137,.122),(1.414,.127,.128))]
    p.loft(profile,c)
    p.drum(0.,0.,1.412,.13,.127,.079,p.bronze,14)
    for j in (-1.,1.):
        p.beam((j*.227,0.,1.265),(j*.326,-.003,.943),.153,c,.136,n=9)
        p.beam((j*.326,-.003,.943),(j*.328,-.083,.683),.131,c,.125,n=9)
        p.beam((j*.328,-.081,.705),(j*.328,-.095,.652),.135,p.slate,.13,n=9)
        p.box(j*.139,-.152,.887,.114,.022,.113,c,cut=.009)
        p.box(j*.139,-.165,.94,.132,.013,.024,p.bronze)
        p.beam((j*.136,-.125,1.379),(j*.01,-.178,1.181),.078,p.linen,.022)
        p.box(j*.25,-.077,1.256,.071,.011,.084,p.orange)
    p.box(0.,-.17,.933,.024,.017,.561,p.brass)
    p.box(-.126,-.167,1.126,.133,.012,.04,p.linen)
    p.box(-.126,-.177,1.129,.094,.008,.013,p.red)


def crystal(p,r,i=0):
    from Tools.sites.city_gen_v2.waterfront_mesh import oval
    c=(p.blue,p.cyan,p.cobalt,p.lit,p.fabric)[i%5]
    a=(i+2)*.582
    p.loft([oval(u,.0,z,w,w*.848,6,phase=a) for u,z,w in [
        (0.,0.,r*.93),(.0,r*.63,r),(.12*r,r*1.99,.872*r),
        (.24*r,r*2.37,.772*r),(.527*r,r*3.37,.076*r)]],c)
    p.drum(.0,.0,.017,r*1.191,r*1.191,.036,p.bronze,8)


def tin(p,r,h,c,index=0):
    p.drum(0.,0.,.5*h,r,r,h,c,12)
    p.drum(0.,0.,.525*h,r+.002,r+.002,.384*h,p.linen if index%3 else p.cobalt,12)
    p.box(.0,-r-.003,h*.507,r*.821,.014,.187*h,p.indigo if index%3 else p.orange)
    for z in (.011,h-.011):
        p.drum(.0,.0,z,r+.005,r+.005,.022,p.brass,12)


def bundle(p,w,d,h,c):
    p.box(.0,.0,.5*h,w,d,h,c,cut=min(.046,.13*h),segments=2)
    p.box(.0,.0,.5*h,.034,d+.006,h+.005,p.linen,cut=.012)
    p.box(.0,.0,.5*h,w+.007,.032,h+.008,p.bronze)
    p.box(-.177*w,-.5*d-.002,.587*h,.249*w,.011,.433*h,p.stone)


def case(p,w=.463,d=.277,h=.287,sam=False):
    p.box(.0,.0,h*.5,w,d,h,p.wall if sam else p.sage,cut=.039,segments=3)
    p.box(.0,.0,h*.812,w+.018,d+.014,h*.094,p.graphite,cut=.041,segments=2)
    for s in (-1.,1.):
        p.box(w*.37*s,-d*.5,.779*h,.064,.033,.073,p.bronze)
        p.box(w*.135*s,.0,h+.021,.023,.033,.056,p.black)
    p.box(.0,.0,h+.052,w*.31,.032,.024,p.graphite)
    if sam:
        p.box(.0,-d*.5,.4*h,.121,.016,.039,p.red)
        p.box(.0,-d*.5,.4*h,.039,.02,.122,p.red)
    else:
        p.box(.0,-d*.5,.39*h,.17,.02,.081,p.slate)
        p.box(-.026,-d*.5-.013,.39*h,.071,.01,.029,p.orange)


def bouquet(p,index=0):
    from Tools.sites.city_gen_v2.waterfront_mesh import oval
    h=.287
    p.loft([oval(0.,0.,z,r,r,13) for z,r in ((.0,.108),(.038,.135),(.221,.156),(.256,.112),(.287,.119))],
           (p.blue,p.linen,p.orange)[index%3])
    p.drum(0.,0.,h,.104,.104,.009,p.black,12)
    for i in range(11):
        a=i*2.39997+index
        r=.104+.154*((i+index)%6)/5.
        x,y=math.cos(a),math.sin(a)
        z=h+.486-.142*(i%3)
        t=math.tau*.173*i
        center=(x*.075,y*.075,h)
        mid=(x*r*.571,y*r*.571,z*.934)
        tip=(x*r,y*r,z-.011)
        p.beam(center,mid,.019,p.sage,n=5)
        for s in (-1.,1.):
            edge=(mid[0]+s*.066*y,mid[1]-s*.066*x,z-.046)
            for a,b,c in ((center,edge,tip),(tip,edge,center)):
                p.face((a,b,c),p.sage if i%2 else p.leaf)
        if i%2==0:
            p.drum(*tip,.045,.041,.073,(p.linen,p.amber,p.wine)[index%3],6)


def bearing(p,r,index):
    k=(p.steel,p.graphite,p.bronze,p.black)[index%4]
    a=p.elevation(.0,.0,r+.012)
    a.ring(.0,.0,.0,r,r,r*.314,r*.871,k,12)
    a.ring(.0,.0,.19*r,r*.674,r*.674,r*.18,r*.379,p.brass,12)
    for i in range(7):
        angle=i*math.tau/7
        a.drum(r*.816*math.sin(angle),r*.816*math.cos(angle),.404*r,
               r*.095,r*.095,r*.137,p.slate if i else p.orange,6)
    p.box(.0,.0,.022,r*1.192,r*1.098,.044,p.slate)


def specimen(p,key,i,hero=False):
    """Each sample rests on its own local plinth."""
    if key=='tempo':
        if hero and i%2 or not hero and i%4==0: scanner(p)
        else: chronometer(p,.29 if hero else .175,i)
    elif key=='selvedge':
        if hero:
            garment(p,i)
        else:
            for j in range(2+i%2):
                bundle(p.moved(z=.094*j,yaw=(i+j*3)%9-4),.398,.289,.089,(p.hide,p.carpet,p.fabric,p.wine)[(j+i)%4])
    elif key=='clement':
        for k in range(2):
            tin(p.moved(x=(k-.5)*.204),.089,.296+i%3*.028,(p.red,p.blue,p.timber)[(i+k)%3],i+k)
        if hero:
            tin(p.moved(y=.215),.121,.518,p.wine,i)
    elif key=='orchid':
        if hero or i%5==1:bouquet(p,i)
        elif i%4==0:case(p,.382,.237,.296,True)
        else:
            for k in range(2):
                tin(p.moved(x=(k-.5)*.147),.061,.312 if k else .214,p.wall,i)
    elif key=='lucent':
        if hero:
            for j in range(3):
                crystal(p.moved(x=(j-1)*.153,y=.014 if j==1 else -.042),(.07,.201,.116)[j],j+i)
        else: crystal(p,.125,i)
    elif key=='trundle':
        if hero or i%3!=2: bearing(p,.277 if hero else .175,i)
        else:case(p,.395,.251)

