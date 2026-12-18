"""Covered streets around the existing Sky Court tower in the lower city.

The fixed constraints are the theatre, the tower, the six terrace landings
and the two columns of the diagonal line. Commercial frontage, passage
widths, public galleries, return stairs and their shop mix fit these hosts.
"""
from __future__ import annotations

import random
import shapely as s

from .. import soundhall
from . import bearing, merchants, stalls, survey
from .plans import Project, Axis, Let, PITCH, Face, middle, union, contour
from .sections import works, crown, finish, piers, tenancies

ORIGIN = Axis(-431.4, 528.6, 0.)
INGRESS = [(2.871, 1.52), (96.08, 37.416), (96.053, 65.731),
           (83.649, 92.015), (5.936, 71.765), (2.933, 37.318)]
RETIRE = (177,)
HALL = Axis(47., 8.8, 0.)


def concert(town, frame):
    body = frame.box(*soundhall.FOOTPRINT)
    town.occupy(Let(soundhall.KEY, frame, 0, 'venue', 'calyx'), body, soundhall.ROOF)
    town.holes[1].append(body)
    town.caps[2].append(body)
    town.openings[1].append(frame.box(11.83, 8.32, 12.17, 11.68))
    for door in soundhall.DOORS:
        x, y, h = door['point']
        u, v = door['facing'][:2]
        town.ports.append((round(h/PITCH), frame.xy(x+1.17*u,y+1.17*v),soundhall.KEY,'calyx'))

    def path(role):
        return [(*frame.xy(x,y),z) for x,y,z in soundhall.walk(role)]
    lobby = path('floor')
    start = (*frame.xy(0.,-1.35),0.)
    rear = (*frame.xy(-8.,23.35),0.)
    high = (*frame.xy(13.35,10.),PITCH)
    town.through.append(('concert hall', [start, *lobby, *path('backstage')[1:], rear]))
    town.through.append(('music gallery', [start, *lobby[:2], *path('balcony'), high]))
    for record in soundhall.ROUTES:
        role=record['role']
        if role not in ('floor','backstage','balcony'):
            town.rooms.append(('calyx '+role,path(role)))


def stalls_against(town,name,axis,width,depth,level=0):
    # Half of the market about a blind spine. On the return of a block
    # the opposite pavement is the original tower's open colonnade.
    rng = random.Random(int(town.seed_at(name,level,'lease')*2**32))
    town.wings.append((axis.subframe(0,depth*.5),width,depth,level,name))
    tenancies(town,name,axis,level,width,depth*2,1,depth-.34,rng)


def lower(town):
    # The railway's pylons form the hinge in the two market courts.
    # Stock rooms can rise to a second storey beneath the viaduct.
    works(town,'west',6.8,6.8,18,10.5,'',shaft=(8,6),
          step=(16,8.6,.22,.55,None),apron=2.54,top_margin=1.96)
    works(town,'paper',7.5,22.6,20,10.4,'',shaft=(10,6),
          step=(18,8.,0.,.12,None),apron=2.61,top_margin=1.95)
    works(town,'kitchen',64.8,12.1,22,11.,'',angle=90,shaft=(8,10),apron=2.38)
    works(town,'hotel',81.7,10.,24,10.8,'',angle=90,shaft=(10,10),apron=2.33)
    stalls_against(town,'pulp',Axis(30.5,6.9,180),8,4.36)
    stalls_against(town,'instruments',Axis(50.5,4.95,180),22,4.30)
    stalls_against(town,'records',Axis(76.,6.02,180),14,4.9)
    # Sky Court's north wall looks across a garden to an inhabited row.
    works(town,'terrace',7.7,84.9,20,9.24,'~keel_08 ~yard_08',shaft=(8,8),
          angle=180,apron=2.14)
    works(town,'jewels',61.1,84.,18,9.81,'crest_10 loom_08',apron=2.17)
    stalls_against(town,'modiste',Axis(6.4,56.35,90),20,4.68)
    stalls_against(town,'iris',Axis(89.9,56.3,-90),20,4.71)
    stalls_against(town,'press',Axis(89.2,78.54,-90),8,4.45)
    stalls_against(town,'studio',Axis(45.15,88.93,180),12,4.48)
    # The indoor hall and outdoor arcade meet between the two central doors.
    concert(town,HALL)


