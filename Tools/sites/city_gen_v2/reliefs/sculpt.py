"""Carving tools in a vertical X/Z elevation with outward depth in metres."""
from __future__ import annotations
from math import hypot, cos, sin, radians, ceil
from Tools.sites.city_gen_v2.chunk_mesh import ChunkMesh
from Tools.sites.city_gen_v2.waterfront_mesh import rect, oval
from Tools.world.orbital_decks.parts import Part

# Colour swatches only for geometry review. Runtime uses the named PBR packages.
STONE, VEIN, SALT, NIGHT, SEA, BRONZE, EDGE, ENAMEL, LAMP = range(9)
MATERIALS = (
    ("MI_PBR_LimestoneClad", (.737, .701, .63)),
    ("MI_PBR_TravertineMarble", (.867, .829, .754)),
    ("MI_PBR_StainedConcrete", (.387, .377, .338)),
    ("MI_PBR_DarkSlateMetal", (.076, .095, .119)),
    ("MI_PBR_CeramicSlateTile", (.195, .255, .307)),
    ("MI_PBR_AnodizedBronze", (.457, .265, .139)),
    ("MI_PBR_CopperBrass", (.802, .572, .289)),
    ("MI_PBR_AccentTeal", (.036, .381, .399)),
    ("MI_Emissive_WarmWindow", (.995, .822, .46)),
)


def panel():
    return Part(ChunkMesh(MATERIALS))


def slab(m, x, y, w, h, back, front, material, bevel=.0, corner=.0):
    """A cut block with a real bevel on its outward rim."""
    b = min(bevel, .48*min(w, h), (front-back)*.91)
    if b < .001:
        m.box(x, y, .5*(back+front), w, h, front-back, material, cut=corner)
    else:
        # Fine rails only need straight mitres. Keep their real edge
        # bevels and reserve the extra 45-degree facets for larger blocks.
        c = max(corner, b+.011) if corner or min(w,h)>.247 else .0
        m.loft([rect(x, y, back, w, h, c), rect(x, y, front-b, w, h, c),
                rect(x, y, front, w-2*b, h-2*b, max(.0,c-b))], material)


def pin(m, x, y, r, back, front, material, n=12, bevel=.0):
    t = min(bevel, .4*r, .85*(front-back))
    rows = [(back, r), (front-t, r)]
    if t > .0:
        rows.append((front, r-t))
    m.loft([oval(x, y, h, s, s, n) for h, s in rows], material)


def points(a, b, n):
    return [a + (b-a)*j/n for j in range(n+1)]


def arc(x, y, radius, a=.0, b=360., n=0, stretch=1., roll=.0):
    u, v = cos(radians(roll)), sin(radians(roll))
    n = n or max(3, ceil((abs(a-b)/360.)*min(108., max(32., 28.*radius))))
    samples = []
    for t in points(radians(a), radians(b), n):
        h, k = radius*cos(t), radius*stretch*sin(t)
        samples.append((x+u*h-v*k, y+v*h+u*k))
    return samples


def cubic(a, b, c, d, n=24):
    return [tuple((1-t)**3*u + 3*t*(1-t)**2*v + 3*t*t*(1-t)*w + t**3*x
                  for u, v, w, x in zip(a, b, c, d)) for t in points(.0, 1., n)]


def chase(m, path, width, back, front, material, bevel=.0):
    """Sweep the cross-section of an applied moulding or a bent rib."""
    end = len(path)-1
    loop = hypot(path[0][0]-path[-1][0], path[0][1]-path[-1][1]) < .00001
    if loop:
        path = [*path[:-1], path[0]]
    rows = []
    for j, (x, y) in enumerate(path):
        a = path[j-1] if j else path[-2 if loop else 0]
        b = path[j+1] if j < end else path[1 if loop else -1]
        dx, dy = b[0]-a[0], b[1]-a[1]
        norm = hypot(dx, dy)
        r = .5*(width if isinstance(width, (int, float)) else width[j])
        h = min(bevel, .42*r, .86*(front-back)) if bevel>=.01 else .0
        shape = [(-r, back), (r, back), (r, front-h)]
        if h:
            shape.extend(((r-h, front), (h-r, front)))
        shape.append((-r, front-h))
        rows.append([(x-dy*s/norm, y+dx*s/norm, z) for s, z in shape])
    m.loft(rows, material, caps=not loop)


def cast(m, bottom, top, back, front, material, crown=.0):
    """A tapered, cambered leaf between paired contours. Both contours
    follow the same direction and each cross-section has a finite width.
    """
    rows = []
    if len(bottom) != len(top):
        raise ValueError("Contours require matching cuts")
    signs=[]
    for a,b,c,d in zip(bottom,bottom[1:],top,top[1:]):
        for u,v,w in ((a,b,c),(d,c,b)):
            cross=(v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
            signs.append(cross)
    if min(signs)*max(signs) <= 0.:
        raise ValueError("Folded or pinched profile")
    if max(signs) < 0.:
        bottom,top=top,bottom
    for a, b in zip(bottom, top):
        u, v = a
        x, y = b
        r = min(crown, .48*hypot(x-u, y-v))
        profile = [(u, v, back), (x, y, back), (x, y, front)]
        if crown:
            profile.extend((u+t*(x-u), v+t*(y-v), front+r*(4.*t*(1.-t))) for t in (.74, .46, .22))
        profile.append((u, v, front))
        rows.append(profile)
    m.loft(rows, material)


def select(m, x, y, angle, size, base, depth, mat=EDGE, count=8):
    """A multi-point rosette cast from lobes of varying projection."""
    for j in range(count):
        q = m.moved(x, y, yaw=angle+360.*j/count)
        width = max(.02, size*(.136 if j%2==0 else .081))
        length = size*(1. if j%2==0 else .67)
        # Fold the two sides into a single brass arris. The tip still
        # has a measurable width after half-precision tangent projection.
        edge = base+depth*.69
        def ridge(y,w):
            return [(w,y,base),(-w,y,base),(-w,y,edge),
                    (.0,y,base+depth*.97),(w,y,edge)]
        q.loft([ridge(size*.181,width),ridge(length,.012)],mat)
    pin(m, x, y, size*.247, base-.007, base+depth, mat, 16, .014)
