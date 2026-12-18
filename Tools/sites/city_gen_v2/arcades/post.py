"""East sorting office. A working baggage counter fitted to the south
retaining wall of the warehouse. Keep the street locker and its reader.
Ground drops .94 m across this elevation. Above the first 1.3 m the
building itself sets back 40 cm from the outer face of the foundation.
"""
from . import goods

FRAME=(436.,1728.6,35.832,.0)
CLERK=(430.473,1727.84,35.8898)
READER=(436.,1726.895,37.278)
LOCKER=30330
WAREHOUSE=6457
FRONTAGE=((LOCKER,"mkst_parcel_drop_locker_bank_4m",(436.,1727.30,35.832,.0)),
          (WAREHOUSE,"cg1_sorting_warehouse_interior_44m",(437.45,1742.,37.,90.)))
LIGHTS=(((430.543,1726.662,38.396),1770.,3.626,[1.,.759,.512]),
        ((436.,1726.204,38.276),1020.,3.064,[.746,.851,1.]))


def check(base):
    for index,name,frame in FRONTAGE:
        slot=base['instances'][index]
        if base['block_part_ids'][slot[0]]!=name or tuple(slot[2:])!=frame:
            raise ValueError("East sorting office frontage moved")


def bird(p):
    # A winged letter in relief, taking the shape of a tern in flight.
    q=p.elevation()
    q.drum(.0,.0,.032,1.853,1.853,.35,p.bronze,40)
    q.ring(.0,.0,.245,1.766,1.766,.074,.126,p.brass,40)
    q.drum(.0,.0,.22,1.661,1.661,.065,p.cobalt,40)
    q.ring(.0,.0,.277,1.408,1.408,.022,.067,p.lit,40)
    q.box(.0,.0,.34,2.066,1.26,.127,p.wall,cut=.157,segments=3)
    for side in (-1.,1.):
        for i in range(4):
            x=side*(1.709-.118*i)
            z=.324-.253*i
            q.moved(x,z,.297,yaw=11.*side).box(.0,.0,.0,1.677-.157*i,.181,.096,p.brass,cut=.082,segments=4)
        q.beam((.955*side,.487,.414),(.0,-.15,.414),.116,p.bronze,.022)
        q.beam((.916*side,-.562,.412),(.343*side,.051,.412),.064,p.bronze,.019)
    q.drum(.0,-.148,.463,.176,.176,.091,p.red,16)


def bays(p):
    # The brow over the south-facing workers' windows is also a runner
    # for the mail chutes. Opaque reveals cover the original blind wall.
    high=1.45
    p.box(high,.305,8.895,43.626,.22,14.814,p.stone,True)
    for z,d,h,m in ((5.591,1.021,.192,p.bronze),(6.047,.426,.083,p.brass),
                    (10.716,.971,.136,p.bronze),(11.027,.712,.256,p.cobalt),
                    (15.822,.678,.177,p.steel),(16.018,1.341,.215,p.cobalt)):
        p.box(high,.411-d*.5,z,43.894,d,h,m,cut=.097,segments=3)
    for i in range(9):
        x=high+5.393*(i-4)
        p.box(x,.015,10.677,.286,.685,10.431,p.bronze,True,.064,3)
        p.box(x,-.302,10.736,.151,.17,10.529,p.brass,cut=.041)
        p.box(x,.106,15.548,.624,.879,.571,p.stone,cut=.107)
        p.box(x,-.25,15.531,.425,.363,.291,p.bronze,cut=.055)
        if i==8:
            break
        mid=x+2.6965
        # High ribbons of louvred glazing. Different rows of blinds
        # indicate occupied rooms behind the old dispatch gallery.
        for lower,z,h in ((True,8.29,3.651),(False,13.394,3.23)):
            if 2<=i<=4 and lower:
                continue
            q=p.elevation(mid,.2,z)
            q.box(.0,.0,.053,4.76,h,.146,p.slate,cut=.213,segments=4)
            q.box(.0,.0,.102,4.481,h-.225,.096,p.darkport,cut=.164,segments=3)
            q.rim(.0,.0,.167,4.593,h-.134,.073,.173,.124,p.bronze,3)
            for j in range(3):
                u=1.45*(j-1)
                open_=(j*13+i*7+3*lower)%9
                q.box(u,-.007,.161,1.372,h-.451,.081,
                      p.cobalt if open_>1 else p.graphite,cut=.057)
                if open_<=3:
                    q.box(u,.862,.205,1.291,.124,.016,p.lit)
                for k in range(1+(open_%5)):
                    q.box(u,h*.5-.417-k*.244,.274,1.368,.147,.151,
                          p.steel if k%2==0 else p.slate)
            for k in range(4):
                q.box((k-1.5)*1.45,.0,.282,.086,h-.25,.21,p.graphite)
            q.box(.0,-.417,.261,4.413,.076,.124,p.bronze)
            p.box(mid,-.162,z-h*.5-.051,4.914,.976,.099,p.brass,cut=.081)
    # Paired brackets step outward from the wall under the sign.
    p.box(-1.25,-.404,8.435,15.842,.297,4.21,p.graphite,True,.097)
    p.elevation().box(-1.25,8.423,.625,15.833,4.364,.176,p.cobalt,cut=.592,segments=6)
    p.elevation().rim(-1.25,8.423,.709,15.521,4.035,.066,.472,.063,p.brass,5)
    for i in range(6):
        p.box(-3.675,-.743,6.985+i*.574,.09,.064,.16,p.brass)
    p.text("RIVER MAIL",1.226,-.737,8.856,9.689,1.176,p.lit)
    p.text("EAST SORTING OFFICE",1.226,-.738,7.472,8.969,.476,p.hull)
    for i in range(2):
        p.box(1.226,-.737,7.973+i*1.668,9.61,.046,.034,p.brass)
    bird(p.moved(-6.351,-.822,8.447))


