"""Courtyard shops, the open tea pavilion and the express overlook."""
from __future__ import annotations

import math

from .. import quiet_signs
from ..capital.motifs import arrow
from .craft import canopy, lanterns, panel, rail, shade
from .plan import ALLEY, LAND, NOODLE, PRIZE, WEST, X

TEA=(-369.49,777.978,ALLEY,90.)
TEA_HALL=(-369.49,777.978,ALLEY)
KIOSKS=((-335.377,783.164,23.67),(-335.377,779.922,23.67))


def lamp_shop(p):
    """A working turner and drying rack, never in the through aisle."""
    p.box(.0,-1.133,.462,3.666,.762,.913,p.timber,True,cut=.048)
    p.box(.0,-1.136,.936,3.761,.835,.096,p.wood,True,cut=.056)
    p.box(.0,-1.541,.792,3.577,.043,.084,p.amber)
    for i in range(18):
        p.box(.198*(i-8.5),-1.514,.411,.059,.033,.546,p.wood)
    panel(p.moved(x=-.735,y=-1.521,z=.462),1.537,.497,"HOOP REPAIRS",p.white,p.red)
    p.box(.0,1.558,1.812,4.719,.294,3.724,p.wood,True)
    p.box(.0,1.419,1.687,4.473,.151,3.291,p.red)
    for side in (-1.,1.):
        for y in (1.372,-1.447):
            p.box(side*2.126,y,1.938,.172,.18,3.876,p.graphite,True)
            p.box(side*2.126,y,.221,.231,.251,.445,p.bronze,True)
        p.beam((side*2.126,-1.447,2.961),(side*2.126,-.621,3.681),.096,p.bronze)
    p.box(.0,.0,3.781,4.914,3.993,.264,p.bronze,True)
    for i in range(13):
        x=(i-6)*.369
        p.box(x,-.19,3.927,.339,4.299,.139,p.red if i%3 else p.oxide,cut=.043)
    # The maker needs a clear silhouette and enough space to turn.
    # Keep finished samples to the sides, with smaller trial pieces
    # and unfinished brass hoops in separate labelled cubbies.
    for side in (-1.,1.):
        for x in (.744,2.023):
            p.box(side*x,1.087,1.481,.083,.598,2.932,p.timber,True,cut=.022)
        for j in range(4):
            z=.451+.741*j
            q=p.moved(side*1.391,1.068,z)
            q.box(.0,.0,.0,1.343,.578,.074,p.wood,True)
            q.box(.0,-.291,.0,1.328,.044,.061,p.brass)
            q.box(.0,-.222,-.047,1.242,.056,.044,p.warm)
            if j==3:
                for i in range(3):
                    q.box((i-1)*.393,.0,.186,.336,.426,.297,p.timber,cut=.041)
                    q.box((i-1)*.393,-.222,.213,.228,.028,.117,p.linen)
                    q.box((i-1)*.393,-.241,.161,.097,.014,.046,p.brass)
                continue
            for i in range(2):
                x=(i-.5)*.628
                if j==i+int(side>0.):
                    for k in range(4+j):
                        q.ring(x,-.031,.086+.053*k,.214,.214,.024,.028,p.brass,16)
                    panel(q.moved(x,-.337,.062),.397,.166,"RIMS",p.linen,p.indigo)
                else:
                    height=.34 if side<.0 and i==0 else .486 if j==1 else .438
                    hue=(p.linen,p.amber,p.warm,p.wine,p.red)[(3*i+j+int(side))%5]
                    shade(q.moved(x,.0,.044+height*.581),height*.427,height,hue,14,False)
    for i in range(9):
        p.box((i-4)*.149,1.281,1.394,.123,.053,2.512,p.timber,cut=.017)
    panel(p.moved(y=1.141,z=2.357),1.561,.322,"NIGHT LIGHTS",p.warm,p.wine)
    p.box(.0,1.138,.661,1.46,.374,1.252,p.wood,True)
    for i in range(6):
        for a in (-1.,1.):
            q=p.moved(a*.347,.92,.191+i*.182)
            q.box(.0,.0,.0,.652,.088,.156,p.timber)
            q.box(.0,-.063,.0,.136,.047,.04,p.brass)
    p.box(.681,-1.274,.998,.476,.214,.022,p.indigo,cut=.043)
    for j in range(3):
        p.box(.648,-1.251+j*.047,1.018,.327,.019,.017,p.brass if j%2 else p.sand)
    for k in range(5):
        p.ring(1.336,-1.163,1.039+k*.031,.274,.274,.034,.028,p.bronze,20)
    shade(p.moved(-1.434,-1.03,1.228),.186,.421,p.warm,14,False)
    for k in range(4):
        p.drum(-.947+.113*k,-.981,1.088,.042,.043,.204,p.blue if k%2 else p.red,8)
    panel(p.moved(y=-1.947,z=3.387),4.393,.699,"THE LANTERN SHOP",p.warm,p.red)
    lanterns(p.moved(y=-1.671),4.204,3.07,.76,.236,True,2)


