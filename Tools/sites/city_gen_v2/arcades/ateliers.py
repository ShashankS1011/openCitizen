"""The work behind each window and the upstairs public rooms."""
from __future__ import annotations
import math
from . import goods
from .tenant import pendant,rug,cabinet,fabric


def notebook(p,w=.323,h=.279):
    p.box(.0,.0,.017,w,h,.034,p.hide,cut=.018)
    p.box(.0,.0,.038,w-.032,h-.032,.012,p.linen,cut=.009)
    p.box(0.,0.,.048,.017,h+.005,.021,p.bronze)
    for j in range(3):
        for s in (-1.,1.):
            p.box(s*.244*w,.056-j*.033,.047,w*.327,.007,.004,p.indigo)
    p.box(.067,-.079,.051,.054,.027,.008,p.red)


def task_light(p):
    p.drum(0.,.0,.031,.146,.146,.062,p.bronze,14)
    p.beam((.0,.0,.042),(.204,.06,.534),.044,p.slate,n=8)
    p.beam((.204,.06,.534),(-.239,-.033,.801),.04,p.slate,n=8)
    for a,b,h in ((.0,.0,.052),(.204,.06,.534),(-.239,-.033,.801)):
        p.drum(a,b,h,.067,.065,.054,p.brass,8)
    p.taper(-.239,-.033,.603,.359,.339,.103,((.0,.0),(.042,.0),(.204,.108)),p.fabric,n=4)
    p.drum(-.239,-.033,.586,.142,.138,.046,p.lit,12)


def table(p,w,d,h=.902):
    p.box(.0,.0,h-.043,w,d,.086,p.timber,True,.057,2)
    p.box(.0,.0,h-.116,w-.111,d-.104,.126,p.wood,True,.048)
    for x in (-w*.5+.163,w*.5-.163):
        for y in (-d*.5+.124,d*.5-.124):
            p.box(x,y,h*.442,.112,.112,h*.884,p.bronze,True,.021)
            p.box(x,y,.066,.132,.132,.128,p.brass,cut=.022)


def cut(p,c):
    # A tailor's paper pattern, bobbins and a heavy old cast iron sewing head.
    p.box(.0,.0,.008,2.161,.946,.016,c,cut=.041)
    for i in range(17):
        p.box(i*.111-.91,-.404,.019,.008,.061 if i%5==0 else .036,.006,p.linen)
    for j in range(3):
        q=p.moved(-.552+j*.143,-.03+j*.025,.02+j*.007,yaw=7.*j-22.)
        q.box(.0,.0,.003,.61,.524,.006,p.linen,cut=.058,segments=3)
        q.rim(.0,.0,.006,.54,.455,.012,.061,.002,p.timber)
    p.box(.36,.0,.043,.668,.354,.054,p.black,cut=.051)
    p.box(.575,.0,.221,.167,.183,.331,p.black,cut=.031)
    p.box(.343,.0,.36,.633,.136,.157,p.black,cut=.048)
    p.box(.098,.0,.291,.169,.159,.202,p.graphite,cut=.033)
    p.box(.093,.0,.139,.016,.013,.159,p.steel)
    p.section(.684,.0,.351).ring(.0,.0,.0,.138,.138,.041,.076,p.brass,14)
    for j in range(5):
        u=.134*j+.281
        p.drum(u,.342,.118,.026,.026,.211,p.brass,8)
        p.drum(u,.342,.107,.045,.045,.138,(p.wine,p.linen,p.indigo,p.orange,p.leaf)[j],10)


def cog(p,r,n,m,inner=None):
    p.ring(.0,.0,.031,r,r,r*.287,.04,m,n*2)
    p.ring(.0,.0,.041,r*.226,r*.226,r*.136,.064,p.bronze,n)
    for i in range(n):
        q=p.moved(yaw=360.*i/n)
        q.box(0.,r,.029,r*2.74/n,r*.228,.054,m)
        if i%3==0:
            q.box(.0,r*.441,.031,r*.082,r*.679,.034,inner or m)


