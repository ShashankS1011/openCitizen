"""Furnace precinct of Meridian.

The local X direction follows the quay, twelve degrees off the world axes.
The station occupies the uphill side of the site. Three streets rise from
the port road. The hot courts and their upper freight ring sit between them.
"""
from __future__ import annotations

from math import sin,cos,tau
import shapely as s

from .plans import Axis, Project, PITCH, Let, rect
from .sections import works, finish
from . import bearing, stalls, survey, charge, merchants


ORIGIN=Axis(1189.50,761.95,12.)
# 1.1 m onto the walking plane along each actual stair heading.
INGRESS=[(109.181,1.52),(138.689,1.52),(168.197,3.619),(212.237,110.659),
         (213.712,140.567),(215.611,182.438),(135.829,146.066)]
CENTRE=(141.,40.)


def copper(town):
    # The long building along the quayside has two great ground openings.
    # Its west end fits between the pylons of the overhead carrier.
    works(town,'railhead',62,8,42,18,'crest_10 mb43_crucible',
          shaft=(16,22),step=(36,14,1.,0.,(14,16)))
    works(town,'bloom',113,8,20,18,'~keel_10 delta_10',shaft=(8,8),angle=180)
    works(town,'slag',145,8,18,16,'~works_08 loom_08',angle=0)
    works(town,'coal',173,11,36,16,'forge_22 cove_10',
          shaft=(14,18),step=(34,14,0,0,(16,14)),angle=180)
    # On the other side of the quay hall the ground turns in two steps.
    works(town,'drawing',71,33,26,13,'forge_16 yard_08',angle=180)
    works(town,'melt',102,36,20,14,'~crest_20',shaft=(8,8))
    works(town,'cabinet',82,53,26,18,'keel_14 ~crest_10',angle=180,
          step=(24,12,0,0,None))
    works(town,'rolling',114,55,42,16,'cove_14 forge_16',
          shaft=(20,16),step=(36,12,-1.,0.,(14,18)))
    # The eastern face folds towards the uphill landing. Long ends of the
    # rolling mill, rack and wrapping house share the same north yard.
    works(town,'rack',162,35,28,18,'~forge_28',shaft=(10,14),
          step=(28,18,0,0,(10,14)),angle=180)
    works(town,'wire',197,33,36,14,'~forge_16 ~keel_10 hall_08',
          angle=90,shaft=(16,16),apron=2.54)
    works(town,'wrap',165,60,26,17,'forge_10 delta_14',shaft=(10,12))
    works(town,'forge',166,83,22,13,'~works_14 keel_08',angle=90)
    works(town,'ships',184,84,24,18,'~crest_22',angle=180,shaft=(10,10),
          step=(24,14,0,0,None),offset=.89)
    works(town,'impeller',171,116,34,16,'delta_10 yard_14 crest_08',
          shaft=(14,16),angle=180)
    # Connect the balconies across the lower streets. The shafts between
    # bridges let sunlight and rain reach the entrances below.
    for a,b,w in (
        ((95,12),(116,12),5.6), ((94,25),(118,25),3.7),
        ((72,19),(72,35),4.4), ((101,23),(105,42),4.9),
        ((132,12),(146,12),5.9), ((154,18),(184,18),5.2),
        ((183,17),(183,37),6.4), ((203,25),(203,40),3.9),
        ((182,44),(202,44),4.8), ((170,48),(170,68),5.2),
        ((189,66),(201,66),4.1), ((201,63),(201,86),5.8),
        ((121,60),(103,60),4.), ((87,43),(87,56),5.4),
        ((94,40),(108,40),4.5), ((153,64),(174,64),4.3),
        ((173,69),(173,86),5.2), ((173,93),(188,93),4.4),
        ((173,102),(173,118),4.1), ((205,95),(205,120),5.5)):
        town.bridge(1,a,b,w)
    for a,b,w in (
        ((98.9,22),(99.,58),4.02),((93,63),(131,63),4.3),
        ((148,64),(169,47),4.6),((180,41),(180,17),5.6),
        ((181,49),(194.,55.6),3.91), ((194.,54),(194.,88),4.04)):
        town.bridge(2,a,b,w)
    # Return the gallery edge behind the quay bollards and the terminal
    # hydraulics which stand inside the elevation of this plot.
    town.holes[1].extend([s.box(169.6,3.,175.2,8.91),s.box(209.16,101.96,215.,112.)])
    town.holes[2].append(s.box(209.16,101.96,215.,112.))
    # Additional refuge and turning space on high corners of the galleries.
    town.extend(1,(78,44,97,55),(121,15,151,30.6),(178,68,192,85),
                (193,92,209,105),(160,54,171,69),(199,114,212,135), (128,12,151,24), (102,28,126,37),
                (163,27,186,36), (180,25,204,36), (191,78,211,89), (117,51,125,55),
                (154,55,169,69), (100,11,115,26), (159,41,172,44), (162,10,183,22),
                (107,51,125,63),(100,68,136,78.1),(205,81,212.5,103), (170,86,182,105))
    town.extend(2,(83,17,97,35),(78,52,101,75),(147,60,158,69),(175,29,190,42), (60,6,92,11),(60,7,71,26), (103,51,131,64),
                (174,24,206,34), (189,79,212.26,102), (163,28,179,40))