def atelier(p):
    """Separate rooms behind awnings stepped to meet the crooked avenue."""
    # Line up with the lantern maker and avoid the rotated station apron.
    for j,(x,y,width,name) in enumerate(((-371.591,737.103,5.524,"IRON AND SILK"),
            (-372.876,742.876,5.356,"WORKSHOP"))):
        q=p.moved(x,y,LAND,90.)
        q.box(.0,2.765,3.852,width,2.131,7.747,p.oxide,True,cut=.229)
        q.box(.0,1.63,1.977,width-.224,.189,3.952,p.wood,True)
        q.box(.0,.021,3.88,width+.167,4.35,.261,p.trim,True)
        for k in range(16):
            q.box((k-7.5)*width/16.,-.142,4.086,width*.059,4.429,.187,
                  p.bronze if (j+k)%4 else p.oxide,cut=.055)
        for side in (-1.,1.):
            q.box((width*.5-.18)*side,-1.344,1.908,.169,.149,3.816,p.graphite,True)
            q.box((width*.5-.18)*side,-1.344,.238,.241,.226,.476,p.red,True)
        panel(q.moved(y=-1.96,z=3.372),width-.472,.66,name,p.white,p.blue if j else p.red)
        # A lived-in upper level faces the gallery across the stairs.
        q.box(.0,.688,5.591,width-.173,2.541,3.194,p.sand,True,cut=.194)
        q.box(.0,-.617,5.853,width-.648,.194,2.081,p.darkport)
        for i in range(4):
            x=(i-1.5)*(width-.757)*.25
            q.box(x,-.719,5.843,(width-1.014)*.25,.083,1.896,p.blue if (i+j)%3 else p.lit)
            q.box(x,-.78,5.661,.054,.066,1.797,p.wood)
        q.box(.0,-.806,5.11,width-.332,.482,.142,p.wood)
        q.box(.0,.035,7.214,width+.171,2.706,.186,p.slate,True)
        q.box(.0,-.317,7.344,width-.229,3.366,.096,p.red)
        rail(q,(-width*.47,-1.968,4.189),(width*.47,-1.968,4.189))
        for side in (-1.,1.):
            rail(q,(width*.47*side,-1.968,4.189),(width*.47*side,-.581,4.189))
    # Slender ladder sign reading from the station doors.
    q=p.moved(-374.554,727.806,LAND,-47.)
    for x in (-.618,.618):
        q.box(x,.0,3.64,.131,.212,7.28,p.graphite,True)
        q.box(x,.0,.373,.332,.359,.746,p.slate,True,cut=.068)
    q.box(.0,.0,5.17,1.459,.454,4.942,p.red,True,cut=.118)
    quiet_signs.column(q,.0,-.241,5.2075,.458,4.364,"SAFFRON NIGHT MARKET",p.warm)
    q.box(.0,.0,7.63,1.743,.743,.132,p.wood,cut=.053)
    panel(q.moved(y=-.133,z=2.161),1.894,.684,"TEA RUN",p.cyan)
    arrow(q,.0,-.233,1.502,True,p.warm)


