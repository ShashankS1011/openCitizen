"""Physical readers, intake desk, wayfinding and the glazed loading throats."""
from __future__ import annotations

from . import dimensions as a


NAMES=("MAIL","PARTS","SUPPLIES")


def accent(p,i):
    return (p.blue,p.orange,p.hull,p.brass)[i]


def arrows(p,x,y,z,n,dir_=1.):
    for k in range(n):
        u=x+k*.166*dir_
        for side in (-1.,1.):
            p.beam((u,y,z+.132*side),(u+.076*dir_,y,z),.021,p.amber,.037)


def reader(p,i):
    """Operator's shoulder-height display. The centre remains clear for live text."""
    trim=accent(p,i)
    title="CLOCK IN" if i==3 else "0"+str(i+1)+"  "+NAMES[i]
    p.taper(.0,.0,-.012,1.924,.913,.138,
            [(.0,.0),(.139,.0),(.177,.081),(.26,.081),(.359,.145),(.981,.145)],
            p.slate,True,n=4)
    p.taper(.0,-.076,.91,1.982,.913,.119,
            [(.0,.089),(.066,.0),(.127,.0),(.156,.025)],p.hull,True,n=4)
    p.box(.0,-.075,1.04,1.943,.919,.027,trim,cut=.109,segments=3)
    p.elevation().box(.0,.582,.335,1.339,.546,.077,p.graphite,cut=.091,segments=3)
    p.elevation().box(.0,.577,.391,1.16,.396,.044,trim,cut=.068,segments=3)
    p.text("GOODS" if i!=3 else "SHIFT",.0,-.418,.577,.897,.147,p.darkport if i!=0 else p.white)
    p.elevation().box(.0,1.436,.0,1.923,.916,.417,p.graphite,True,cut=.139,segments=3)
    p.elevation().box(.0,1.434,.201,1.807,.778,.117,p.steel,cut=.087,segments=3)
    p.elevation().box(.0,1.434,.268,1.772,.746,.034,p.black,cut=.082,segments=3)
    p.elevation().box(.0,1.677,.287,1.618,.172,.019,trim,cut=.035,segments=2)
    p.text(title,.0,-.305,1.679,1.37,.106,p.black if i in (1,2) else p.white)
    # Status line at y=-.302 z=1.431. The chromed lower lip ends before it.
    p.box(.0,-.297,1.279,1.451,.027,.012,p.brass)
    for k in range(14):
        p.box(-.653+.054*k,-.307,1.204,.026,.014,.041,p.amber if k<9 else p.trim)
    arrows(p,.398,-.301,1.203,2)
    p.box(.0,.2,1.52,1.548,.19,.572,p.slate,cut=.069)
    for k in range(8):
        p.box(-.559+.16*k,.303,1.562,.076,.079,.249,p.trim,cut=.012)
    p.drum(.572,-.392,1.071,.111,.111,.041,p.graphite,16)
    p.drum(.572,-.392,1.093,.087,.087,.027,p.blue,16)
    p.ring(.572,-.392,1.107,.075,.075,.012,.016,p.cyan,16)
    for k in range(8):
        p.box(-.773+k*.136,-.388,1.083,.112,.144,.029,p.graphite,cut=.014)
        p.box(-.773+k*.136,-.393,1.101,.067,.078,.011,p.amber if k==0 else p.trim,cut=.005)


def intake(p):
    q=p.moved(*a.COUNTER)
    q.taper(.0,.0,.0,3.632,.636,.089,
            [(.0,.047),(.246,.047),(.284,.0),(1.019,.0)],p.wood,True,n=3)
    q.box(.0,.0,.106,3.611,.614,.2,p.black,cut=.051)
    for k in range(31):
        q.box((k-15)*.114,-.349,.621,.081,.063,.747,p.timber,cut=.021)
    q.taper(.0,-.044,.992,3.824,.811,.113,
            [(.0,.019),(.037,.0),(.098,.0),(.119,.014)],p.stone,True,n=4)
    q.box(.0,-.371,.94,3.499,.041,.031,p.warm)
    q.box(.0,-.381,.54,2.701,.05,.408,p.darkport,cut=.024)
    q.text("PARCEL INTAKE",.0,-.419,.545,2.236,.17,p.wall)
    # Docket printer, scale and a tray of luggage seals.
    q.taper(.911,-.036,1.096,.619,.474,.069,[(.0,.0),(.208,.0),(.303,.045)],p.graphite,n=3)
    q.box(.916,-.212,1.336,.41,.251,.162,p.steel,cut=.033)
    q.box(.938,-.342,1.381,.233,.029,.046,p.amber)
    q.box(.924,-.342,1.292,.346,.016,.024,p.black)
    q.box(-1.204,.0,1.163,.656,.446,.124,p.slate,cut=.052)
    q.box(-1.204,.0,1.258,.621,.404,.093,p.steel,cut=.044)
    for i in range(4):
        q.drum(-.699+i*.117,-.135,1.155,.042,.042,.116,p.blue if i else p.orange,12)
        q.drum(-.699+i*.117,-.135,1.221,.036,.036,.037,p.silver,12)
    # A glass-fronted intake shelf leaves the clerk's face unobstructed.
    q.box(.0,1.931,1.718,4.201,.367,3.476,p.graphite,True,cut=.091)
    for row in range(5):
        for k in range(7):
            x=(k-3)*.563
            z=.377+row*.607
            q.elevation(x,1.675,z).box(0.,.0,.041,.538,.569,.181,p.steel,True,cut=.043)
            q.box(x,1.553,z,.452,.066,.473,p.slate if (k+row)%5 else p.cobalt,cut=.019)
            q.box(x-.082,1.495,z+.101,.197,.053,.049,p.orange if k%3 else p.wall)
            q.box(x+.143,1.502,z+.097,.038,.047,.129,p.black)
            q.box(x-.067,1.491,z-.062,.215,.039,.028,p.brass)
    for x in (-1.899,1.899):
        q.box(x,.947,1.628,.161,2.224,3.249,p.hull,True,cut=.057)
        q.box(x,-.177,1.328,.077,.078,2.528,p.blue)
    q.box(.0,.721,3.347,4.252,2.713,.337,p.hull,True,cut=.121)
    q.box(.0,.65,3.172,3.889,2.387,.18,p.wood,cut=.098)
    q.box(.0,.427,3.091,2.971,.373,.056,p.white)
    q.elevation().box(.0,3.329,.648,4.109,.416,.173,p.darkport,cut=.09)
    q.text("FREIGHT DESK",.0,-.749,3.334,3.748,.26,p.warm)


