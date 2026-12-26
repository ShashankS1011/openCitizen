"""Where do trees, bushes and grass end? Reads it off finished pictures of the game.

  far_edge.py <picture> <distances> [--change name:from:to ...] [--csv file]

<distances>: written by the planet lab for the same camera (LAB_DIST=<file> planet_lab arden view ...): metres and share of wood for every point.
The picture is cut into rings, each a quarter farther than the one before it. Wood and open land are taken apart. Between each two neighbouring rings:
how far the mean colour moves (CIE L a b), how the contrast changes at three sizes, and how the share of dark points changes. No step out to 12 km,
whether at a place where the game changes what it draws or not, may be more than 2.0 in colour, a fifth in contrast or a tenth in dark points over
what is usual in the same picture (the median of all steps: haze and the lie of the land move every ring a little). Also the roughness of the line against the sky, by distance."""
import argparse
import sys

import numpy as np
from PIL import Image

LIMITS = dict(colour=2.0, contrast=.20, dark=.10)
CHANGES = ("grass:120:270", "trees:3200:5900", "pieces:6200:9000")


def lab_of(rgb):
    v = rgb / 255.
    v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    xyz = v @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])
    f = np.cbrt(np.maximum(xyz / np.array([.9505, 1., 1.089]), .008856))
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1), v @ np.array([.2126, .7152, .0722])


def blur(a, n):
    """Mean over n x n points."""
    if n < 2:
        return a
    p = np.pad(a, ((n // 2 + 1, n - n // 2 - 1), (n // 2 + 1, n - n // 2 - 1)), mode="edge").cumsum(0).cumsum(1)
    return (p[n:, n:] - p[:-n, n:] - p[n:, :-n] + p[:-n, :-n])[:a.shape[0], :a.shape[1]] / (n * n)


def rings_of(picture, far, wood):
    lab, light = lab_of(picture)
    rings = 60. * 1.25 ** np.arange(0, 30)
    # Contrast of one size: what a blur of that size keeps and one of three times that size takes away, over the mean.
    parts = [np.abs(blur(light, n) - blur(light, 3 * n)) / np.maximum(blur(light, 9 * n), .004) for n in (1, 3, 9)]
    mean = np.maximum(blur(light, 61), .004)
    out = {}
    for kind, where in (("wood", wood > .5), ("open", (wood >= 0) & (wood < .08))):
        rows = []
        for a, b in zip(rings, rings[1:]):
            m = where & (far >= a) & (far < b)
            if m.sum() < 900:
                rows.append(None)
                continue
            rows.append(dict(a=a, b=b, n=int(m.sum()), lab=lab[m].mean(0), contrast=np.array([p[m].mean() for p in parts]), dark=float((light[m] < .5 * mean[m]).mean())))
        out[kind] = rows
    return out


def skyline(picture, far):
    """How ragged the edge against the sky is, by the distance of the land under it: spread of its height, in points, after a slow line is taken out."""
    _, light = lab_of(picture)
    h, w = far.shape
    top = np.full(w, -1)
    for x in range(w):
        land = np.nonzero(far[:, x] < 1e8)[0]
        if len(land) and land[0] > 12:
            y0 = land[0]
            strip = light[max(0, y0 - 40):y0 + 12, x]
            step = strip[:-1] - strip[1:]
            top[x] = max(0, y0 - 40) + int(np.argmax(step))
    found, good = {}, top >= 0
    for lo, hi in ((300, 1000), (1000, 3000), (3000, 6000), (6000, 9000), (9000, 30000)):
        under = np.array([far[min(h - 1, t + 45), x] if t >= 0 else 0 for x, t in enumerate(top)])
        m = good & (under >= lo) & (under < hi)
        if m.sum() < 60:
            continue
        line = top.astype(float)
        slow = np.convolve(np.pad(line, 20, mode="edge"), np.ones(41) / 41, "valid")
        found[(lo, hi)] = float(np.std((line - slow)[m]))
    return found


def step(p, q):
    return dict(colour=float(np.linalg.norm(p["lab"] - q["lab"])), contrast=float(np.max(np.abs(np.log(np.maximum(q["contrast"], 1e-4) / np.maximum(p["contrast"], 1e-4))))),
                dark=abs(q["dark"] - p["dark"]))


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("picture"); ask.add_argument("distances"); ask.add_argument("--change", action="append"); ask.add_argument("--quiet", action="store_true")
    a = ask.parse_args()
    raw = np.fromfile(a.distances, np.float32)
    w, h = np.frombuffer(raw[:2].tobytes(), np.int32)
    field = raw[2:].reshape(h, w, 2)
    picture = np.asarray(Image.open(a.picture).convert("RGB").resize((w, h), Image.LANCZOS), np.float32)
    far, wood = field[..., 0], field[..., 1]
    table = rings_of(picture, far, wood)
    changes = [(n, float(x), float(y)) for n, x, y in (c.split(":") for c in (a.change or CHANGES))]
    bad = 0
    for kind, rows in table.items():
        steps = [(p, q, step(p, q)) for p, q in zip(rows, rows[1:]) if p and q]
        if not steps:
            continue
        if not a.quiet:
            for r in rows:
                if r:
                    print(f"{kind} {r['a'] / 1000:6.2f}-{r['b'] / 1000:<6.2f} km  L a b {r['lab'][0]:5.1f} {r['lab'][1]:5.1f} {r['lab'][2]:5.1f}  contrast {r['contrast'][0]:.3f} {r['contrast'][1]:.3f} {r['contrast'][2]:.3f}  dark {r['dark']:.3f}  {r['n']} points")
        near = [(p, s) for p, _, s in steps if p["b"] < 12000]
        if len(near) < 4:
            continue
        for k, most in LIMITS.items():
            usual = float(np.median([s[k] for _, s in near]))
            seen = [(p["b"], s[k]) for p, s in near if s[k] - usual > most]
            bad += len(seen)
            for at, v in seen:
                known = [n for n, x, y in changes if x * .95 <= at <= y * 1.05 and (n == "grass") == (kind == "open")]
                print(f"FAIL {kind} {k:8s} step {v:.2f} at {at / 1000:.2f} km ({known[0] + ' change there' if known else 'no change of the game is known there'}); usual {usual:.2f}, allowed {most:.2f} more")
            if not seen:
                print(f"ok   {kind} {k:8s} largest step {max(s[k] for _, s in near):.2f}, usual {usual:.2f}, allowed {most:.2f} more")
    for (lo, hi), v in skyline(picture, far).items():
        print(f"skyline over land {lo / 1000:.1f} to {hi / 1000:.1f} km off: ragged by {v:.2f} points")
    print(f"far_edge: {bad} steps can be seen")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
