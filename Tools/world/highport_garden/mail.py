"""Night shift. Loose letters and gravity racks rather than a sales bar."""
from __future__ import annotations

import math
import random
from . import plan as a
from .motifs import plaque,sprig,pendant,tile
from .botany import fern,twig


def letter(p,ink=None,r=.221):
    ink=p.wall if ink is None else ink
    p.box(.0,.0,.0,r,r*.697,.012,ink,cut=.008)
    p.face(((-r*.422,r*.307,.008),(r*.423,r*.307,.008),(.0,-r*.037,.008)),p.linen)
    p.box(.196*r,-.104*r,.008,r*.491,.016,.003,p.bronze)
    for j in range(3):
        p.box(-.222*r,(.148-j*.077)*r,.008,r*.247,.007,.003,p.slate)
    p.box(-.337*r,-.202*r,.01,r*.098,r*.114,.007,p.red)
    p.drum(.0,.0,.014,r*.046,r*.046,.011,p.wine,8)


def carrier(p,rng):
    w=rng.uniform(.17,.289)
    h=rng.uniform(.064,.161)
    d=rng.uniform(.107,.204)
    p.box(.0,.0,h*.5,w,d,h,rng.choice((p.linen,p.hull,p.hide,p.sand,p.wall)),cut=.009)
    p.box(.0,.0,h*.5,w+.009,d*.104,h+.005,rng.choice((p.tire,p.bronze,p.fabric)))
    p.box(.0,.0,h*.5,.018,d+.012,h+.008,p.tire)
    p.box(.0,-d*.502,h*.619,w*.441,.012,h*.476,p.hull)
    p.box(.0,-d*.538,h*.611,w*.337,.013,h*.061,p.cobalt)


def case(p,seed):
    """An open case of gravitational mail slots and a hand trolley."""
    rng=random.Random(seed)
    p.taper(.0,.0,.0,2.772,.932,.186,[(.0,.107),(.123,.0),(.818,.0),(.9,.039)],p.wood,True)
    p.box(.0,.0,.824,2.831,.998,.083,p.bronze,cut=.113)
    p.box(.0,.0,.923,2.874,1.027,.14,p.timber,cut=.128)
    p.box(.0,.099,1.842,2.61,.763,1.823,-1,True)
    p.box(.0,.431,1.824,2.647,.137,1.761,p.tire)
    for i in (-1,0,1):
        p.box(i*.858,-.463,.462,.809,.057,.516,p.timber,cut=.055)
        p.box(i*.858,-.497,.627,.32,.054,.047,p.brass)
    for j in range(8):
        p.box((j-3.5)*.371,.106,1.813,.036,.661,1.628,p.bronze)
    for j in range(6):
        h=.997+j*.327
        p.box(.0,.093,h,2.629,.721,.043,p.wood)
        p.box(.0,-.274,h,2.648,.021,.042,p.brass)
        if j==5:
            continue
        for i in range(7):
            x=(i-3)*.371
            p.box(x,-.277,h,.147,.022,.037,p.linen)
            if rng.random()<.237:
                continue
            tray=p.moved(x,rng.uniform(-.131,.078),h+.023,rng.uniform(-8.,8.))
            if rng.random()<.357:
                carrier(tray,rng)
            else:
                count=rng.randrange(1,5)
                tray.box(.0,.0,count*.023,.253,.188,count*.043,
                         rng.choice((p.hide,p.linen,p.wall,p.sand,p.blue,p.hull)),cut=.009)
                for k in range(count):
                    tray.box(.0,-.011,k*.043+.008,.259,.176,.01,p.linen)
                letter(tray.moved(.0,.0,count*.044,rng.uniform(-7.,7.)))
    plaque(p.moved(.0,-.043,2.837),"B   04   NIGHT" if seed==801 else "A   01   DAWN",2.728,.326,p.cobalt,True)
    for s in (-1.,1.):
        p.box(s*.962,.029,2.788,.059,.152,.429,p.steel)
    for k in range(2):
        p.box(.0,-.511,.203+k*.307,2.457,.036,.021,p.brass)


