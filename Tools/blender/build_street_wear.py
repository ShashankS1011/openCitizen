"""People at a distance, in the clothes they wear close up.

    blender -b -P Tools/blender/build_street_wear.py -- --roles rigger_averagemale,... [--triangles 9000] [--preview]

Only the nearest few people get a full MetaHuman. Everybody else in the street is one light mesh with painted
vertices. This dresses the same body in the same outfit (build_orbital_workwear.py), puts its own head on, paints
face and hair, drops what the outer layers hide and reduces the rest. One section, the mannequin's bones.
Vertex alpha says what a point is: 1 skin, a half hair, 0 cloth. Skin and hair are painted as shading only, because the
same body serves several people: the game gives each the skin of their own head and their own colour of hair.
Every haircut is on the head, marked in the first UV; the material folds away those the person does not wear.
"""
import argparse
import json
import os
from math import atan2, cos, exp, pi, radians, sin, sqrt
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
import build_orbital_workwear as wear
from orbital_fabrics import DYE_DEPTH, finish_profile, form_name, linear, palette, worn_colour

OUT = wear.ROOT / "SourceAssets/generated/street_wear" if hasattr(wear, "ROOT") else HERE.parents[2] / "SourceAssets/generated/street_wear"
if os.environ.get("STREET_OUT"):      # (a try, beside the figures the game has)
    OUT = Path(os.environ["STREET_OUT"])
BONES = 79        # the mannequin's 88 without its nine helpers for hands and feet
# What the paint is relative to: the brightest skin and hair, so that nothing clips.
SKIN, HAIR = .80, .70
# The cuts, numbered as in SpaceMetaHuman.cpp (StreetTones): the styles people wear close up.
CUTS = {"fade": 1, "coils": 2, "layers": 3, "bob": 4, "long": 5, "sleek": 6, "updo": 7, "loose": 8, "knot": 11}
# Beard and moustache are worn beside a haircut: the game adds these to its number (FOLD in import_street_wear.py).
BEARDS = {"beard": (9, 16), "moustache": (10, 32)}
# Two people share each of these bodies. The clothes are the same, the heads are not (second_heads.py).
TWICE = ("AverageMale", "AverageFemale", "ShortMale", "ShortFemale", "TallMale", "TallFemale")
SECOND = "_head02"
# In the place of the haircuts, on clothes: the cloths to which SpaceMetaHuman.cpp gives everybody their own dye. Never above
# zero in the first, or it would be taken for hair.
DYED = {"Drill": (-1, 0), "Second": (0, 1), "Accent": (0, -1)}
# Only for the preview picture: skin, hair and cut.
SHOWN = {
    "AverageMale": ((.141, .045, .018), (.010, .009, .009), "fade"), "AverageFemale": ((.320, .148, .108), (.055, .030, .016), "bob"),
    "ShortMale": ((.236, .105, .068), (.022, .013, .009), "layers"), "ShortFemale": ((.190, .072, .044), (.012, .010, .009), "long"),
    "TallMale": ((.308, .138, .100), (.085, .062, .044), "loose"), "TallFemale": ((.082, .023, .008), (.008, .007, .007), "coils"),
    "pilot": ((.133, .041, .017), (.008, .007, .007), "sleek"), "officer": ((.521, .235, .165), (.10, .036, .015), "updo"),
}


def smooth(x, a, b):
    t = max(0., min((x-a)/(b-a), 1.))
    return t*t*(3.-2.*t)


