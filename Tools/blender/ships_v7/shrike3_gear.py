"""The gear of the Shrike in fitted plates: three slender round legs with one wheel each, and the doors that close over them. NumPy only, metres.

A leg turns a quarter forward about its trunnion and lies in the shoulder under the wing (the nose leg in the bow); so what stands
ahead of it goes up and what stands behind it goes down. The door hangs from its inner edge, so that one sees the leg. fitted() gives the game these moves.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k, shrike3_hull as hull
except ImportError:
    import armour_kit as k
    import shrike3_hull as hull

X, Y, Z = np.eye(3)
GROUND = -1.18
# Where it stands (x, y), the height of the trunnion over the ground, radius and half width of the tyre.
LEGS = {"gear_nose": (3.75, 0., 1.16, .220, .085), "gear_port": (-3.05, 1.76, 1.35, .270, .112), "gear_stbd": (-3.05, -1.76, 1.35, .270, .112)}
FOLD, OPEN = 90., 94.


def wheel(skin, r, w):
    o = np.array((0., -w, r))
    full, hub = 2.*w, r*.60
    tyre = [(hub, .010), (hub+.03, .0), (r-.050, .004), (r-.022, .016), (r-.007, .036)]
    for i in range(3):
        a, b = (.040+(full-.080)*(i+j)/3. for j in (0., 1.))
        tyre += [(r, a+.005), (r, b-.009), (r-.010, b-.006), (r-.010, b-.001)]
    k.lathe(skin, o, Y, [*tyre, (r-.007, full-.036), (r-.022, full-.016), (r-.050, full-.004), (hub+.03, full), (hub, full-.010)], "Seal", 72, .12, .5)
    k.lathe(skin, o, Y, [(hub+.002, .004), (hub+.010, .008), (hub+.010, full-.008), (hub+.002, full-.004)], "Gun", 56, .6, .3)
    for s in (1., -1.):
        out = o+Y*(full if s > 0. else 0.)
        k.lathe(skin, out-Y*s*.004, Y*s, [(hub+.004, 0.), (hub+.002, .005), (hub-.012, .005), (hub-.026, -.028), (hub*.52, -.040), (hub*.46, -.012), (hub*.40, .002), (0., .002)], "Stone", 56, .7, .3)
        c = k.plane(out, X*(-1. if s > 0. else 1.), Z)
        # Nine long windows between spokes.
        for a in np.arange(9)*math.tau/9.:
            u = np.array((math.cos(a), math.sin(a)))
            v = np.array((-u[1], u[0]))
            q = k.soft(np.array([u*hub*.60-v*hub*.07, u*hub*.80-v*hub*.17, u*hub*.80+v*hub*.17, u*hub*.60+v*hub*.07]), .012)
            k.relief(c, skin, q, [k.Ring(0., -.050), k.Ring(0., -.034, rub=.6), k.Ring(.003, -.034)], "Seal", shade=False)


def leg(name):
    """Ahead is +X, outboard +Y, the ground at 0."""
    _, _, top, r, w = LEGS[name]
    skin = hull.Outside(41)
    b = r/.27
    wheel(skin, r, w)
    side = w+.030*b      # (the arm holds the wheel from outside)
    k.lathe(skin, (0., -w-.012, r), Y, [(0., 0.), (.030*b, 0.), (.036*b, .006), (.036*b, w+side+.036), (.030*b, w+side+.044), (0., w+side+.044)], "Steel", 28, .5, .2)
    # The arm: one forging, broad at the shoulder, round about the axle, and over the wheel to the rod.
    high = 2.*r+.045*b
    arm = k.soft(np.array([(-.052*b, r-.052*b), (.052*b, r-.052*b), (.062*b, r+.06*b), (.074*b, high), (.060*b, high+.085*b), (-.060*b, high+.085*b), (-.074*b, high), (-.062*b, r+.06*b)]), .030*b)
    k.prism(skin, (0., side, 0.), X, Z, arm, .046*b, "Slate", .010*b, [(k.soft(np.array([(-.020*b, r+.12*b), (.020*b, r+.12*b), (.030*b, high-.05*b), (-.030*b, high-.05*b)]), .014*b), "Seal")])
    k.prism(skin, (0., side/2.-.006, high+.040*b), Y, Z, k.soft(k.rect(-side/2.-.055*b, side/2.+.028*b, -.034*b, .045*b), .024*b), .120*b, "Slate", .012*b)
    k.bolts(k.plane((0., side+.023*b, 0.), -X, Z), skin, [(u, v) for u in (-.040*b, .040*b) for v in (high+.012*b, high+.055*b)], 0., .008*b)
    # Rod, gland, barrel: one line that grows towards the hull.
    foot = high+.080*b
    neck = foot+.17*b
    k.lathe(skin, (0., 0., 0.), Z, [(.062*b, foot-.02), (.070*b, foot+.004), (.070*b, foot+.016*b), (.050*b, foot+.024*b)], "Gun", 40, .6, .2)
    k.lathe(skin, (0., 0., 0.), Z, [(.046*b, foot), (.046*b, neck+.04)], "Steel", 40, .05, 0.)
    k.lathe(skin, (0., 0., 0.), Z, [(.050*b, neck), (.070*b, neck+.004), (.076*b, neck+.012*b), (.076*b, neck+.040*b), (.066*b, neck+.048*b), (.066*b, neck+.060*b, "Seal"), (.080*b, neck+.072*b, "Gun")], "Gun", 40, .7, .2)
    k.lathe(skin, (0., 0., 0.), Z, [(.078*b, neck+.070*b), (.084*b, neck+.080*b), (.084*b, neck+.15*b), (.100*b, top-.13*b), (.104*b, top-.03*b), (.085*b, top+.040*b), (0., top+.055*b)], "Slate", 48, .35, .2)
    for z in (neck+.12*b, top-.16*b):
        k.lathe(skin, (0., 0., 0.), Z, [(.080*b, z-.014), (.094*b+(z > neck+.13*b)*.010*b, z-.010), (.094*b+(z > neck+.13*b)*.010*b, z+.010), (.080*b, z+.014)], "Gun", 48, .7, .2)
    # The trunnion it turns on.
    k.lathe(skin, (0., -.185*b, top), Y, [(0., 0.), (.040*b, 0.), (.046*b, .006), (.046*b, .055*b), (.075*b, .062*b), (.080*b, .070*b), (.080*b, .300*b), (.075*b, .308*b), (.046*b, .315*b), (.046*b, .364*b), (.040*b, .370*b), (0., .370*b)], "Gun", 36, .5, .3)
    # Torque links behind; a drag strut from the barrel to the trunnion's level.
    pins = [np.array((-.085*b, 0., neck+.045*b)), np.array((-.205*b, 0., (neck+high)/2.+.03*b)), np.array((-.070*b, 0., high+.045*b))]
    for p, q, wide in ((pins[0], pins[1], .080*b), (pins[2], pins[1], .048*b)):
        d, long = k.unit(q-p), float(np.linalg.norm(q-p))
        k.prism(skin, p, d, k.unit(np.cross(Y, d)), k.soft(np.array([(-.026*b, -.026*b), (long+.018*b, -.016*b), (long+.018*b, .016*b), (-.026*b, .026*b)]), .012*b), wide, "Slate", .005*b)
    for p in pins:
        k.lathe(skin, p-Y*.052*b, Y, [(0., 0.), (.014*b, 0.), (.016*b, .003), (.016*b, .101*b), (.014*b, .104*b), (0., .104*b)], "Steel", 18, .6, .2)
    k.piston(skin, (-.225*b, 0., top-.06*b), (-.088*b, 0., neck+.16*b), .024*b, share=.6)
    # Pressure and brake: two lines, held to the barrel, down the arm to the hub.
    for s in (.030, -.030):
        k.hose(skin, [(.092*b, s, top-.12*b), (.118*b, s, top-.22*b), (.112*b, s+.01, neck+.06*b), (.098*b, side*.6, foot+.05*b), (.080*b, side+.018*b, high-.02), (.030*b, side+.030*b, r+.05*b)], .008, bend=.06)
    # Two round lamps one over the other.
    for z in (.66, .77):
        lamp = np.array((.080*b, 0., z+(neck-.75)*.5+.12*b))
        k.prism(skin, lamp+X*.018, X, Z, k.rect(-.022, .020, -.020, .020, .006), .050, "Gun", .004)
        k.lathe(skin, lamp+X*.030, X, [(.022, 0.), (.044, .012), (.047, .022), (.047, .058), (.044, .062), (.040, .062), (.037, .050)], "Graphite", 32, .6, .2)
        k.lathe(skin, lamp+X*.030, X, [(.0375, .046), (.037, .050), (.026, .054), (0., .056)], "Lamp", 28, 0., 0.)
    return skin


def placed(name):
    x, y, *_ = LEGS[name]
    skin = leg(name)
    skin = skin if y >= 0. else skin.mirrored()
    return skin.moved(lambda p: p+np.array((x, y, GROUND)))


def _hinge(name):
    c, (x0, x1, v0, v1) = hull.doorway(name)
    p = c.at(np.linspace(x0, x1, 9), np.full(9, v0))
    return np.array((0., p[:, 1].mean()-.004, p[:, 2].max()+.010))


def door(name, shut=False):
    """One shell over the well, as open as it stands when she is on the ground. (Built to port; starboard is the mirror image.)"""
    c, (x0, x1, v0, v1) = hull.doorway(name)
    skin = hull.Outside(43)
    tone = "Slate" if name == "gear_nose" else "Ash"
    q = k.rect(x0+.004, x1-.004, v0+.004, v1-.004)
    hull.lay(c, skin, q, tone, .010, r=.035, foot=-.030)
    hull.door(c, skin, ((x0+x1)/2., (v0+v1)/2.), ((x1-x0)*.42, (v1-v0)*.46), .010, tone, r=.05)
    # Inside: a pan with ribs, and the lugs of the hinge.
    a, b = np.linspace(x0+.012, x1-.012, 14), np.linspace(v0+.012, v1-.012, 7)
    c.lining(skin, a, b, .029, "Graphite")
    for u in np.linspace(x0+.12, x1-.12, 5):
        p, n, _, _ = c.frame(np.column_stack((np.full(9, u), np.linspace(v0+.05, v1-.05, 9))))
        inner, outer = p-n*.058, p-n*.028
        way = (inner[:, 1:], outer[::-1, 1:])
        k.prism(skin, (u, 0., 0.), Y, Z, np.concatenate(way), .022, "Slate", .004)
    for v in (v0+.07, v1-.07):
        p, n, _, _ = c.frame(np.column_stack((np.linspace(x0+.06, x1-.06, 12), np.full(12, v))))
        k.tube(skin, p-n*.046, .016, "Gun", 10)
    at = _hinge(name)
    for u in (x0+.22, x1-.22):
        k.lathe(skin, (u-.035, at[1]+.022, at[2]+.034), X, [(0., 0.), (.016, 0.), (.018, .003), (.018, .067), (.016, .070), (0., .070)], "Steel", 16, .7, .2)
    if not shut:
        a = -math.radians(OPEN)
        turn = np.array([(1., 0., 0.), (0., math.cos(a), -math.sin(a)), (0., math.sin(a), math.cos(a))])
        skin = skin.moved(lambda p: (p-at)@turn.T+at)
    return skin.mirrored() if name.endswith("stbd") else skin


def fitted():
    """For the report (ahead, starboard, up): how each part goes from down to up."""
    out = {}
    for name, (x, y, top, *_) in LEGS.items():
        at, s = _hinge(name), -1. if name.endswith("stbd") else 1.
        out[name] = {"window": [.30, 1.], "turns": [{"pivot": [x, -y+0., round(GROUND+top, 4)], "axis": [0., 1., 0.], "deg": -FOLD}], "slide": [0., 0., 0.]}
        out[name+"_door"] = {"window": [0., .34], "turns": [{"pivot": [0., round(float(-at[1]*s), 4), round(float(at[2]), 4)], "axis": [1., 0., 0.], "deg": -OPEN*s}], "slide": [0., 0., 0.]}
    return out


if __name__ == "__main__":
    for name in LEGS:
        s = placed(name)
        p = np.concatenate([q for v in s.p.values() for q in v]).reshape(-1, 3)
        print(name, s.count(), p.min(0).round(3), p.max(0).round(3), door(name).count())
    print(fitted())
