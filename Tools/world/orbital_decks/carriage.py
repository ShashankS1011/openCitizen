"""The two-stop rim shuttle. The world and car share one local metre frame.
CAR_Y is the drop centre on the twin guide rails. The car seal meets the
stop sill within 40 mm. Each sliding gate is a mirrored pair of shutters.
"""
from __future__ import annotations

import math


CAR_Y = 77.10
CAR_DECK_Z = .188
WEST_X = -72.
GATE_Y = 74.302
DOOR_Y = -2.163
LEAF_X = .651
LEAF_TRAVEL = 1.346
INTERNAL_HEIGHT = 2.784


def hand(q,x):
    for i in (-1.,1.):
        y = i*1.204
        q.beam((x,y,.202),(x,y,3.132),.052,q.brass,n=8)
        q.drum(x,y,.208,.068,.068,.091,q.graphite,10)
        q.drum(x,y,3.063,.062,.062,.092,q.steel,10)


def seat(q):
    q.taper(0.,.0,.181,2.126,.522,.101,
            [(0.,.035),(.291,0.),(.348,.017)],q.graphite,True)
    q.box(0.,-.255,.362,1.934,.057,.104,q.hull,cut=.028)
    q.box(0.,-.269,.346,1.722,.069,.036,q.amber)
    for i in (-1.,0.,1.):
        x = i*.676
        q.taper(x,-.04,.529,.638,.496,.101,
                [(0.,.016),(.074,.0),(.128,.033)],q.fabric,False,4)
        q.elevation(x,.21,.883).taper(0.,0.,0.,.632,.659,.065,
                                      [(-.011,.024),(.074,.0),(.107,.021)],q.fabric,False,4)
        q.box(x,.095,1.119,.481,.032,.047,q.bronze,cut=.013)
    for s in (-1.,1.):
        q.beam((s*1.042,.213,.506),(s*1.042,.213,.87),.053,q.steel)
        q.beam((s*1.042,.213,.87),(s*1.042,-.235,.87),.056,q.brass)


