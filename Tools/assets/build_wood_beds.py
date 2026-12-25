"""What lies on the floor of a wood with real thickness: beds of fallen leaves and of needles over a low swell, cushions of moss, windfall twigs.

In metres, Z up, one material slot each, opaque, for instanced Nanite drawing. The leaves are those of build_woodland.py (the outlines of the
ambientCG scans); here some hundreds lie over each other, thick in the middle and as single strays at the rim, so that no edge shows on the ground."""
from __future__ import annotations

import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from Tools.assets.build_bank_plants import UP, unit, vector
from Tools.assets.build_woodland import Group, atlas

DEST = ROOT / "SourceAssets/generated/wood_beds"
DARK, ROTTED, MOSS, TWIG = 1, 2, 6, 7  # strips of the material: duff under the leaves; so many strips on, the same leaves half rotted; moss; bark of thin twigs
SPAN = (4.4, 3.2)  # m, what the chart of the duff covers (import_wood_beds.py lays the scan by it)


class Bed(Group):
    def swell(self, wide, high, long=1.0, lumpy=.75, ragged=1.0):
        """A low uneven back: height at a place, falling below the ground at the rim."""
        turn, waves = self.rng.uniform(0., tau), [(self.rng.uniform(1.5, 5.), self.rng.uniform(0., tau), self.rng.uniform(0., tau)) for _ in range(6)]
        def reach(phi):
            return wide * (1. + ragged * (.16 * np.sin(2 * phi + turn) + .10 * np.sin(3 * phi + 2.1 * turn) + .06 * np.sin(5 * phi + turn * 3.3)))
        def height(x, y):
            a = x / long
            r = np.hypot(a, y) / reach(np.arctan2(y, a))
            lumps = sum(np.sin((x * np.cos(d) + y * np.sin(d)) * k * 2.2 / wide + p) for k, d, p in waves) / 6.
            return high * (np.clip(1. - r * r, -.6, 1.) ** 1 * (1. + lumpy * lumps) - .10)
        self.reach, self.height, self.long = reach, height, long
        return height

    def body(self, slot, rings=16, sides=40, drop=.006, crumbs=0.):
        """The closed ground of the bed, just under what lies on it. With crumbs it has their relief, and its chart is a plan of the bed
        (SPAN), so that the material lays the scan of a real floor on it: a smooth sheet showed between the leaves like asphalt."""
        phi = np.linspace(0., tau, sides + 1)
        rows = []
        for t in np.linspace(.86, .02, rings):
            r = self.reach(phi) * t
            x, y = r * np.cos(phi) * self.long, r * np.sin(phi)
            rows.append(np.stack((x, y, self.height(x, y) - drop - .045 * max(0., t - .55) / .31), 1))  # (it dips under before what lies on it ends)
        rows = np.array(rows)
        if crumbs:
            grain = np.random.default_rng(self.rng.randrange(1 << 30))
            rough = sum(w * np.sin(rows[..., 0] * k * np.cos(d) + rows[..., 1] * k * np.sin(d) + p) * np.sin(rows[..., 1] * k * np.cos(d) - rows[..., 0] * k * np.sin(d) + q)
                        for w, k, d, p, q in zip(np.repeat((.42, .30, .28), 3), np.repeat((31., 74., 150.), 3) * grain.uniform(.8, 1.2, 9), *grain.uniform(0., tau, (3, 9))))
            rows[..., 2] += crumbs * (rough + .35 * grain.normal(size=rough.shape))
        rows[:, -1] = rows[:, 0]
        self.strip(rows, slot, True)
        if crumbs:
            chart = self.charts[-1]
            chart[:, 6] = (slot + .051 + .898 * np.clip(chart[:, 0] / SPAN[0] + .5, 0., 1.)) / 8.
            chart[:, 7] = .017 + .966 * np.clip(chart[:, 1] / SPAN[1] + .5, 0., 1.)

    def place(self, spread=.55):
        phi, t = self.rng.uniform(0., tau), self.rng.uniform(0., 1.) ** spread
        r = float(self.reach(phi)) * t * 1.16
        x, y = r * cos(phi) * self.long, r * sin(phi)
        return x, y, max(float(self.height(x, y)), 0.), t

    def leaves(self, much, kinds):
        """The litter of a wood is its floor, not a heap on it: low, wide, thinning out for half its breadth, dark and rotted below, few fresh ones on top."""
        rnd = self.rng.uniform
        self.swell(rnd(.95, 1.15), rnd(.045, .075), rnd(1.1, 1.35), 1.1)
        self.body(DARK, 48, 150, .010, .0045)
        for i in range(much):
            below = i < .62 * much
            x, y, z, t = self.place(.60 if below else .52)
            num = kinds[i % len(kinds)]
            first = len(self.charts)
            self.leaf(num, int(rnd(0., len(atlas(num)) - .001)), np.array([x, y, 0.]), rnd(0., tau), rnd(.026, .098) ** 1. * (.9 if below else 1.), rnd(.1, 1.))
            if below:
                z -= .006 * (1. - t)
                for chart in self.charts[first:]:
                    chart[:, 6] += ROTTED / 8.
                    chart[:, 2] *= .45
            # (Each lies along the slope it fell on, tipped a little by those beneath it.)
            d = .05
            sx = (float(self.height(x + d, y)) - float(self.height(x - d, y))) / (2 * d) if z > 0. else 0.
            sy = (float(self.height(x, y + d)) - float(self.height(x, y - d))) / (2 * d) if z > 0. else 0.
            sx, sy = sx + self.rng.gauss(0., .22) * (1. - .6 * t), sy + self.rng.gauss(0., .22) * (1. - .6 * t)
            for chart in self.charts[first:]:
                off = chart[:, :2] - (x, y)
                chart[:, 2] += z + rnd(.000, .012) * (1. - .7 * t) + np.clip(off @ (sx, sy), -.018, .03)
                chart[:, 3:6] = unit(chart[:, 3:6] - np.array([sx, sy, 0.]) * chart[:, 5:6])

    def carpet(self, much):
        """Needles: ribbons as in build_woodland.py, lying on the swell."""
        rnd = self.rng.uniform
        self.swell(rnd(.95, 1.15), rnd(.040, .065), rnd(1.1, 1.35), 1.1)
        self.body(DARK, 48, 150, .003, .0045)
        for _ in range(much):
            x, y, z, t = self.place(.6)
            phi = rnd(0., tau)
            axis, side = vector(phi), vector(phi + pi * .5)
            long, wide = rnd(.018, .060), rnd(.0010, .0018)
            n = np.linspace(-.5, .5, 3)
            spine = np.outer(n * long, axis) + np.outer(n * n * rnd(-.3, .3) * long, side) + np.array([x, y, 0.])
            low = np.array([max(float(self.height(p[0], p[1])), 0.) for p in spine])
            spine[:, 2] = low + rnd(.000, .010) + np.abs(n) * rnd(0., .008)
            edge = wide * np.array([.8, 1., .3])
            self.strip(spine[:, None, :] + edge[:, None, None] * (side + UP * rnd(-.4, .4))[None, None, :] * np.array([.5, -.5])[None, :, None], 0)
        for _ in range(3):
            self.twig(self.place()[:3], rnd(.10, .24), .0028)

    def moss(self, much):
        """A mat of short upright shoots that creeps over what it lies on, with lobes and gaps, not a cushion set down."""
        rnd = self.rng.uniform
        self.swell(rnd(.34, .46), rnd(.020, .034), rnd(1., 1.6), .7, 2.3)
        self.body(MOSS, 14, 32, .002)
        for _ in range(much):
            x, y, z, t = self.place(.5)
            if t > .96:
                continue
            d = .03
            lean = np.array([-(float(self.height(x + d, y)) - float(self.height(x - d, y))) / (2 * d), -(float(self.height(x, y + d)) - float(self.height(x, y - d))) / (2 * d), 1.])
            up = unit(lean + np.array([self.rng.gauss(0., .30), self.rng.gauss(0., .30), 0.]))
            phi, tall = rnd(0., tau), rnd(.007, .020) * (1. - .55 * t)
            across = unit(np.cross(up, vector(phi)))
            root = np.array([x, y, z - .005])
            rows = [(root + up * (tall * f) + across * (w * k)) for f, w in ((0., .0042), (.55, .0050), (1., .0012)) for k in (-1., 1.)]
            self.strip(np.array(rows).reshape(3, 2, 3), MOSS)

    def twig(self, at, long, thick):
        rnd = self.rng.uniform
        phi, bend = rnd(0., tau), rnd(-.25, .25)
        n = np.linspace(0., 1., 7)
        x = at[0] + long * (n - .5) * cos(phi) - bend * long * (n - .5) ** 2 * sin(phi) + .012 * np.sin(9. * n + phi) * long
        y = at[1] + long * (n - .5) * sin(phi) + bend * long * (n - .5) ** 2 * cos(phi)
        z = at[2] + thick * .6 + np.abs(n - rnd(.2, .8)) * rnd(.0, .10) * long
        line = np.stack((x, y, z), 1)
        self.spindle(line, thick * (1. - .65 * n), TWIG, 5, vector(phi + pi * .5), UP)
        return line, phi

    def foot(self, leafy):
        """The foot of a tree whose trunk is half a metre thick: the earth its roots have lifted, the roots running out over it and under again, litter
        and moss caught between them. (Without it a trunk stands on the ground like a post.)"""
        rnd = self.rng.uniform
        roots, phi = [], rnd(0., tau)
        for k in range(self.rng.randrange(6, 9)):
            phi += tau / 7. * rnd(.6, 1.4)
            roots.append((phi, rnd(.95, 2.0), rnd(.040, .082), rnd(-.8, .8), rnd(0., tau)))
        def line(root, n):
            """Along a root: how far out, where, and how thick it is there."""
            a, long, thick, turn, wave = root
            r = .10 + long * n
            b = a + turn * n ** 1.5 + .13 * np.sin(6. * n + wave) * np.minimum(1., 3. * n)
            return r * np.cos(b), r * np.sin(b), thick * (1.15 - 1.0 * n ** .8) * (1. + .10 * np.sin(23. * n + wave) + .07 * np.sin(41. * n + 2. * wave))
        tracks = [np.stack(line(q, np.linspace(0., 1., 24)), 1) for q in roots]
        turn = rnd(0., tau)
        def height(x, y):
            x, y = np.asarray(x, float), np.asarray(y, float)
            r = np.hypot(x, y)
            z = .15 * np.exp(-np.maximum(r - .22, 0.) / .42) * (1. + .30 * np.sin(2. * np.arctan2(y, x) + turn)) + .016 * np.sin(9. * x + turn) * np.sin(8. * y) - .012
            over = np.zeros_like(z)
            for t in tracks:  # (earth heaped against each root)
                d = np.min(np.hypot(x[..., None] - t[:, 0], y[..., None] - t[:, 1]) - .9 * t[:, 2], axis=-1)
                over = np.maximum(over, .060 * np.exp(-np.maximum(d, 0.) / .085) * np.exp(-r / 1.1))
            return (z + over) * np.clip((1.9 - r) / .5, 0., 1.) - .05 * np.clip((r - 1.45) / .4, 0., 1.)
        self.reach, self.height, self.long = (lambda p: 1.85 * (1. + .10 * np.sin(3 * p + turn))), height, 1.
        self.body(DARK, 60, 150, .0, .0035)
        n = np.linspace(0., 1., 22)
        for q in roots:
            x, y, thick = line(q, n)
            # Now and then it dips under the litter; at the trunk it rises into the wood.
            up = .22 * thick - .75 * thick * n - .06 * np.clip(n - .62, 0., 1.) - .030 * np.clip(np.sin(8. * n + q[4]), 0., 1.) * n + .16 * np.exp(-n * 13.)
            a = np.arctan2(np.gradient(y), np.gradient(x))
            self.spindle(np.stack((x, y, height(x, y) - .02 + up), 1), thick, TWIG, 9, vector(q[0] + pi * .5), UP)
            if rnd(0., 1.) < .8:  # it forks
                k = self.rng.randrange(8, 14); b = a[k] + rnd(.35, .8) * self.rng.choice((-1, 1)); m = np.linspace(0., 1., 12); l = rnd(.3, .8)
                fx, fy, ft = x[k] + l * m * cos(b), y[k] + l * m * sin(b), thick[k] * .72 * (1. - .8 * m)
                self.spindle(np.stack((fx, fy, height(fx, fy) - .012 + .05 * ft - .05 * m), 1), ft, TWIG, 7, vector(b + pi * .5), UP)
        spots = lambda: (lambda p, r: (r * cos(p), r * sin(p)))(rnd(0., tau), .24 + 1.45 * rnd(0., 1.) ** .8)
        if leafy:
            for i in range(620):
                x, y = spots(); num = (16, 27, 16)[i % 3]; first = len(self.charts); below = i < 340
                self.leaf(num, int(rnd(0., len(atlas(num)) - .001)), np.array([x, y, 0.]), rnd(0., tau), rnd(.026, .09), rnd(.1, 1.))
                z, d = float(height(x, y)), .04
                sx, sy = (float(height(x + d, y)) - float(height(x - d, y))) / (2 * d) + self.rng.gauss(0., .2), (float(height(x, y + d)) - float(height(x, y - d))) / (2 * d) + self.rng.gauss(0., .2)
                for chart in self.charts[first:]:
                    if below:
                        chart[:, 6] += ROTTED / 8.; chart[:, 2] *= .45
                    off = chart[:, :2] - (x, y)
                    chart[:, 2] += z + rnd(.002, .012) + np.clip(off @ (sx, sy), -.03, .04)
                    chart[:, 3:6] = unit(chart[:, 3:6] - np.array([sx, sy, 0.]) * chart[:, 5:6])
        else:
            for _ in range(5200):
                x, y = spots(); p, l = rnd(0., tau), rnd(.018, .060); m = np.linspace(-.5, .5, 3); axis, side = vector(p), vector(p + pi * .5)
                s = np.outer(m * l, axis) + np.outer(m * m * rnd(-.3, .3) * l, side) + np.array([x, y, 0.])
                s[:, 2] = height(s[:, 0], s[:, 1]) + rnd(.001, .010)
                edge = rnd(.0010, .0018) * np.array([.8, 1., .3])
                self.strip(s[:, None, :] + edge[:, None, None] * (side + UP * rnd(-.4, .4))[None, None, :] * np.array([.5, -.5])[None, :, None], 0)
        # Moss on the backs of the roots and on the side away from the sun.
        for _ in range(9000):
            q = self.rng.choice(roots); m = rnd(0., .8) ** 1.3
            x, y, thick = (float(v) for v in line(q, np.array(m)))
            a = rnd(-1., 1.); side = vector(q[0] + pi * .5)
            at = np.array([x, y, float(height(x, y)) - .02 + .22 * thick - .75 * thick * m - .06 * max(m - .62, 0.) - .030 * max(sin(8. * m + q[4]), 0.) * m + .16 * np.exp(-m * 13.)]) + side * (a * thick * .9) + UP * (thick * (1. - .55 * a * a) * .92)
            if sin(5. * x + turn) + sin(4. * y + 2. * turn) < -.9:
                continue
            p, tall = rnd(0., tau), rnd(.006, .017); across = vector(p); up = unit(UP + side * a * .6 + np.array([self.rng.gauss(0., .3), self.rng.gauss(0., .3), 0.]))
            self.strip(np.array([(at + up * (tall * f) + across * (w * k)) for f, w in ((0., .0046), (.55, .0054), (1., .0012)) for k in (-1., 1.)]).reshape(3, 2, 3), MOSS)

    def windfall(self, count):
        rnd = self.rng.uniform
        for _ in range(count):
            long = rnd(.12, .62) ** 1.0
            line, phi = self.twig((rnd(-.55, .55), rnd(-.5, .5), 0.), long, .0025 + .007 * long * rnd(.6, 1.2))
            for f in (2, 3, 4):
                if rnd(0., 1.) < .55 and long > .22:  # side shoots
                    a, l = phi + rnd(.4, .9) * (1 if f % 2 else -1), long * rnd(.18, .38)
                    m = np.linspace(0., 1., 4)
                    side = line[f] + np.outer(m * l, vector(a)) + np.outer(m * l * rnd(.0, .28), UP)
                    self.spindle(side, .0026 * (1. - .7 * m), TWIG, 4, vector(a + pi * .5), UP)


