"""Small working businesses with a deep shopfront, service lane and back room."""
from __future__ import annotations
import math
from . import goods,plan as a


def fabric(p,tenant):
    return getattr(p,tenant.color),getattr(p,tenant.sign)


def rug(p,c,x,y,w,d):
    p.box(x,y,.008,w,d,.016,p.carpet,cut=.081,segments=2)
    p.rim(x,y,.016,w-.093,d-.098,.046,.063,.005,p.brass)
    p.box(x,y,.019,w-.291,d-.301,.007,c,cut=.054)
    for hand in (-1.,1.):
        p.box(x+hand*(w*.5-.262),y,.024,.023,d-.558,.005,p.linen)
        for j in range(11):
            v=y+(j-5)*.074*d
            p.box(x+hand*(w*.5-.354),v,.025,.087,.023,.003,p.timber)


def ceiling(p,c):
    # Oak joists, lathwork above both windows and a recessed rope light.
    for x in (6.092,9.39,13.479):
        p.box(x,.791,3.949,.196,16.671,.218,p.wood,cut=.031)
        p.box(x,.788,3.846,.111,16.621,.024,p.brass)
    for y in (-7.191,-5.143,-3.196,-1.246,1.472,4.414,7.898):
        p.box(9.812,y,3.989,7.868,.148,.162,c)
        p.box(9.812,y,3.896,7.854,.093,.03,p.brass)
    for y in (-7.246,8.775):
        p.box(9.692,y,3.752,7.24,.138,.12,p.slate)
        p.box(9.692,y,3.684,7.117,.071,.046,p.white)
    for z in (.116,.212,3.636):
        p.box(13.696,.74,z,.093,16.784,.089,p.bronze)
        p.box(5.919,-3.02,z,.097,8.989,.078,p.wood)


def pendant(p,x,y,z,c,shape=0):
    p.drum(x,y,.5*(4.042+z),.016,.016,4.042-z,p.bronze,6)
    p.drum(x,y,z+.214,.067,.067,.191,p.brass,9)
    if shape%3==0:
        p.taper(x,y,z,.535,.536,.184,((.0,.0),(.066,.0),(.269,.182)),c,n=3)
        p.drum(x,y,z-.021,.222,.219,.052,p.lit,14)
        p.ring(x,y,z+.016,.296,.294,.041,.042,p.brass,15)
    else:
        n=6 if shape%3==1 else 12
        p.drum(x,y,z-.043,.163,.163,.399,p.lit,n)
        for h in (-.221,.14):
            p.drum(x,y,z+h,.19,.19,.062,p.bronze,n)
        for i in range(n):
            t=i*math.tau/n
            p.box(x+math.cos(t)*.166,y+math.sin(t)*.166,z-.035,.022,.022,.387,c)


def cabinet(p,c,led,w,h,t):
    # Hinged panels, pull handles and a flush glazed top.
    p.box(0.,0.,.054,w-.054,t-.023,.108,p.bronze,cut=.038)
    p.box(0.,0.,h*.5,w-.044,t-.023,h-.089,c,True,.031)
    p.box(.0,.0,h-.096,w,t,.037,p.brass,cut=.037)
    p.box(.0,.0,h-.039,w+.026,t+.018,.078,p.wood,cut=.031)
    n=max(1,round(w/.531))
    for j in range(n):
        x=w*((j+.5)/n-.5)
        p.box(x,-t*.5,.46*h,w/n-.049,.032,h-.313,p.wood,cut=.009)
        p.box(x,-t*.5-.024,.63*h,.142,.023,.021,p.brass)
        p.box(x,-t*.5-.018,.43*h,w/n-.135,.016,h-.511,c)
    p.box(.0,-t*.5-.014,h-.114,w-.104,.016,.019,led)


