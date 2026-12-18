"""Twinned waiting rooms sheltering the transit staircase and ticket readers."""
from __future__ import annotations

from .directory import display
from .datum import NEWS, STREET, STATION_FLOOR
from .metalwork import guard, lamp, pier, sunburst


def stair(p):
    # Existing 13-step stair retains its own treads and buried collision.
    # Fit thin fall protection to previously ankle-high curbs on both sides.
    for side in (-1.,1.):
        x=side*1.514
        guard(p,x,-12.685,-19.685,2.497,.159,timber=True)
        for k in range(14):
            v=k/13.
            y=-12.685-v*7.
            z=2.334*(1.-v)
            p.box(x,y,z+.226,.232,.225,.378,p.bronze,cut=.043)
            if k%2==0:
                p.box(x,y,z+.251,.261,.186,.054,p.lit)
        # Return balustrade around the exposed end of the station plinth.
        a=p.moved(7.186*side,-12.541,2.337,yaw=90.)
        guard(a,.0,-5.701,5.701,.0,timber=True)
        guard(p,12.798*side,-12.538,-9.063,2.337,timber=True)
        # Long walnut ribs attach to the concrete cheek of the platform.
        q=p.moved(x=7.143*side,y=-12.722)
        q.box(.0,.0,1.131,10.97,.252,2.379,p.wood,True,cut=.072)
        for k in range(47):
            t=(k-23)*.23
            q.box(t,-.155,1.141,.122,.107,2.197,p.timber,cut=.034)
        q.box(0.,-.214,2.225,10.94,.086,.119,p.brass)
        q.box(0.,-.219,2.141,10.82,.052,.046,p.warm)
    # The stock stair meets its receiving pavement on a cut edge.
    # Set a flush landing stone over that joint, including rounding error.
    p.box(.0,-19.724,-.062,2.781,.859,.142,p.stone,True)
    for y in (-19.885,-20.006):
        p.box(.0,y,.011,2.719,.029,.005,p.brass)
    # Shallow pan of brass around the open side. No raised curbs cross
    # either accessible aisle between the two waiting rooms.
    for side in (-1.,1.):
        p.box(side*2.013,-18.046,.004,.082,9.684,.009,p.brass)
        p.box(side*2.193,-18.046,.004,.028,9.684,.008,p.bronze)
    for i in range(3):
        p.ring(.0,-22.842,.005,1.998-.117*i,1.998-.117*i,.052,.01,p.bronze,64)
    p.moved(yaw=180.).label("CONCORD",0.,22.836,.016,2.942,.342,p.bronze)


def lights(p):
    """Physical soffit and working fixtures over the transit turnstiles."""
    floor=STATION_FLOOR-STREET
    for y in (-11.812,-9.823):
        p.box(.0,y,floor+4.221,14.106,.399,.174,p.bronze,cut=.14)
        for j in range(5):
            x=(j-2)*2.476
            p.box(x,y,floor+4.135,2.194,.348,.091,p.graphite,cut=.113)
            p.box(x,y,floor+4.082,1.98,.237,.036,p.white,cut=.089)
    # Low-slung rib hoods stop uplighting the rear surface of the glass.
    for side in (-1.,1.):
        x=side*6.876
        p.box(x,-6.143,floor+4.139,.23,6.428,.127,p.bronze)
        for k in range(2):
            lamp(p,x,-6.083+k*2.431,floor+4.05,.234,.822)
    p.box(.0,-5.577,floor+4.187,13.885,.397,.165,p.bronze,cut=.112)
    for j in range(5):
        x=(j-2)*2.525
        p.box(x,-5.614,floor+4.053,1.841,.221,.099,p.white,cut=.078)


