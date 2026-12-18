"""Moving parts are separate meshes, with pivots at the shaft and the tray."""
import math
from . import plan as a


def plate(p,title):
    p.text(title+" ARCADE",.0,-7.061,7.291,9.376,.694,p.lit)
    # The projecting rivets keep a useful depth extent on the asset and
    # nest in the matching bronze surround on every district arch.
    for s in (-1.,1.):
        p.elevation(s*4.994,-7.051,7.29).drum(.0,.0,.0,.069,.069,.076,p.brass,8)


def parcel(p):
    p.box(.0,.0,.131,.449,.568,.262,p.sand,cut=.037,segments=3)
    for h in (.058,.223):
        p.rim(.0,.0,h,.456,.576,.008,.039,.014,p.hide)
    p.box(.0,.0,.132,.066,.579,.267,p.indigo)
    p.box(.0,.0,.132,.458,.066,.271,p.indigo)
    q=p.moved(.088,.127,.269,yaw=-11.)
    q.box(.0,.0,.004,.151,.201,.008,p.linen,cut=.011)
    q.drum(-.032,.051,.01,.024,.024,.011,p.wine,14)
    for j in range(5):
        q.box(-.012,-.006-.015*j,.009,.118-.021*(j%3),.006,.003,p.graphite)
    p.drum(.0,.0,.142,.039,.039,.297,p.brass,14)
    p.drum(.0,.0,.294,.026,.026,.011,p.lit,12)


def balance(p):
    # Broad aquamarine ticks indicate the interval when the player may
    # set the clock. No dependence on a HUD colour or local-language clue.
    x,y,z=a.BALANCE
    for d in (-1.,1.):
        p.box(x+d*.226,y+.128,5.269,.081,.112,.314,p.bronze,cut=.017)
        p.box(x+d*.226,y+.099,5.146,.233,.242,.07,p.brass,cut=.026)
    q=p.elevation(x,y,z)
    q.drum(.0,.0,-.134,.471,.471,.209,p.wood,32)
    q.ring(0.,0.,-.079,.482,.482,.051,.144,p.brass,36)
    q.drum(.0,.0,-.062,.437,.437,.046,p.indigo,32)
    q.ring(.0,.0,-.035,.37,.37,.009,.019,p.bronze,36)
    for i in range(-12,13):
        r=q.moved(yaw=6.*i)
        h=.092 if i%3==0 else .059
        r.box(.0,.39-h*.5,-.027,.011,h,.026,p.lit if abs(i)>2 else p.cyan)
    for i in (-1,1):
        q.moved(yaw=15.*i).box(.0,.331,-.027,.025,.168,.028,p.cyan)
    q.box(.0,-.168,-.031,.563,.113,.027,p.bronze,cut=.012)
    q.box(.0,-.168,-.019,.54,.096,.019,p.slate,cut=.009)
    p.text("SET ON BLUE",x,y+.007,z-.168,.483,.067,p.lit)
    q.drum(.0,-.301,-.018,.041,.041,.045,p.brass,16)
    p.box(x,y+.053,z+.61,1.331,.093,.21,p.cobalt,cut=.039)
    p.text("HOUSE TIME",x,y-.004,z+.61,1.236,.111,p.white)
    p.beam((x,y+.061,z+.371),(x,y+.061,z+.589),.08,p.bronze)


def pointer(p):
    q=p.elevation()
    q.drum(.0,.0,.004,.061,.061,.045,p.brass,24)
    q.drum(.0,.0,.037,.044,.044,.027,p.lit,24)
    q.box(.0,.135,.003,.022,.451,.022,p.brass)
    q.box(.0,.185,.014,.012,.351,.009,p.white)
    q.face([(-.029,.34,.019),(.029,.34,.019),(.0,.409,.019)],p.lit)
    q.drum(.0,-.078,.002,.023,.023,.033,p.brass,10)


def crest(p):
    # On the ordinary arches these form a fixed watchmakers' crest. At
    # Uptown, individual hands follow the same local clock as Tern House.
    q=p.elevation(.0,-6.27,10.164)
    for length,angle,ink,width in ((.724,2.076,p.lit,.092),(1.183,-.922,p.white,.064)):
        x,y=math.sin(angle),math.cos(angle)
        q.beam((-.113*x,-.113*y,.348),(length*x,length*y,.352),width,ink,.048)
    q.drum(.0,.0,.38,.112,.112,.087,p.brass,20)


def gondola(p):
    # The tiny car hangs from its own rail. Two differently coloured
    # lanterns indicate which direction the model is travelling.
    p.box(.0,.0,-.148,.343,.123,.133,p.indigo,cut=.034,segments=3)
    p.box(.0,.0,-.198,.318,.119,.053,p.wine,cut=.033)
    for x in (-.098,.0,.098):
        p.box(x,.0,-.132,.078,.127,.041,p.lit,cut=.007)
    p.box(.0,.0,-.081,.322,.122,.018,p.brass,cut=.034)
    for s in (-1.,1.):
        p.box(.16*s,.0,-.174,.028,.069,.018,p.beacon if s>0 else p.white)
        p.box(.092*s,.0,-.045,.024,.041,.072,p.slate)
        p.elevation(.092*s,.0,.0).drum(.0,.0,.0,.032,.032,.058,p.graphite,10)
        p.box(.092*s,-.03,.0,.022,.012,.012,p.brass)


