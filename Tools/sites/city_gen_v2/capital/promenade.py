"""The east-west ticket concourse, with repeating steel arches over the water."""
from __future__ import annotations

import math

from .motifs import arrow, balustrade, corner, light, navigation, pile, sign
from .plan import NAMES, SCREEN


def promenade(p):
    # A repeatable 12 metre bay. Only the ribs on the leading edge are
    # structural. This keeps the windows, the two joins and both sills open.
    p.box(.0,.0,-.617,12.,12.,1.234,p.slate,True)
    for i in range(4):
        x=(i-1.5)*3.
        for j in range(4):
            y=(j-1.5)*3.
            p.box(x,y,.004,2.978,2.976,.019,p.stone if j in (1,2) else p.deck,cut=.08)
        for side in (-1.,1.):
            p.box(x,side*2.898,.024,2.966,.115,.015,p.brass)
            p.box(x,side*2.747,.024,2.963,.035,.015,p.blue)
            p.box(x,side*2.578,.024,1.439,.063,.015,p.warm)
            p.box(x,side*5.827,-.415,2.913,.69,.624,p.trim,cut=.081)
    for side in (-1.,1.):
        y=side*4.521
        pile(p.moved(z=-1.178),.0,y,1.054,33.)
        p.box(.0,y,-1.155,12.,1.147,.971,p.graphite)
        for dx in (-1.,1.):
            p.beam((.0,y,-6.891),(dx*5.915,y,-1.412),.743,p.steel)
        p.box(.0,side*6.085,-.166,11.981,.207,.072,p.cyan)
        p.box(.0,side*6.012,-.856,11.984,.107,.394,p.graphite)
        p.box(.0,side*5.601,4.756,11.971,.758,.67,p.graphite)
        p.box(.0,side*5.601,4.42,11.863,.686,.042,p.steel)
        p.box(.0,side*5.601,4.363,11.822,.186,.032,p.warm)
        corner(p,-5.716,side*5.679,.0,4.461,.516)
    # Rolled roof panels. Interior ribs and linear lamps follow the
    # underside. The slightly proud ridges outside take the sun.
    def profile(t):
        return 6.173*math.sin(t),4.649+2.719*math.cos(t)
    samples=[profile(v*math.pi/20.) for v in range(-10,11)]
    for j,((y,z),(v,h)) in enumerate(zip(samples,samples[1:])):
        p.beam((0.,y,z),(0.,v,h),12.,p.cobalt if j%3 else p.slate,.196,True)
        for x in (-5.716,.0):
            p.beam((x,y,z-.166),(x,v,h-.166),.239,p.steel,.247)
            p.beam((x,y,z+.109),(x,v,h+.109),.078,p.bronze,.105)
    for side in (-1.,1.):
        for x in (-5.716,.0):
            p.beam((x,5.334*side,4.381),(x,5.013*side,6.026),.184,p.trim)
            p.beam((x,5.183*side,4.583),(x,3.611*side,6.586),.182,p.steel)
            p.beam((x,3.694*side,6.374),(x,1.045*side,6.374),.169,p.bronze)
            p.beam((x,1.045*side,6.374),(x,2.697*side,6.888),.097,p.brass)
        p.box(.0,1.28*side,6.302,11.973,.219,.15,p.slate)
        p.box(.0,1.28*side,6.216,11.761,.156,.053,p.white)
    p.box(.0,.0,7.491,11.936,1.024,.216,p.bronze,cut=.09)
    p.box(.0,.0,7.629,11.628,.336,.082,p.orange)


def horizon(p):
    for x in (-3.908,.0,3.908):
        p.box(x,.0,.438,3.949,.327,.876,p.stone,True)
        p.box(x,-.127,.906,4.021,.48,.093,p.timber,cut=.039)
        p.box(x,-.198,.768,3.835,.069,.108,p.brass)
        p.box(x,-.245,.69,3.621,.053,.022,p.warm)
        p.window(x,.0,2.714,3.929,3.706)
        p.box(x,.144,.467,3.833,.173,.427,p.armour,cut=.049)
        p.box(x,.248,.469,3.186,.142,.132,p.bronze)
        for j in (0,1):
            sign_dir=(-1)**j
            px=x+1.909*sign_dir
            p.box(px,.0,2.254,.101,.292,4.496,p.steel,True)
            p.beam((px,-.092,2.977),(px-sign_dir*.899,-.092,4.43),.086,p.brass)
            p.beam((px,.155,3.343),(px-sign_dir*.664,.155,4.457),.097,p.trim)
            p.box(px,-.166,2.251,.076,.089,2.573,p.bronze)
    p.box(.0,-.186,1.046,11.924,.091,.069,p.brass)
    p.box(.0,.013,4.413,11.91,.466,.125,p.graphite)