def canopy(p,side):
    x=side*7.384
    y=-18.879
    q=p.moved(x,y)
    for post_x in (-3.828,3.828):
        for post_y in (-4.374,4.658):
            pier(q.moved(x=post_x,y=post_y),5.44,.939)
            q.beam((post_x,post_y,3.806),(post_x*.661,post_y,5.399),.194,p.brass)
            q.beam((post_x,post_y,4.021),(post_x,post_y*.781,5.378),.134,p.bronze)
        q.box(post_x,.185,5.396,.338,10.741,.317,p.hull)
        q.box(post_x,.185,5.187,.184,10.617,.112,p.bronze)
        q.box(post_x,.185,5.106,.126,10.492,.041,p.lit)
    for v in (-4.374,4.658):
        q.box(0.,v,5.368,8.871,.404,.366,p.hull)
        q.box(0.,v,5.172,8.232,.238,.153,p.bronze)
    q.box(.0,.161,5.632,9.129,10.687,.254,p.wood,cut=.371,segments=5)
    q.taper(.0,.161,5.716,9.27,10.757,.464,[(.0,.0),(.162,.0),(.436,.331)],p.hull,n=5)
    q.rim(.0,.161,5.637,9.294,10.78,.161,.466,.099,p.brass,4)
    for k in range(33):
        q.box((k-16)*.213,.131,5.41,.146,10.266,.241,p.timber,cut=.037)
    for v in (-2.706,2.623):
        lamp(q,.0,v,5.335,.895,1.259)
    # Ornamental eaves shelter the adjacent walk, uninterrupted along -Y.
    for v in (-4.73,4.197):
        sign=q.moved(y=v,yaw=180. if v>0 else .0)
        sign.elevation().box(.0,4.794,.0,6.784,.861,.299,p.darkport,cut=.189,segments=4)
        sign.elevation().rim(.0,4.794,.149,6.732,.812,.04,.179,.034,p.brass,4)
        sign.text("TIDE EDITIONS" if side<0. else "CITY GUIDE",.0,-.177,4.795,5.047,.391,p.warm)
        rear=sign.moved(yaw=180.)
        rear.text("CONCORD  19",0.,-.173,4.932,4.942,.278,p.wall)
        rear.text("EXPRESS AND COAST LINE",0.,-.172,4.589,4.839,.161,p.cyan)
        for k in (-1.,1.):
            sunburst(sign.elevation(k*2.777,-.185,4.795),.245)


def news(p):
    """Books and ferry timetables with a person behind a real counter."""
    q=p.moved(*NEWS,yaw=90.)
    q.box(0.,-.179,.408,4.416,.627,.823,p.wood,True,cut=.061,segments=3)
    for j in range(39):
        q.box((j-19)*.111,-.509,.413,.057,.077,.713,p.timber,cut=.021)
    q.taper(.0,-.176,.798,4.578,.794,.097,[(0.,.02),(.095,.0),(.124,.027)],p.stone,True,n=4)
    q.box(0.,-.553,.822,4.384,.069,.066,p.brass)
    q.box(0.,-.519,.776,4.319,.071,.033,p.warm)
    q.box(0.,-.553,.433,1.84,.104,.496,p.blue,cut=.055)
    q.text("NEWS",0.,-.612,.427,1.083,.233,p.white)
    # The inner face of the display cases is open to the vendor.
    q.box(0.,2.037,1.463,4.522,.162,2.983,p.wood,True,cut=.057)
    q.box(0.,1.768,.413,4.583,.574,.947,p.bronze,True,cut=.079)
    q.box(0.,1.717,2.819,4.608,.652,.567,p.timber,True,cut=.082)
    q.text("TIDE EDITIONS",0.,1.372,2.842,3.65,.253,p.lit)
    tones=(p.sage,p.wood,p.red,p.cobalt,p.linen,p.blue,p.oxide,p.hull)
    for k in range(4):
        z=.928+.403*k
        q.box(.0,1.77,z,4.551,.609,.052,p.timber,True)
        q.box(.0,1.467,z,4.551,.047,.058,p.brass)
        q.box(.0,1.492,z-.046,4.552,.044,.027,p.warm)
        for i in range(30):
            if (i*23+k*53)%11<2:
                continue
            x=(i-14.5)*.142
            h=.226+.023*((i*5+k)%6)
            q.box(x,1.725,z+.021+h*.5,.124,.334,h,tones[(i*7+k)%8])
            q.box(x,1.547,z+.106,.082,.041,.025,p.brass)
    for v in range(4):
        x=(v-1.5)*1.501
        q.box(x,1.757,1.691,.072,.544,1.739,p.bronze)
    for side in (-1.,1.):
        for i in range(3):
            x=side*(1.018+.436*i)
            for k in range(3+(i+int(side))%4):
                b=q.moved(x,-.221,.921+.046*k,yaw=(k%3-1)*4.)
                b.box(0.,0.,.024,.33,.46,.046,tones[(i*7+k*3)%8],cut=.013)
                b.box(.0,-.224,.024,.293,.021,.027,p.linen)
                b.box(.0,.057,.049,.259,.113,.006,p.brass)
    q.box(.337,-.149,.973,.383,.331,.106,p.graphite,cut=.029)
    for i in range(5):
        for j in range(4):
            q.box(.331+(i-2)*.061,-.141+(j-1.5)*.058,1.038,.047,.044,.029,p.warm if i==4 else p.steel)


def build(p):
    stair(p)
    lights(p)
    canopy(p,-1.)
    canopy(p,1.)
    news(p)
    display(p,7.312,-17.034)

