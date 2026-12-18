"""Shallow fitted storefront fixtures in the original display boxes."""
from __future__ import annotations

from random import Random
from math import cos,sin,pi

from .craft import CHAR,WOOD,SACK,IVORY,SLATE,WOOL,rivet,crest,plate,prism
from .keepsakes import turned,manuscript,tray,teapot
from ..waterfront_mesh import oval


def frame(p,material,metal,slats=False):
    # Measured host slot includes 110 mm into the wall. Short fixing
    # rails on the back touch either the plaster or the exposed sheet.
    for z in (-.343,.416):
        p.box(.0,.032,z,1.674,.152,.072,material)
    p.box(.0,-.023,.0,1.756,.031,1.041,CHAR)
    if slats:
        for i in range(14):
            p.box((i-6.5)*.121,-.041,.0,.117,.01,1.01,p.woodgrain)
    for s in (-1.,1.):
        x=s*.881
        p.box(x,-.111,.0,.056,.208,1.132,material,cut=.009)
        p.box(x,-.216,.0,.023,.016,1.097,metal)
        for z in (-.457,.282,.372):
            p.box(x,-.121,z,.061,.211,.042,metal,cut=.004)
            rivet(p.elevation(),x,z,.229,.011,CHAR)
    p.box(.0,-.117,-.539,1.852,.227,.071,material,cut=.014)
    p.box(.0,-.118,.539,1.824,.222,.065,material)
    p.box(.0,-.119,.581,1.87,.244,.028,metal,cut=.011)
    p.box(.0,-.232,-.536,1.815,.014,.012,metal)
    p.box(.0,-.183,.496,1.377,.027,.03,CHAR)
    p.box(.0,-.197,.481,1.292,.016,.012,p.warm)


def board(p,x,h,w,mat):
    p.box(x,-.128,h-.018,w,.204,.036,mat,cut=.006)
    p.box(x,-.229,h-.015,w-.031,.008,.013,p.bronze)


def coax(p,x,y,z,rad,mat):
    """Test leads hooked over an isolated reel, the last two turns loose."""
    p=p.elevation(x,y,z)
    p.drum(.0,.0,.033,.027,.027,.141,p.weathered,12)
    p.drum(.0,.0,.104,.049,.049,.014,p.bronze,12)
    for j in range(4):
        r=rad-.005*j
        p.ring(.0,-.741*rad,.043+.016*j,r,r,.012,.013,mat if j!=1 else p.tire,24)
    for s,h in ((-1.,.056),(1.,.01)):
        a=(s*rad,-rad*.811,.044)
        b=(s*(rad-.011),-rad*1.848-h,.048)
        c=(s*(rad-.039),-rad*2.139-h,.056)
        p.beam(a,b,.013,mat,n=7)
        p.beam(b,c,.014,mat,n=7)
        p.box(*c,.019,.044,.02,p.bronze)


def voltmeter(d,x,z,w,h,mark,angle):
    q=d.moved(x,z,.163)
    q.box(.0,.0,.0,w,h,.046,CHAR,cut=.018)
    q.box(.0,.0,.023,w-.025,h-.031,.008,q.linen)
    dial=q.moved(.0,.032-h*.5,.029)
    for a in range(-45,46,9):
        arm=dial.moved(yaw=a)
        arm.box(.0,h*.642,.001,.005,.013,.002,mark if a<-19 else q.tire)
    hand=dial.moved(yaw=angle)
    hand.box(.0,h*.302,.002,.006,h*.67,.002,mark)
    rivet(dial,.0,.0,.005,.011,q.bronze)


def radio(p):
    frame(p,p.trim,p.weathered)
    board(p,.0,-.078,1.717,p.trim)
    # A two-channel signal tester and a part-opened relay box.
    q=p.elevation()
    q.box(-.393,-.291,.137,.858,.382,.167,p.weathered,cut=.026)
    q.box(-.393,-.291,.214,.804,.352,.026,p.tire)
    q.box(-.396,-.192,.231,.681,.07,.012,CHAR)
    for j in range(42):
        x=-.717+.0157*j
        q.box(x,-.18,.239,.004,.019 if j%5 else .031,.005,p.linen)
    q.box(-.492,-.192,.242,.011,.057,.007,p.warm)
    for x,r in ((-.704,.047),(-.556,.083),(-.196,.083),(-.072,.039)):
        q.drum(x,-.352,.229,r,r,.024,p.bronze,16)
        q.drum(x,-.352,.242,r*.79,r*.79,.013,p.tire,16)
        q.moved(x,-.352,.247,yaw=360.*r).box(.0,r*.419,.002,.006,r*.569,.004,p.linen)
    for j in range(4):
        q.box(-.385,-.422+.048*j,.238,.122,.021,.013,p.blue if j==1 else p.trim)
    for x in (-.702,-.333):
        z=.184
        q.box(x+.047,z,.095,.357,.503,.095,p.trim)
        voltmeter(q,x+.047,z+.091,.321,.211,p.orange,-26. if x<-.5 else 17.)
        for j in range(7):
            q.box(x-.079+.041*j,z-.091,.146,.018,.054,.021,p.tire)
        q.box(x+.047,z-.178,.151,.274,.03,.016,p.tire)
        q.box(x+.051,z-.175,.164,.144,.017,.01,p.lit if x>-.5 else p.bronze)
    for j in range(2):
        x=.28+j*.325
        coax(p,x,-.112,.323,.134-.013*j,p.orange if j==0 else p.blue)
    for j in range(2):
        for i in range(3):
            x=.218+.236*i
            z=-.402+.181*j
            reach=.223-.037*((i+j)%3)
            q.box(x,z,reach*.5+.017,.226,.169,reach-.035,p.trim)
            q.box(x,z,reach,.222,.161,.018,p.weathered)
            q.box(x,z+.017,reach+.01,.135,.068,.014,p.tire)
            q.box(x,z+.027,reach+.017,.094,.029,.009,p.sand)
            q.box(x,z-.033,reach+.018,.091,.026,.02,p.bronze)