def front_case(p,t):
    c,led=fabric(p,t)
    cabinet(p,c,p.lit,3.793,.718,.871)
    for i in range(3):
        x=(i-1)*1.178
        h=.047 if t.key=="selvedge" else (.291,.506,.162)[i]
        p.taper(x,.0,.718,.82,.648,.077,((.0,.0),(h,.032)),p.stone)
        p.rim(x,.0,.718+h,.807,.642,.031,.08,.014,p.brass)
        goods.specimen(p.moved(x,.0,.721+h,yaw=(11.,.0,-22.)[i]),t.key,i,True)
        # Each specimen is labelled on a small die-cut ticket.
        p.box(x-.224,-.401,.879,.241,.028,.127,p.linen,cut=.011)
        for j,w in enumerate((.165,.106,.075)):
            p.box(x-.299+w*.5,-.417,.899-j*.021,w,.007,.011,p.indigo)
    for x in (-1.838,1.829):
        p.box(x,.307,1.677,.029,.031,1.925,p.brass)
    p.box(-.004,.319,2.662,3.808,.279,.113,c,cut=.04)
    p.box(-.004,.221,2.59,3.591,.064,.049,p.lit)


def shelves(p,t,w,n,levels=3,base=.821,offset=0):
    c,led=fabric(p,t)
    depth=.411
    p.box(.0,.18,1.592,w,.128,2.823,p.wood,True)
    top=base+levels*.577
    for j in range(n+1):
        x=w*(j/n-.5)
        p.box(x,.0,top*.5,.045,depth,top,p.bronze)
        if j%2==1:
            p.box(x,-.218,top*.53,.021,.026,top*.927,p.brass)
    cells=max(1,math.floor(w/n/.453))
    for i in range(levels+1):
        z=base+i*.577
        p.box(.0,.0,z-.022,w+.065,.483,.044,p.timber,True)
        p.box(.0,-.223,z-.02,w+.057,.042,.061,p.brass)
        p.box(.0,-.116,z-.057,w-.059,.023,.027,led if i==levels else p.lit)
        if i==levels: continue
        for j in range(n):
            for k in range(cells):
                item=i*5+j*7+k*3+offset
                if item%8 in (0,4) or (j%2==0 and k+1==cells and i==1):
                    continue
                x=w*((j+(k+.483)/cells)/n-.5)
                key=t.key
                if key=='orchid' and item%5==1:item+=1
                sample=p.moved(x,-.063,z+.006,yaw=3*(item%4)-5)
                if (j+i+k)%5==1:
                    goods.case(sample,.379,.238,.251,t.key=='orchid')
                elif key=="tempo" and i==1:
                    goods.scanner(sample)
                elif key=="selvedge" and i==0:
                    goods.bundle(sample,.359,.258,.231,p.hide)
                else:
                    goods.specimen(sample,key,item)
            # Scattered returns and loose receipts.
            if (offset+i+j)%5==0:
                x=w*((j+.31)/n-.5)
                p.box(x,-.231,z-.061,.15,.026,.117,p.linen)
                p.box(x,-.248,z-.036,.109,.01,.011,p.black)
    p.box(0.,.127,top+.107,w+.038,.389,.186,c,cut=.042)


def counter_pair(p,t):
    c,led=fabric(p,t)
    # The omitted centre receives the original 2.4 m operating checkout
    # with the same scanner keys used by staffed counters at Crown Quay.
    for i,s in enumerate((-1.,1.)):
        f=p.moved(a.TILL[0],a.TILL[1]+s*1.684,0.,yaw=-90.)
        cabinet(f,c,p.lit,.904,.923,.918)
        if i:
            if t.key=="orchid":
                goods.bouquet(f.moved(.0,.047,.927),2)
            else:
                goods.specimen(f.moved(.0,.036,.927),t.key,5)
        else:
            # Keep a clear collection tray facing the public aisle.
            f.box(.0,-.025,.928,.78,.683,.01,p.carpet,cut=.054)
            f.rim(.0,-.025,.932,.79,.682,.024,.062,.026,p.brass)
    h=p.moved(13.437,-3.514,0.,yaw=-90.)
    cabinet(h,c,led,4.581,.816,.534)
    shelves(h,t,4.515,4,3,.823)
    # Reserve the centre lamp cone for the operator's face.
    pendant(p,11.375,-4.883,2.495,c,1)
    pendant(p,11.375,-1.821,2.744,c,0)
    p.box(11.284,-3.338,3.651,1.638,3.252,.126,c,cut=.143)
    p.box(11.273,-3.338,3.566,1.233,2.867,.048,p.lit,cut=.097)