def threshold(p):
    # Arched surround for an exit. The eight metre opening leaves a
    # broad view of an arriving ship from anywhere on the promenade.
    for side in (-1.,1.):
        x=side*4.616
        p.box(x,.0,2.232,1.721,.529,4.464,p.slate,True,cut=.093)
        p.box(x,.0,2.128,1.268,.697,3.859,p.wall,cut=.111)
        p.box(x,.0,2.108,.177,.824,3.571,p.bronze)
        p.box(x,.0,2.164,.041,.867,3.356,p.warm)
        p.beam((side*4.005,.0,2.266),(side*2.527,.0,4.085),.415,p.trim,.319)
        p.box(x,.0,.431,1.799,.981,.862,p.steel,True,cut=.115)
    p.box(.0,.0,4.061,8.99,.67,.683,p.cobalt,True)
    p.box(.0,.0,3.687,7.763,.51,.082,p.brass)
    p.box(.0,.0,3.614,5.261,.327,.048,p.white)


def walkout(p):
    """Thirteen metres from the promenade to the marked apron."""
    # Bridge the chamfer at the apron lip with a slightly raised seam.
    p.box(.0,-.113,-.514,12.,13.232,1.028,p.graphite,True)
    for i in range(6):
        x=(i-2.5)*1.992
        p.box(x,-.109,.014,1.964,13.185,.017,p.armour,cut=.115)
        p.box(x,.0,-.849,1.966,12.799,.683,p.slate,cut=.177)
    for side in (-1.,1.):
        x=side*5.716
        balustrade(p,(x,-6.727,.0),(x,6.505,.0),True)
        p.box(side*2.713,.0,.023,.221,12.994,.028,p.orange)
        p.box(side*2.419,.0,.023,.102,12.994,.028,p.hull)
        for j in range(3):
            y=-5.44+j*4.363
            p.beam((x,y,-.63),(x*.888,y,4.784),.25,p.steel,.341,True)
            p.beam((x*.958,y,.193),(x*.834,y,4.627),.089,p.warm)
            p.beam((x*.878,y,3.056),(x*.489,y,5.023),.271,p.bronze)
            p.box(x,y,.32,.64,.859,1.33,p.cobalt,True,cut=.11)
            p.box(x,y,1.05,.632,.822,.102,p.brass,cut=.09)
        p.box(x,.0,-.348,.826,13.005,.618,p.slate)
        p.box(x+side*.418,.0,-.292,.071,12.891,.155,p.cyan)
        p.beam((x,-5.819,-.59),(side*4.594,3.971,-4.61),.513,p.steel)
        pile(p.moved(z=-1.),x*.817,3.734,1.071,33.,True)
    for i in range(4):
        y=4.449-3.181*i
        p.box(.0,y,5.07,11.054,3.279,.316,p.cobalt,True,cut=.28)
        p.box(.0,y,5.288,10.762,2.98,.211,p.bronze,cut=.26)
        p.box(.0,y,4.884,10.646,.349,.218,p.steel)
        light(p,.0,y,4.728,6.163)
    for j in range(6):
        p.box(.0,5.435-j*2.033,.018,.173,1.277,.023,p.steel)
    # Mounted directly behind each public express console.
    q=p.moved(5.008,.731,1.582,-90.)
    q.box(.0,.0,.0,2.493,.159,3.592,p.slate,True,cut=.069)
    sign(q.moved(z=1.232),"TERMINAL",2.694,.698)
    q.text("EXPRESS",.0,-.096,.688,1.587,.164,p.cyan)
    # The staff work edge is 92 cm from the marked post. The body and the
    # canopy fit outside both stripes on the passenger approach.
    q=p.moved(-3.061,2.851,.0,90.)
    q.box(.0,.0,.117,1.584,.74,.234,p.graphite,True,cut=.126)
    q.box(.0,.0,.556,1.424,.627,.798,p.slate,True,cut=.104)
    q.box(.0,.0,.964,1.629,.783,.108,p.armour,True,cut=.098)
    q.box(.0,-.338,.667,1.379,.156,.343,p.cobalt,cut=.062)
    q.text("CHECK  IN",.0,-.425,.665,1.143,.15,p.warm)
    q.box(.0,-.337,.173,1.264,.107,.059,p.orange)
    q.box(.0,.073,1.032,.693,.343,.074,p.steel,cut=.042)
    q.box(.0,.073,1.075,.626,.263,.042,p.black,cut=.031)
    for i in range(7):
        for j in range(3):
            q.box(.074*(i-3),.072*(j-.17),1.102,.047,.041,.017,
                  p.white if j else p.cyan if i<4 else p.amber)
    q.drum(-.588,.024,1.139,.091,.091,.247,p.bronze,14)
    q.box(-.529,.028,1.392,.406,.118,.264,p.graphite,cut=.044)
    q.box(-.529,-.031,1.392,.347,.031,.207,p.blue)
    q.box(-.528,.091,1.392,.337,.011,.196,p.indigo)
    for j in range(4):
        q.box(-.531,-.047,1.445-j*.041,.211+j*.031,.008,.017,p.cyan)
    # A sunshade curves up toward the aisle without crossing the boundary.
    q.box(.871,.58,1.386,.16,.229,2.758,p.bronze,True,cut=.042)
    q.box(.0,.379,2.641,1.878,1.531,.166,p.cobalt,True,cut=.083)
    light(q,.0,.132,2.527,1.726)
    # ASpaceSite installs a live 68 × 92 cm pad panel on this face. Keep
    # it by the departures desk, clear of the whole landing volume.
    q=p.moved(SCREEN[0],SCREEN[1]+46.5,SCREEN[2],90.)
    q.box(.0,.296,-1.342,1.191,.916,.216,p.slate,True,cut=.141)
    q.box(.0,.369,-1.263,1.036,.709,.151,p.orange,cut=.136)
    q.box(.0,.341,-.909,.668,.419,.647,p.steel,True,cut=.084)
    q.box(.0,.324,.0,.997,.583,1.318,p.graphite,True,cut=.066)
    q.box(.0,.039,.0,.752,.052,1.008,p.black)
    for side in (-1.,1.):
        q.box(side*.421,.024,.0,.043,.091,.989,p.cyan)
        q.box(side*.453,.317,-.654,.103,.543,.236,p.orange)
    q.box(.0,.151,-.547,.753,.633,.061,p.bronze)
    q.box(.0,.078,.617,1.217,.398,.188,p.cobalt)
    q.text("HANGAR",.0,-.139,.618,.794,.122,p.white)
    q.box(.0,.354,.768,1.279,.904,.112,p.steel,cut=.106)


