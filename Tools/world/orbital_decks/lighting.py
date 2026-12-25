"""Place practical light pools at the actual fittings in each pressure zone."""
from .deck_survey import FLOOR
from .dispatch import layout

WHITE=(.82,.917,1.)
SEA=(.442,.794,1.)
IVORY=(1.,.846,.673)
HONEY=(1.,.665,.367)
ROSE=(1.,.467,.242)


def illuminate(m):
    def lamp(room,x,y,z,lm,radius,color,source=.482):
        m.lights.append(dict(name=f"{room}_{len(m.lights):03}",point=[x,y,round(FLOOR+z,4)],
             colour=list(color),lumens_suggested=lm,radius_m=radius,source_radius_m=source))

    # SpaceSite applies the same 2.8 lamp gain as it does to V6. The dark
    # foundry gets a slightly warmer key on shared light-coloured panels.
    for x in (-266.,-248.,-230.):
        for y in (-9.4,9.4):
            lamp("dock",x,y,13.98,32400,21.9,IVORY if m.industrial else WHITE,.87)
    for y in (-4.29,4.29):
        lamp("customs",-219.34,y,5.92,8940,10.5,SEA,.46)
    for x in (-205.5,-192.,-178.5):
        lamp("galleria",x,.0,7.86,24300,14.54,IVORY,.82)
    for side in (-1.,1.):
        for x in (-207.15,-197.3,-187.692,-177.38):
            lamp("shop",x,side*6.982,3.875,8780,6.47,IVORY if side>0 else WHITE,.54)
        for x in (-205.,-192.,-179.):
            lamp("club",x,side*8.44,8.58,6840,7.87,IVORY)
    # Keys rake across the face, under each canopy. The large source leaves
    # a broad readable highlight along the ledger and the brass tap.
    # Keep the rays underneath the cloth valance. Warm pools at different
    # depths light the bowls, the corner cook and the rear display shelves.
    lamp("soba",-206.392,8.582,2.124,3476,3.86,IVORY,.376)
    lamp("soba",-207.942,8.465,2.037,2251,3.88,HONEY,.31)
    lamp("kitchen",-208.832,9.424,2.026,2311,2.96,IVORY,.298)
    lamp("kitchen",-206.617,10.072,2.304,1306,2.43,HONEY,.259)
    lamp("counter",-179.123,7.435,2.474,3162,3.64,IVORY,.422)
    lamp("arrival",-207.957,.24,3.967,6266,6.993,WHITE,.42)
    lamp("club_host",-202.615,8.093,7.276,3173,4.681,IVORY)
    lamp("orrery",-204.321,10.011,7.846,2225,3.115,HONEY,.346)
    for x in range(-164,-83,8):
        lamp("connector",x,.0,3.227,3570,6.92,WHITE)
    for x,y in ((-132.,-8.),(-124.,8.),(-108.,-8.),(-100.,8.)):
        lamp("junction",x,y,3.266,3190,6.191,IVORY)
    lamp("operations",-132.,-19.,5.899,11556,12.433,SEA)
    lamp("lounge",-123.316,20.788,5.55,11828,13.326,IVORY)
    lamp("lounge",-129.166,19.344,3.581,4195,5.175,HONEY)
    lamp("cantina",-100.,19.,4.641,8475,10.641,HONEY)
    lamp("cantina",-103.,24.,3.233,1672,5.748,ROSE)
    lamp("medbay",-107.817,-14.528,2.926,1786,5.887,WHITE,.63)
    for side in (-1.,1.):
        lamp("scanner",-108.+side*3.2,-17.459,2.772,8940,5.77,WHITE,.783)
        lamp("medical_rail",-108.+side*3.2,-19.088,2.511,1430,2.862,SEA,.368)
        lamp("treatment",-108.+side*4.182,-14.57,2.739,3350,3.921,IVORY,.446)
    lamp("bunks",-76.88,.0,2.874,2093,5.493,HONEY)
    for y in range(8,68,8):
        lamp("link",-84.,y,3.389,3922,7.023,IVORY if y<24 else WHITE)
    for y in (24.,40.):
        lamp("staff",-76.964,y-.384,3.025,2534 if m.industrial else 3414,6.815,WHITE if m.industrial else IVORY,.54)
    if m.industrial:
        # Three isolated sample pools instead of an unmotivated hard
        # source on the analyst. The extraction hood gets a cool area fill.
        for x in (-77.45,-76.,-74.55):
            lamp("spectrometer",x,28.054,1.745,862,1.721,WHITE,.208)
        lamp("assay",-76.,27.355,2.958,6980,4.981,SEA,.691)
        lamp("extraction",-73.99,24.192,3.393,5220,5.704,IVORY,.628)
    # Repeating low-intensity pools down the pedestrian side. The car has
    # its own travelling lights. A stronger cool patch marks the two gates.
    for x in range(-84,int(m.end_x),12):
        stop = x in (-72.,m.end_stop)
        lamp("stop" if stop else "walk",x,71.757,3.957,6845 if stop else 4512,
             9.55,SEA if stop else IVORY,.615)
    lamp("sundial",-54.288,58.475,4.99,8725,10.72,HONEY)
    lamp("cocktails",-46.697,57.523,3.336,5633,6.61,IVORY,.46)
    lamp("bar",-45.976,58.513,2.443,2380,3.794,IVORY,.453)
    for y in (39.31,51.776,62.531):
        lamp("boarding",73.479,y,5.739,9980,12.111,IVORY,.633)
        lamp("gallery",64.081,y,7.996,6787,7.671,WHITE)
    for y in (46.276,59.19):
        lamp("inspection",123.679,y,5.908,15123,12.87,WHITE,.684)
        lamp("yard",117.652,y,7.449,6874,8.882,SEA)
    lamp("maintenance",122.762,57.843,2.747,3717,4.632,IVORY,.379)
    lamp("repair",120.819,60.372,2.639,6225,4.716,IVORY,.513)
    lamp("drydock",122.603,61.709,4.563,15310,7.74,WHITE,.768)
    for y in (65.533,76.517):
        lamp("transfer",m.end_x+7.984,y,4.967,7752,11.06,IVORY)
    layout.lights(m,lamp,WHITE,IVORY,SEA,HONEY)
    for side in (-1,1):
        lamp("apron",m.end_x+20.,71.25+side*5.,5.499,11864,12.86,WHITE,.54)
    if not m.industrial:
        flood(m)


# Floodlights on the hull, seen from a ship that comes in. SpaceSite lets a "work_light" reach further than the lamps of the rooms.
FLOODS=(("mouth",-299.,27.,18.),("mouth",-299.,-27.,18.),("dock",30.,-66.,10.),("dock",-30.,-66.,10.),("yard",343.,-74.,28.),
        ("yard",343.,-142.,28.),("wing",262.,76.,10.),("wing",262.,-76.,10.),("tower",31.,31.,66.),("tower",-31.,-31.,66.))


def flood(m):
    for place,x,y,z in FLOODS:
        m.lights.append(dict(name=f"flood_{place}_{len(m.lights):03}",point=[x,y,z],colour=list(IVORY if place in ("yard","tower") else WHITE),
             lumens_suggested=900000,radius_m=80.,source_radius_m=.8,work_light=True))
