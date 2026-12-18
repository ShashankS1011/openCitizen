"""Public passage kit. All dimensions in metres. The service channel runs along X.

Full collision at grade is a flush insert below the grate. At height the body
uses the actual girder/reveal envelope. Cables and small lights are visual only.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import sin, cos, tau
from pathlib import Path

import numpy as np

from ..civic.finish import finish
from . import streetscape
from ..harbour.metal import start, CONCRETE, GRATE, bend
from ..waterfront_mesh import rect

DEST = Path(__file__).resolve().parents[4] / 'SourceAssets/generated/loc_kit/meridian_passages'
FOLDER = '/Game/Art/Modular/MeridianPassages'
SPEC = 'meridian_passages_v1'
OUT = 'passages.json'


def plate(m, x, y, width, depth, finish, studs):
    # Stone and steel wear inserts have separate 5 mm chamfered shoulders.
    m.loft([rect(x, y, z, width-j, depth-j, .038, 2)
            for z, j in ((.006, .0), (.036, .0), (.041, .011))], finish)
    if studs:
        for a in (-1, 1):
            for b in (-1, 1):
                u, v = x+a*(width*.5-.066), y+b*(depth*.5-.066)
                m.drum(u, v, .041, .02, .02, .003, m.black, n=8)
                m.drum(u, v, .043, .011, .011, .004, m.steel, n=6)


def trench(m, n, steel=False, end=False):
    # A continuous dark recess, overlaid with individual welded cross-bars.
    h = n*.5
    m.box(0, 0, -.037, n, 3.8, .154, -1, True)
    m.box(0, 0, -.016, n, 3.8, .048, m.black)
    for a in (-1, 1):
        m.box(0, a*.133, .022, n, .046, .04, m.steel)
        m.box(0, a*.177, .02, n, .03, .037, GRATE)
        m.box(0, a*.072, .015, n, .017, .021, m.tire)
    for i in range(n*12):
        m.box((i+.5)/12-h, 0, .032, .036, .232, .019, GRATE if i%12 else m.steel)
    for side in (-1, 1):
        a = m.moved(yaw=90*(1-side))
        if steel:
            for j in range(n):
                x = j-h+.5
                plate(a, x, .713, .991, 1.022, m.deck if j%3 else m.slate, j%2 == 0)
                plate(a, x, 1.666, .992, .447, CONCRETE, False)
                a.box(x, 1.332, .024, .99, .186, .03, GRATE)
                for k in range(8):
                    a.box(x+(k-3.5)*.12, 1.332, .039, .07, .144, .007, m.black)
                if j%3 == 1:
                    a.box(x, 1.79, .042, .53, .025, .003, m.warm)
        else:
            for j in range(n//2):
                x = j*2-h+1
                plate(a, x, .816, 1.991, 1.217, CONCRETE, True)
                plate(a, x-.63, 1.669, .727, .442, m.deck, False)
                plate(a, x+.37, 1.669, 1.246, .442, m.slate, False)
                a.box(x+.37, 1.761, .042, .96, .034, .004, m.black)
                a.box(x+.37, 1.761, .044, .89, .016, .003, m.warm if end else m.bronze)


def elbow(m):
    # A 4 x 8.2 landing between the offset runs. A circular utility access
    # occupies the centre of the turn. Two runs return into it at right angles.
    m.box(0, 0, -.037, 4, 8.2, .154, -1, True)
    m.box(0, 0, -.026, 4, 8.2, .074, m.black)
    for side in (-1, 1):
        a = m.moved(yaw=180 if side == -1 else 0)
        plate(a, 1.046, .0, 1.88, 3.91, CONCRETE, True)
        plate(a, -.996, 3.167, 1.985, 1.836, CONCRETE, True)
        plate(a, 1., 3.26, 1.981, 1.635, m.deck, False)
        plate(a, -.449, 2.086, .67, .245, m.slate, False)
        plate(a, -1.395, 2.086, 1.173, .245, m.slate, False)
        a.box(.989, 2.2, .018, 2.018, .381, .028, GRATE)
        a.box(.0, 1.63, .018, .19, 1.218, .028, GRATE)
        for k in range(22):
            a.box(.06+k*.09, 2.2, .034, .041, .341, .012, m.steel)
        for k in range(12):
            a.box(0, 1.012+k*.09, .034, .168, .041, .012, m.steel)
    m.drum(0, 0, .027, 1.153, 1.153, .034, m.tire, n=40)
    m.ring(0, 0, .044, 1.122, 1.122, .082, .009, m.bronze, 40)
    m.ring(0, 0, .044, .976, .976, .065, .009, m.steel, 40)
    m.drum(0, 0, .042, .861, .861, .01, m.slate, n=32)
    for i in range(16):
        a = m.moved(yaw=360*i/16)
        a.drum(.949, 0, .049, .023, .023, .006, m.tire, n=8)
        a.box(1.08, 0, .048, .047, .129, .006, m.warm if i%4==0 else m.tire)
    for side in (-1, 1):
        m.box(.4*side, 0, .048, .082, .33, .006, m.black, cut=.018)
        m.box(.4*side, 0, .053, .041, .3, .008, m.steel, cut=.01)

def cable(m, x, z, sag, delta, material, width, span=2.26):
    # Face-mounted strain clamps, cable shoes and slack with a hanging weight.
    knots = [(x+t*delta, t*span, z-sag*(1-t*t)) for t in np.linspace(-1., 1., 21)]
    bend(m, knots, width, width, material, sides=8)
    for i in (0, -1):
        a = knots[i]
        m.box(*a, .18, .52, .22, m.graphite, cut=.015)
        b = knots[1 if i == 0 else -2]
        m.beam(a, b, width*2.14, m.steel, n=10)
    return knots


def pendant(m, x, y, z, dz, key):
    m.drum(x, y, z-dz*.5, .024, .024, dz, m.tire, n=8)
    a = m.moved(x, y, z-dz)
    a.drum(0, 0, -.015, .124, .124, .094, m.tire, n=10)
    a.drum(0, 0, -.211, .143, .143, .302, key, n=12)
    a.ring(0, 0, -.073, .22, .22, .066, .067, m.bronze, 16)
    a.ring(0, 0, -.355, .18, .18, .042, .034, m.tire, 16)
    for i in range(6):
        q = a.moved(yaw=i*60)
        q.box(.164, 0., -.215, .019, .025, .267, m.tire)


def lines(m):
    for j, (x, z, sag, delta, w) in enumerate((
        (-.84, 6.63, .88, .46, .042), (.57, 6.21, 1.6, -.82, .054),
        (.93, 5.8, .62, -.42, .074), (-.64, 5.92, 1.1, -.96, .019),
        (-.64, 5.8, 1.12, -.96, .024), (-.02, 7.53, 1.08, -.08, .026)
    )):
        knots = cable(m, x, z, sag, delta, m.tire if j != 3 else m.bronze, w)
        if j == 1:
            for station in (5, 13):
                pendant(m, *knots[station], .41 if station == 5 else .32, m.warm)
    # The same paired export contract as the opaque spans, with only the
    # corner cable shoes in the collision mesh. No broad invisible top.
    for y in (-1, 1):
        m.box(.93-.42*y, 2.26*y, 5.8, .18, .52, .22, -1, True)


def bearer(a, x, z, length, gusset):
    # Rolled H section with a pair of load spreaders at its ends.
    a.box(x, 0, z, .118, length, .33, a.tire)
    for dz in (-.16, .16):
        a.box(x, 0, z+dz, .227, length, .054, a.weathered)
    for side in (-1., 1.):
        u = a.moved(x, side*length*.5, z, 90*side)
        u.box(0, 0, -.03, .34, .49, .725, a.tire, cut=.036)
        if gusset:
            u.beam((-.95, 0, -.06), (0, 0, -.59), .122, a.graphite, .165)
            u.box(0, 0, -.48, .324, .376, .436, a.tire, cut=.04)
        for j in (-1, 1):
            for k in (-1, 1):
                u.beam((-.183, k*.168, -.02+.29*j), (-.165, k*.168, -.02+.29*j),
                       .048, a.steel, n=6)


def utility(m):
    # Curved pipes, return bends and high tension conductors on a perforated bearer.
    z = 4.42
    for x in (-.591, .591):
        bearer(m, x, z, 4.62, True)
    for j in range(11):
        m.box(0, (j-5)*.398, z+.135, 1.2, .103, .112, GRATE)
    for j, (x, radius, skin) in enumerate([(-.521, .184, m.bronze),
                                            (.014, .238, m.graphite), (.53, .083, m.steel)]):
        u = m.moved(x, 0, z+.184+radius)
        u.beam((0, -2.405, 0), (0, 2.405, 0), radius*2, skin, n=16)
        for y in (-1.79, -.971, .985, 1.89):
            u.beam((0, y-.062, 0), (0, y+.062, 0), radius*2.28, m.tire, n=16)
            u.beam((0, y-.022, 0), (0, y+.022, 0), radius*2.32, m.steel, n=16)
    for i in (-1., 1.):
        m.box(0, 1.08*i, z-.12, 1.1, .248, .132, m.graphite, cut=.027)
        m.box(0, 1.08*i, z-.19, .917, .109, .021, m.warm, cut=.032)
    knots = cable(m, -.95, 4.935, 1.12, -.23, m.tire, .059)
    cable(m, -.99, 5., .91, -.231, m.bronze, .039)
    m.box(0, 0, z+.317, 1.419, 4.621, .63, -1, True)


def balcony(m):
    z = 5.16
    for dx in (-.846, .846):
        bearer(m, dx, z, 4.64, True)
    for j in range(37):
        m.box(0, (j-18)*.124, z+.217, 1.96, .064, .075, GRATE)
    m.box(0, 0, z+.036, 1.96, 4.65, .442, -1, True)
    for side in (-1, 1):
        a = m.moved(yaw=90*(1-side))
        a.box(.08, -1.29, z, 1.547, .226, .218, m.tire, cut=.032)
        a.box(0, -1.293, z-.107, 1.236, .065, .04, m.warm)
        a.box(.911, 0, z+.38, .117, 4.52, .291, m.graphite)
        a.box(.947, 0, z+.388, .077, 4.42, .064, m.bronze)
        for j in range(5):
            x, y = .918, (j-2)*1.047
            a.box(x, y, z+.89, .096, .082, 1.12, m.weathered, cut=.019)
            if j < 4:
                a.beam((x, y+.032, z+.55), (x, y+1.03, z+1.34), .045, m.tire)
                a.box(x+.045, y+.627, z+.875, .022, .433, .542,
                      m.oxide if j%2 else m.weathered, cut=.009)
        for dz in (.74, 1.173, 1.409):
            a.beam((.918, -2.31, z+dz), (.918, 2.31, z+dz), .075 if dz>1.4 else .033,
                   m.steel, n=8)
        a.box(.918, 0, z+.92, .081, 4.622, 1.07, -1, True)
    cable(m, 1.08, z+.434, .86, .1, GRATE, .058)


def loom(m):
    # Occupied crossing with a folded roof, projecting floor, lit slit windows,
    # and span-wise gutters. The diagonal external blades cast real shadows.
    z = 4.145
    for dx in (-.728, .728):
        bearer(m, dx, z, 4.61, True)
    m.box(0, 0, z+.18, 1.91, 4.73, .177, m.tire)
    m.box(0, 0, z+1.5, 1.869, 4.702, 2.675, m.graphite, cut=.072)
    m.box(0, 0, z+1.41, 1.902, 4.676, 2.85, -1, True)
    m.box(0, 0, z+2.936, 2.183, 4.69, .214, m.tire, cut=.084)
    for i in range(7):
        m.box((i-3)*.29, 0, z+3.082, .254, 4.6, .092, m.oxide)
    for side in (-1, 1):
        a = m.moved(yaw=90*(1-side))
        a.box(0, 1.3, z-.03, 1.382, .245, .206, m.tire, cut=.06)
        a.box(0, 1.3, z-.128, .967, .065, .047, m.cyan)
        a.box(.947, 0, z+.549, .204, 4.682, .494, m.weathered)
        a.box(1.003, 0, z+.685, .132, 4.662, .087, m.bronze)
        a.box(.985, 0, z+2.527, .147, 4.621, .488, m.cobalt)
        for j in range(7):
            y = (j-3)*.581
            a.box(.976, y, z+1.523, .103, .548, 1.353, m.tire, cut=.038)
            a.box(1.014, y, z+1.686, .046, .499, .812, m.lit if j%3 else m.graphite)
            a.box(1.044, y, z+1.64, .045, .52, .052, m.steel)
            a.beam((1.093, y-.209, z+.48), (1.093, y+.17, z+2.917),
                   .137, m.weathered, .139)
    cable(m, -1.27, z+1.12, 1.581, -.12, m.tire, .063)


BUILDERS = {
    'steel04': lambda m: trench(m, 4, steel=True),
    'stone04': lambda m: trench(m, 4),
    'stone18': lambda m: trench(m, 18, end=True),
    'elbow': elbow,
    'cord': lines,
    'tray': utility,
    'loom': loom,
    'walk': balcony,
    **streetscape.BUILDERS,
}


def create(name):
    m = start()
    BUILDERS[name](m)
    return m


def limits(t):
    return (np.round(t.min((0, 1)).astype(float), 5).tolist(),
            np.round(t.max((0, 1)).astype(float), 5).tolist())


def compile_kit(output=DEST):
    output.mkdir(parents=True, exist_ok=True)
    parts = []
    for short in BUILDERS:
        key = 'mp42_'+short
        m = create(short)
        item = finish(m, key, output)
        stamp = sha256()
        for suffix in ('.glb', '_c.glb'):
            stamp.update((output/(key+suffix)).read_bytes())
        sets = m.mesh.triangles()
        lo, hi = limits(np.concatenate([t for (mat, _), t in sets.items() if mat >= 0]))
        a, b = limits(np.concatenate([t for (_, solid), t in sets.items() if solid]))
        item.update(path=f'{FOLDER}/SM_{key}.SM_{key}', signature=stamp.hexdigest(),
                    bounds_min=lo, bounds_max=hi, moving=False,
                    collision_bounds_min=a, collision_bounds_max=b)
        parts.append(item)
    manifest = dict(schema=SPEC, folder=FOLDER, parts=parts)
    (output/OUT).write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dest', type=Path, default=DEST)
    args = ap.parse_args()
    for p in compile_kit(args.dest)['parts']:
        print(p['id'], p['triangles'], p['bounds_min'], p['bounds_max'])


if __name__ == '__main__':
    main()