def pavilion(p):
    """A terraced tea hall under two stepped roof planes."""
    for sign in (-1.,1.):
        x=sign*4.016
        for y in (-6.961,-2.34,2.34,6.961):
            p.box(x,y,2.286,.301,.315,4.572,p.red,True,cut=.073)
            p.box(x,y,.312,.491,.493,.663,p.graphite,True,cut=.083)
            p.box(x,y,.732,.337,.339,.139,p.brass,cut=.054)
            p.box(x,y,4.0,.413,.469,.382,p.wood,True,cut=.064)
            for s in (-1.,1.):
                p.beam((x,y,3.523),(x,y+.827*s,4.313),.146,p.bronze)
            p.beam((x,y,3.604),(x-sign*.709,y,4.33),.173,p.wood)
        p.box(x,.0,4.427,.499,15.331,.387,p.wood,True)
        p.box(x+.209*sign,.0,4.338,.177,15.443,.105,p.oxide)
        p.box(x,.0,4.186,.12,13.779,.039,p.warm)
        # Raised roof with a paper lantern strip under each eave.
        for k in range(14):
            y=(k-6.5)*1.133
            f=p.moved(y=y,yaw=-sign*90.)
            canopy(f,.0,.0,6.358,.0,4.926,4.697,1.128,p.oxide if k%3 else p.red,.267,True)
            f.beam((.496,.0,6.418),(.496,4.988,4.733),.117,p.red)
            f.beam((-.203,.0,6.053),(-.203,4.897,4.413),.208,p.wood)
    p.box(.0,.0,6.473,.317,16.32,.281,p.wood,True)
    p.box(.0,.0,6.58,.474,16.366,.138,p.brass)
    for y in (-6.961,-2.34,2.34,6.961):
        p.box(.0,y,4.506,8.381,.287,.331,p.wood,True)
        p.box(.0,y,5.338,.291,.332,1.732,p.red)
        for s in (-1.,1.):
            p.beam((s*.156,y,4.602),(s*2.118,y,5.37),.149,p.timber)
    for side in (-1.,1.):
        q=p.moved(y=side*7.817,yaw=180. if side>0. else 0.)
        panel(q.moved(z=4.772),5.634,.922,"TEA HOUSE",p.warm,p.red)
        lanterns(q,7.735,4.156,1.14,.452,True,1)
    p.box(-2.597,.0,1.944,.282,13.42,3.888,p.wood,True)
    for j in range(8):
        y=(j-3.5)*1.53
        p.box(-2.424,y,2.126,.152,1.356,2.855,p.red if j%3 else p.oxide,True)
        for i in range(4):
            p.box(-2.332,y+.297*(i-1.5),2.148,.131,.062,2.676,p.timber)
    q=p.moved(3.935,.0,.0,90.)
    panel(q.moved(z=4.163),6.863,.753,"UPPER TERRACE",p.white,p.red)
    lanterns(q.moved(x=-4.555),4.046,4.086,.661,.267)
    lanterns(q.moved(x=4.555),4.046,4.086,.661,.267)
    rail(p,(-3.93,-6.879,.0),(-3.93,6.879,.0))


