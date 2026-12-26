"""The four dune fields of the desert worlds, 4 km square, wrapping round, wind towards +x: make_dunes.py <out.pdune> [<work folder for metres>]

Oriented waves whose phase is the argument of narrow-band complex noise (phasor noise, Tricard et al. 2019): crest lines run on for a
long way, bend, fork and end as real ones do, and any cross-section can be hung on them. Here it is a windward slope of some ten degrees,
a sharp edge and a slip face at the angle at which sand slides. Where a dune is low it has run ahead of its higher neighbours: that bends
crests into crescents with their horns down the wind (Bagnold). Small dunes ride on the windward sides of large ones and never on a slip face.
File form (PlanetDunes.cpp): PDUNES02, kinds, size, cell, four tops, four fields of 16 bit.
"""
import struct
import sys

import numpy as np

N, CELL = 2048, 2.0
WIDE = N * CELL
SLIDE = np.tan(np.radians(32.5))
KX, KY = np.meshgrid(np.fft.fftfreq(N, CELL), np.fft.fftfreq(N, CELL))
X, Y = np.meshgrid((np.arange(N) + .5) * CELL, (np.arange(N) + .5) * CELL)


def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0., 1.)
    return t * t * (3. - 2. * t)


EDGE = 1.6  # metres to either side over which a crest is rounded


def soft(rng, wide):
    """Smooth noise of about -1..1 with features of this width."""
    f = np.fft.fft2(rng.standard_normal((N, N))) * np.exp(-(KX ** 2 + KY ** 2) * (wide * .75) ** 2 * 2.)
    out = np.fft.ifft2(f).real
    return out / (2.2 * out.std())


def waves(rng, apart, turn=0., length=.16, bend=.16):
    """Phase in turns, growing down the wind, and strength 0..1 of crests this far apart; turn: of the wind, in radians."""
    a, b = KX * np.cos(turn) + KY * np.sin(turn), -KX * np.sin(turn) + KY * np.cos(turn)
    k = 1. / apart
    band = np.exp(-.5 * ((a - k) / (length * k)) ** 2 - .5 * (b / (bend * k)) ** 2) * (a > 0)
    field = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N)) + 1j * rng.standard_normal((N, N))) * band)
    much = np.abs(field)
    return np.angle(field) / (2. * np.pi), np.clip(much / (1.35 * much.mean()), 0., 1.)


def moved(h, dx, dy):
    """The field as it stands this many metres further on (wrapping)."""
    x, y = (X + dx) / CELL - .5, (Y + dy) / CELL - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    at = lambda a, b: h[(j + b) & (N - 1), (i + a) & (N - 1)]
    return (at(0, 0) * (1 - u) + at(1, 0) * u) * (1 - v) + (at(0, 1) * (1 - u) + at(1, 1) * u) * v


def back(phase, lee):
    """Cross-section 0..1 of a dune: rises over the windward side, falls over the last share `lee` of a wave."""
    p = phase - np.floor(phase)
    up = np.clip(p / (1. - lee), 0., 1.)
    rise = up ** 1.35 * (1. - .10 * np.sin(np.pi * up))
    return np.where(p < 1. - lee, rise, 1. - (p - (1. - lee)) / lee)


def slide(h, times=400):
    """Lets down what is steeper than sand can lie; what one cell loses its neighbour gets."""
    for _ in range(times):
        worst, d = 0., np.zeros_like(h)
        for dy, dx, run, much in ((0, 1, 1., .20), (1, 0, 1., .20), (1, 1, 2 ** .5, .10), (1, -1, 2 ** .5, .10)):
            fall = h - np.roll(h, (-dy, -dx), (0, 1))
            over = np.sign(fall) * np.maximum(np.abs(fall) - SLIDE * CELL * run, 0.)
            worst = max(worst, float(np.abs(over).max()))
            d -= much * over
            d += np.roll(much * over, (dy, dx), (0, 1))
        h = h + d
        if worst < .06:
            break
    return np.maximum(h, 0.)


def rows(rng, apart, share, turn=0., crescent=.30, rest=.0, **how):
    """Rows of dunes across the wind: height in metres and how far a place is from a slip face (0 on it .. 1)."""
    phase, much = waves(rng, apart, turn, **how)
    much = step(rest, 1., much)
    tall = apart * share * much
    # A low dune is ahead of a high one: its crest lies further down the wind.
    phase = phase - crescent * (1. - much) ** 1.5
    lee = np.clip(tall / SLIDE / apart * 1.04, .02, .45)
    p = phase - np.floor(phase)
    return tall * back(phase, lee), step(0., .10, np.minimum(1. - lee - p, p + .10)), much


def riders(rng, calm, apart, share, turn):
    h, _, _ = rows(rng, apart, share, turn, crescent=.25, length=.22, bend=.22)
    return h * calm


def transverse(rng):
    """Rows that belong together only for some hundred metres: they bend round their highest parts, fork, and run out."""
    h, calm, much = rows(rng, 341.3, .125, length=.21, bend=.36, crescent=.46)
    up = step(.03, .5, h / (341.3 * .125))
    uneven = step(-.5, .6, soft(rng, 500.))
    return h + riders(rng, calm * up * uneven, 62., .055, .12) + 2.2 * soft(rng, 900.) + 4.