def showroom(p,t):
    c,led=fabric(p,t)
    ceiling(p,c)
    front_case(p.moved(11.397,-7.136),t)
    counter_pair(p,t)
    rug(p,c,8.769,-3.651,3.299,5.624)
    pendant(p,8.177,-5.801,2.878,c)
    pendant(p,8.177,-1.531,2.917,c)
    p.box(6.142,-4.816,.456,.513,2.065,.904,p.wood,True,.043)
    p.box(6.153,-4.816,.923,.568,2.121,.044,p.brass,cut=.037)
    if t.key=='selvedge':
        goods.garment(p.moved(6.179,-4.742,.951,263.),3)
    else:
        for i in range(3):
            goods.specimen(p.moved(6.173,-5.46+i*.663,.951,-93.),t.key,i)
    # Small signboard and a warmer band below the workroom transom.
    v=p.moved(11.43,.448,.0)
    cabinet(v,c,led,3.981,.834,.529)
    for j in range(4):
        x=(j-1.5)*.84
        if t.key in ("selvedge","orchid","trundle","lucent"):
            goods.specimen(v.moved(x,.004,.841,yaw=7.*(j-2)),t.key,j+7,True)
        elif t.key=="tempo":
            goods.scanner(v.moved(x,.004,.841,yaw=13.*(j-2)))
        else:
            goods.specimen(v.moved(x,.004,.841,yaw=4.*(j-2)),t.key,j+7)
    p.box(8.011,-7.772,2.942,2.158,.241,.063,p.brass)


def mark(p,key,c,k):
    p=p.elevation(0.,-.138,.0)
    # Each tenant has a recognizable blade, visible from both directions.
    p.drum(0.,0.,.015,.386,.386,.122,c,24)
    p.ring(0.,0.,.084,.39,.39,.035,.047,p.brass,28)
    p.ring(0.,0.,.089,.316,.316,.011,.014,p.bronze,26)
    def line(a,b,w=.027):
        p.beam((*a,.101),(*b,.101),w,k,.019)
    def ring(x,y,r):
        p.ring(x,y,.099,r,r,.019,.02,k,14)
    if key=='tempo':
        ring(.0,.0,.225)
        line((.0,.0),(.12,.057))
        line((.0,.0),(-.083,.146))
        p.box(.0,.258,.1,.066,.042,.026,k)
    elif key=='selvedge':
        for d in (-1.,1.):
            ring(.083*d,-.128,.072)
            line((.055*d,-.072),(-.123*d,.182))
    elif key=='trundle':
        for i in range(9):
            angle=i*math.tau/9.
            line((.13*math.cos(angle),.13*math.sin(angle)),
                 (.214*math.cos(angle),.214*math.sin(angle)),.061)
        ring(.0,.0,.118)
    elif key=='lucent':
        poly=[(-.236,.071),(-.112,.172),(.112,.172),(.236,.071),(.0,-.207)]
        for a,b in zip(poly,poly[1:]+poly[:1]): line(a,b)
        line(poly[0],poly[3])
        for d in (-1.,1.):line((.126*d,.071),poly[4])
    elif key=='clement':
        for d in (-1.,1.):
            for j in range(3):line((.0,-.122+j*.112),(.116*d,-.024+.112*j),.042)
        line((.0,-.221),(.0,.204))
    else:
        p.box(.0,.0,.095,.361,.098,.028,k)
        p.box(.0,.0,.095,.097,.361,.032,k)