def precision(p):
    p.box(.0,.0,.014,2.121,.947,.028,p.fabric,cut=.032)
    for i,(x,y,r) in enumerate(((-.431,.045,.331),(.004,.227,.114),(.066,-.125,.131),(-.044,.023,.053))):
        cog(p.moved(x,y,.032),r,21-i*3,p.brass if i%2==0 else p.steel)
    p.drum(.338,.313,.068,.123,.123,.084,p.black,16)
    p.beam((.338,.313,.117),(-.046,.114,.34),.046,p.brass,n=7)
    lens=p.moved(-.208,.045,.336)
    lens.ring(.0,.0,.0,.211,.211,.036,.073,p.steel,18)
    lens.drum(.0,.0,.002,.187,.187,.016,p.glass,18)
    for j in range(4):
        y=-.321+j*.115
        p.box(.63,y,.062,.41,.026,.023,p.steel,cut=.006)
        p.box(.479,y,.073,.162,.052,.046,p.hide,cut=.021)
    p.box(.921,.0,.042,.196,.708,.029,p.slate,cut=.03)
    for k in range(3):
        p.drum(.921,(k-1)*.224,.066,.062,.062,.047,(p.cyan,p.warm,p.beacon)[k],12)


def greenhouse(p,c):
    p.box(.0,.0,.084,2.156,.784,.168,c,cut=.069)
    p.box(.0,.0,.16,2.04,.669,.028,p.hide)
    for i in range(5):
        goods.bouquet(p.moved((i-2)*.417,.091 if i%2 else -.108,.171,yaw=77*i),i)
    for sign in (-1.,1.):
        p.box(sign*1.015,.323,.68,.041,.041,1.248,p.steel)
    p.box(0.,.319,1.288,2.165,.21,.084,p.slate,cut=.026)
    p.box(0.,.255,1.232,2.109,.079,.037,p.white)


def crystal_cutter(p,c):
    p.box(.0,.0,.076,2.013,.798,.152,p.graphite,cut=.08)
    for x,h in ((-.874,.24),(.72,.137)):
        p.box(x,.0,.381,h,.631,.601,p.steel,cut=.044)
        p.section(x,.0,.587).drum(.0,.0,.0,.181,.181,.381,p.brass,18)
    p.beam((-.692,.0,.587),(.529,.0,.587),.092,p.graphite,n=8)
    p.section(-.42,.0,.587).ring(.0,.0,.0,.364,.364,.052,.061,p.cyan,18)
    for i in range(4):
        goods.crystal(p.moved(.72-i*.213,-.321,.155),.062+i*.011,i+1)


def galley(p,c):
    p.box(.0,.0,.04,2.161,.937,.08,p.steel,cut=.067)
    p.box(.0,.0,.089,2.113,.91,.017,p.black,cut=.044)
    for i in range(3):
        x=.668*(i-1)
        p.drum(x,.0,.118,.297,.297,.048,p.slate,18)
        p.ring(x,.0,.141,.272,.272,.031,.016,p.warm,18)
        r=.251-.035*(i%2)
        p.drum(x,.0,.247,r,r,.206,p.bronze,18)
        p.drum(x,.0,.358,r+.019,r+.019,.027,p.steel,18)
        p.drum(x,.0,.392,.056,.056,.065,p.wood,8)
        p.box(x,.0,.321,r*2+.173,.054,.038,p.black)
        p.drum(x,-.379,.115,.043,.043,.048,c,8)


def stock(p,t,origin,width):
    for shelf in range(3):
        h=.421+shelf*.652
        p.box(origin,.0,h,width,.538,.066,p.wood,True,cut=.027)
        p.box(origin,-.264,h+.015,width,.027,.031,p.brass)
        count=max(1,math.floor(width/.768))
        for j in range(count):
            n=j+5*shelf
            if n%7==3:continue
            x=origin+width*((j+.5)/count-.5)
            q=p.moved(x,.0,h+.035,yaw=5*math.cos(n*2.47))
            if n%5==2:
                goods.case(q,sam=t.key=="orchid")
            elif n%2:
                goods.bundle(q,.617,.419,.383,(p.timber,p.slate,p.hide)[shelf])
            else:
                goods.specimen(q,t.key,n)
    for s in (-1.,1.):
        p.box(origin+s*width*.481,.189,1.132,.086,.096,2.264,p.bronze,True)
    p.box(origin,.161,2.281,width,.291,.094,p.slate)
    p.box(origin,.061,2.207,width-.181,.055,.037,p.lit)


