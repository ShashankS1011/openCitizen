"""Low extensions on the existing sidewalks. Door position is X=0."""
from __future__ import annotations

import math

from ..capital.motifs import arrow, navigation
from .plan import STOP_NAMES


def shelter(p):
    p.box(.0,-2.964,.07,10.314,2.844,.228,p.stone,True,cut=.462,segments=4)
    p.rim(.0,-2.964,.183,10.311,2.841,.071,.461,.012,p.brass,4)
    p.box(.0,-1.694,.188,9.502,.091,.013,p.amber)
    p.box(.0,-1.549,.079,9.235,.051,.173,p.blue)
    for i in range(36):
        x=(i-17.5)*.25
        p.box(x,-1.842,.192,.171,.089,.016,p.trim,cut=.023)
    for i in range(17):
        x=(i-8)*.523
        if abs(x)<1.:
            continue
        p.box(x,-3.064,.188,.012,1.972,.008,p.slate)
    for side in (-1.,1.):
        x=side*3.966
        q=p.moved(x,-2.642,.186)
        q.drum(.0,.0,.151,.197,.197,.311,p.graphite,12,True)
        q.drum(.0,.0,1.787,.097,.097,3.521,p.trim,12,True)
        q.drum(.0,.0,1.74,.112,.112,.613,p.bronze,12)
        q.ring(.0,.0,2.037,.133,.133,.056,.053,p.warm,12)
        for sign in (-1.,1.):
            q.beam((.0,.0,2.451),(.814*sign,.0,3.29),.087,p.brass)
            q.beam((.0,.0,2.449),(.0,sign*.793,3.318),.075,p.brass)
        # Keep the clear landing beyond the jamb, even with a full queue.
        p.label("WAIT",side*2.746,-2.109,.201,1.361,.324,p.graphite)
        for y in (-3.831,-3.214,-2.593):
            p.box(.826*side,y,.191,.041,.412,.021,p.brass)
        p.beam((.0,-2.471,.197),(side*.317,-2.793,.197),.045,p.blue,.011)
        p.box(side*4.743,-2.003,.572,.157,.16,.793,p.graphite,True,cut=.036)
        p.box(side*4.743,-2.003,.943,.158,.161,.127,p.amber,cut=.038)
    p.box(.0,-2.704,3.673,9.91,2.458,.129,p.slate,True,cut=.416,segments=4)
    p.box(.0,-2.704,3.749,9.724,2.269,.104,p.blue,cut=.379,segments=4)
    p.rim(.0,-2.704,3.702,9.936,2.486,.023,.417,.064,p.brass,4)
    for y in (-3.628,-1.751):
        p.box(.0,y,3.593,8.781,.069,.072,p.warm)
    for k in range(41):
        p.box((k-20)*.225,-2.704,3.548,.073,1.654,.178,p.wood)
    for x in (-2.532,2.532):
        p.box(x,-1.289,3.868,3.615,1.58,.11,p.cobalt,cut=.11)
        p.rim(x,-1.289,3.921,3.611,1.576,.039,.107,.047,p.steel)
        for k in range(8):
            p.box(x+(k-3.5)*.426,-1.289,3.927,.019,1.549,.026,p.slate)
    # Overhead name and numbered rosette on the street side.
    p.box(.0,-2.123,3.019,7.061,.204,.794,p.graphite,True,cut=.083)
    p.box(.0,-2.123,2.671,6.982,.221,.043,p.brass)
    p.box(.0,-2.123,3.376,6.982,.221,.048,p.brass)
    for sign in (-1.,1.):
        q=p.moved(sign*2.939,-2.123+sign*.137,3.019,180. if sign>0 else .0)
        navigation(q,"Q1",.362,True)
    for x in (-2.316,2.316):
        p.box(x,-2.163,3.469,.067,.067,.432,p.brass)


def nameplate(p,index):
    for sign in (-1.,1.):
        q=p.moved(sign*-.371,-2.123+sign*.114,3.025,180. if sign>0 else .0)
        q.text(STOP_NAMES[index].upper(),.0,-.016,.103,4.356,.273,p.white)
        q.text("NEXT    "+STOP_NAMES[(index+1)%4].upper(),-.073,-.016,-.188,3.987,.14,p.amber)
        arrow(q,2.388,-.013,-.091,right=sign<0)
    q=p.moved(2.022,-3.839,.196)
    q.label("0"+str(index+1),.0,.0,.0,.947,.55,p.graphite)


def refuge(p):
    """Protect the glass pavilion on the old median."""
    for side in (-1.,1.):
        for y in (-.77,.0,.77):
            x=side*(2.386-abs(y)*.411)
            p.drum(x,y,.323,.132,.132,.611,p.slate,10,True)
            p.ring(x,y,.586,.142,.142,.029,.069,p.amber,10)
        p.beam((1.907*side,-.77,.139),(2.58*side,.0,.139),.093,p.graphite,.122)
        p.beam((1.907*side,.77,.139),(2.58*side,.0,.139),.093,p.graphite,.122)
    for j in range(7):
        p.box(-4.343-j*.661,.0,.022,.297,1.662-j*.176,.021,p.orange,cut=.027)


def crossing(p):
    for side in (-1.,1.):
        # Continuous stone mat with flush covers and two thin edge
        # guides. The civic boulevard is level here. Leave both
        # physical beacons, their bases and the boarding route intact.
        p.box(.0,side*5.489,.01,3.43,10.96,.02,p.stone,cut=.052)
        for x in (-1.819,1.819):
            p.box(x,side*5.489,.009,.183,10.96,.018,p.bronze,cut=.032)
            p.box(x,side*5.489,.022,.073,10.892,.014,p.slate)
        # Match the dry cover over the central cable run to the other
        # pedestrian approaches on this avenue. Keep the cover flush.
        p.box(.0,side*.385,.019,2.929,.732,.011,p.graphite,cut=.096)
        p.box(.0,side*.386,.025,2.804,.645,.009,p.steel,cut=.073)
        for end in (-1.,1.):
            p.box(end*1.078,side*.385,.028,.312,.094,.009,p.graphite,cut=.028)
        for j in range(6):
            y=side*(.879+j*1.777)
            p.box(.0,y,.021,3.388,.034,.008,p.slate)
            p.box((-1.)**j*1.384,y,.024,.271,.083,.009,p.bronze,cut=.021)
        for x in (-2.221,2.221):
            q=p.moved(x,side*11.537,.161)
            q.box(.0,.0,.449,.202,.246,.916,p.graphite,True,cut=.042)
            q.box(.0,.0,1.001,.197,.241,.222,p.warm,cut=.042)
            q.box(.0,.0,1.157,.214,.257,.101,p.blue,cut=.039)
        p.box(.0,side*11.34,.173,3.68,.298,.018,p.orange,cut=.047)
        for i in range(12):
            p.box((i-5.5)*.29,side*11.36,.186,.231,.193,.011,p.steel,cut=.026)

