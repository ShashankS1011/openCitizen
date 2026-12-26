"""The open country's paint (Tools/planet/country_ground.hlsl) drawn on the Mac at the very points a camera of the game sees (LAB_PLACES of lab.cpp), and held against its pictures.

  field_paint.py which <places.bin> <picture of the colour alone>            which pattern of the paint makes the spots one sees
  field_paint.py grass <places.bin> <picture with grass far out> <usual picture>    colour and grain of both at the same points, by distance
  field_paint.py draw  <places.bin> <out.jpg> <lat> <lon> [name=value ...]               the paint of now over the paint proposed
"""
import sys
import numpy as np
from PIL import Image

TILE = 307200.0


def load(path):
    raw = np.fromfile(path, np.float32); w, h = np.frombuffer(raw[:2].tobytes(), np.int32)
    a = raw[2:].reshape(h, w, -1).astype(np.float64) # (since 25 Dec 20 numbers: the last four are the planted grass)
    more = dict(tall=a[..., 16], stands=a[..., 17], lush=a[..., 18], moist=a[..., 19]) if a.shape[2] > 19 else {}
    return dict(more, m=a[..., :3], mu=np.maximum(a[..., 3], .003), ground=a[..., 4:7], plants=a[..., 7], rock=a[..., 8], sand=a[..., 9], canopy=a[..., 10], light=a[..., 11], far=a[..., 12], square=np.maximum(a[..., 13], .015), east=a[..., 14], north=a[..., 15])


def hash3(x, y, z):
    x, y, z = (np.modf(v * .1031)[0] for v in (x, y, z)); d = x * (y + 33.33) + y * (z + 33.33) + z * (x + 33.33)
    return np.modf((x + y + 2 * d) * (z + d))[0]


def at(tiled, size, salt):
    """Tone.At: tiled in centimetres."""
    n = max(np.floor(TILE / size + .5), 1.); x = tiled * (n / TILE); i = np.floor(x); f = x - i; i -= n * np.floor(i / n); j = i + 1; j -= n * np.floor(j / n); f = f * f * (3 - 2 * f); i = i + salt; j = j + salt
    c = lambda a, b, d: hash3((i, j)[a][..., 0], (i, j)[b][..., 1], (i, j)[d][..., 2]); mix = lambda p, q, k: p + (q - p) * f[..., k]
    return mix(mix(mix(c(0, 0, 0), c(1, 0, 0), 0), mix(c(0, 1, 0), c(1, 1, 0), 0), 1), mix(mix(c(0, 0, 1), c(1, 0, 1), 0), mix(c(0, 1, 1), c(1, 1, 1), 0), 1), 2)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def near(d):
    return np.mod(d['m'], TILE * .01) * 100.


def wide(d, k=8.):
    return np.mod(d['m'] * (100. / k), TILE)


def middle(d, texel=.48):
    """sum: the middle sizes, 7 to 240 m."""
    w, p1, s = wide(d), d['far'] * .0011, 0.
    for k, a in enumerate((7., 17., 41., 100., 240.)):
        shown = (1 - ss(.14, .40, p1 / a)) * (ss(120., 320., d['far']) if k < 2 else ss(120., 220., d['far']))
        s = s + shown * (at(w, a * 12.5, 81. + k) - .5) * (.34 if k < 2 else .62)
    return s


def linear(path, size):
    im = np.asarray(Image.open(path).convert('RGB').resize(size, Image.LANCZOS), np.float64) / 255
    return np.where(im < .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4)


def which(places, picture):
    from scipy import ndimage as nd
    d = load(places); h, w = d['far'].shape; lum = np.log(np.maximum(linear(picture, (w, h)) @ [.2126, .7152, .0722], 1e-3)); P = near(d); s = middle(d)
    terms = {'field: clumps of 19 and 6 m': np.log(lerp(1.36, .64, ss(.34, .64, at(P, 1900., 31.) * .5 + at(P, 610., 33.) * .5))),
             'mottle of 19 and 4 m': np.log(1 + .34 * (at(P, 1900., 31.) * .6 + at(P, 430., 32.) * .4 - .5) * (1 - ss(300., 1500., d['far']))),
             'dry and damp, 7 to 240 m': np.where(s > 0, 1., -1.8) * np.minimum(np.abs(s), .5) * .17,
             'the country map': np.log(np.maximum(d['ground'] @ [.2126, .7152, .0722], 1e-3))}
    for lo, hi in ((170, 350), (350, 700), (700, 1500), (1500, 3000)):
        m = (d['far'] > lo) & (d['far'] < hi) & (d['plants'] > .6) & (d['canopy'] < .05) & (d['rock'] < .05); print(f'{lo}-{hi} m, {m.sum()} points', end='')
        if m.sum() < 2000: print(); continue
        wt = nd.gaussian_filter(m.astype(float), 25)
        local = lambda v: (v - nd.gaussian_filter(np.where(m, v, 0.), 25) / np.maximum(wt, 1e-3))[m]
        y = local(nd.gaussian_filter(lum, .8)); X = np.stack([local(v) for v in terms.values()], 1); one = [np.corrcoef(X[:, k], y)[0, 1] for k in range(X.shape[1])]; b, *_ = np.linalg.lstsq(X, y, rcond=None)
        print(f', spread {y.std():.3f}, all together explain {1 - (y - X @ b).var() / y.var():.2f}')
        for k, name in enumerate(terms): print(f'     {name:30} alone {one[k]:+.2f}, its own spread {X[:, k].std():.3f}, weight {b[k]:.2f}')