def chute(p,w,tag):
    # Corrugated shutters and steel guards protect the vehicle doors.
    # Shutters are visibly latched. The warehouse's west door stays open.
    p.box(.0,-.094,2.234,w,.296,4.65,p.slate,True)
    p.box(.0,-.261,1.924,w-.261,.075,3.833,p.graphite)
    for i in range(16):
        p.box(.0,-.319,.12+i*.233,w-.384,.064,.201,p.steel if i%4 else p.slate)
    p.box(.0,-.258,4.215,w-.086,.35,.718,p.cobalt,True,.111,4)
    p.text(tag,.0,-.441,4.197,w-.795,.354,p.hull)
    for s in (-1.,1.):
        x=s*(w*.5-.121)
        p.box(x,-.254,1.953,.161,.338,4.057,p.steel,True,.037)
        p.box(x,-.427,.498,.178,.104,1.196,p.orange,cut=.041)
        p.box(x,-.394,3.47,.091,.101,.334,p.amber,cut=.031)
        p.box(x*.754,-.363,.541,.139,.108,1.108,p.bronze,cut=.026)
    p.box(.0,-.363,.43,w-.274,.154,.165,p.graphite,True,.036)
    p.box(.0,-.427,.433,.432,.107,.244,p.bronze,cut=.039)
    p.box(.0,-.491,.427,.126,.034,.071,p.black)


def shelves(p,w,n):
    # Slips and mixed-size luggage on the dispatch wall. The staff aisle
    # stays clear between the front desk and these shallow pigeonholes.
    p.box(.0,-.016,1.218,w,.109,2.75,p.wood,True)
    for j in range(n+1):
        p.box((j-n*.5)*w/n,-.211,1.592,.024,.339,1.984,p.bronze)
    for k in range(6):
        z=.612+.376*k
        p.box(.0,-.194,z,w,.426,.042,p.timber,True,.016)
        if k==5:
            break
        for j in range(n):
            x=(j-(n-1)*.5)*w/n
            r=(k*7+j*5+n)%13
            q=p.moved(x,-.223,z+.024,yaw=(r%4-1)*3.)
            if r<3:
                continue
            if r>10:
                goods.case(q,.402,.258,.244)
            elif r<8:
                goods.bundle(q,w/n-.086-.03*(r%3),.286,.217+.032*(r%4),(p.sand,p.hide,p.linen)[r%3])
            else:
                for m in range(1+r%3):
                    t=q.moved(z=.037*m,yaw=-6.+m*4.)
                    t.box(.0,.0,.018,w/n*.78,.267,.036,p.linen,cut=.011)
                    t.box(.061,.0,.022,.042,.28,.034,p.wine)
    p.box(.0,-.218,.202,w,.421,.82,p.wood,True)
    p.box(.0,-.451,.453,w,.039,.052,p.brass)