def carriage(p):
    # The thin walking plate sits just above rail crowns at 142 mm.
    p.box(0.,0.,.153,9.176,4.294,.07,p.graphite,True,cut=.44,segments=3)
    for x in (-3.994,-2.,.0,2.,3.994):
        p.box(x,.0,.192,1.967 if abs(x)<3. else 1.156,4.002,.012,p.deck,cut=.107)
    for s in (-1.,1.):
        p.box(0.,s*.962,.199,8.602,.046,.011,p.amber)
        p.box(0.,s*1.142,.199,8.552,.161,.011,p.stone)
    # Panoramic observation side.
    p.box(0.,2.058,.468,7.962,.204,.576,p.cobalt,True)
    p.window(0.,2.076,1.805,7.949,2.17)
    p.box(0.,2.059,3.054,7.944,.249,.434,p.hull,True)
    p.beam((-3.976,1.838,1.128),(3.976,1.838,1.128),.068,p.brass,n=10)
    p.box(0.,1.937,.717,7.919,.176,.063,p.wood)
    p.box(0.,1.937,.589,7.77,.085,.035,p.cyan)
    p.box(0.,2.169,.461,7.833,.091,.174,p.hull)
    p.box(0.,2.208,.472,7.745,.048,.052,p.cyan)
    # Weather moulding. Door pockets at +/- 2 m tuck behind the open leaves.
    for s in (-1.,1.):
        x = s*2.656
        p.box(x,-2.027,.496,2.664,.178,.649,p.cobalt,True)
        p.window(x,-2.031,1.804,2.664,2.103)
        p.box(x,-2.027,3.043,2.664,.178,.487,p.hull,True)
        p.box(x,-2.124,.443,2.623,.041,.142,p.steel)
        p.box(x,-2.146,.443,2.576,.013,.049,p.cyan)
        p.box(x,-1.925,.73,2.538,.056,.049,p.bronze)
        p.box(s*1.38,-2.038,1.763,.148,.174,3.172,p.graphite,True)
        p.box(s*1.381,-1.944,1.416,.135,.028,2.391,p.steel)
        p.box(s*1.38,-1.921,1.46,.036,.018,1.851,p.amber)
        p.box(s*1.276,2.044,1.749,.138,.196,3.039,p.slate,True)
        p.beam((s*1.276,2.01,1.125),(s*1.276,1.838,1.125),.058,p.steel)
        p.beam((s*1.276,1.945,2.621),(s*1.276,1.376,3.124),.109,p.steel)
        seat(p.moved(s*2.746,1.731))
        seat(p.moved(s*2.754,-1.684,yaw=180.))
        hand(p,s*1.619)
        # Rounded fairing and wrap-around viewport at each end.
        q = p.moved(s*4.456,0.,yaw=s*90.)
        q.box(0.,0.,.55,3.165,.256,.787,p.slate,True)
        q.window(0.,-.024,1.868,3.15,1.963)
        q.box(0.,0.,3.022,3.157,.278,.441,p.cobalt,True)
        q.box(0.,-.163,.836,3.094,.136,.08,p.trim)
        q.box(0.,.164,.843,3.094,.136,.083,p.timber)
        q.elevation().box(0.,.521,.144,2.69,.414,.101,p.hull,cut=.174,segments=3)
        q.elevation().box(0.,.521,.203,2.51,.301,.067,p.black,cut=.131,segments=3)
        q.text("RIM   01",0.,-.255,.521,1.061,.149,p.amber)
        for j in (-1.,1.):
            q.box(j*.948,-.226,.506,.404,.063,.097,p.white)
            q.beam((j*1.477,.0,.182),(j*2.018,.491,.182),.221,p.trim,.129)
            q.beam((j*1.477,.0,1.746),(j*2.018,.491,1.746),.226,p.cobalt,3.124,True)
            q.beam((j*1.496,-.061,.728),(j*2.11,.478,.728),.135,p.steel)
            q.beam((j*1.471,-.119,.611),(j*2.127,.432,.611),.065,p.amber)
            q.beam((j*1.461,.193,2.546),(j*2.012,.819,3.111),.144,p.steel)
            q.box(j*1.499,.027,1.788,.123,.324,3.165,p.graphite,True)
            q.box(j*2.019,.481,1.752,.208,.196,3.129,p.graphite,True)
        # Transit diagram on the ceiling fascia over the end vestibule.
        u = p.moved(s*4.279,0.,yaw=-s*90.)
        u.elevation().box(0.,2.781,.0,2.646,.507,.227,p.black,cut=.065)
        u.text("GALLERIA   BERTH",0.,-.122,2.862,2.215,.135,p.white)
        u.box(0.,-.123,2.682,1.967,.019,.026,p.cyan)
        for xx in (-.969,.969):
            u.elevation().drum(xx,2.683,.139,.059,.059,.031,p.warm)
    p.taper(.0,.0,3.133,9.244,4.377,.775,[(0.,.04),(.187,.0),(.344,.114),(.491,.313)],p.hull,True,4)
    for x in (-3.55,-1.784,0.,1.784,3.55):
        p.box(x,.0,3.116,1.728,3.104,.193,p.stone,cut=.189)
        p.box(x,.0,3.008,1.594,1.102,.15,p.slate,cut=.263,segments=3)
        p.rim(x,.0,2.916,1.527,.963,.04,.181,.023,p.white)
        for k in (-1.,1.):
            p.box(x,k*1.297,3.014,1.616,.154,.064,p.bronze)
            p.box(x,k*1.297,2.976,1.544,.112,.031,p.warm)
    for y in (-.813,.813):
        p.beam((-3.881,y,2.686),(3.881,y,2.686),.054,p.brass,n=8)
        for x in (-3.723,-1.876,.0,1.876,3.723):
            p.beam((x,y,2.687),(x,y,3.133),.033,p.steel,n=8)
    p.box(0.,-2.082,3.062,2.826,.212,.282,p.hull,True)
    p.box(0.,-1.969,2.983,2.591,.066,.045,p.white)
    # Dynamic destination/countdown board. In local metres its face is
    # centred at (0, -1.760, 2.824) and looks into the cabin (+Y).
    q=p.moved(y=-1.851,z=2.824,yaw=180.)
    q.elevation().box(0.,0.,0.,2.493,.412,.156,p.black,cut=.081,segments=3)
    q.elevation().rim(.0,.0,.079,2.485,.406,.024,.078,.012,p.steel)
    for x in (-1.126,1.126):
        q.elevation().drum(x,0.,.086,.047,.047,.019,p.cyan,14)
        q.box(x,.008,.166,.119,.118,.357,p.slate)


