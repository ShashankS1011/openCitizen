"""The insides of the armoured fighters round their pilot: python3 -m unittest Tools.tests.test_fighter_nest

The joints were recorded from a flight (a pilot in the seat of the Wyvern) and moved to the fighters' seat as SpaceFighterSeat.h does it.
Metres in the axes of shrike_cockpit.py: the eye at EYE, +X forward, +Y port, +Z up.
"""
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/blender/ships_v7"))
import build_kestrel_refit as kestrel      # noqa: E402
import build_wyvern_grips as moulded      # noqa: E402
import fighter3_nest as nest      # noqa: E402
import kestrel3_hull      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402

SEAT, BODY = 1.15, .02
# From the hips, port side: x, y, z.
JOINTS = {"pelvis": (.023, 0., .594), "spine_03": (-.025, 0., .754), "spine_05": (-.095, 0., .980), "head": (-.075, 0., 1.218),
          "upperarm": (-.105, .129, 1.042), "calf": (.425, .144, .528), "thigh": (.030, .100, .584)}
FOOT, BALL = (SEAT+.581, .160, .140), (SEAT+.730, .1835, .1031)      # (the feet are held to the seat, not to the body)
WRISTS = {1.: (1.3112, .4517, .7705), -1.: (1.2802, -.4511, .7201)}
UPPER, FORE = .279, .270
GIVES = {"Hood", "Pad"}


def joint(name, side=1.):
    x, y, z = JOINTS[name]
    return np.array((SEAT+BODY+x, side*y, z))


def elbow(side):
    a, q = joint("upperarm", side), np.array(WRISTS[side])
    d = q-a
    far = np.linalg.norm(d)
    way = d/far
    along = (UPPER**2-FORE**2+far**2)/(2.*far)
    out = np.array((-.15, side*.45, -1.))
    out -= way*(out@way)
    return a+way*along+out/np.linalg.norm(out)*np.sqrt(max(UPPER**2-along**2, 0.))


def limbs():
    for side in (1., -1.):
        k = (1., side, 1.)
        yield "upper arm", joint("upperarm", side), elbow(side), .050, .046
        yield "forearm", elbow(side), np.array(WRISTS[side]), .043, .030
        yield "thigh", joint("thigh", side), joint("calf", side), .078, .058
        yield "shin", joint("calf", side), np.array(FOOT)*k, .056, .044
        yield "trunk", joint("spine_03")+(0., side*.05, 0.), joint("spine_05")+(0., side*.05, 0.), .105, .105


def points(skin):
    for paint, parts in skin.p.items():
        p = np.concatenate(parts).reshape(-1, 3, 3)
        near = p[np.abs(p.mean(1)-(1.2, 0., .7)).max(1) < 1.1]
        for u, v in ((.33, .33), (.05, .05), (.9, .05), (.05, .9), (.5, .02), (.02, .5), (.49, .49)):
            yield paint, near[:, 0]+u*(near[:, 1]-near[:, 0])+v*(near[:, 2]-near[:, 0])


