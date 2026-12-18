"""The overhead feed floor and the hot side of the East Foundry.

The high balcony reaches the existing bodies of the mills. Only the
crescent against the casting void follows the furnace's circular section.
The west return is a machine room carried on the two stepped colonnades.
"""
from __future__ import annotations

from math import pi, cos, sin, ceil
import shapely as s

from .plans import Axis, PITCH, RUN, BEAM, CLEAR, contour, union, clean
from .sections import piers, tenancies
import random
from .fabrication import at


def arc(x,y,inner,outer,start,end,n):
    outline=[]
    for i in (range(n+1),reversed(range(n+1))):
        r=outer if not outline else inner
        for j in i:
            t=(start+(end-start)*j/n)*pi/180.
            outline.append((x+r*cos(t),y+r*sin(t)))
    return s.Polygon(outline)


def cast(town,centre):
    # Expand the high side of the galleries to carry a rising walk and the
    # rear of the eastern shops. The open ends look straight into the press.
    x,y=centre
    from .arches import feet
    for a in feet(centre):
        town.ties.append((3,a.box(-.555,-1.296,.555,1.296)))
    town.extend(2,(127.6,49.5,154.77,54.3),(154.83,32.25,162.3,52.67),
                (96.15,33.76,101.88,52.64),(101.45,26.96,124.1,41.18),(100.4,32.6,103.3,36.77))
    town.extend(3,arc(x,y,10.75,16.5,-155.,178.,33),
                (95.847,30.5,104.,47.),(98.5,29.51,122.6,41.11),
                (124.21,23.83,132.,33.72),(151.,24.9,159.,36.),(149.,52.,157.1,54.),
                (119.1,29.87,131.1,40.),(121.83,40.,130.6,48.6),
                (126.7,47.4,142.45,57.27),(141.6,50.07,149.8,57.1),
                (152.,32.,162.,48.),(154.,44.,164.,54.45),
                (121.,22.954,128.6,30.127),(125.6,19.195,133.,25.4),
                (145.894,20.927,154.,27.),(154.,18.127,161.71,34.73))
    # The lower shops belong to the plenum. Its roof is the western quadrant
    # of the high public walk. Cross the plant directly through the middle.
    piers(town,'plenum',Axis(112.,34.21,0.),18.,8.24,2,(6,8))
    town.stair(98.94,48.57,-90,2)
    town.stair(150.42,51.765,180,2)
    town.stair(157.44,34.94,90,2)
    town.bridge(3,(103.,35.4),(128.3,35.4),4.66)
    town.bridge(3,(127.6,26.3),(148.4,23.3),4.03)
    town.bridge(3,(162.3,28.8),(148.9,32.5),5.16)
    town.bridge(3,(157.4,47.),(146.4,53.1),4.15)
    # Banks of instruments step out from the walls of the operating towers.
    # The deck returns under them, with a clean termination against the wall.
    town.extend(3,(151.,49.,157.,53.),(123.,23.,132.,33.),(131.,20.8,134.1,26.9))
    for name,a,w,d in (('assay',Axis(112.,35.553,0.),20.,5.52),
                       ('brass',Axis(128.,25.21,180.),10.,5.92),
                       ('control',Axis(158.11,25.52,180.),8.,7.34)):
        town.wings.append((a.subframe(0.,d*.5),w,d,3,name))
        tenancies(town,name,a,3,w,d*2,-1,d-.327,random.Random(town.seed_at(name,'heat')))
    town.extend(3,(122.8,22.83,133.,26.9),(122.9,19.16,133.1,24.),
                (153.6,18.1,162.3,25.83))
    # Open the centre beyond the inner ring of machinery. The northern
    # landings pull the profile inwards, with wide seats for the stair beam.
    eye=s.Point(x,y).buffer(11.94,quad_segs=12)
    town.holes[3].append(eye.intersection(s.box(129.,28.,153.,49.77)))
    # The beams seat on the tower face, with a small tolerance on penetrations.
    # A deck never overlaps the occupied section of a tower.
    for j in (2,3):
        solids=town.shafts(j)
        town.holes[j].append(contour(solids,.002))