def overlook(p):
    """Railing at a four metre drop on the other end of Noodle Lane."""
    z=ALLEY
    rail(p,(-333.901,768.72,z),(-333.901,795.847,z))
    for y in (777.338,785.644):
        p.box(-334.025,y,z+1.864,.226,.234,3.728,p.red,True)
    p.box(-334.089,781.493,z+3.656,.393,8.481,.222,p.bronze,True)
    for i,(x,y,h) in enumerate(KIOSKS):
        q=p.moved(x,y,h,-90.)
        panel(q.moved(y=-.195,z=2.659),2.674,.598,"CROWN QUAY" if not i else "CAPITOL",p.white,p.blue)
        for x0 in (-1.068,1.068):
            q.box(x0,.179,1.69,.094,.108,3.342,p.graphite,True)
            q.beam((x0,.179,3.244),(x0,1.319,3.629),.124,p.wood)
    panel(p.moved(-334.089,781.5,z+3.428,-90.),6.979,.632,"NIGHT EXPRESS",p.warm,p.red)
    # Mat at the finish is colour-coded like the two checkpoint clocks.
    p.box(-351.999,783.127,23.682,3.043,1.991,.024,p.red,cut=.18)
    for j in range(9):
        p.box(-351.999+(j-4)*.305,782.18,23.699,.147,.077,.011,p.warm)
    # Small hatch in the side of the original noodle bar. Counter staff
    # use the open end between the vending machine and the stock pots.
    panel(p.moved(-351.4,784.643,26.327),2.708,.62,"SAFFRON KITCHEN",p.warm,p.red)
    for dx in (-1.,1.):
        p.beam((-351.4+dx,784.722,26.327),(-351.4+dx,785.682,26.899),.071,p.trim)
    # Keep spoons, tea tins and the menu on the wall behind the
    # worker, well clear of the 1.08 m surface and pickup approach.
    g=p.moved(-350.752,785.396,23.67)
    g.box(.0,.0,1.272,1.866,.11,2.218,p.wood,True,cut=.061)
    g.box(.0,-.074,1.401,1.761,.097,1.689,p.tire)
    g.box(.0,-.142,.879,1.822,.317,.101,p.bronze,True)
    for i,title in enumerate(("ROAST      TEA","RICE      SOUP","SPICE      OIL")):
        g.text(title,.0,-.139,2.051-.222*i,1.47,.134,p.white if i!=2 else p.amber)
    g.box(.0,-.127,1.439,1.651,.054,.031,p.bronze)
    for i in range(7):
        x=.217*(i-3)
        m=(p.wine,p.linen,p.oxide,p.fabric)[(i*5)%4]
        g.drum(x,-.212,1.089,.089,.089,.313,m,14)
        g.drum(x,-.212,1.269,.095,.095,.061,p.brass,12)
        g.box(x,-.294,1.149,.071,.043,.114,p.wall)
    for sign in (-1.,1.):
        g.box(sign*.909,-.162,1.612,.074,.221,1.537,p.red)
        g.box(sign*.909,-.283,1.919,.033,.038,.607,p.warm)
    # Connect the race clock to the existing card dispenser front.
    p.box(PRIZE[0],784.568,24.278,1.141,.241,1.116,p.tire,True,cut=.038)



def loom(p):
    q=p.moved(-371.591,737.103,LAND,90.)
    # Roll ends and salvaged fabric behind the weaver. Keep the private
    # passage open along its entire length.
    q.box(.0,-1.037,.476,3.67,.824,.952,p.bronze,True,cut=.08)
    q.box(.0,-1.037,.964,3.768,.887,.126,p.wood,True,cut=.083)
    q.box(.0,1.09,.512,4.219,.629,1.024,p.timber,True)
    for k in range(14):
        x=(k-6.5)*.289
        slot=(p.red,p.blue,p.orange,p.fabric,p.carpet)[(k*7+k//3)%5]
        height=.735+.094*(k%5)
        q.drum(x,1.09,1.021+.5*height,.134,.134,height,slot,12)
        q.drum(x,1.09,1.021+height,.068,.068,.076,p.bronze,10)
        q.ring(x,1.09,1.378,.141,.141,.013,.083,p.brass,12)
        if k%3:
            q.box(x,-1.465,.662,.272,.046,.756,slot)
            q.box(x,-1.143,1.037,.278,.688,.041,slot)
            q.box(x,-1.498,.383,.235,.018,.032,p.warm)
    for k in range(6):
        x=(k-2.5)*.665
        q.box(x,1.483,2.635,.66,.12,1.703,p.fabric if k%2 else p.oxide)
        q.elevation(x,1.398,2.587).ring(.0,.0,.0,.233,.323,.042,.029,p.brass,14)
        if k in (0,5):
            shade(q.moved(x,-1.133,2.622),.23,.658,p.warm)
            q.drum(x,-1.133,3.405,.019,.019,1.036,p.tire,8)
