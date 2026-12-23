"""Small outdoor fittings in street metres, front edge at Y=0.

Yaw is measured from the person facing out to the walk (-Y). The Z value of
a seat is the usable cushion or slat surface, not a pelvis or actor pivot.
The shoe of a freestanding object extends into the paving as on the verges.
"""
from . import dining, niche, public_art, seating

SIZES = {
    'supper': (2.65, 2.15, 2.85),
    'coffee': (2.45, 1.81, 1.43),
    'bench': (2.17, .85, 1.30),
    'perch': (1.63, .77, 1.12),
    'sculpture': (1.68, 1.68, 3.96),
    'shrine': (1.19, .89, 2.34),
}
BUILDERS = {
    'supper': dining.supper,
    'coffee': dining.coffee,
    'bench': seating.bench,
    'perch': seating.perch,
    'sculpture': public_art.sculpture,
    'shrine': niche.shrine,
}
SEATS = {
    'supper': dining.SUPPER,
    'coffee': dining.COFFEE,
    'bench': seating.BENCH,
    'perch': seating.PERCH,
    'sculpture': (),
    'shrine': (),
}