def grass(places, *pictures):
    from scipy import ndimage as nd
    d = load(places); h, w = d['far'].shape; open_ = (d['plants'] > .4) & (d['canopy'] < .10) & (d['rock'] < .15) & (d['far'] > 0)
    ims = [linear(p, (w, h)) for p in pictures]; print('  metres   points | per picture: r g b, light, green/red | grain: spread of log light at 1.5, 3, 6, 12, 24 points | darkest and lightest tenth over the mean')
    for lo, hi in ((20, 40), (40, 70), (70, 110), (110, 150), (150, 200), (200, 260), (260, 330), (330, 500), (500, 800), (800, 1500), (1500, 3000)):
        m = nd.binary_erosion(open_, iterations=2) & (d['far'] >= lo) & (d['far'] < hi)
        if m.sum() < 1200: continue
        for k, im in enumerate(ims):
            Y = im @ [.2126, .7152, .0722]; L = np.log(np.maximum(Y, 1e-3)); c = im[m].mean(0); f = m.astype(float); out = []
            soft = lambda q: nd.gaussian_filter(np.where(m, L, 0), q) / np.maximum(nd.gaussian_filter(f, q), 1e-3)
            for q in (.6, 1.2, 2.4, 4.8, 9.6): keep = m & (nd.gaussian_filter(f, 2 * q) > .7); out.append((soft(q) - soft(2 * q))[keep].std() if keep.sum() > 400 else np.nan)
            y = np.sort(Y[m]); print(f'{lo:5}-{hi:<5} {m.sum():6} | {k} {c[0]:.3f} {c[1]:.3f} {c[2]:.3f}  {y.mean():.3f} {c[1] / c[0]:.2f} | ' + ' '.join(f'{v:.3f}' for v in out) + f' | {y[len(y) // 10] / y.mean():.2f} {y[len(y) * 9 // 10] / y.mean():.2f}')


def fit(places, lat, lon, *say):
    from scipy import ndimage as nd
    d = load(places); new = dict(NEW); new.update((a, float(b)) for a, b in (s.split('=') for s in say)); open_ = (d['plants'] > .4) & (d['canopy'] < .10) & (d['rock'] < .15) & (d['far'] > 0)
    for name, o in (('now', OLD), ('new', new)):
        L = np.log(paint(d, float(lat), float(lon), **o) @ [.2126, .7152, .0722])
        for lo, hi in ((110, 200), (200, 330), (330, 500), (500, 800), (800, 1500), (1500, 3000), (3000, 6000)):
            m = open_ & (d['far'] >= lo) & (d['far'] < hi); f = m.astype(float); out = []
            if m.sum() < 1500: continue
            soft = lambda q: nd.gaussian_filter(np.where(m, L, 0), q) / np.maximum(nd.gaussian_filter(f, q), 1e-3)
            for q in (.6, 1.2, 2.4, 4.8, 9.6): keep = m & (nd.gaussian_filter(f, 2 * q) > .7); out.append((soft(q) - soft(2 * q))[keep].std() if keep.sum() > 400 else np.nan)
            print(f'{name} {lo:5}-{hi:<5} mean {np.exp(L[m]).mean():.3f} | ' + ' '.join(f'{v:.3f}' for v in out))