def counter(p):
    """Public side is -Y. The low central section leaves the clerk's face,
    hands and eye line clear at normal player and crew heights."""
    p.taper(.0,.0,.0,3.573,.914,.163,[(.0,.131),(.112,.042),(.171,.0),
                                    (.688,.0),(.791,.049),(.858,.013)],p.wood,True,3)
    p.rim(.0,.0,.141,3.586,.932,.048,.167,.057,p.brass)
    p.rim(.0,.0,.263,3.586,.932,.047,.164,.017,p.warm)
    p.rim(.0,.0,.714,3.572,.916,.041,.164,.041,p.brass)
    p.box(.0,.0,.893,3.769,1.041,.117,p.bronze,True,cut=.216,segments=3)
    p.box(.0,.0,.941,3.728,1.015,.067,p.timber,cut=.214,segments=3)
    p.box(.0,.068,.976,1.949,.798,.023,p.fabric,cut=.117)
    plaque(p.moved(.0,-.52,.522),"NIGHT MAIL",1.778,.357,p.cobalt,True)
    for s in (-1.,1.):
        for j in range(9):
            p.box(s*(1.041+j*.069),-.454,.478,.038,.069,.327,p.bronze)
        p.elevation().drum(1.296*s,.47,.51,.197,.197,.041,p.wood,12)
        sprig(p.moved(1.296*s,-.538,.47),.154,p.brass,p.warm)
    # Receiving tray. The brass handle is on the customer's side.
    p.taper(.613,-.301,1.011,.592,.539,.077,[(.0,.046),(.047,.0),(.265,.004)],p.bronze)
    p.elevation().box(.613,1.162,.587,.541,.211,.069,p.graphite,cut=.027)
    p.box(.613,-.629,1.206,.451,.072,.057,p.black)
    p.box(.613,-.666,1.232,.457,.021,.011,p.warm)
    p.text("RECEIPT",.613,-.635,1.112,.377,.067,p.linen)
    p.box(.613,-.288,1.286,.478,.423,.048,p.steel,cut=.068)
    p.box(.613,-.284,1.309,.372,.301,.023,p.cobalt,cut=.026)
    p.label("01",.613,-.283,1.322,.168,.102,p.hull)
    # Counterweight, fixed shaft and die of the hand press. A separate
    # brass platen moves down onto the letter throughout the stamping action.
    p.taper(-.667,-.102,.991,.54,.618,.089,[(.0,.042),(.058,.0),(.107,.018)],p.bronze)
    p.box(-.667,-.185,1.101,.48,.407,.038,p.steel,cut=.018)
    p.drum(-.667,.109,1.334,.067,.067,.614,p.graphite,12)
    p.box(-.667,-.058,1.615,.183,.453,.134,p.bronze,cut=.059)
    p.drum(-.667,-.193,1.644,.102,.102,.145,p.steel,12)
    p.drum(-.667,-.193,1.536,.052,.052,.402,p.black,12)
    p.elevation().drum(-.667,1.62,.294,.049,.049,.02,p.warm,12)
    plaque(p.moved(-.667,-.438,1.041),"STAMP",.493,.111,p.cobalt)
    # A colleague's mug, desk light and reply postcards left after break.
    p.drum(-1.418,.137,1.005,.159,.159,.036,p.brass,14)
    p.drum(-1.418,.137,1.066,.069,.069,.156,p.indigo,12)
    p.ring(-1.418,.137,1.148,.071,.071,.008,.017,p.hull,16)
    p.elevation().ring(-1.339,1.079,-.137,.053,.049,.009,.024,p.indigo,12)
    p.drum(-1.513,-.151,1.005,.162,.162,.047,p.bronze,14)
    p.beam((-1.513,-.151,1.029),(-1.633,-.051,1.471),.036,p.brass,n=8)
    p.beam((-1.633,-.051,1.471),(-1.285,.0,1.626),.051,p.brass,n=8)
    p.box(-1.221,.0,1.603,.392,.224,.115,p.fabric,cut=.063)
    p.box(-1.223,.0,1.542,.329,.194,.039,p.warm,cut=.047)
    for i in range(5):
        letter(p.moved(1.292+.073*math.sin(2.3*i),-.186+i*.023,1.+i*.018,17.-i*6.),p.sand if i%2 else p.wall)
    p.drum(1.437,.136,1.073,.118,.118,.187,p.steel,12)
    fern(p.moved(1.437,.136,1.16),778,.316)


