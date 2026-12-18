"""The lower ribs of the Archive Way conservatory and streetside plaques.

Match the spiralling lower ring at its original 64 segment resolution.
The long glazed chambers above the masonry plinth are weather louvers,
distinct from the two street entrances to the biodome.
"""
from __future__ import annotations

import math
from random import Random

from .detail import LIME,SEAL,MARBLE,TILE,WINDOW,AGED
from .detail import foliage
from .library import fan

FRAME=(400.,880.,11.39,.0)


def louver(m,index):
    # The lower host narrows by half a metre per metre of rise. Orient
    # the vertical sections in the same plane, not on a flat billboard.
    angle=-67.5+(index+.5)*5.625
    q=m.moved(-62.6,62.6,1.61,yaw=angle+90.)
    def layout(x,y,z):
        depth=(49.-.5*z)*math.cos(math.pi/64)
        return q.pt(x,y-depth,z)
    from ....world.orbital_decks.parts import Part
    r=Part(q.mesh,layout)
    r.box(.0,-.024,2.177,4.716,.118,3.19,TILE,cut=.043)
    r.elevation(.0,-.091,2.171).rim(.0,.0,.0,4.538,2.989,.071,.243,.046,m.bronze,4)
    r.elevation(.0,-.139,2.17).box(.0,.0,.0,4.36,2.796,.069,WINDOW,cut=.158,segments=3)
    r.box(.0,-.202,2.923,4.292,.073,.063,m.brass)
    for side in (-1.,1.):
        r.box(side*2.211,-.166,2.209,.081,.132,2.738,m.brass)
        r.box(side*2.198,-.236,2.447,.038,.035,1.619,m.warm)
        r.box(side*2.336,-.155,2.078,.092,.298,3.976,m.graphite)
    if index in (2,5,8,11):
        r.elevation(.0,-.219,2.181).box(.0,.0,.0,3.349,2.027,.096,m.fabric,cut=.194,segments=3)
        r.text(("SEED","ROOT","LEAF","BLOOM")[index//3],.0,-.286,1.862,2.363,.311,m.linen)
        r.text("GLASS  GARDENS",.0,-.286,1.492,2.337,.126,m.brass)
        fan(r,.0,-.281,2.162,.759)
    else:
        for j in range(9):
            x=(j-4)*.428
            r.beam((x,-.174,.913),(x,-.174,3.437),.086,m.trim)
            for s in (-1.,1.):
                r.beam((x,-.176,2.859),(x+.197*s,-.174,3.469),.041,m.bronze)
        r.box(.0,-.212,1.034,4.486,.159,.411,m.cobalt)
        for i in range(15):
            r.box((i-7)*.281,-.313,1.063,.039,.103,.218,m.brass)
    r.box(.0,-.213,.652,4.706,.397,.221,m.bronze)
    r.box(.0,-.313,.741,4.416,.196,.071,m.brass)
    r.box(.0,-.321,.512,4.637,.191,.052,m.warm)
    if index not in (2,7,11):
        foliage(r,.0,-.28,.721,4.214,188+index,.481)
    # Vertical second row is independent of the cyan seal at the
    # upper edge. Only narrow drainage caps bridge adjacent sectors.
    u=q.moved(.0,-46.912,4.019)
    for side in (-1,1):
        u.beam((side*2.251,-.12,.0),(side*2.183,2.207,2.043),.168,m.bronze)
        u.beam((side*2.252,-.179,.063),(side*2.189,2.145,2.098),.058,m.brass)


def bed(m,span,rng):
    # The waterproof base always ends in the host wall. Narrow raised
    # fittings are on the high face rather than the public cut-through.
    m.box(.0,-.014,-.518,span-.038,.103,1.08,SEAL,cut=.018)
    m.box(.0,-.057,-.1,span-.029,.142,.166,LIME,cut=.031)
    m.elevation(.0,-.081,-.614).rim(.0,.0,.0,span-.258,.701,.022,.112,.026,m.bronze)
    if rng.random()<.51:
        for k in range(11):
            m.box((k-5)*.244,-.098,-.609,.146,.071,.374,AGED)
    else:
        m.box(.0,-.083,-.606,span-.331,.071,.586,TILE)
        m.box(.0,-.122,-.586,span-.413,.014,.117,m.bronze)
        m.box(.0,-.139,-.594,span-.457,.018,.036,m.warm)
    m.box(.0,-.028,.052,span-.129,.325,.159,m.bronze,cut=.071)
    m.box(.0,-.173,.141,span-.199,.051,.036,m.brass)
    foliage(m,.0,-.016,.127,span-.299,rng.randrange(0,65535),.487)


def base(m):
    for i in range(12):
        louver(m,i)
    rng=Random(4718)
    # A climbing green rail between the biodome and the newspaper cart.
    # Walkers have 3.5 m to the kerb. Plants grow above shoulder level.
    for j in range(10):
        x=-60.391+j*3.789
        bed(m.moved(x,13.8,1.75),3.748,rng)
    # Meet at the exact outside corner, preserving the old crossing
    # and the box's queue line. The plaque follows the road around it.
    for q in (m.moved(-18.937,13.8,1.753),m.moved(-13.8,15.518,1.753,yaw=90.)):
        q.box(.0,-.034,-.643,3.312,.142,1.17,LIME)
        q.elevation(.0,-.12,-.559).box(.0,.0,.0,3.066,.871,.089,m.fabric,cut=.139,segments=4)
        q.elevation(.0,-.171,-.559).rim(.0,.0,.0,2.983,.803,.022,.111,.021,m.brass,4)
        q.text("GLASS GARDENS",.0,-.196,-.568,2.749,.246,m.linen)
        q.box(.0,-.011,-.026,3.412,.31,.174,m.bronze,cut=.041)
        q.box(.0,-.179,.014,3.318,.077,.056,m.brass)
    bed(m.moved(-15.536,13.8,1.75),3.271,rng)
    for j in range(9):
        y=19.318+j*3.763
        bed(m.moved(-13.8,y,1.75,yaw=90.),3.746,rng)


def portico(m):
    # Three pieces of marble and inset bronze repeat the existing
    # terrace joints. A brass grille over each dry vent follows the
    # wonky old chamfer of the cast stair plinth.
    for s in (-1.,1.):
        for i in range(4):
            x=s*(11.859+.92*i)
            m.box(x,-13.779,.593,.868,.365,.996,MARBLE,cut=.047)
            for j in (-1.,.0,1.):
                m.box(x+j*.218,-13.976,.632,.106,.044,.713,m.bronze)
        for h in (.133,1.136):
            m.box(13.582*s,-13.927,h,4.552,.163,.072,m.brass,cut=.038)
        # Ventilator grilles below the main return cut into the
        # original deep apron, whose southern face tapers into the quay.
        for j in range(3):
            x=s*(12.053+j*1.116)
            q=m.elevation(x,-14.127,-.417)
            q.box(.0,.0,.0,1.061,.613,.194,m.graphite,cut=.044)
            for k in range(7):
                q.box(.0,-.217+k*.071,.104,.988,.039,.061,m.bronze)
        m.box(13.59*s,-13.317,1.466,3.484,.166,.483,m.cobalt,cut=.029)
        m.box(13.59*s,-13.404,1.451,3.327,.041,.084,m.warm)
        q=m.moved(16.054*s,-.029,.0,yaw=s*90.)
        for j in range(8):
            x=(j-3.5)*3.347
            r=q.moved(x,.0,.0)
            r.box(.0,.0,.601,3.331,.193,1.106,LIME,cut=.032)
            r.box(.0,-.058,.154,3.307,.147,.079,m.brass)
            r.box(.0,-.058,1.102,3.307,.147,.101,m.bronze)
            r.box(.0,-.11,.653,2.88,.077,.618,TILE)
            for i in range(18):
                r.box(-1.283+i*.151,-.153,.646,.052,.044,.514,m.bronze)
            r.box(.0,-.184,.648,2.881,.021,.033,m.brass)
        for x in (-10.87,-3.81,3.81,10.87):
            q.box(x,-.096,4.761,.141,.344,7.842,m.graphite)
            q.box(x,-.289,4.824,.076,.077,7.813,m.brass)
            q.box(x,-.335,4.449,.041,.019,3.146,m.warm)
            q.beam((x,-.196,7.993),(x,-1.079,8.733),.142,m.bronze)
        q.box(.0,-.445,8.831,26.444,1.456,.199,m.cobalt,cut=.178)
        q.box(.0,-1.186,8.813,26.42,.088,.077,m.brass)
    # Shield the upper field of the old retaining face along the
    # westward walk towards the road. Stay on the interior of the curb.
    for side in (-1,1):
        for i in range(6):
            x=side*(.941+1.88*i)
            m.box(x,-16.695,-.316,1.822,.069,.754,TILE,cut=.021)
            m.elevation(x,-16.732,-.296).rim(.0,.0,.0,1.703,.641,.034,.071,.031,m.bronze)
            for k in range(8):
                m.box(x+(k-3.5)*.184,-16.776,-.324,.077,.042,.447,m.trim)