def header(p):
    # The wayfinding board is legible from the customs doorway.
    q=p.moved(x=-1.891,y=8.363)
    for x in (-2.693,2.693):
        q.drum(x,.0,5.401,.071,.071,1.414,p.steel,10)
        q.drum(x,.0,5.118,.107,.107,.184,p.brass,10)
    for side in (-1.,1.):
        q.box(side*3.791,.0,4.241,.193,.376,1.632,p.orange,cut=.062)
    q.elevation().box(.0,4.247,.0,7.663,1.618,.309,p.graphite,cut=.236,segments=4)
    for sign,label in ((q,"RIM DISPATCH"),(q.moved(yaw=180.),"CUSTOMS")):
        sign.elevation().box(.0,4.267,.186,7.307,1.46,.141,p.darkport,cut=.133,segments=3)
        sign.text(label,.0,-.272,4.538,6.071,.46,p.white)
        sign.text("PAID  SHIFTS" if sign is q else "PASSENGER LINE",.0,-.278,3.892,5.928,.269,p.lit)


def berth(p,i):
    colour=accent(p,i)
    # A narrow machinery band at either side of the central reader.
    for s in (-1.,1.):
        q=p.moved(x=s*3.409,y=18.826)
        q.taper(.0,.0,.0,1.706,5.352,.223,
                [(.0,.0),(.191,.0),(.358,.131),(.919,.131),(1.031,.066)],p.slate,True,n=4)
        q.box(.0,.0,1.052,1.526,5.068,.097,p.graphite,True,cut=.13)
        for x in (-.68,.68):
            q.box(x,.0,1.137,.133,5.213,.173,p.hull,True,cut=.041)
            q.box(x,.0,1.222,.099,5.137,.061,colour)
        for j in range(21):
            dy=(j-10)*.224
            q.beam((-.614,dy,1.111),(.614,dy,1.111),.197,p.steel,n=8)
        q.elevation().box(.0,.512,2.656,1.19,.517,.099,p.black,cut=.113)
        q.text("0"+str(i+1),-.271,-2.717,.512,.422,.274,p.lit)
        arrows(q,.106,-2.719,.512,3)
        for j in range(2):
            box=q.moved(y=(-1.162+j*2.016)*s,z=1.208)
            parcel(box,i+j*(1 if s>0 else 2))
    q=p.moved(y=21.667)
    for x in (-3.487,3.487):
        q.box(x,.0,3.07,.348,.626,6.181,p.graphite)
        q.box(x,-.308,2.917,.19,.134,4.651,colour)
        q.box(x,-.401,1.776,.126,.041,.328,p.lit)
        q.box(x,-.401,2.221,.126,.041,.328,p.lit)
    for s in (-1.,1.):
        q.beam((3.511*s,-.189,3.936),(2.16*s,-.189,5.494),.279,p.hull)
    q.elevation().box(.0,5.118,.281,6.674,1.414,.332,p.graphite,cut=.184,segments=3)
    q.elevation().box(.0,5.131,.453,6.409,1.236,.155,p.black,cut=.119)
    q.elevation().box(-2.436,5.127,.574,1.418,1.103,.12,colour,cut=.11)
    q.text("0"+str(i+1),-2.436,-.646,5.112,1.217,.696,p.black if i else p.white)
    q.text(NAMES[i],.533,-.583,5.279,4.157,.531,p.white)
    # The live loading order occupies the lower half of this board.
    reader(p.moved(y=a.READER_Y),i)


def parcel(p,kind):
    h=.493+.067*(kind%3)
    p.taper(.0,.0,.0,.97,1.17,.107,
            [(.0,.029),(.067,.0),(h-.07,.0),(h,.049)],(p.hull,p.slate,p.cobalt,p.bronze,p.graphite)[kind%5],n=2)
    for x in (-.321,.321):
        p.box(x,.0,h*.5,.076,1.19,h+.032,p.orange if kind%2 else p.blue,cut=.018)
    p.box(.0,-.581,h*.537,.396,.041,h*.61,p.linen)
    p.box(.0,-.606,h*.682,.337,.023,.046,p.black)
    for i in range(8):
        p.box(-.147+i*.041,-.611,h*.425,.011+.005*(i%3),.019,h*.194,p.black)


def fit(p):
    intake(p)
    header(p)
    reader(p.moved(*a.CLOCK),3)
    for i,x in enumerate(a.BAYS):
        berth(p.moved(x=x),i)