def press(p):
    p.drum(.0,.0,.048,.097,.097,.103,p.steel,12)
    p.drum(.0,.0,.164,.086,.086,.172,p.bronze,12)
    p.drum(.0,.0,.153,.091,.091,.042,p.amber,12)
    p.drum(.0,.0,-.011,.099,.099,.036,p.wine,12)


def note(p):
    """Address side on the pad. The same folded piece can be moved to the tray."""
    letter(p,r=.298)
    p.drum(.084,.019,.018,.031,.031,.016,p.cobalt,12)
    p.ring(.084,.019,.026,.031,.031,.008,.012,p.warm,12)


def starboard(p):
    """Glass counter placing a night filter over the artificial sun."""
    p.box(.0,.0,.14,1.722,.609,.277,p.tire,True,cut=.172)
    p.taper(.0,.0,.156,1.673,.571,.138,[(.0,.016),(.308,.082),(.653,.013)],p.hull,True)
    p.box(.0,.0,.832,1.789,.659,.171,p.wood,True,cut=.135)
    p.elevation().box(.0,1.061,.0,1.831,.458,.507,p.bronze,True,cut=.063)
    p.elevation().box(.0,1.061,.262,1.777,.415,.061,p.black,cut=.058)
    p.elevation().drum(.0,1.059,.314,.142,.142,.072,p.steel,16)
    p.elevation().drum(.0,1.059,.356,.107,.107,.034,p.warm,16)
    for s,key in ((-1.,"DUSK"),(1.,"DAWN")):
        p.text(key,s*.509,-.296,1.061,.521,.132,p.linen)
        p.box(s*.512,-.301,.975,.56,.017,.023,p.cyan if s<0 else p.amber)
    for x in (-.582,.582):
        p.box(x,.174,1.415,.052,.08,.26,p.brass)
    plaque(p.moved(y=.142,z=1.576),"DAYLIGHT",1.497,.266,p.fabric,True)
    for i in range(7):
        x=(i-3)*.188
        p.drum(x,.0,1.311,.031,.031,.057,p.brass if i%2 else p.hull,9)


def exchange(p):
    """Wet hampers and specimen labels under the sorting balcony."""
    p.box(.0,.0,.117,3.713,1.411,.234,p.graphite,True,cut=.263)
    p.taper(.0,.0,.186,3.981,1.662,.416,[(.0,.132),(.241,.0),(.521,.0)],p.hull,True)
    p.rim(.0,.0,.624,4.052,1.711,.088,.416,.162,p.bronze)
    p.box(.0,.0,.714,3.924,1.544,.064,p.tire,cut=.344)
    for i in range(4):
        x=(i-1.5)*.888
        p.rim(x,.0,.747,.831,1.426,.031,.103,.081,p.steel)
        for j in range(5):
            y=(j-2)*.231
            p.box(x,y,.791,.737,.197,.037,p.blue,cut=.051)
            for s in (1.,-1.):
                fern(p.moved(x+s*.168,y,.828),867*i+j*172+int(s),.316+.084*math.sin(i+j*.624))
        p.box(x,-.794,.856,.063,.036,.31,p.steel)
        plaque(p.moved(x,-.811,.991),("MINT","ROSE","THYME","TEA")[i],.584,.158,p.cobalt)
    for s in (-1.,1.):
        p.box(1.727*s,.634,1.462,.126,.13,1.61,p.slate)
        p.box(1.727*s,.0,2.247,.126,1.392,.118,p.bronze)
    for y in (-.447,.0,.447):
        p.box(.0,y,2.198,3.671,.214,.121,p.steel,cut=.028)
        p.box(.0,y,2.133,3.423,.143,.056,p.white,cut=.038)