def high(town):
    # The datum extends above only part of each street. Every shaft is
    # open to rain or the asymmetrical light of another floor.
    town.extend(1, (4.,4.1,29.8,17.5), (5.,20.,30.,35.7),
                (28.1,18.23,35.4,30.9), (30.65,3.,36.39,14.21),
                (34.7,1.7,63.22,8.96), (55.61,5.69,72.2,11.58),
                (58.6,11.,67.21,27.1), (57.1,27.,73.,35.2),
                (68.,2.06,85.,10.), (75.,8.4,94.95,29.87),
                (1.4,39.9,7.32,67.5), (3.,44.,10.22,66.8),
                (85.,34.8,94.61,68.96), (85.,67.,94.97,82.27),
                (39.14,80.52,51.55,90.), (85.,27.58,95.15,37.),
                (2.26,15.,8.,23.), (6.,31.,31.,36.), (5.36,80.97,27.5,93.))
    town.extend(2, (8.4,6.75,25.12,20.12),
                (64.61,21.7,92.75,34.61))
    for a,b,w in (
        ((23.,10.),(34.5,10.),3.6), ((24.,27.),(31.,27.),5.25),
        ((9.4,11.),(12.3,27.),4.), ((20.,15.),(20.,28.),3.92),
        ((17.,32.7),(70.,32.7),4.0), ((61.86,9.),(61.86,21.),3.34),
        ((70.,26.),(86.,26.),4.5), ((69.,8.),(70.,18.),4.04),
        ((9.5,31.),(5.13,47.),4.3), ((8.94,56.),(8.94,85.4),3.13),
        ((26.,83.1),(65.,82.99),4.77),
        ((86.,35.),(91.,51.),4.64), ((91.,74.),(76.,85.92),4.42)):
        town.bridge(1,a,b,w)
    # Set the upper street behind the shoulders of each existing pier.
    # Two lateral cut-outs are the throats of the actual elevated line.
    town.holes[1].extend([
        s.box(.9,39.8,3.62,46.22),s.box(58.15,90.25,59.9,95.67),
        s.box(91.22,67.65,97.32,74.31),s.box(94.45,34.8,97.5,45.14),
        s.box(93.32,40.53,97.5,45.14),s.box(80.24,74.5,84.27,79.74),
        s.Point(64.25,7.61).buffer(2.4,quad_segs=4),
        s.Point(30.12,15.01).buffer(2.33,quad_segs=4),
    ])
    town.extend(1,(84.51,34.,93.9,44.), (79.7,79.8,90.4,83.1))
    town.bridge(2,(14.,14.),(22.,27.),4.18)
    town.bridge(2,(24.,27.7),(38.,27.7),4.32)
    town.bridge(2,(22.,10.75),(37.,10.75),3.96)
    town.bridge(2,(53.,24.),(69.,25.1),5.75)
    for v in [(3.94,6.8,90.,0),(62.13,21.63,90.,0),(86.5,41.52,90.,0),
              (10.,81.23,0.,0),(50.3,82.2,180.,0),
              (9.45,33.97,0.,1),(26.18,6.45,180.,1),
              (79.48,14.13,90.,1),(92.8,31.84,180.,1)]:
        town.stair(*v)


def eaves(town):
    # The taller stacks turn with the actual approach street, just beyond
    # the suspended line. Their covered entrances open onto the second deck.
    piers(town,'weld',Axis(71.04,26.5,90.),16,9.7,1,(6,6))
    piers(town,'inn',Axis(88.41,23.8,90.),12,9.4,1)
    town.extend(2,(63.82,16.28,77.4,36.02),(80.13,15.04,94.88,35.42))
    crown(town,'bell','cc41_keel_10',Axis(70.1,25.45,90.0),2)
    crown(town,'inn','cc41_delta_10',Axis(87.1,23.16,90.0),2)
    crown(town,'etch','cc41_loom_08',Axis(23.28,29.04,0.),2)
    town.extend(2, (17.58,23.54,30.41,33.03))
    # Shop bays on the elevated street meet the east face of the hall
    # above the paper works and the second arcade leading to the theatre.
    stalls_against(town,'brass',Axis(30.22,24.91,-90.),12,3.91,1)
    stalls_against(town,'oils',Axis(50.26,5.12,180.),16,3.37,1)
    stalls_against(town,'flame',Axis(6.71,56.6,90.),20,4.52,1)
    stalls_against(town,'silk',Axis(90.63,55.,-90.),14,3.7,1)
    # A small high court on the roof of the double-height concert hall.
    # Every entrance faces a walkable gallery or one of the bridge mouths.
    crown(town,'offices','cc41_delta_10',Axis(46.66,26.52,0.),2)
    town.extend(2,(39.,21.,54.2,33.6))
    town.extend(1,(64.,27.11,79.,36.57))


def draft(seed=7801):
    town=Project(701,ORIGIN,11.64,seed,'spark')
    town.site=survey.measured(town)
    lower(town)
    high(town)
    eaves(town)
    finish(town)
    bearing.choose(town,town.site)
    stalls.mounts(town)
    stalls.panels(town)
    merchants.mounts(town)
    return town