def desk(p):
    p.box(.0,.0,.394,3.537,.573,.928,p.wood,True,.072,3)
    p.taper(.0,.0,.842,3.683,.676,.074,
            ((.0,.057),(.031,.0),(.071,.0),(.118,.01)),p.stone,True)
    p.box(.0,.0,.097,3.618,.596,.181,p.bronze,True,.047)
    p.box(.0,.0,.914,3.706,.697,.024,p.brass,cut=.081,segments=4)
    for j in range(17):
        p.box((j-8)*.197,-.289,.528,.159,.059,.642,
              p.timber if j%2 else p.wood,cut=.026)
    q=p.elevation(.0,-.318,.481)
    q.box(.0,.0,.015,1.776,.433,.073,p.brass,cut=.071,segments=3)
    q.box(.0,.0,.056,1.716,.382,.025,p.fabric,cut=.067,segments=3)
    p.text("TERN HOUSE",.0,-.392,.491,1.497,.164,p.lit)
    goods.case(p.moved(-1.314,.029,.961,yaw=13.),.548,.346,.325)
    goods.tin(p.moved(.926,.057,.961),.072,.196,p.sage)
    goods.bouquet(p.moved(1.54,.038,.961),2)
    # The weighing plate and its drum. Each face has a different tick
    # count so a passenger can read gross weight from the other side.
    q=p.moved(-.775,.054,.968,yaw=7.)
    q.box(.0,.0,.075,.416,.261,.145,p.bronze,cut=.031,segments=3)
    q.box(.0,.0,.201,.314,.174,.234,p.red,cut=.036)
    q.box(.0,.0,.337,.419,.288,.069,p.steel,cut=.054,segments=4)
    for angle in (.0,180.):
        r=q.moved(yaw=angle).elevation(.0,-.099,.217)
        r.drum(.0,.0,.013,.139,.139,.054,p.brass,18)
        r.drum(.0,.0,.042,.117,.117,.018,p.linen,20)
        for j in range(-5,6):
            r.moved(yaw=j*21.).box(.0,.092,.054,.006,.023,.012,p.graphite)
        r.moved(yaw=31.).box(.0,.031,.059,.009,.101,.011,p.red)
    q=p.moved(.437,.019,.962,yaw=-12.)
    q.box(.0,.0,.012,.362,.493,.023,p.hide,cut=.012)
    q.box(.0,.0,.029,.329,.486,.011,p.linen)
    for i in range(7):
        q.box(-.021,.071-.041*i,.036,.24-.022*(i%3),.006,.002,p.graphite)
    q.drum(.055,.151,.037,.047,.047,.008,p.wine,12)
    q.beam((.126,-.179,.042),(.149,.031,.042),.012,p.brass,n=6)


def window(p):
    top=3.843
    left,right=-9.548,3.345
    mid=(left+right)*.5
    depth=2.766
    width=right-left
    p.box(mid,.014,2.445,width,.173,5.965,p.graphite,True)
    for x in (left,right,-2.602):
        p.box(x,-.231,2.451,.248,.544,5.665,p.bronze,True,.069,3)
        p.drum(x,-.436,2.415,.119,.119,5.571,p.steel,12)
        for z in (.663,2.646,3.971,4.766):
            p.drum(x,-.436,z,.146,.146,.101,p.brass,12)
    # Four rows of handwritten announcements on the track guide,
    # centred behind the worker with bays of packages at each end.
    x=CLERK[0]-FRAME[0]
    p.box(x,-.113,1.443,1.438,.096,2.472,p.fabric,True,.031)
    p.elevation().rim(x,1.683,.161,1.374,1.698,.039,.097,.046,p.brass)
    p.text("DISPATCH",x,-.167,2.352,1.213,.122,p.lit)
    for j,name in enumerate(("STAR PORT","CROWN","EAST QUAY","HIGH LINE")):
        z=2.124-.231*j
        p.text(name,x-.149,-.169,z,.907,.113,p.hull)
        p.box(x+.441,-.184,z,.203,.055,.072,p.lit if j==1 else p.orange)
    shelves(p.moved(-7.815,-.079,.059),2.992,6)
    shelves(p.moved(-3.758,-.079,.013),1.966,4)
    desk(p.moved(x,-1.545,.0578))
    # Supporting jambs preserve an exit for the clerk on both sides.
    for i,u in enumerate((left,-2.602,right)):
        p.box(u,-1.693,1.516,.149,.213,3.383,p.bronze,True,.046,3)
        p.box(u,-1.691,.237,.282,.321,1.065,p.slate,True,.061,3)
        p.box(u,-1.693,.803,.271,.298,.073,p.brass,cut=.041)
        for side in (-1.,1.):
            if (i==0 and side<.0) or (i==2 and side>.0):
                continue
            p.beam((u,-1.693,2.439),(u+side*.613,-1.693,3.148),.074,p.brass,n=8)
    # A ventilated backing meets the existing locker. Keep the original
    # screen, controls and openable parcels visible below the new frieze.
    p.box(.0,-.461,1.341,4.62,.86,2.719,p.cobalt,True,.131,3)
    p.box(.0,-1.277,.013,4.08,1.144,.254,p.slate,True,.049)
    p.box(.0,-1.421,2.737,4.62,.511,.581,p.fabric,True,.111)
    p.elevation().rim(.0,2.733,1.677,4.577,.518,.019,.08,.043,p.brass)
    p.text("TERN HOUSE",.0,-1.686,2.733,2.136,.21,p.lit)
    for side in (-1.,1.):
        q=p.elevation(1.596*side,-1.688,2.732)
        q.box(.0,.0,.0,.039,.288,.021,p.lit)
        q.beam((-.117,-.029,.0),(.0,-.161,.0),.039,p.lit,.027)
        q.beam((.117,-.029,.0),(.0,-.161,.0),.039,p.lit,.027)
    # A deep, suspended canopy, on a pair of independent tie rods at each
    # end. Work lights stay near the hands, below the daylight shutters.
    p.box(mid,-depth*.422,top-.693,width+.572,depth+.465,.184,p.bronze,True,.143,4)
    p.box(mid,-depth*.461,top-.575,width+.354,depth+.191,.103,p.steel,cut=.121)
    for i in range(11):
        u=left+(right-left)*i/10.
        p.box(u,-depth*.434,top-.531,.067,depth+.163,.072,p.brass)
        if i in (0,4,6,10):
            p.beam((u,.134,5.423),(u,-2.576,top-.606),.087,p.steel,n=8)
        if i in (2,3,7,8):
            p.box(u,-1.848,2.984,.93,.309,.157,p.graphite,cut=.052)
            p.box(u,-1.841,2.894,.838,.174,.062,p.lit if i<5 else p.white,cut=.052)
    p.box(mid,-2.673,3.498,width+.362,.269,.644,p.cobalt,True,.114,4)
    p.elevation().rim(mid,3.481,2.815,width+.173,.603,.031,.088,.051,p.brass)
    p.text("PARCEL OFFICE",x-.478,-2.824,3.496,4.926,.321,p.lit)
    p.text("LEFT LUGGAGE",.068,-2.824,3.496,4.764,.321,p.white)
    p.box(-3.002,-2.843,3.477,.051,.091,.427,p.brass)
    p.box(mid,-2.689,3.118,width+.478,.167,.061,p.brass)
    for i in range(2):
        z=4.338+i*.667
        p.box(mid,.013,z,width-.317,.426,.536,p.graphite)
        for j in range(14):
            p.box(mid+(j-6.5)*.88,-.191,z,.784,.176,.387,
                  p.cobalt if (j+3*i)%9 else p.lit,cut=.061)
        p.box(mid,-.186,z-.124,width-.671,.338,.075,p.bronze)