def barchan(rng):
    phase, much = waves(rng, 455.1, length=.20, bend=.34)
    there = step(.52, .98, much * (.80 + .45 * soft(rng, 700.)))
    phase = phase - .42 * (1. - there) ** 1.3
    tall = 30. * there
    lee = np.clip(tall / SLIDE / 455.1 * 1.04, .02, .4)
    p = phase - np.floor(phase)
    # (A single dune stands on bare ground: its windward foot begins two thirds of a wave behind the crest, not at the last dune.)
    foot = .40
    q = np.clip((p - foot) / (1. - foot), 0., 1.)
    h = tall * back(np.minimum(q, .99999), lee / (1. - foot))
    calm = step(0., .08, 1. - lee - p) * step(.15, .6, h / 30.)
    return h + riders(rng, calm, 38., .035, .2)


def ridges(rng, apart, turn, tall, winding=.055, slack=.10, spread=.075, low=.45):
    """Backs with an edge, their crest along `turn`, a slip face now on this side, now on that; height and 0..1 up the back."""
    phase, much = waves(rng, apart, turn + np.pi / 2., length=slack, bend=spread)
    p = phase + winding * soft(rng, .55 * apart)
    p = p - np.floor(p) - .5
    tall = tall * (low + (1. - low) * step(.1, .9, much)) * (1. + .16 * soft(rng, .7 * apart)) * step(.02, .30, much)
    lean = .5 + .5 * np.tanh(2.2 * soft(rng, .75 * apart))  # (which side the last wind left steep)
    steep, gentle = tall / SLIDE * 1.03, tall / np.tan(np.radians(14.))
    run = np.where(p > 0, steep * lean + gentle * (1. - lean), steep * (1. - lean) + gentle * lean)
    t = np.clip(1. - np.abs(p) * apart / np.maximum(run, .1), 0., 1.)
    return tall * t ** 1.12, t, run > .7 * gentle


def linear(rng):
    """Seif dunes: long backs along the wind, their edge winding from side to side."""
    h, t, easy = ridges(rng, 819.2, 0., 64.)
    calm = step(.05, .35, t) * (1. - step(.75, .98, t)) * easy
    uneven = step(-.3, .7, soft(rng, 380.))
    return h + riders(rng, calm * uneven, 74., .050, .35) + riders(rng, (1. - step(.0, .25, t)) * step(-.1, .8, soft(rng, 450.)), 130., .045, .1)


def star(rng):
    """Winds from everywhere: long edges from three sides that meet in peaks, highest where they cross. Three sizes, as in the Badain Jaran and Issaouane: a few
    giants on broad bodies of sand, linked by long ridges; lesser ones in swarms about them; rows of small dunes on the open floor between."""
    late = lambda x: x * x / (x + 20.)  # (its foot comes in softly, or it shows as a line across the other's flank)
    def meet(apart, turns, tall, **how):
        parts = [ridges(rng, apart, turn, tall, **how) for turn in turns]
        h = np.sort(np.stack([q[0] for q in parts]), 0)
        who = np.argmax(np.stack([q[0] for q in parts]), 0)
        return h[2] + .6 * late(h[1]) + .4 * late(h[0]), np.take_along_axis(np.stack([q[2] for q in parts]), who[None], 0)[0]
    wide = step(-.75, 1.05, soft(rng, 1050.))
    body = 46. * wide ** 1.6
    great, easy = meet(1900., (.35, 1.30, 2.45), 122., winding=.085, slack=.22, spread=.26, low=.12)
    great *= .10 + .90 * wide
    swarm = step(-.35, .75, soft(rng, 620.))
    lesser, easier = meet(840., (.05, 1.10, 2.15), 52., winding=.12, slack=.20, spread=.24, low=.25)
    lesser *= .06 + .94 * swarm
    top, second = np.maximum(great, lesser), np.minimum(great, lesser)
    peak = body + top + .45 * late(second)
    low, calm, _ = rows(rng, 170.7, .085, .5, crescent=.4, length=.24, bend=.40)
    free = 1. - step(4., 26., top)
    ride = riders(rng, np.where(great > lesser, easy, easier) * step(8., 30., top) * (1. - step(70., 120., top)) * step(-.3, .7, soft(rng, 380.)), 56., .040, 1.1)
    return peak + low * free * step(-.4, .6, soft(rng, 700.)) + ride + 3.


def main():
    out, fields = sys.argv[1], []
    for name, make, seed in (("barchan", barchan, 11), ("linear", linear, 23), ("transverse", transverse, 37), ("star", star, 41)):
        h = make(np.random.default_rng(seed))
        h = slide(np.maximum(h - h.min() if name == "transverse" else h, 0.))
        # (A sharper edge than its grid can carry comes out as a row of teeth where it runs aslant.)
        h = np.maximum(np.fft.ifft2(np.fft.fft2(h) * np.exp(-2. * (np.pi * EDGE) ** 2 * (KX ** 2 + KY ** 2))).real, 0.)
        gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * CELL), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * CELL)
        s = np.degrees(np.arctan(np.hypot(gx, gy)))
        print(f"{name}: mean {h.mean():.1f}, half {np.median(h):.1f}, 90% {np.percentile(h, 90):.1f}, top {h.max():.1f} m; slope half {np.median(s):.0f}, 99% {np.percentile(s, 99):.0f}, slip faces {(s > 28).mean():.3f}")
        if len(sys.argv) > 2:
            h.astype(np.float32).tofile(f"{sys.argv[2]}/{name}.f32")
        fields.append(h)
    with open(out, "wb") as f:
        f.write(b"PDUNES02" + struct.pack("<IIf4f", 4, N, CELL, *[float(h.max()) for h in fields]))
        for h in fields:
            f.write(np.round(h / h.max() * 65535.).astype("<u2").tobytes())


if __name__ == "__main__":
    main()