def relief(q):
    # Amber waterlines surround an ivory relief model of the shore.
    # Individual towers and the pier stop flank the high line.
    for i in range(19):
        y=.077+.041*math.cos(i*.588)
        x=1.664-.185*i
        high=.047+.031*(1.+math.sin(i*1.217))+.006*i
        q.box(x,y+.184,.965+high*.5,.186,.509,high,q.sand,cut=.015)
        q.box(x,y+.181,.977+high,.181,.495,.041,q.sage,cut=.013)
        if i%3==1:
            q.drum(x+.027,y+.223,high+1.087,.054,.069,.176,q.fabric,8)
        if i in (1,2,5,6,7,11,12,13,16,17):
            continue
        for j in (0,1):
            cell=q.moved(x,y+.053+j*.179,high+.99)
            h=.101+j*.113+.327*math.sin(i*.848-j*.43)**4
            cell.box(.0,.0,h*.5,.121,.122,h,q.stone,cut=.014)
            cell.box(.0,.0,h+.027,.104,.101,.053,q.brass,cut=.016)
            if h>.3:
                for m in range(3):
                    cell.box(.0,.0,h-.053*(m+1),.123,.124,.014,q.cobalt,cut=.014)
    # Paired port cranes, marble dome, vaulted shop, pitched lodging.
    for x in (1.286,1.49):
        q.box(x,.063,1.223,.056,.059,.427,q.brass)
        q.beam((x,-.099,1.286),(x,.261,1.516),.039,q.orange)
        q.beam((x,-.093,1.289),(x,-.091,1.173),.012,q.steel,n=6)
    cap=q.moved(.613,.119,1.173)
    cap.box(.0,.0,.023,.534,.222,.052,q.hull)
    for j in range(7):
        cap.box((j-3)*.068,.0,.174,.039,.147,.256,q.stone)
    cap.box(.0,.0,.333,.529,.228,.073,q.linen,cut=.026)
    cap.drum(.0,.0,.406,.138,.117,.112,q.brass,18)
    cap.drum(.0,.0,.473,.101,.096,.064,q.stone,14)
    cap.drum(.0,.0,.527,.036,.036,.058,q.brass,12)
    hall=q.moved(-.558,.146,1.171)
    hall.box(.0,.0,.123,.54,.226,.234,q.indigo,cut=.016)
    hall.box(.0,-.117,.094,.378,.014,.105,q.lit)
    for j in range(7):
        x=(j-3)*.071
        hall.box(x,-.133,.092,.018,.023,.15,q.brass)
        hall.elevation(x,.0,.224).drum(.0,.0,.0,.049,.058,.226,q.steel,10)
    lodge=q.moved(-1.383,.203,1.116)
    lodge.box(.0,.0,.223,.364,.322,.457,q.linen,cut=.023)
    lodge.taper(.0,.0,.438,.412,.388,.032,((.0,.0),(.137,.139)),q.indigo)
    for j in range(3):
        for i in range(4):
            lodge.box(.079*(i-1.5),-.161,.119+.112*j,.041,.014,.072,q.darkport)
    # The free width of the cable path is 170 mm. The track remains
    # visible over the harbour even when the clock is switched off.
    q.beam((-1.705,-.229,1.532),(1.705,-.229,1.532),.033,q.brass)
    for x in (-1.697,1.697):
        q.drum(x,-.229,1.257,.03,.03,.571,q.steel,10)
        q.drum(x,-.229,1.537,.063,.064,.047,q.brass,10)
        q.drum(x,-.229,1.579,.038,.038,.037,q.lit,10)
        q.box(x,-.209,1.02,.377,.277,.08,q.stone,cut=.051)
    for i in range(19):
        q.box((i-9)*.193,-.394,.974,.101,.027,.019,q.blue,cut=.007)
    q.box(.0,-.516,.98,3.291,.171,.025,q.darkport,cut=.034)
    q.label("TERN HOUSE    ARCADE    CROWN QUAY",.0,-.513,.997,3.113,.098,q.lit)
    for i,x in enumerate((-.483,.466)):
        q.box(x,-.506,1.008,.015,.118,.014,q.brass)
    # A projecting marker reads from the head of the stairs.
    q.box(-1.715,.247,1.813,.032,.035,1.479,q.brass)
    blade=q.moved(-1.743,.26,2.352,yaw=-90.)
    blade.box(.0,.0,.0,1.751,.082,.38,q.indigo,cut=.061)
    blade.text("RIDGE LINE",.0,-.047,.0,1.514,.193,q.lit)
    blade.box(.0,.0,-.166,1.633,.087,.021,q.brass)