class Nest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kept, cockpit.NEST = cockpit.NEST, "moulded"
        front, _ = kestrel._site(kestrel.PILOT, kestrel3_hull, wall=1.02)
        behind, _ = kestrel._site(kestrel.SECOND, kestrel3_hull, flies=False)
        cls.made = {"Shrike": nest.build(cockpit.SHRIKE, False), "Kestrel": nest.build(front, True), "Kestrel, second seat": nest.build(behind, True)}

    @classmethod
    def tearDownClass(cls):
        cockpit.NEST = cls.kept

    def test_pilot_goes_through_nothing(self):
        for name, skin in self.made.items():
            for paint, p in points(skin):
                for limb, a, b, r0, r1 in limbs():
                    d = b-a
                    t = np.clip((p-a)@d/(d@d), 0., 1.)
                    deep = (r0+(r1-r0)*t-np.linalg.norm(p-a-t[:, None]*d, axis=1)).max(initial=0.)
                    self.assertLess(deep, .025 if paint in GIVES else .004, f"{name}: {limb} in {paint}")

    def test_back_and_seat_carry(self):
        """The pads meet the back of the suit and the underside of the thighs."""
        for name, skin in self.made.items():
            p = np.concatenate([np.concatenate(skin.p[k]).reshape(-1, 3) for k in GIVES if k in skin.p])
            p = p[np.abs(p[:, 1]) < .10]
            back = p[(np.abs(p[:, 2]-joint("spine_05")[2]) < .04) & (p[:, 0] < 1.1)][:, 0].max()
            self.assertLess(abs(back-.865), .035, name)      # (measured on the back of the flight suit)
            pan = p[(np.abs(p[:, 0]-1.36) < .05) & (p[:, 2] < .60)][:, 2].max()
            self.assertLess(abs(pan-.470), .025, name)

    def test_elbows_are_bent(self):
        for side in (1., -1.):
            a, b, c = joint("upperarm", side), elbow(side), np.array(WRISTS[side])
            bend = np.degrees(np.arccos((a-b)@(c-b)/np.linalg.norm(a-b)/np.linalg.norm(c-b)))
            self.assertTrue(95. < bend < 145., bend)

    def test_game_lays_the_hands_where_the_grips_are(self):
        text = (ROOT/"Source/SpaceGame/Private/SpaceFighterSeat.h").read_text(encoding="utf-8")
        frames = (ROOT/"Source/SpaceGame/Public/SpaceWyvernHelm.h").read_text(encoding="utf-8")
        number = lambda q: np.array([float(k.rstrip(".")) if k.rstrip(".") else 0. for k in q.split(",")])
        vectors = [number(k) for k in re.findall(r"FVector\(([-\d., ]+)\)", text)]
        for target, ship in ((np.array(nest.LEVER), (7., .340, .663)), (np.array(nest.STICK), moulded.PIVOT*.001)):
            ship, target = np.array(ship)*(100., -100., 100.), (target-(SEAT, 0., 0.))*(100., -100., 100.)
            for want in (ship, target):
                self.assertTrue(any(np.allclose(k, want, atol=.02) for k in vectors), want)
        self.assertIn(f"DegreesToRadians({nest.STICK_YAW:.0f}.)", text)
        for name, side in (("Quadrant", 1.), ("Column", -1.)):
            w = number(re.search(name+r" = \{\s*\{([^}]*)\}", frames).group(1))*(.01, -.01, .01)
            if side > 0.:
                q = w-(7., .340, .663)+np.array(nest.LEVER)
            else:
                a = np.radians(nest.STICK_YAW)
                d = w-moulded.PIVOT*.001
                q = np.array((d[0]*np.cos(a)+d[1]*np.sin(a), -d[0]*np.sin(a)+d[1]*np.cos(a), d[2]))+nest.STICK
            np.testing.assert_allclose(q, WRISTS[side], atol=.001)

    def test_boots_stand_on_the_treads(self):
        (x0, z0), k = nest.SOLE
        for x, sole in ((FOOT[0]-.03, .053), (BALL[0]-.01, .093)):      # (measured on the suit)
            self.assertLess(abs(z0+k*(x-x0)-sole), .012)
        self.assertTrue(nest.TOES[0] < BALL[1]-.05 and BALL[1]+.05 < nest.TOES[1])

    def test_nothing_shows_its_back(self):
        """The game draws one side only: of all that is seen first from the pilot's eye, downwards and to the sides, little may face away."""
        eye = cockpit.EYE
        for name, skin in self.made.items():
            t = np.concatenate([np.concatenate(k).reshape(-1, 3, 3) for k in skin.p.values()])
            c, n = t.mean(1), np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
            area = np.linalg.norm(n, axis=1)
            way = c-eye
            far = np.linalg.norm(way, axis=1)
            ok = (area > 2.e-5) & (way[:, 2] < -.2) & (way[:, 0] > .3)
            c, n, way, far = c[ok], n[ok]/area[ok, None], way[ok]/far[ok, None], far[ok]
            cell = np.stack((np.arctan2(way[:, 1], way[:, 0]), np.arcsin(way[:, 2])), 1)//np.radians(1.5)
            _, cell = np.unique(cell.astype(int), axis=0, return_inverse=True)
            order = np.lexsort((far, cell.reshape(-1)))
            first = order[np.unique(cell.reshape(-1)[order], return_index=True)[1]]
            backs = np.mean(np.sum(n[first]*way[first], 1) > .05)
            self.assertLess(backs, .14, name)      # (joints between plates, and what the dash covers in the ship; a flank turned round makes it .16)

    def test_no_colours_inside(self):
        """Only what warns has a colour, and there is nothing here that does."""
        for name, skin in self.made.items():
            self.assertFalse({"Amber", "Ochre", "Rose", "Drive"} & set(skin.p), name)

    def test_the_displays_fill_a_good_fifth_of_the_view(self):
        """From the player's own eye (88 degree lens, gaze 6 degrees down), whole, and clear of what stands beside them."""
        kept, cockpit.NEST = cockpit.NEST, "moulded"
        try:
            tilt, lens = np.radians(-6.), np.tan(np.radians(44.))
            ahead, up = np.array((np.cos(tilt), 0., np.sin(tilt))), np.array((-np.sin(tilt), 0., np.cos(tilt)))

            def seen(p):
                v = np.asarray(p)-cockpit.EYE
                return v[..., 1]/(v@ahead)/lens, (v@up)/(v@ahead)/lens*16./9.
            for side in (1., -1.):
                c, wide, high = cockpit.pane(side)
                _, right, rise, _ = cockpit.screen(side)
                x, y = seen([c+right*a*wide/2.+rise*b*high/2. for a in (-1., 1.) for b in (-1., 1.)])
                self.assertTrue(.21 <= (x.max()-x.min())/2. <= .23, (x.max()-x.min())/2.)
                self.assertGreater(y.min(), -.95)
                self.assertLess(y.max(), -.26)          # (the edge of the coaming)
                w, r, u, _ = cockpit.wing(side)
                edge = seen([w-r*side*-.0835*1.+u*b for b in (-.10, 0., .10)])[0]*side
                self.assertGreater(edge.min(), (x*side).max()-.02)
        finally:
            cockpit.NEST = kept


if __name__ == "__main__":
    unittest.main()
