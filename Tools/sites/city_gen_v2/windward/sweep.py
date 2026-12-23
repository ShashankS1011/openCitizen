"""Curved gallery and botanical hall. Ground courses follow the MC6 foundations."""
from __future__ import annotations

import math

from .frames import battered, chord, crest, lobby, office, transom
from .panes import window


def elbow(p, x, z, side, depth=1.1):
    """Cast bronze knee, drawn in side elevation rather than stacked slabs."""
    a=(x, .121, z-1.19)
    b=(x, -depth, z)
    for s in (-1,1):
        q=p.moved(x=s*.091)
        q.beam(a,b,.084,p.bronze,.161)
        q.beam((x,.023,z-.46),b,.069,p.steel)
    q=p.section(x,-depth*.743,z-.209)
    q.drum(0,0,0,.179,.179,.308,p.graphite,16)
    q.drum(0,0,.161*side,.108,.108,.026,p.brass,16)


def wing(p,*,street=True):
    """A twenty-sided swept plinth and a nine-level gallery in the outer blinds."""
    datum=p.moved(y=60.)
    for inside in (False,True):
        # Surveyed battered foundation loft z=-18..10, radius 79→77.5 m
        # on the external arc, 43→44.5 on the inner return. The loft angle
        # narrows by half a degree, so fit the bays to its middle course.
        r=(43.+1.5*22.5/28.) if inside else (79.-1.5*22.5/28.)
        degrees=(38.-.5*22.5/28.)*.1
        for j in range(20 if street else 0):
            q,w=chord(datum,r,degrees,(j-9.5)*degrees,inside)
            q=battered(q, .023,1.5/28.,4.5)
            seed=j+(13 if inside else 0)
            # A clear entrance setback and service bay preserve any original
            # working portal. The ridge above it sweeps through the opening.
            if j not in (9,10):
                lobby(q,w-.074,seed,service=(j in (0,4,15,19)))
            transom(q,w-.071,seed+1,4.923,8.543)
            q.box(0,-.303,9.312,w-.018,1.0,.703,p.slate,cut=.061)
            q.box(0,-.666,9.529,w-.032,.552,.286,p.hull,cut=.064)
            q.box(0,-.652,8.923,w*.852,.139,.087,p.warm if j%5==0 else p.brass)
            if j in (9,10):
                q.box(0,-.093,4.376,w-.025,.61,.434,p.bronze,cut=.069)
                q.box(0,-.394,4.346,w*.732,.073,.177,p.warm)
            x=(-1. if j<10 else 1.)*(w*.5-.219)
            if j%4==0 or j in (9,10):
                elbow(q,x,9.164,1,1.01)
        # The glazed centre has a different taper to the podium. Pair short
        # windows between each of the existing ten sweeping sun blades.
        for j in range(9):
            z=14.+(j+.5)*7.8
            radius=47.5+(z-10.)*2./76. if inside else 74.-(z-10.)*2./76.
            dt=(35.-(z-10.)/76.)*.1
            for k in range(1,19):
                b,w=chord(datum,radius,dt,(k-9.5)*dt,inside)
                q=battered(b,.051,2./76.,z)
                w-=.062
                for i in range(2):
                    rise=2.386 if (j in (0,3,4,8)) else 2.71
                    office(q,0,z+(i-.5)*rise,w,rise,j*43+k*29+i*5,
                           colour=p.bronze if k%4 else p.steel)
                # A scalloped fin rises from each fourth blind to visually
                # connect the floors through the old horizontal silhouette.
                if (k%4 in (1,2)) and not inside:
                    side=(-1,1)[k%2]
                    x=side*w*.395
                    q.beam((x,-.18,z-3.1),(x,-2.06,z+3.19),.21,p.bronze,.376)
                    q.beam((x,-.342,z-3.061),(x,-2.213,z+3.169),.077,p.brass,.134)
                    if j%3==0:
                        q.box(x,-1.191,z+.26,.143,.212,1.03,p.warm)
    if not street:
        return
    # The two-piece awning follows the old port, above the actual pedestrian
    # profile. A bronze brake and a narrow light source cap the nose.
    q=p.moved(y=-17.94)
    for s in (-1,1):
        t=q.moved(x=2.544*s,y=.109,yaw=1.9*s)
        t.box(0,-.766,4.648,5.151,2.123,.267,p.cobalt,cut=.229,segments=3)
        t.box(0,-1.798,4.653,4.607,.177,.179,p.brass,cut=.07)
        elbow(t,2.107*s,4.571,s,1.682)
    crest(q,0,-1.949,4.919,.736)


def garden(p):
    """A stepped conservatory drum, sixteen-sided service rhythm, sixty-four facets."""
    for i in range(64):
        a=(i+.5)*360./64.
        # Original arrival port at -Y already has a canopy and stone piers.
        if i<3 or i>60 or 30<=i<=33:
            continue
        base,w=chord(p,48.,360./64.,a)
        q=battered(base,.05,.5,2.)
        # A landing light behind an inclined arch. The original podium loses
        # two metres of radius between the landing and the second terrace.
        q.box(0,-.012,1.885,w-.084,.244,3.28,p.darkport)
        if i%4:
            window(q,0,-.153,1.917,w-.618,2.656,(i*7+4)%16,1+(i%3==0))
            for j in (-1,1):
                x=j*(w*.5-.262)
                q.box(x,-.147,1.952,.144,.312,2.951,p.bronze,cut=.054)
                q.box(x*.391,-.183,1.922,.076,.116,2.736,p.steel)
            q.box(0,-.115,.5,w-.173,.338,.251,p.slate)
        else:
            for j in range(7):
                q.box(0,-.172,.763+j*.353,w*.752,.219,.158,p.steel,cut=.06)
            q.box(0,-.266,2.043,.326,.071,2.996,p.brass)
        q.box(0,-.038,3.587,w,.511,.331,p.bronze,cut=.069)
        b,w2=chord(p,44.25,360./64.,a)
        upper=battered(b,.048,1.5/3.2,5.6)
        upper.box(0,-.014,5.219,w2-.093,.271,1.576,p.cobalt)
        window(upper,0,-.167,5.258,w2-.494,1.277,(i*13)%16,0)
        upper.box(0,-.366,5.961,w2-.033,.871,.152,p.bronze,cut=.047)
        upper.box(0,-.715,5.909,w2*.75,.19,.061,p.warm if i%3 else p.brass)
        # Free-standing raked ribs meet the steps of both host tiers. They
        # finish above the walk instead of puncturing the original surface.
        if i%2:
            b.beam((0,-2.831,3.565),(0,-.173,6.611),.374,p.hull,.719)
            b.beam((0,-3.221,3.619),(0,-.487,6.821),.111,p.brass,.199)
            b.beam((0,-1.233,4.11),(0,-1.597,5.016),.269,p.slate)
        if i%8==4:
            crest(b,0,-2.498,4.138,.589)