def workroom(p,t):
    c,led=fabric(p,t)
    rug(p,c,10.374,5.626,4.941,3.594)
    table(p.moved(10.888,5.782),3.436,1.279)
    bench=p.moved(10.843,5.768,.903)
    if t.key=="selvedge":cut(bench,c)
    elif t.key=="tempo":precision(bench)
    elif t.key=="lucent":crystal_cutter(bench,c)
    elif t.key=="clement":galley(bench,c)
    elif t.key=="orchid":greenhouse(bench,c)
    else:
        for i in range(3): goods.bearing(bench.moved(-.735+i*.581),.317-i*.05,i)
    notebook(bench.moved(-1.339,-.171,yaw=-14))
    task_light(bench.moved(1.344,.269))
    stock(p.moved(13.401,5.263,.0,yaw=-90.),t,.0,5.797)
    for x in (7.212,11.748):
        pendant(p,x,4.931,2.814,c,2)
    # Personal effects on the windowsill. The maker keeps a clear path to
    # the rear courtyard door, even with the parcel tray open.
    cabinet(p.moved(9.644,8.779),c,led,6.584,.754,.606)
    goods.case(p.moved(12.267,8.772,.757,yaw=-14.))
    for i in range(3):
        goods.bundle(p.moved(7.623+i*.573,8.71,.756,yaw=i*6.),.54,.344,.257,p.hide)
    goods.bouquet(p.moved(10.983,8.683,.754),4)
    notebook(p.moved(10.278,8.736,.758,yaw=9))
    # The tools on this wall are different from the merchandise in front.
    p.box(11.501,1.031,1.941,3.233,.07,1.984,p.wood,cut=.032)
    for i in range(8):
        x=10.144+.381*i
        h=.418+.354*((i*3)%7)/6.
        p.box(x,1.078,2.33,.048,.088,.142,p.brass)
        if t.key=="selvedge":
            p.drum(x,1.171,1.83,.112,.112,.93,(p.indigo,p.linen,p.sage,p.hide)[i%4],9)
        elif t.key=="tempo":
            cog(p.moved(x,1.094,2.077,yaw=180.).elevation(),.149,12,p.brass)
            p.beam((x,1.109,1.91),(x,1.109,1.26),.029,p.brass)
        else:
            p.box(x,1.119,2.185-h*.5,.091,.058,h,p.steel,cut=.015)
            p.box(x,1.124,2.21-h,.14,.081,.247,c,cut=.019)


def loft(p,t):
    c,led=fabric(p,t)
    # Each first floor is a usable salon with two patron seats, one
    # research table and a view across the clock shaft.
    for x in (6.173,9.266,13.421):
        p.box(x,1.861,3.708,.194,14.136,.155,p.wood)
        p.box(x,1.856,3.622,.071,14.031,.037,p.brass)
    for y in (-4.448,-.535,3.677,8.669):
        p.box(9.688,y,3.682,7.874,.146,.235,c)
        p.box(9.687,y,3.533,7.707,.046,.063,p.lit)
    rug(p,c,10.216,-.308,5.106,5.646)
    cabinet(p.moved(13.278,-1.114,.0,yaw=-90.),c,led,6.237,.854,.663)
    # Leave the end of the counter clear for this room's letterpress.
    for i in range(5):
        q=p.moved(13.209,-3.573+.785*i,.856,yaw=-90.)
        if i==3:
            task_light(q)
        elif i==4:
            notebook(q)
        else:
            goods.specimen(q,t.key,i,True)
    salon=p.moved(10.799,-1.527,.0)
    table(salon,2.112,1.342,.711)
    if t.key=="tempo":
        precision(salon.moved(z=.712))
    elif t.key=="selvedge":
        cut(salon.moved(z=.712),c)
    elif t.key=="orchid":
        greenhouse(salon.moved(z=.712),c)
    else:
        for i in range(3):
            goods.specimen(salon.moved((i-1)*.622,.0,.713),t.key,i,True)
    for x,y in ((10.941,-1.643),(10.736,6.518),(6.727,1.818)):
        pendant(p,x,y,2.781,c,1)
    # Tea service is at a real seat, with no generated person inside the
    # aisle. This opens the balcony directly onto the stair landing.
    table(p.moved(10.627,6.374),.913,1.06,.641)
    goods.bouquet(p.moved(10.483,6.437,.646),2)
    notebook(p.moved(10.861,6.211,.644,yaw=-17))
    p.drum(10.889,6.68,.729,.097,.097,.176,p.linen,12)
    rug(p,c,10.871,6.171,4.642,4.476)
    cabinet(p.moved(7.067,8.713,.0),c,led,1.99,.783,.621)
    goods.bouquet(p.moved(7.433,8.734,.786),3)
    for i in range(2):
        goods.case(p.moved(6.659,8.66,.787+i*.338,yaw=i*8.91))