def build(p):
    bays(p)
    # The skewed municipal base follows the changing street level.
    for x,w,z,tag in ((-17.459,5.529,.316,"INBOUND"),(-12.226,4.565,.221,"LOCAL"),
                      (6.247,5.274,-.177,"AIR MAIL"),(11.803,5.368,-.296,"EXPRESS"),
                      (17.588,5.874,-.419,"SORTING")):
        chute(p.moved(x,.0,z),w,tag)
        p.box(x,.011,2.256,w+.339,.197,6.325,p.slate,True)
        p.box(x,-.21,4.958+z,w+.336,.825,.163,p.bronze,True,.059)
        for i in (-1.,1.):
            p.box(x+i*w*.342,-.402,4.852+z,.72,.233,.057,p.lit)
    window(p)
    panel(p)
    # Baggage return chutes on the blind east corner.
    p.box(21.946,.043,2.333,2.793,.173,6.274,p.graphite,True)
    for j,u in enumerate((21.024,21.656,22.288,22.92)):
        p.drum(u,-.264,2.281,.213,.213,6.211,p.cobalt if j==1 else p.steel,12,True)
        for z in (.096,1.723,3.474,5.152):
            p.drum(u,-.264,z,.246,.246,.114,p.brass,12)
        p.drum(u,-.264,1.941,.217,.217,.161,p.orange,12)
    p.box(21.981,-.342,3.477,2.617,.469,.932,p.bronze,True,.164)
    p.box(21.981,-.553,3.477,2.431,.127,.784,p.graphite,cut=.044)
    p.text("EAST 04",21.981,-.622,3.477,2.044,.391,p.lit)


def panel(p):
    # Re-skin only the unlit centre panel. Individual parcel cabinets,
    # latches, the brass jamb, receipt slot and key deck remain in use.
    p=p.moved(z=.06)
    t=p.elevation(.0,-1.685,1.386)
    t.box(.0,.0,.0,.513,.524,.016,p.cobalt,cut=.017,segments=3)
    t.rim(.0,.0,.007,.484,.492,.006,.019,.005,p.brass)
    p.text("TERN HOUSE",.0,-1.697,1.561,.435,.068,p.white)
    for u,label,material in ((-.114,"HOLD",p.cyan),(.114,"CLAIM",p.lit)):
        p.text(label,u,-1.698,1.227,.17,.046,material)
        t.rim(u,-.013,.008,.213,.202,.003,.011,.005,p.brass)
        t.box(u,-.018,.011,.127,.085,.007,material,cut=.01)
        t.rim(u,.027,.012,.067,.026,.006,.006,.006,material)
        for side in (-1,1):
            t.box(u+side*.037,-.018,.016,.013,.093,.006,p.cobalt)
            t.box(u+side*.037,-.061,.016,.018,.022,.007,material)