def head(path, second=False):
    """Skin, eyeballs and where the features are. second: of the other person with this body."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path.resolve()), use_anim=False, use_custom_normals=True)
    added = set(bpy.data.objects)-before
    ob = max((x for x in added if x.type == "MESH"), key=lambda x: len(x.data.vertices))
    m = ob.matrix_world
    points = [m@v.co for v in ob.data.vertices]
    if second:
        size = 1. if max(p.z for p in points)-min(p.z for p in points) > 5. else .01
        points = [p+V(d)*size for p, d in zip(points, np.load(path.parent/path.name.replace("_Face.fbx", "_Head02.npy")).tolist(), strict=True)]
    names = [s.name for s in ob.material_slots]
    groups = [g.name for g in ob.vertex_groups]
    parts = {"skin": [], "eye": [], "teeth": []}
    # The named people's files hold a lower level of detail, and there every material name sits one place further on.
    sizes = np.bincount([poly.material_index for poly in ob.data.polygons], minlength=len(names))
    moved = max(range(len(names)), key=lambda k: sizes[k])
    moved = "Teeth" in names[moved]
    for poly in ob.data.polygons:
        n = names[poly.material_index]
        if moved:
            key = "skin" if "Teeth" in n else "teeth" if n.startswith("MI_EyeL") else "eye" if n.startswith("MI_EyeR") or "EyeShell" in n else None
        else:
            key = "skin" if "Face_Skin" in n else "eye" if n.startswith("MI_Eye") else "teeth" if "Teeth" in n else None
        if key:
            parts[key].append(tuple(poly.vertices))
    weights = [{groups[g.group]: g.weight for g in v.groups} for v in ob.data.vertices]
    for x in added:
        bpy.data.objects.remove(x, do_unlink=True)
    return points, parts, weights


class Figure:
    def __init__(self):
        self.p, self.w, self.f, self.c, self.cut = [], [], [], [], []

    def add(self, points, weights, faces, colour, cuts=(0, 0), dyes=None):
        """colour(face index, corner vertex index) -> r, g, b, what it is. cuts: the one or two haircuts it belongs to.
        dyes(face index): on clothes, which of the person's own dyes it takes (DYED)."""
        used = sorted({i for f in faces for i in f})
        at = {i: len(self.p)+k for k, i in enumerate(used)}
        self.p += [points[i] for i in used]
        self.w += [weights[i] for i in used]
        for k, f in enumerate(faces):
            self.f.append(tuple(at[i] for i in f))
            self.c.append([colour(k, i) for i in f])
            self.cut.append(dyes(k) if dyes else cuts)


def seen(points, faces, blockers, reach, rings=0):
    """Drop faces that another layer covers from every side. rings: how many rows of neighbours stay with the rest."""
    tree = BVHTree.FromPolygons(*blockers)
    keep = []
    for f in faces:
        pts = [points[i] for i in f]
        c = sum(pts, V())/len(pts)
        n = (pts[1]-pts[0]).cross(pts[2]-pts[0])
        if n.length < 1.e-9:
            continue
        n.normalize()
        a = n.orthogonal().normalized()
        b = n.cross(a)
        c = c+n*.04
        for u, v, w in ((0., 0., 1.), (.75, 0., .66), (-.75, 0., .66), (0., .75, .66), (0., -.75, .66),
                        (.66, .66, .35), (-.66, .66, .35), (.66, -.66, .35), (-.66, -.66, .35)):
            if tree.ray_cast(c, a*u+b*v+n*w, reach)[0] is None:
                keep.append(f)
                break
    for _ in range(rings):
        edge = {i for f in keep for i in f}
        have = set(keep)
        keep += [f for f in faces if f not in have and any(i in edge for i in f)]
    return keep