def endcap(p):
    horizon(p)
    p.box(.0,.0,5.128,11.964,.377,1.392,p.graphite,True)
    p.box(.0,.0,6.211,9.414,.367,1.187,p.slate,True)
    p.box(.0,.0,6.857,6.11,.284,.646,p.cobalt,True)
    for side in (-1.,1.):
        p.beam((side*5.787,.0,5.419),(side*1.46,.0,7.136),.407,p.steel)
    sign(p.moved(y=-.29,z=5.131),"CAPITAL  QUAY",5.86,.763)


def nameplate(p,index):
    """The bay number can be read on foot, from orbit and down both aisles."""
    key=f"{index+1:02}"
    # An arriving pilot from the sea and an outbound pilot can both read
    # the designation right side up, at the near end of the deck.
    for angle in (.0,180.):
        plate=p.moved(y=-109.5,z=.062,yaw=angle)
        for x in (-30.,30.):
            plate.label(key,x,-62.,.0,16.249,13.579,p.hull)
            plate.box(x,-70.,.0,15.469,.631,.024,p.orange)
    sign(p.moved(y=7.142,z=4.081,yaw=180.),key+"  "+NAMES[index].upper(),6.721,.912)
    sign(p.moved(y=6.378,z=4.081),"MAIN  TERMINAL",6.639,.914)
    for side in (-1.,1.):
        navigation(p.moved(side*4.612,7.231,2.393,180.),key,.561,True)
        q=p.moved(side*2.812,-5.806,3.742)
        sign(q,key+"  "+NAMES[index].upper(),2.819,.773)
        back=q.moved(y=.149,yaw=180.)
        sign(back,"GATE   "+key,2.799,.773,lit=p.warm)
        for x in (-1.097,1.097):
            q.box(x,.071,.849,.067,.097,1.281,p.bronze)
    identifier(p,index)
    # The number belongs to the outermost fender, facing incoming ships.
    q=p.moved(y=-212.871,z=-2.563)
    q.box(.0,.0,.0,17.317,1.077,4.466,p.graphite,cut=.324)
    sign(q.moved(y=-.621),key+"  "+NAMES[index].upper(),15.128,2.574)


