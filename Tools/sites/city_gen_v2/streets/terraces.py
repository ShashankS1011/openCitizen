"""Furnish the street edge, reading room, tea terrace and parcel yard.

A delivery cart can be left by a column. A trolley must not occupy a door
or the landing on the opposite side of a crosswalk. These coordinates use
the same measured floor profiles as the posted footpaths and service lane.
"""
from __future__ import annotations

from . import plan as p
from ..guesthouse.layout import at

CHAIR="mkhs_designer_accent_armchair_1m"
PALM="mkl_potted_palm_planter"
TREE="mkf_sculpted_planter_tree"
OLIVE="mkhs_sculpted_olive_tree_planter_3m"
CROWN="meridian_next_olive_crown"
BENCH="mkf_civic_planter_bench_4m"


def populate(install,reuse):
    def setpiece(name,x,y,z,a=.0):
        reuse(name,(x,y,z,a))
        if name==OLIVE:
            reuse(CROWN,(x,y,z,a+21.))

    def row(item,positions):
        for x,y,z,yaw in positions:
            install(item,(x,y,z,yaw))

    def group(frame,name,points):
        for x,y,z,yaw in points:
            setpiece(name,*at(frame,(x,y,z)),frame[-1]+yaw)

    # The barrow is on the west sidewalk, at the inside edge. The
    # opposite side is kept open for an actual brake and release test.
    row("barrow",[(378.73,892.913,11.641,0.)])
    row("box",[(384.737,892.921,11.647,12.),(373.64,866.748,11.628,180.)])
    row("lamp",[(370.163,890.468,11.644,.0),(382.496,890.461,11.636,.0),
                (385.828,866.523,11.425,.0),(375.903,869.543,11.62,.0),
                (413.215,861.188,11.243,.0),(411.583,902.792,12.005,.0),
                (418.473,890.326,11.558,.0),(429.884,890.331,11.51,.0),
                (441.442,890.326,11.51,.0),(452.768,890.325,11.513,.0),
                (424.159,869.292,11.51,.0),(447.035,869.389,11.51,.0)])
    setpiece(TREE,373.93,890.873,11.629,63.)
    setpiece(PALM,456.325,891.669,11.524,8.)
    setpiece(PALM,414.79,891.103,11.534,-11.)
    # Seat faces the book, not the adjacent path. Two are pulled out.
    group(p.LIBRARY,CHAIR,[
        (-10.333,1.159,1.23,84.),(-10.336,3.414,1.23,94.),
        (-9.841,8.469,1.23,87.),(-2.467,8.51,1.23,273.),
        (-8.852,8.882,5.21,94.),(-1.496,8.907,5.21,261.)])
    group(p.LIBRARY,PALM,[(-11.942,10.669,1.23,12.),(-12.388,8.827,5.21,72.)])

    # Pair of awnings and a small pocket garden by the rail viaduct.
    # The vertical columns for the overhead route stand behind these.
    for frame in ((-345.412,802.722,23.64,4.),(-353.556,801.963,23.64,-13.)):
        install("parasol",frame)
        group(frame,CHAIR,[(-.863,-2.524,.0,185.),(.818,-2.519,.0,173.),
                           (-.879,2.531,.0,3.),(.778,2.505,.0,353.)])
    setpiece("mkst_terraced_flowerbed_divider_6m",-345.5,798.246,23.64,4.)
    setpiece(OLIVE,-339.833,803.283,23.64,8.)
    setpiece(PALM,-339.984,799.899,23.64,83.)
    setpiece(PALM,-350.098,802.83,23.64,-34.)
    setpiece(TREE,-357.816,798.783,23.64,27.)
    setpiece(TREE,-362.376,812.862,23.64,28.)
    setpiece(BENCH,-338.921,820.314,23.64,36.)
    setpiece(TREE,-339.918,823.026,23.64,34.)
    row("lamp",[(-336.766,805.108,23.64,.0),(-349.61,805.166,23.64,.0),(-355.252,805.109,23.64,.0),
                (-337.754,812.018,23.64,.0),(-361.943,819.323,23.64,.0)])
    group(p.TEA,PALM,[(-6.562,3.902,.066,103.),(7.128,6.478,.066,26.)])
    row("baggage",[(-337.125,815.966,23.64,36.)])

    # The letter room: intake goods by the side access and one parcel
    # trolley paused behind the counter. There is no post on the ramp.
    row("box",[(-67.948,338.071,3.936,-90.),(-62.734,356.047,3.64,-99.)])
    row("lamp",[(-69.643,346.018,3.938,-90.),(-69.774,355.923,3.945,-90.),
                (-69.533,334.435,3.934,-90.),(-59.51,359.816,3.64,-90.)])
    row("baggage",[(-62.871,354.031,3.64,-117.),(-53.816,355.373,3.706,-96.),
                   (-63.465,336.904,3.64,-128.)])
    setpiece(OLIVE,-60.12,337.262,3.64,-31.)
    setpiece(TREE,-56.885,359.61,3.64,15.)
    setpiece(PALM,-64.194,358.74,3.64,9.)