def models():
    for i, (tag, make) in enumerate((("bed_leaves_a", lambda b: b.leaves(1900, (16, 27, 16))), ("bed_leaves_b", lambda b: b.leaves(1800, (27, 16, 27))),
                                     ("bed_needles_a", lambda b: b.carpet(13000)), ("bed_needles_b", lambda b: b.carpet(12000)),
                                     ("moss_a", lambda b: b.moss(5200)), ("moss_b", lambda b: b.moss(4800)),
                                     ("foot_leaves_a", lambda b: b.foot(True)), ("foot_leaves_b", lambda b: b.foot(True)),
                                     ("foot_needles_a", lambda b: b.foot(False)), ("foot_needles_b", lambda b: b.foot(False)),
                                     ("twigs_a", lambda b: b.windfall(9)), ("twigs_b", lambda b: b.windfall(7)))):
        bed = Bed(300 + i if i < 6 else 330 + i if i < 10 else 296 + i)
        make(bed)
        mesh, record = bed.mesh(tag)
        mesh.doc["asset"]["generator"] = "Arden forest floor"
        mesh.doc["materials"][0]["name"] = "WoodBed"
        yield mesh, record


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    records = []
    for mesh, record in models():
        mesh.write(DEST / (record["item"] + ".glb"))
        print(record)
        records.append(record)
    (DEST / "manifest.json").write_text(json.dumps(records, indent=2) + "\n")