def frontage(p,t,side):
    c,k=fabric(p,t)
    # Signs sit outside the curved frame. Each has a uniquely shaped blade
    # projecting into the pedestrian's line of sight at the same height.
    x=a.DX*side
    entry=side*a.ENTRY_X
    awning=t.key in {"clement","orchid","selvedge"}
    sign=p.moved(x,-8.543,3.667)
    front=sign.elevation()
    front.taper(.0,.0,-.113,6.931,.841,.084,((.0,.0),(.108,.015),(.212,.061)),p.bronze,n=3)
    front.rim(.0,.0,.096,6.791,.738,.026,.048,.034,p.brass)
    front.box(.0,.0,.113,6.683,.648,.024,c,cut=.038)
    sign.text(t.title,0.,-.138,.0,5.15,.508,k)
    for d in (-1.,1.):
        for i in range(3):
            front.box(d*(2.337+.29*i),.0,.141,.181,.034+.061*i,.029,p.brass)
        front.box(d*3.162,0.,-.401,.097,.247,.661,p.bronze)
        sign.drum(d*3.124,-.138,-.331,.031,.031,.032,p.steel,8)
        p.box(d*3.097+x,-8.277,3.283,.117,.537,.072,p.steel)
    p.box(entry,-8.003,3.108,2.357,.125,.342,c,cut=.039)
    p.text(t.label,entry,-8.08,3.112,2.169,.169,k)
    cx=side*11.391
    if awning:
        count=13
        for i in range(count):
            u=cx+(i-(count-1)*.5)*.312
            mat=c if i%2 else p.linen
            t0=.025*(i%2)
            p.beam((u,-7.92,3.01+t0),(u,-8.814,2.684+t0),.311,mat,.068)
            p.box(u,-8.803,2.611,.309,.089,.158,mat,cut=.021)
            p.elevation(u,-8.807,2.538).drum(0.,0.,.0,.155,.072,.067,mat,10)
        for dx in (-1.956,1.956):
            p.beam((cx+dx,-7.929,2.311),(cx+dx,-8.796,2.66),.041,p.brass)
    else:
        p.box(cx,-8.231,2.872,4.191,.782,.108,c,cut=.071)
        p.box(cx,-8.624,2.863,4.167,.039,.036,p.brass)
        for i in range(5):
            p.box(cx+(i-2)*.889,-8.271,2.806,.294,.185,.026,k,cut=.038)
    # Blade axis runs across the pavement, both sign faces are modelled.
    bx=side*6.214
    p.box(bx,-8.491,3.152,.098,1.413,.076,p.bronze)
    p.box(bx,-8.913,2.971,.053,.074,.402,p.brass)
    p.moved(bx,-8.913,2.727,yaw=90.).elevation().drum(.0,.0,.0,.362,.362,.347,c,24)
    for d in (-1,1):
        mark(p.moved(bx,-8.913,2.727,yaw=90.*d),t.key,c,k)
    # Up and down the risers a second, smaller panel identifies the door.
    p.box(side*9.633,-5.529,7.823,7.303,.201,.674,c,cut=.068)
    salons=dict(tempo="CLOCK STUDIO",trundle="REPAIR BAY",selvedge="FITTING ROOM",
                clement="TASTING ROOM",lucent="LENS MAKER",orchid="CONSERVATORY")
    p.text(salons[t.key],
           side*9.633,-5.641,7.815,5.977,.334,k)
    for j in range(6):
        p.box(side*(6.379+j*1.269),-5.645,7.537,.326,.027,.027,p.brass)
    back=dict(tempo="SERVICING",trundle="STORES",selvedge="PATTERNS",
              clement="KITCHEN",lucent="STONES",orchid="REMEDIES")
    p.text(back[t.key],side*8.106,.53,3.35,1.547,.167,p.lit)
    # The small glass blade hangs from the ceiling on two rods.
    for d in (-.61,.61):
        p.box(side*8.106+d,.547,3.722,.011,.011,.72,p.bronze)
    p.text("COLLECT",side*a.TILL[0],-5.515,.714,.65,.107,p.lit)
    # The counter has its own department panel under the far window.
    p.text(t.title,side*11.428,-.038,2.878,3.583,.43,k)
    baffle=p.moved(side*11.432,.016,2.886)
    baffle.box(.0,.0,.0,3.993,.083,.718,c,cut=.033)
    for z in (-.343,.343):
        baffle.box(.0,-.047,z,3.849,.028,.021,p.brass)


def fit(p,t,side):
    wing=p.moved(side=side)
    showroom(wing,t)
    frontage(p,t,side)
    from . import ateliers,keepsakes
    ateliers.workroom(wing,t)
    ateliers.loft(wing.moved(z=a.FLOOR),t)
    keepsakes.build(p,t,side)
    keepsakes.plate(p,t,side)
    if t.key=="tempo":
        from .objects import balance
        balance(p)