def corona(town):
    x,y=CENTRE
    at=Axis(x,y,0.)
    for angle,length in [(0,21.),(90,16.),(180,23.),(270,15.)]:
        q=at.subframe(0,0,angle)
        town.bridge(1,q.xy(8.26,0.),q.xy(length,0.),4.)
        town.openings[1].append(q.box(8.16,-1.99,8.34,1.99))
    town.landmarks.append(('fe48_corona',at))
    town.landmarks.append(('fe48_circuit',at))
    town.build('fe48_corona',s.Point(x,y).buffer(5.18,quad_segs=28),0,21.36)


def lightwells(town):
    # Light to the stairs and counters on the lower arcade. The diagonal
    # returns preserve the two turning lanes around each street corner.
    for floor,wells in (
        (1,[(135.65,19.9,143.4,27.77), (102.93,30.71,109.42,35.39),
            (82.81,47.58,94.03,51.63), (162.82,55.74,170.31,59.22),
            (179.9,78.09,188.41,82.99), (125.4,71.73,133.69,75.65),
            (206.42,116.69,209.82,128.24)]),
        (2,[(85.31,27.11,98.5,32.47), (180.71,29.3,188.2,32.61),
            (80.56,69.23,95.7,72.54), (109.57,59.14,115.41,62.15),
            (192.5,81.13,209.7,83.71)])):
        for x,y,u,v in wells:
            k=min(.89,(v-y)*.2)
            town.holes[floor].append(s.box(x+k,y+k,u-k,v-k).buffer(k,join_style='bevel'))


def access(town):
    # Ground to the furnace gallery. Keep upper and lower landings protected
    # independently, including a path past the low end of each flight.
    for x,y,a in [(67,29.58,0),(108.24,10,90),(138.82,3.8,90),
                  (168.15,8,90),(159.1,52.6,90),(111.,74.76,0),
                  (112,30.8,0),(195.,81.,270),(188.,110.7,180)]:
        town.stair(x,y,a)
    for x,y,a in [(62.8,11.,90),(109.42,54.97,0),(166.,31.1,0),(203.,30.6,180),(210.34,86.,90)]:
        town.stair(x,y,a,1)


def draft(seed=1703):
    town=Project(113,ORIGIN,17.64,seed,'works')
    copper(town)
    corona(town)
    access(town)
    lightwells(town)
    charge.cast(town,CENTRE)
    finish(town)
    town.site=survey.measured(town)
    bearing.choose(town,town.site)
    stalls.mounts(town)
    stalls.panels(town)
    merchants.mounts(town)
    return town