def leaf(p):
    """One leaf. The moving mate rotates 180 degrees about local Z."""
    p.box(0.,0.,.552,1.308,.084,.81,p.graphite,True)
    p.box(0.,0.,2.749,1.308,.088,.451,p.cobalt,True)
    p.window(0.,0.,1.749,1.296,1.656)
    for s in (-1.,1.):
        p.box(s*.594,0.,1.75,.114,.094,1.676,p.steel,True)
        p.box(s*.606,.0,1.733,.03,.109,2.274,p.amber)
        p.box(0.,s*.046,.566,1.234,.018,.661,p.hull)
        p.box(0.,s*.058,.384,1.184,.013,.114,p.blue)
        p.box(0.,s*.061,.402,.938,.021,.032,p.cyan)
        p.box(.401,s*.053,1.697,.156,.041,.46,p.black)
        p.box(.402,s*.078,1.701,.062,.034,.368,p.cyan)
        p.box(0.,s*.046,1.139,1.237,.017,.028,p.hull)
        p.box(0.,s*.046,1.09,1.237,.017,.012,p.hull)


def stop(p):
    # The rear of the landing lip (0.56 m from gate plane) ends before
    # the moving car by 29 mm. A low steel nosing leaves one 18.8 cm step.
    p.box(0.,.076,.087,2.601,.987,.174,p.steel,True)
    p.box(0.,.291,.177,2.439,.442,.018,p.tire)
    for j in range(13):
        p.box(0.,-.335+j*.067,.18,2.55,.03,.019,p.steel)
    p.box(0.,-.332,.192,2.548,.067,.021,p.amber)
    for s in (-1.,1.):
        x = s*1.466
        p.box(x,-.159,1.618,.313,.303,3.147,p.graphite,True)
        p.box(x,-.311,1.626,.255,.074,3.039,p.hull)
        p.box(x,-.354,1.636,.05,.03,2.803,p.amber)
        p.box(x,-.367,1.431,.274,.07,.391,p.black)
        p.box(x,-.416,1.443,.108,.042,.18,p.cyan)
        p.beam((s*.547,-.943,.027),(s*1.407,-.943,.027),.077,p.amber)
        p.beam((s*1.425,-.952,.027),(s*1.425,-.427,.027),.077,p.amber)
    p.elevation().box(0.,3.502,.139,3.727,.947,.416,p.steel,cut=.155)
    p.elevation().box(0.,3.51,.369,3.496,.813,.138,p.black,cut=.127)
    p.text("SHUTTLE",0.,-.461,3.687,1.807,.214,p.white)
    # Dynamic service readout and departure indicator sit just in front.
    p.box(-1.407,-.449,3.484,.158,.045,.498,p.orange)
    for i in range(5):
        p.box(1.296+i*.066,-.449,3.424,.028,.031,.204+.045*i,p.cyan)
    p.box(0.,-.468,3.092,2.932,.078,.042,p.warm)