def identifier(p,index):
    """Pendant gate marker, illuminated on both approaches to the pier."""
    key=f"{index+1:02}"
    hue=(p.cobalt,p.wine,p.sage,p.indigo,p.graphite)[index]
    accent=(p.cyan,p.warm,p.white,p.cyan,p.amber)[index]
    for side in (-1.,1.):
        q=p.moved(side*.071,12.5,4.396,side*90.)
        sign(q,key+"   "+NAMES[index].upper(),5.126,.921,back=hue)
        for s in (-1.,1.):
            navigation(q.moved(s*3.176,.0,.0),key,.591,index%2==0)
        q.box(.0,-.044,-.696,7.249,.151,.206,p.slate,cut=.051)
        q.box(.0,-.106,-.639,6.983,.077,.047,accent)
        arrow(q,-side*3.176,-.129,-.698,side<0,accent)
    for s in (-1.,1.):
        p.box(.0,12.5+s*3.16,5.623,.106,.091,2.246,p.bronze)
        p.box(.0,12.5+s*1.61,5.749,.081,.076,1.979,p.trim)
    # Chart over the window sill opposite each gate. Different colours
    # and orbital curves are visible from a ship, the hall and the aisle.
    q=p.moved(.0,17.94,2.715)
    q.box(.0,.0,.0,6.917,.198,2.926,hue,cut=.084)
    for x in (-3.287,3.287):
        q.box(x,.083,.0,.144,.391,3.561,p.bronze)
        q.box(x,-.111,.0,.04,.079,2.849,accent)
    q.text("CAPITAL",1.311,-.108,.957,2.217,.317,p.white)
    q.text("BERTH   "+key,1.311,-.108,.084,2.731,.791,accent)
    q.text(NAMES[index].upper(),1.311,-.108,-.92,2.127,.406,p.white)
    q.box(1.311,-.104,-.542,2.613,.018,.043,p.brass)
    q=q.elevation(-1.716,-.115,.0)
    q.drum(.0,.0,.0,.446,.446,.037,p.brass,32)
    phase=math.pi*(.61+index*.31)
    for j in range(4):
        r=.637+.198*j
        q.ring(.0,.0,.05,r,r,.018,.019,p.steel if j else p.white,36)
        q.drum(r*math.sin(phase),r*math.cos(phase),.07,.069,.069,.027,accent if j%2 else p.white,16)
        phase+=2.438


def directory(p):
    """Departure board across from the hall entrance."""
    q=p.moved(y=-5.357,z=1.436,yaw=180.)
    q.box(.0,.0,.0,7.532,.38,3.064,p.wood,True,cut=.171)
    q.elevation().box(.0,.0,.216,7.296,2.794,.194,p.black,cut=.139,segments=3)
    q.text("CAPITAL   DEPARTURES",.0,-.328,.975,6.467,.377,p.white)
    q.box(.0,-.328,.634,6.385,.036,.027,p.brass)
    for i,name in enumerate(NAMES):
        u=(i-2)*1.317
        q.text(f"{i+1:02}",u,-.331,.273,.715,.295,p.cyan)
        q.text(name.upper(),u,-.332,-.178,1.139,.206,p.warm)
        arrow(q,u,-.348,-.738,i>0)
    for i in (-1.,1.):
        q.box(i*3.808,.0,.0,.147,.266,3.241,p.brass,cut=.045)
        panel=p.moved(x=i*.082,y=.0,z=3.687,yaw=i*90.)
        sign(panel,"01   ASTER" if i<0 else "02   TO   05",4.997,.738)
        q.box(i*3.837,.0,1.211,.231,.308,.665,p.warm,cut=.077)
        p.box(.0,i*2.035,5.261,.087,.087,2.516,p.bronze)