def dress(role):
    form = form_name(role)
    fig, arm = wear.Form.load(wear.SHAPES/f"{form}_Body.fbx", keep=True)
    work = wear.Atelier(role, fig).build()
    s = work.s
    tint = {i: linear(spec[0]) for i, spec in enumerate(palette(role).values())}
    figure = Figure()

    # Clothes. Hidden shirt backs and the insides of hems go.
    data = bpy.data.meshes.new("probe")
    data.from_pydata(work.p, [], work.f)
    data.update()
    dark = work.cavities(data)
    rubbed = work.edge_rub(data)
    out = [v.normal.copy() for v in data.vertices]
    bpy.data.meshes.remove(data)
    fine = getattr(work, "fine", set())
    index = {f: i for i, f in enumerate(work.f) if i not in fine}
    under = [f for f, i in index.items() if i < work.cloth_faces or i in work.hands]
    kept = [i for i in index.values() if not (i < work.cloth_faces or i in work.hands)]
    # (Two rows more than are seen: in the fold of a blouse the shirt had a line of holes.)
    kept += [index[f] for f in seen(work.p, under, (work.p, work.f), 5.*s, rings=2)]
    # What lies under a plate or a coat goes in by half a centimetre: with a tenth of the triangles it came through in dark specks.
    laid = BVHTree.FromPolygons(work.p, [f for i, f in enumerate(work.f) if i >= work.cloth_faces and i not in work.hands])
    low = {i for k in kept if k < work.cloth_faces and k not in work.hands for i in work.f[k]}
    for i in low:
        if laid.ray_cast(work.p[i]+out[i]*.02*s, out[i], 2.5*s)[0] is not None:
            work.p[i] = work.p[i]-out[i]*.5*s
    cloth = [i for i in kept if i not in work.hands]
    bare = [i for i in kept if i in work.hands]

    names, yarn = list(palette(role)), finish_profile(role)

    def dye(k, i):
        m = work.mat[cloth[k]]
        # (M_StreetPeople raises the paint to DYE_DEPTH once more)
        return *[c**(1./DYE_DEPTH) for c in worn_colour(names[m], tint[m], rubbed[i], dark[i], yarn)], 0.
    figure.add(work.p, work.w, [work.f[i] for i in cloth], dye, dyes=lambda k: DYED.get(names[work.mat[cloth[k]]], (0, 0)))
    figure.add(work.p, work.w, [work.f[i] for i in bare], lambda k, i: (*[SKIN*(1.-.4*dark[i])]*3, 1.))

    def crown(second=False):
        """The head with every haircut on it."""
        top_part, locks, fall = Figure(), Figure(), Figure()
        # The head, painted: brows, lips, eyes, a little blood in the cheeks.
        points, parts, weights = head(wear.SHAPES/f"{form}_Face.fbx", second)
        eyes = {1.: [], -1.: []}
        for f in parts["eye"]:
            for i in f:
                eyes[1. if points[i].x > 0. else -1.].append(points[i])
        centre = {k: sum(v, V())/len(v) for k, v in eyes.items()}
        front = {k: min(p.y for p in v) for k, v in eyes.items()}
        teeth = [points[i] for f in parts["teeth"] for i in f]
        mouth = min(p.y for p in teeth), sum(p.z for p in teeth)/len(teeth)
        top = max(p.z for p in points)
        skull = V((0., centre[1.].y+7.6*s, centre[1.].z+3.0*s))

        def face(_, i):
            p = points[i]
            r = g = b = SKIN
            what = 1.
            side = 1. if p.x > 0. else -1.
            e = centre[side]
            x, z = (p.x-e.x)*side, p.z-e.z
            if p.y < e.y+1.5*s:
                arch = 2.05*s+.42*s*(1.-((x-.5*s)/(3.*s))**2)
                brow = (1.-smooth(abs(z-arch), .16*s, .52*s))*(1.-smooth(abs(x-.35*s), 1.7*s, 2.45*s))
                what = 1.-.42*brow
                socket = exp(-((x/(1.7*s))**2+((z-.2*s)/(1.1*s))**2))*.30
                r, g, b = r*(1.-socket), g*(1.-1.1*socket), b*(1.-1.1*socket)
            # (The lips meet a little under the middle of the teeth.)
            lip = (1.-smooth(abs(p.x), 1.7*s, 2.6*s))*(1.-smooth(abs(p.z-mouth[1]+.1*s), .42*s, .85*s))*(1.-smooth(p.y, mouth[0]-.2*s, mouth[0]+1.2*s))
            r, g, b = r*(1.-.16*lip), g*(1.-.42*lip), b*(1.-.36*lip)
            cheek = exp(-(((abs(p.x)-4.2*s)/(1.7*s))**2+((p.z-mouth[1]-2.7*s)/(1.6*s))**2))*.12
            return r*(1.+cheek*.4), g*(1.-cheek), b*(1.-cheek), what

        low = work.neck.z-7.*s
        shell = [f for f in parts["skin"] if all(points[i].z > low for i in f)]
        clothes = ([*work.p, *points], [*[work.f[i] for i in cloth], *[tuple(i+len(work.p) for i in f) for f in shell]])
        shell = seen(points, shell, clothes, 5.*s, 4)

        def line(p, low=0.):
            """How far inside the hair a point of the scalp is, in cm. low: how much further it comes down at the nape."""
            a = atan2(p.x, -(p.y-skull.y))
            back = smooth(abs(a), 1.15, 2.3)
            temple = .7*exp(-((abs(a)-.52)/.2)**2)
            edge = centre[1.].z+(6.3+temple-5.2*smooth(abs(a), .80, 1.22)-1.0*smooth(abs(a), 1.22, 1.6)-(5.2+low)*back)*s
            # The ear stays out of it.
            ear = max(7.3*s-abs(p.x), p.z-centre[1.].z-1.2*s)
            return min(p.z-edge, ear*1.6)

        def cap(cuts, sides, over, locked, low=0., curl=0.):
            """The hair that lies on the head: its depth at the sides and on top, how far it falls in locks or curls."""
            scalp = [f for f in parts["skin"] if all(line(points[i], low) > -.95*s for i in f)]
            raised = {}
            for i in {i for f in scalp for i in f}:
                p = points[i]
                d = (p-skull).normalized()
                a, h, at = atan2(p.x, -(p.y-skull.y)), (p.z-skull.z)/s, line(p, low)
                k = smooth(at, -.1*s, 1.9*s)
                crown = smooth(p.z, centre[1.].z+3.4*s, centre[1.].z+8.4*s)
                lock = locked*(sin(15.*a+2.2*sin(.9*h)+.5*h))
                # (Lumps the size of a thumb: smaller ones do not survive the reduction, and the head came out smooth.)
                ball = curl*(sin(1.15*p.x/s+.7*h)*sin(1.1*p.y/s+.4*h)+.6*sin(1.2*h+1.3*a))
                # The edge goes in under the skin, so that the line one sees is even.
                raised[i] = p+d*s*(-.34*(1.-smooth(at, -.75*s, .1*s))+.05+k*(sides+(over-sides)*crown+lock+ball))

            def strand(_, i):
                p = raised[i]
                a = atan2(p.x, -(p.y-skull.y))
                k = .75+.55*(.5+.5*sin(29.*a+.8*(p.z-skull.z)))
                return *[HAIR*k/1.3]*3, .5
            locks.add(raised, weights, scalp, strand, tuple(CUTS[c] for c in cuts))
            return scalp
        scalp = cap(("fade", "fade"), .22, 1.55, .10, curl=.22)
        # (As thick as the hair close up stands off the head: thinner caps looked cropped, and hair must not grow as one walks up.)
        cap(("coils", "coils"), 2.5, 3.5, 0., .8, .55)
        cap(("layers", "loose"), 1.7, 2.7, .34, 1.4, .14)
        cap(("bob", "bob"), 2.1, 2.9, .34, 1.6, .16)
        cap(("long", "long"), 1.15, 1.45, .16, 1.0)
        cap(("sleek", "updo"), .30, .42, .07, .6)
        # Beard and moustache: those of the game are a line along the jaw and a short one over the lip, with skin showing through.
        lips = mouth[1]-.1*s
        for kind, (code, _) in BEARDS.items():
            def inside(p, kind=kind):
                """How far in, in cm."""
                x, z = abs(p.x)/s, (p.z-lips)/s
                if kind == "moustache":
                    return min(z-.45, 1.7-z, 2.9-x, (mouth[0]+1.5*s-p.y)/s)
                # Under the lower lip, beside the mouth, along the jaw and up in front of the ears; the throat stays free.
                upper = float(np.interp(x, (0., 2.2, 2.8, 3.6, 5.2, 6.4, 7.4), (-1.1, -1.1, 1.0, -.5, -.6, 1.6, 4.6)))
                return min(upper-z, z+4.9-.25*x, (skull.y+.5*s-p.y)/s)
            coat = [f for f in parts["skin"] if all(inside(points[i]) > -.35 for i in f)]
            if not coat:
                continue
            whose = {}
            for f in coat:
                way = (points[f[1]]-points[f[0]]).cross(points[f[2]]-points[f[0]])
                for i in f:
                    whose[i] = whose.get(i, V())+way
            thick = .24
            raised = {i: points[i]+n.normalized()*s*(-.22+(thick+.22)*smooth(inside(points[i]), -.3, .45)) for i, n in whose.items()}
            locks.add(raised, weights, coat, lambda _, i: (*[HAIR*(.86+.10*sin(9.*points[i].x/s+4.*points[i].z/s))]*3, .68), (code, code))
        hidden = set(scalp)
        skinned = [f for f in shell if f not in hidden or min(line(points[i]) for i in f) < .7*s]
        top_part.add(points, weights, skinned, face)

        def eye(_, i):
            p = points[i]
            side = 1. if p.x > 0. else -1.
            e = centre[side]
            r = sqrt((p.x-e.x)**2+(p.z-e.z)**2)/s
            if p.y > front[side]+.7*s or r > .62:
                return .19, .18, .17, 0.     # (what the lids and lashes leave of the white: painted white, everybody stared)
            return (.012, .008, .006, 0.) if r < .28 else (.075, .040, .020, 0.)
        top_part.add(points, weights, parts["eye"], eye)

        # Longer hair hangs from the widest part of the head and is as far out as the head and ears under it.
        round_head = BVHTree.FromPolygons(points, [f for f in parts["skin"] if all(points[i].z > skull.z-22.*s for i in f)])

        def out(a, z):
            way = V((sin(a), -cos(a), 0.))
            hit = round_head.ray_cast(V((0., skull.y, z))+way*40.*s, -way, 40.*s)[3]
            return 40.*s-hit if hit is not None else 0.

        clothes = BVHTree.FromPolygons(work.p, work.f)

        def rests(a, z):
            """How far out the clothes are there, and what moves them."""
            way = V((sin(a), -cos(a), 0.))
            hit, _, face, far = clothes.ray_cast(V((0., skull.y, z))+way*24.*s, -way, 24.*s)
            return (24.*s-far, work.w[work.f[face][0]]) if hit is not None else (0., None)

        def curtain(cuts, angles, heights, off, close, over=False):
            """Rows of locks from the crown down. close: how much nearer to the neck each row may come than the one above.
            over: below the chin they lie on the clothes and go with them, and a lock that meets the shoulder ends there."""
            n, last = len(angles), None
            rings, held, lies = [], [None]*n, []
            for j, z in enumerate(heights):
                t = j/(len(heights)-1.)
                bare = [max(out(a+d, z) for d in (-.12, -.06, -.03, 0., .03, .06, .12)) for a in angles]
                row = []
                for k, a in enumerate(angles):
                    near = bare[k] if last is None or bare[k] < last[k]+1.2*s else last[k]     # (not out over the shoulders)
                    r = max(near+off[0]+(off[1]-off[0])*min(1., 2.5*t), 0. if last is None else last[k]*close)
                    moves = None
                    if over and z < skull.z-6.*s:
                        # (Half a row up and down as well, or the edge of a collar comes through between two rows.)
                        out_there, moves = max((rests(a+d, z+h*s) for d in (-.08, 0., .08) for h in (-1.3, 0., 1.3)), key=lambda hit: hit[0])
                        if held[k] is None and out_there+.7*s > last[k]+(2.6+1.8*smooth(-cos(a), .62, .86))*s:     # (down the back it goes on)
                            held[k] = z+1.2*s
                        r = last[k] if held[k] is not None else max(r, out_there+.7*s)
                    row.append(r)
                    lies.append(moves)
                last = row
                # The ends next to the face turn in. (Real hair does not end in one line: the last rows differ by a finger or two.)
                def drop(k):
                    if held[k] is not None:
                        return held[k]-.03*s*j
                    return z+(smooth(t, .6, 1.)*(1.5*sin(1.7*k+.6)+1.1*sin(4.1*k))*s if over else 0.)
                rings.append([V((sin(a)*r, skull.y-cos(a)*r, drop(k)+(.35*sin(2.3*k)+.5*(k % 2))*s*t))
                              for k, a in enumerate(angles) for r in [row[k]*(1.-(.05*t if k in (0, n-1) else 0.))+(.16*s if k % 2 else -.16*s)*min(1., 3.*t)]])
            faces = [(j*n+k, j*n+k+1, (j+1)*n+k+1, (j+1)*n+k) for j in range(len(rings)-1) for k in range(n-1)]
            extra = [p for ring in rings for p in ring]
            bones = [{"head": 1.} if p.z > skull.z-12.*s else {"head": .55, "neck_02": .45} for p in extra]
            for i, (p, moves) in enumerate(zip(extra, lies)):
                if moves:
                    share = smooth(-p.z, -(skull.z-12.*s), -(skull.z-20.*s))
                    bones[i] = {b: w for b in {*bones[i], *moves} for w in [bones[i].get(b, 0.)*(1.-share)+moves.get(b, 0.)*share] if w > .004}
            fall.add(extra, bones, faces, lambda k, i: (*[HAIR*(1. if (i % n) % 2 else .58)*(1.-.30*(i//n)/len(rings))]*3, .5), tuple(CUTS[c] for c in cuts))

        def spread(a, b, n):
            return [a+(b-a)*k/(n-1) for k in range(n)]
        eyes_z = centre[1.].z
        curtain(("bob", "bob"), spread(1.48, 2.*pi-1.48, 25), [skull.z+h*s for h in (5.4, 3.6, 1.8, 0., -1.8, -3.6, -5.2, -6.6)], (2.0, 1.15), .955)
        curtain(("long", "loose"), spread(1.08, 2.*pi-1.08, 31), [skull.z+h*s for h in (5.4, 3.4, 1.2, -1.2, -3.8, -6.4, -9., -11.4, -13.8, -16.4, -19., -21.6, -24.)], (.85, .55), .982, over=True)
        # Bangs down to the brows, for the long cut.
        curtain(("long", "knot"), spread(-1.02, 1.02, 15), [eyes_z+h*s for h in (8.6, 6.8, 5., 3.3)], (1.15, 1.0), .99)
        # Up on the crown in a knot, a few strands loose in front of the ears. (The cap of "sleek" goes with it: FOLD.)
        for side in (1., -1.):
            curtain(("knot", "knot"), [side*a for a in spread(1.06, 1.27, 3)][::int(side)], [eyes_z+h*s for h in (5.6, 3.0, .4, -2.4, -5.4, -8.4)], (.75, .55), .985)
        top = max(points[i].z for f in parts["skin"] for i in f)
        n, rings = 14, []
        for t in np.linspace(0., 1., 9):
            c = V((0., skull.y+2.2*s, top+(-.8+7.2*t)*s))
            r = (3.7*sqrt(max(0., 1.-(2.*t-1.)**2))**.8+.05)*s
            rings += [c+V((sin(a), cos(a), 0.))*r*(1.+.09*sin(4.*a+5.*t)) for k in range(n) for a in [2.*pi*k/n]]
        fall.add(rings, [{"head": 1.} for _ in rings], [(j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k) for j in range(8) for k in range(n)],
                  lambda k, i: (*[HAIR*(.66+.34*((i % n+i//n) % 2))]*3, .5), (CUTS["knot"],)*2)
        # Tied low at the nape: a cap or a scarf goes over the head without the knot coming through it.
        n, rings = 16, []
        for t in np.linspace(0., 1., 8):
            c = V((0., skull.y+(6.6+3.0*t)*s, skull.z+(-3.3-1.5*t)*s))
            r = (3.1*sqrt(max(0., 1.-(2.*t-1.)**2))+.05)*s
            rings += [c+V((sin(a), 0., cos(a)))*r*(1.+.10*sin(5.*a+3.*t)) for k in range(n) for a in [2.*pi*k/n]]
        fall.add(rings, [{"head": 1.} for _ in rings], [(j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k) for j in range(7) for k in range(n)],
                  lambda k, i: (*[HAIR*(.68+.32*((i % n) % 2))]*3, .5), (CUTS["updo"],)*2)
        return top_part, locks, fall
    return figure, crown, arm, s


def reduce_bones(arm, figure):
    """Keep the bones the mannequin has; what the finer ones carried goes to their parents."""
    keep = json.loads((HERE.parent/"mannequin_bones.json").read_text())
    parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
    home = {}
    for name in parent:
        at = name
        while at and at not in keep:
            at = parent[at]
        home[name] = at or "pelvis"
    for i, w in enumerate(figure.w):
        merged = {}
        for bone, k in w.items():
            # The face has bones of its own under the head.
            at = home.get(bone, "head")
            merged[at] = merged.get(at, 0.)+k
        figure.w[i] = merged
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone in list(arm.data.edit_bones):
        if bone.name not in keep:
            arm.data.edit_bones.remove(bone)
    bpy.ops.object.mode_set(mode="OBJECT")
    return len(arm.data.bones)


def solid(name, figure, goal, features=None):
    """One painted, weighted mesh, reduced to the goal. features(point) in 0..1 keeps detail there."""
    data = bpy.data.meshes.new(name)
    data.from_pydata(figure.p, [], figure.f)
    layer = data.color_attributes.new(name="Paint", type="BYTE_COLOR", domain="CORNER")
    flat = np.array([c for face in figure.c for c in face], dtype=np.float32)
    layer.data.foreach_set("color", np.clip(flat, 0., 1.).ravel())
    cut = data.uv_layers.new(name="Cut")
    cut.data.foreach_set("uv", np.repeat(np.array(figure.cut, dtype=np.float32), [len(f) for f in figure.f], axis=0).ravel())
    data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), dtype=bool))
    data.update()
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    groups = {k: ob.vertex_groups.new(name=k) for k in sorted({b for w in figure.w for b in w})}
    for i, w in enumerate(figure.w):
        for bone, k in w.items():
            groups[bone].add([i], k, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    data.calc_loop_triangles()
    before = len(data.loop_triangles)
    mod = ob.modifiers.new("Street", "DECIMATE")
    mod.ratio, mod.use_collapse_triangulate = min(1., goal/before), True
    if features:
        guard = ob.vertex_groups.new(name="reduce")
        for i, p in enumerate(figure.p):
            guard.add([i], features(p), "REPLACE")
        mod.vertex_group, mod.vertex_group_factor = "reduce", 1.
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if features:
        ob.vertex_groups.remove(ob.vertex_groups["reduce"])
    # (Where a sheet of cloth ends, its rim must not be shaded into the cloth: the lapped halves of a back looked torn.)
    ob.data.set_sharp_from_angle(angle=radians(58.))
    return ob, before


def build(role, goal, shots):
    wear.scene()
    figure, crown_of, arm, s = dress(role)
    bones = reduce_bones(arm, figure)
    for second in (False, True) if form_name(role) in TWICE else (False,):
        finish(role+(SECOND if second else ""), figure, crown_of(second), arm, s, bones, goal, shots)


def finish(role, figure, crowns, arm, s, bones, goal, shots):
    top, locks, fall = crowns
    reduce_bones(arm, top)
    reduce_bones(arm, locks)
    reduce_bones(arm, fall)
    name = "SK_StreetWear_"+role
    front = min(p.y for p in top.p)
    # (Plate over plate needs more than cloth does: the breastplates had dark tears.)
    ob, before = solid(name, figure, goal*(1.24 if role.split("_")[0] in ("guard", "watch", "officer") else 1.08))
    crown, more = solid("head", top, goal*.30, lambda p: .10+.90*smooth(p.y, front+4.*s, front+10.*s))
    hair, most = solid("hair", locks, goal*.27)
    long_hair, rest = solid("long_hair", fall, 1.e9)
    before += more+most+rest
    bpy.ops.object.select_all(action="DESELECT")
    hair.select_set(True)
    long_hair.select_set(True)
    crown.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    data = ob.data
    data.materials.append(bpy.data.materials.new("StreetFabric"))
    data.calc_loop_triangles()
    after = len(data.loop_triangles)
    ob.parent = arm
    ob.modifiers.new("Skin", "ARMATURE").object = arm
    if shots:
        picture(role, ob, arm, shots)
    arm.name = "root"
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    arm.select_set(True)
    path = OUT/f"{name}.fbx"
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"ARMATURE", "MESH"},
                             global_scale=1., apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                             axis_forward="-Y", axis_up="Z", primary_bone_axis="Y", secondary_bone_axis="X",
                             use_armature_deform_only=False, armature_nodetype="NULL", add_leaf_bones=False,
                             bake_anim=False, mesh_smooth_type="FACE", colors_type="SRGB")
    height = max(p.z for p in top.p)-min(p.z for p in figure.p)
    spec = dict(role=role, triangles=after, of=before, bones=bones, height_cm=round(height, 1), sections=1)
    (OUT/f"{role}.json").write_text(json.dumps(spec, indent=2)+"\n")
    print(f"[StreetWear] {spec}", flush=True)
    bpy.data.objects.remove(ob)


def picture(role, ob, arm, shots):
    m = ob.data.materials[0]
    m.use_nodes = True
    node = m.node_tree.nodes["Principled BSDF"]
    paint = m.node_tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Paint"
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    skin, hair, cut = SHOWN.get(form_name(role.removesuffix(SECOND)), SHOWN["AverageMale"])
    cut = os.environ.get("STREET_CUT") or cut

    def between(low, high, kind="MIX", share=None):
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", kind
        for k, value in ((6, low), (7, high)):
            if isinstance(value, tuple):
                mix.inputs[k].default_value = (*value, 1.)
            else:
                link(value, mix.inputs[k])
        if share:
            part = nodes.new("ShaderNodeMapRange")
            part.inputs[1].default_value, part.inputs[2].default_value = share
            link(paint.outputs["Alpha"], part.inputs[0])
            link(part.outputs[0], mix.inputs[0])
        else:
            mix.inputs[0].default_value = 1.
        return mix.outputs[2]
    # (The shader of import_street_wear.py: from cloth to hair to skin.)
    tone = between(between((1., 1., 1.), tuple(c/HAIR for c in hair), share=(0., .5)), tuple(c/SKIN for c in skin), share=(.5, 1.))
    link(between(paint.outputs["Color"], tone, "MULTIPLY"), node.inputs["Base Color"])
    node.inputs["Roughness"].default_value = .68
    # The cuts this person does not wear.
    off = bpy.data.materials.new("Folded")
    off.use_nodes = True
    clear = off.node_tree.nodes.new("ShaderNodeBsdfTransparent")
    off.node_tree.links.new(clear.outputs[0], off.node_tree.nodes["Material Output"].inputs[0])
    ob.data.materials.append(off)
    uv = ob.data.uv_layers["Cut"].data
    for poly in ob.data.polygons:
        pair = [round(c) for c in uv[poly.loop_start].uv]
        poly.material_index = int(pair[0] > 0 and CUTS[cut] not in pair and not (cut == "knot" and pair == [6, 7]) and not (pair[0] in (9, 10) and "male" in role and "female" not in role))
    sc = bpy.context.scene
    sc.cycles.transparent_max_bounces = 64
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, -.18))
    bpy.context.object.data.materials.append(wear.material("Slate", (.07, .084, .099)))
    sc.world = bpy.data.worlds.new("Studio")
    sc.world.color = (.20, .235, .27)
    for pos, colour, power, size in (((-135, -180, 230), (1., .90, .80), 1.2e6, 128.), ((115, -100, 157), (.65, .83, 1.), .5e6, 115.), ((60, 190, 200), (1., .96, .9), 1.1e6, 120.)):
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.rotation_euler = (V((0., 0., 105.))-lamp.location).to_track_quat("-Z", "Y").to_euler()
        lamp.data.color, lamp.data.energy, lamp.data.size = colour, power, size
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 10, True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    bpy.ops.object.camera_add()
    cam = sc.camera = bpy.context.object
    cam.data.type, cam.data.clip_end = "ORTHO", 1600.
    height = max((ob.matrix_world@V(c)).z for c in ob.bound_box)
    wear.pose_rig(arm, False)
    for shot in shots:
        yaw, pitch, focus, cover, w, h = {"idle": (.31, .045, .5, 1.06, 500, 720), "rear": (2.75, .035, .5, 1.06, 500, 720),
                                          "head": (.45, .05, .925, .20, 640, 720), "side": (1.55, .02, .925, .20, 640, 720)}[shot]
        target = V((0., 0., focus*height))
        cam.location = target+V((sin(yaw), -cos(yaw), pitch))*385.
        cam.rotation_euler = (target-cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = cover*height
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
        sc.render.filepath = str(OUT/f"{role}_{shot}.png")
        bpy.ops.render.render(write_still=True)
    for b in arm.pose.bones:
        b.matrix_basis.identity()
    for poly in ob.data.polygons:
        poly.material_index = 0
    ob.data.materials.pop(index=1)
    bpy.context.view_layer.update()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roles", required=True)
    parser.add_argument("--triangles", type=int, default=12000)
    parser.add_argument("--preview", default="")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    for role in args.roles.split(","):
        build(role, args.triangles, [x for x in args.preview.split(",") if x])