def lamps():
    copper=[1.,.643,.329]
    parchment=[1.,.849,.637]
    for point in ((430.75,913.256,16.665),(426.474,916.644,19.70),(431.88,917.963,19.865),
                  (423.08,909.22,16.342),(442.,909.731,18.754)):
        yield point,2180.,5.27,parchment,.461
    for point in ((430.832,897.595,16.645),(378.951,892.491,13.697),(448.936,891.721,14.182)):
        yield point,815.,4.542,copper,.16
    for point in ((-349.87,817.192,26.261),(-356.376,816.285,26.147),(-345.935,816.196,26.262),
                  (-355.192,810.675,26.377),(-348.145,810.675,26.377),(-345.5,802.623,26.149),
                  (-353.364,801.945,26.177)):
        yield point,(1900. if point[1]>813. else 690.),4.512,copper,.321
    for point in ((-55.549,351.15,6.386),(-57.737,343.546,6.412),(-60.661,348.743,6.925),
                  (-65.67,343.275,6.619),(-68.59,353.174,6.673)):
        yield point,1620.,4.687,parchment,.337


def reading_lights():
    """Fit pool lights to each desk hood, service sign and shelving strip.

    The book's surface is only 33 cm from a lamp. The cased strips use a
    short soft beam, with no volumetric scatter or shadows. Three upper
    pendants carry the broad fill below the skylight.
    """
    warm=(1.,.746,.488)
    paper=(1.,.899,.752)

    def strip(at_m,aim,width,height,lumens,reach,colour,axis=(1.,.0,.0)):
        pos=at(p.LIBRARY,at_m)
        panel=dict(point=pos,aim=aim,axis=axis,width_m=width,height_m=height,
                   lumens=lumens,reach_m=reach)
        return dict(kind="street_reading",point=pos,panels=[panel],colour=colour,
                    lumens_suggested=lumens*.42,radius_m=reach,source_radius_m=.2)

    # Six small pools at the book ends, never on the sitter's face.
    for side in (-1.,1.):
        for loc,along in (
                ((-7.709,2.268+1.148*side,2.374),(.0,1.,.0)),
                ((-6.154+1.148*side,8.469,2.374),(1.,.0,.0)),
                ((-5.165+1.148*side,8.907,6.354),(1.,.0,.0))):
            yield strip(loc,(.0,.0,-1.),.459,.091,111.,1.156,warm,along)

    # Aisle beneath each named stack. Slight kick back towards the spines.
    for y in (-1.741,1.653,8.067):
        yield strip((-13.188,y,3.694),(-.146,.0,-.989),2.912,.084,1035.,3.187,paper,(.0,1.,.0))
    for x in (-6.311,-2.873,1.796):
        yield strip((x,11.287,3.694),(.0,.146,-.989),2.912,.084,1035.,3.187,paper)
    for x in (-8.712,-1.1,8.66):
        yield strip((x,8.626,7.176),(.0,.126,-.992),1.075,.189,2490.,4.843,paper)
    yield strip((.0,6.001,4.198),(.0,.165,-.986),5.934,.174,3240.,4.359,paper)