def edge(now, *views):
    """The start value that makes the ground behind the last blade as light as the grass before it. Each view: <places>,<picture>,<grass from>,<to>,<paint from>,<to>."""
    from PIL import Image
    ratios = []
    for v in views:
        file, picture, *span = v.split(','); a, b, c, e = map(float, span); d = load(file); h, w = d['far'].shape
        c8 = np.asarray(Image.open(picture).convert('RGB').resize((w, h), Image.BOX), float) / 255; lin = np.where(c8 <= .04045, c8 / 12.92, ((c8 + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]
        open_ = (d['plants'] > .4) & (d['canopy'] < .10) & (d['rock'] < .15); g, p = (float(lin[open_ & (d['far'] >= x) & (d['far'] < y)].mean()) for x, y in ((a, b), (c, e)))
        ratios.append(g / p); print(f'{picture.split("/")[-1]}: grass {g:.3f}, behind it {p:.3f}, off by {100 * (p / g - 1):+.0f} %', file=sys.stderr)
    print(f'{float(now) * float(np.exp(np.mean(np.log(ratios)))):.3f}')


OLD = dict(kind=0)
NEW = dict(kind=1, deep=1., start=.35, w1=1.5, w2=1.2, w3=.8, w4=.62, w5=.5)


def paint(d, lat, lon, kind, **o):
    """What the field's paint multiplies the country's colour with."""
    P, far, p1 = near(d), d['far'], d['far'] * .0011
    if kind == 0:
        c = ss(.34, .64, at(P, 1900., 31.) * .5 + at(P, 610., 33.) * .5); sh = np.where(far < 2500, lerp(.58, .64, np.clip(np.log2(np.maximum(far, 160) / 160) / 3.97, 0, 1)), .68)
        return (sh * lerp(1.36, .64, c))[..., None] * np.ones(3)
    k = np.pi / 180; la, lo = lat * k, lon * k; u = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]); e = np.array([-np.sin(lo), np.cos(lo), 0.]); n = np.cross(u, e); f = np.array([1, -1, 1]); U, E, N = u * f, e * f, n * f
    turn = np.arctan2(d['north'], d['east']) * 16 / np.pi; first = np.floor(turn); into = ss(.15, .85, turn - first); longer = np.clip(np.log2(.5 / d['square']), 0, 3); step = np.floor(longer); more = longer - step; t = 0.
    for size, part in ((60., o['w1']), (190., o['w2'])):           # what stands: as wide as it is, and as long on the ground as it hides of it
        shown = 1 - ss(.22, .60, p1 * 100 / size)
        for q, much in ((0, 1 - into), (1, into)):
            a = (first + q) * np.pi / 16; cells = np.floor(TILE / size + .5)
            along = np.cos(a)[..., None] * E + np.sin(a)[..., None] * N; across = -np.sin(a)[..., None] * E + np.cos(a)[..., None] * N; X = np.round(cells * across); one = []
            for z in (0, 1):
                s = 2. ** -(step + z); Y = np.round(cells * s[..., None] * along); Z = np.round(cells * s[..., None] * U)
                one.append(at(np.stack([(P * v).sum(-1) for v in (X, Y, Z)], -1) / cells, size, 141. + 4 * (size > 100) + z))
            t = t + much * shown * part * (lerp(one[0], one[1], more) - .5)
    for size, part, salt in ((520., o['w3'], 151.), (1450., o['w4'], 152.), (4100., o['w5'], 153.)):   # patches of the turf, flat on the ground
        come = ss(.03, .12, p1 * 100 / size); shown = 1 - ss(.20, .55, p1 * 100 / size)
        t = t + part * lerp(.35, 1., come) * shown * (at(P, size, salt) - .5)
    light = np.exp(np.clip(2 * o['deep'] * t, -1.3, .8) - .5 * o.get('level', .10)); heads = lerp(np.array([.93, 1.02, 1.03]), np.array([1.08, 1.02, .88]), np.clip(.5 + t, 0, 1)[..., None])
    q = np.clip(np.log2(np.maximum(far, 160) / 160) / 3.97, 0, 1)          # (160 m .. 2.5 km, evenly by doublings: no ring anywhere)
    return (lerp(o['start'], .64, q) * light)[..., None] * heads


def draw(places, out, lat, lon, *say):
    d = load(places); new = dict(NEW); new.update((a, float(b)) for a, b in (s.split('=') for s in say)); rows = []
    s = middle(d); m = np.clip(s, -.5, .5) * 2; tint = np.where((m > 0)[..., None], [1.20, 1.10, .84], [.66, .80, .66]); base = d['ground'] * lerp(1., tint, np.minimum(np.abs(m), 1)[..., None] * .85)
    lit = (d['light'][..., None] * np.array([3.1, 2.9, 2.65]) + np.array([.34, .45, .62])) * (d['far'] > 0)[..., None]; field = np.clip(d['plants'] * 1.2, 0, 1) * ss(140, 165, d['far'])
    for o in (OLD, new):
        c = base * lerp(1., paint(d, float(lat), float(lon), **o), field[..., None]); c = np.where((d['canopy'] > .12)[..., None], c * .45, c); air = 1 - np.exp(-d['far'] / 26000)
        c = lerp(c * lit, np.array([.42, .52, .66]), air[..., None] * .8) * 1.25; c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14); rows.append(np.clip(c, 0, 1) ** (1 / 2.2))
    Image.fromarray((np.concatenate(rows, 0) * 255).astype(np.uint8)).save(out, quality=93)


if __name__ == '__main__':
    {'which': which, 'grass': grass, 'draw': draw, 'fit': fit, 'edge': edge}[sys.argv[1]](*sys.argv[2:])
