"""Granite, bronze and teak inlays. Profiled to the open portion of the attached deck."""

import shapely as s

from .plan import Axis
from .street_rooms import PLAZA


def disc(x,y,r):
    return s.Point(x,y).buffer(r,quad_segs=32 if r>4.6 else 16)


def ring(x,y,r,w):
    return disc(x,y,r).difference(disc(x,y,r-w))


def collect(ground,*parts):
    return s.union_all(parts,grid_size=.005).intersection(ground)


def dial(area):
    """Walk the calendar from the front steps of the hall. The guide starts on
    its centreline, flares at the crossing and divides around the measuring ring.
    """
    local=PLAZA.local_geometry(area)
    inset=local.buffer(-.34,join_style='mitre')
    # Distances above the structural skin, in metres. Broad strokes remain
    # visible from the line. Fine subdivisions are for someone on foot.
    yield area,'stone',.009,0.
    yield PLAZA.global_geometry(local.difference(inset)),'deck',.017,0.
    c=disc(0,0,8.37)
    avenues=s.union_all([s.box(-3.,-32.,3.,32.),s.box(-19.,-2.86,19.,2.86)])
    canopies=s.union_all([s.box(11.,-16.5,17.87,16.5),s.box(-17.87,-16.5,-11.,16.5)])
    yield PLAZA.global_geometry(inset.intersection(avenues.difference(c))),'limestone',.017,0.
    yield PLAZA.global_geometry(inset.intersection(canopies.difference(avenues))),'timber',.017,90.
    yield PLAZA.global_geometry(c),'cobalt',.015,0.
    yield PLAZA.global_geometry(ring(0,0,7.134,1.491)),'stone',.021,0.
    grid=[]
    bronze=[]
    accent=[]
    for j in (-1,1):
        x=j*2.721
        grid.extend([s.box(x-.12,-31.,x+.12,31.),s.box(-18.,x-.12,18.,x+.12)])
        bronze.extend([s.box(x-.033,-31.,x+.033,31.),s.box(-18.,x-.033,18.,x+.033)])
        for k in (-1,1):
            # Arced entry off the long promenade. The trees rise from the
            # same line as the portico. The slabs continue beneath their seats.
            for x,y in ((6.46*j,11.92*k),(8.68*j,19.61*k)):
                grid.append(ring(x,y,3.12,.408))
                bronze.append(ring(x,y,2.934,.064))
            for x in (11.29,17.586):
                grid.append(s.box(x*j-.128,-16.67,x*j+.128,16.67))
                bronze.append(s.box(x*j-.042,-16.67,x*j+.042,16.67))
            for step in range(4,14):
                y=k*step*2.21
                grid.append(s.box(-17.,y-.025,17.,y+.025))
                if step%3==0:
                    accent.append(s.box(j*2.13-.228,y-.053,j*2.13+.228,y+.053))
            a=Axis(11*j,23*k,45*j*k)
            grid.append(a.box(-.149,-11.,.149,11.))
            bronze.append(a.box(-.031,-11.,.031,11.))
    out=inset.difference(c)
    yield PLAZA.global_geometry(collect(out,*grid)),'slate',.023,0.
    yield PLAZA.global_geometry(collect(out,*bronze)),'bronze',.029,0.
    yield PLAZA.global_geometry(collect(out,*accent)),'brass',.034,0.
    # Two scales, 12 long triangles for the year and 120 individual ticks.
    rays=[]
    copper=[ring(0,0,r,w) for r,w in ((4.59,.13),(5.592,.08),(5.94,.056),
                                         (6.986,.063),(7.376,.109),(8.296,.166))]
    light=[]
    for n in range(120):
        a=Axis(0,0,3.*n)
        width=.048 if n%5 else .086
        copper.append(a.box(7.452 if n%5==0 else 7.738,-width*.5,8.05,width*.5))
        if n%10==0:
            rays.append(a.global_geometry(s.Polygon([(4.36,-.51),(7.739,0.),(4.36,.51)])))
            copper.append(a.global_geometry(s.Polygon([(4.54,-.05),(7.37,0.),(4.54,.232)])))
            light.append(a.global_geometry(disc(7.885,0,.097)))
        elif n%5==0:
            rays.append(a.global_geometry(s.Polygon([(4.36,-.29),(6.51,0.),(4.36,.29)])))
            light.append(a.global_geometry(disc(5.147,0,.092)))
    yield PLAZA.global_geometry(collect(c,*rays)),'slate',.026,0.
    yield PLAZA.global_geometry(collect(c,*copper)),'brass',.032,0.
    yield PLAZA.global_geometry(collect(c,*light)),'warm',.036,0.