def codices(p,left,z,n,rng,wide=False):
    x=left
    for j in range(n):
        h=rng.uniform(.193,.294) if not wide else rng.uniform(.274,.393)
        w=rng.uniform(.039,.065)
        d=rng.uniform(.116,.169)
        mat=rng.choice((p.wine,p.indigo,p.hide,p.woodgrain,p.linen,p.sage,p.cobalt))
        y=-.064-d*.5
        p.box(x+.5*w,y,z+.5*h,w-.005,d-.005,h-.012,p.linen)
        p.box(x+.5*w,y-.5*d,z+.5*h,w,.016,h,mat,cut=.005)
        for s in (-1.,1.):
            p.box(x+.5*w+(w-.004)*.5*s,y,z+.5*h,.004,d,h,mat)
        p.box(x+.5*w,y-.5*d-.009,z+.754*h,w*.77,.022,.012,p.bronze)
        p.box(x+.5*w,y-.5*d-.009,z+.612*h,w*.579,.014,.026,p.linen if mat!=p.linen else CHAR)
        p.box(x+.5*w,y-.5*d-.009,z+.113*h,w*.873,.014,.007,p.bronze)
        x+=w+.003
    return x


def library(p):
    frame(p,WOOD,p.bronze,True)
    rng=Random(1939)
    # Mixed travelogues, hand-bound ledgers, rolled maps and two unread
    # letters left beneath the reader's shelf.
    for z in (-.14,.198):
        board(p,.0,z,1.713,WOOD)
    codices(p,-.826,-.5035,9,rng)
    codices(p,.378,-.5035,7,rng)
    for j in range(5):
        z=-.5035+.041*j
        manuscript(p,.036,-.139,z,(-2.4,3.,7.,-1.,-6.)[j],(p.wine,p.hull,p.hide,p.cobalt,CHAR)[j],.321,.142,.041)
    a=codices(p,-.788,-.14,4,rng)
    codices(p,a+.041,-.14,6,rng)
    codices(p,.378,-.14,8,rng)
    q=p.elevation()
    q.box(.082,-.061,.142,.467,.151,.141,p.woodgrain,cut=.009)
    q.box(.082,-.061,.214,.443,.129,.018,p.wood)
    crest(q,.082,-.061,.222,.049,p.sand,p.bronze,p.tire)
    for i in range(6):
        q.moved(-.065+i*.06,.057,.141,yaw=(i-3)*4.).box(.0,.0,.0,.047,.159-.012*(i%3),.124,p.linen)
    # Curved rolled maps on the top shelf lie horizontally.
    for j in range(5):
        q=p.section(-.841,-.134,.243)
        dz=.069*(j//2)
        y=.042*(-1 if j%2 else 1)
        q.drum(y,dz,.217,.042,.042,.4-j*.018,p.sand if j%2 else p.linen,10)
        for x in (.139,.289):
            q.drum(y,dz,x,.046,.046,.014,WOOD,10)
    codices(p,-.331,.198,10,rng)
    codices(p,.269,.198,9,rng)


def larder(p):
    frame(p,p.woodgrain,p.bronze,True)
    for z in (-.158,.17):
        board(p,.0,z,1.713,p.woodgrain)
    for i,x in enumerate((-.733,-.531,-.379,-.189,.011)):
        r=.071+(.005 if i%2 else .0)
        h=.164+.023*(i%5)
        q=p.moved(x,-.14,.17)
        hue=(p.blue,p.plaster,p.sage,p.sand,p.red)[i]
        q.loft([oval(.0,.0,a*h,v*r,v*r,10)for a,v in (
            (.0,.831),(.067,.992),(.661,1.),(.746,.742),(.889,.678),(.954,.681))],hue)
        q.drum(.0,.0,h*.946,.052,.052,.031,WOOD,10)
        q.drum(.0,.0,h+.014,.027,.027,.013,p.bronze,8)
        q.box(.0,-r,.371*h,.064,.008,.042,p.linen)
        q.box(.0,-r-.005,.379*h,.048,.004,.008,CHAR)
    for i,x in enumerate((.255,.452,.702)):
        turned(p,x,-.141,.17,.076 if i%2 else .082,.206-.028*i,p.sand if i==1 else p.cobalt,p.bronze)
    for i in range(3):
        x=-.692+.252*i
        for j in range(4-i):
            tray(p,x,-.138,-.158+j*.022,.111,.089,IVORY if j%2 else p.blue)
    teapot(p,.146,-.135,-.158,-11.,p.plaster)
    for i in range(3):
        x=.383+i*.174
        turned(p,x,-.137,-.158,.065,.113+.013*i,p.plaster if i!=1 else p.blue,p.bronze)
    for i in range(4):
        x=-.612+.407*i
        q=p.moved(x,-.137,-.5035)
        q.box(.0,.0,.087,.384,.172,.174,SACK,cut=.016)
        q.box(.0,.0,.171,.381,.183,.019,p.woodgrain,cut=.006)
        for j in range(3):
            y=.178+j*.034
            q.box((j-1)*.014,.005,y+.018,.299,.142,.036,(WOOL,p.wine,p.linen,p.sage)[(i+j)%4],cut=.011)
        q.box(.0,-.088,.079,.069,.009,.041,p.sand)
        q.box(.0,-.095,.082,.051,.006,.009,WOOD)


def pieces():
    yield "radio",radio
    yield "library",library
    yield "larder",larder
