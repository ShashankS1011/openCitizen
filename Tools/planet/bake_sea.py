#!/usr/bin/env python3
"""The sea's waves, worked out beforehand: three sizes of them, each a square of 256 x 256 points and a loop of 64 pictures.

Tessendorf's sum of waves (Simulating Ocean Water, 2001) over a JONSWAP spectrum with the spreading of Donelan and Banner, by FFT.
Every wave's frequency is rounded to a whole number of turns a loop, so that the last picture runs into the first. For each size
two atlases of 8 x 8 pictures: move.png (sideways x, y and height) and lean.png (slope x, y and foam). Foam is where the surface
folds over (the Jacobian of the sideways movement), and it takes some seconds to die; its share is spread evenly over 0..1, so that
"more than 1 - c" covers the share c of the water. T_SeaLace.png: the web that foam tears into, a square of 16 m, spread the same way
(red the web, green bubbles, blue streaks along x). country_sea_tables.hlsl: what the bytes mean, and how much slope each smaller
picture of the texture has lost, which the material gives to the roughness. CountrySeaWinds.inl: how high each size stands by wind.

Run with a Python that has numpy and Pillow; writes into SourceAssets/generated/sea and Tools/planet.
"""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "SourceAssets/generated/sea"
N, FRAMES, G = 256, 64, 9.81
WIND, FETCH = 12.0, 260e3                       # the sea all strengths are given for: 12 m/s over 260 km
# side of the square (3072 m over a whole number), loop in s, shortest and longest wave in it, sideways share
SIZES = [(512.0, 48.0, 26.0, 300.0, 1.15), (96.0, 18.0, 4.6, 26.0, 1.05), (16.0, 6.0, 0.24, 4.6, 0.85)]
FADE = [5.0, 3.0, 0.9]                          # s until foam has fallen to a third


def spectrum(k, angle, WIND=WIND):
    """Energy by wave vector: JONSWAP, spread round the wind, which blows along +x."""
    w = np.sqrt(G * k)
    peak = 22.0 * (G * G / (WIND * FETCH)) ** (1 / 3)
    alpha = 0.076 * (WIND ** 2 / (FETCH * G)) ** 0.22
    sigma = np.where(w <= peak, 0.07, 0.09)
    r = np.exp(-((w - peak) ** 2) / (2 * sigma ** 2 * peak ** 2))
    s = alpha * G * G / w ** 5 * np.exp(-1.25 * (peak / w) ** 4) * 3.3 ** r
    q = w / peak
    beta = np.where(q < 0.95, 2.61 * np.maximum(q, .56) ** 1.3, np.where(q < 1.6, 2.28 * q ** -1.3, 10 ** (-0.4 + 0.8393 * np.exp(-0.567 * np.log(np.maximum(q, 1e-3) ** 2)))))
    d = beta / (2 * np.tanh(beta * np.pi)) / np.cosh(np.clip(beta * angle, -40, 40)) ** 2
    d = 0.86 * d + 0.14 / (2 * np.pi)           # (some of it always runs another way: crossing seas)
    return s * d * (0.5 * np.sqrt(G / k)) / k   # per m^2 of wave vector


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def even(a):
    """The same picture with every brightness equally common."""
    grey, edges = np.histogram(a, 4096)
    return np.interp(a, edges[1:], np.cumsum(grey) / a.size).astype(np.float32)


def web(n, across, rng, warp, stretch=1):
    """How far a place is from the border between the two nearest of points strewn one to a square; it repeats. stretch: longer along x."""
    down = across * stretch
    at = rng.random((down, across, 2)) * .84 + .08
    y, x = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n, indexing="ij")
    x, y = (x + warp[0]) * across, (y + warp[1]) * down
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    one, two = np.full((n, n), 9., np.float32), np.full((n, n), 9., np.float32)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            p = at[(j + dj) % down, (i + di) % across]
            d = np.hypot(i + di + p[..., 0] - x, j + dj + p[..., 1] - y)
            two = np.where(d < one, one, np.minimum(two, d))
            one = np.minimum(one, d)
    return two - one


def soft(n, across, rng):
    f = np.fft.fftfreq(n, 1 / n)
    kx, ky = np.meshgrid(f, f)
    a = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-((np.hypot(kx, ky) - across) / (.45 * across)) ** 2)))
    return a / a.std()


def lace(rng, n=2048):
    warp = [.010 * soft(n, 5, rng) + .0035 * soft(n, 17, rng) for _ in range(2)]
    big, mid, small = web(n, 13, rng, warp), web(n, 38, rng, [w * 1.2 for w in warp]), web(n, 120, rng, [w * .6 for w in warp])
    thread = lambda d, w: np.exp(-(d / w) ** 1.3)
    v = .95 * thread(big, .16) + .60 * thread(mid, .20) + .32 * thread(small, .30) + .20 * soft(n, 9, rng) + .13 * soft(n, 31, rng) + .06 * rng.normal(size=(n, n))
    streak = thread(web(n, 5, rng, [w * .5 for w in warp], 9), .24) + .22 * soft(n, 60, rng) + .5 * soft(n, 5, rng)
    Image.fromarray((np.stack([even(v), even(thread(small, .4) + .25 * rng.normal(size=(n, n))), even(streak)], -1) * 255).astype(np.uint8)).save(OUT / "T_SeaLace.png")


def integral(y, x): return float((.5 * (y[1:] + y[:-1]) * np.diff(x)).sum())


WINDS = [0, 2, 4, 6, 8, 10, 12, 16, 20, 25, 30, 40]


def winds():
    """Height of each size of waves under other winds, over that under 12 m/s; and the height of the sea (4 sigma) in m."""
    rows = []
    for u in WINDS:
        row, total = [], 0.
        for _, _, short, long, _ in SIZES:
            k = np.geomspace(2 * np.pi / long, 2 * np.pi / short, 400)
            e = [integral(sum(spectrum(k, a, max(v, .8)) for a in np.linspace(-np.pi, np.pi, 72, endpoint=False)) * 2 * np.pi / 72 * k, k) for v in (u, WIND)]
            row.append(float(np.sqrt(e[0] / e[1])))
            total += e[0]
        row[0] = float(np.hypot(row[0], .17))              # (the long swell of a storm far off runs in on fair days too)
        rows.append(row + [float(4 * np.sqrt(total + .17 ** 2))])
    return rows


def bake(index, rng):
    L, loop, short, long, choppy = SIZES[index]
    f = np.fft.fftfreq(N, 1 / N) * 2 * np.pi / L
    kx, ky = np.meshgrid(f, f)                  # rows run along y
    k = np.hypot(kx, ky); k[0, 0] = 1.0
    kc = 2 * np.pi / k
    band = smooth(short * .92, short * 1.08, kc) * (1 - smooth(long * .92, long * 1.08, kc)); band[0, 0] = 0
    dk = 2 * np.pi / L
    amp = np.sqrt(np.maximum(spectrum(k, np.arctan2(ky, kx)), 0) * band / 2) * dk
    h0 = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) / np.sqrt(2) * amp
    back = np.conj(np.roll(np.roll(h0[::-1, ::-1], 1, 0), 1, 1))
    turn = 2 * np.pi / loop
    w = np.maximum(np.round(np.sqrt(G * k) / turn), 1) * turn
    move, lean = np.zeros((FRAMES, N, N, 3), np.float32), np.zeros((FRAMES, N, N, 3), np.float32)
    fold = np.zeros((FRAMES, N, N), np.float32)
    real = lambda a: np.real(np.fft.ifft2(a)) * N * N
    for t in range(FRAMES):
        at = t * loop / FRAMES
        h = h0 * np.exp(-1j * w * at) + back * np.exp(1j * w * at)    # (minus: crests run with the wind, along +x)
        z = real(h)
        x, y = choppy * real(-1j * kx / k * h) * -1, choppy * real(-1j * ky / k * h) * -1
        xx, yy, xy = choppy * real(kx * kx / k * h) * -1, choppy * real(ky * ky / k * h) * -1, choppy * real(kx * ky / k * h) * -1
        sx, sy = real(1j * kx * h), real(1j * ky * h)
        move[t] = np.stack([x, y, z], -1)
        lean[t, ..., 0], lean[t, ..., 1] = sx / np.maximum(1 + xx, .35), sy / np.maximum(1 + yy, .35)
        fold[t] = (1 + xx) * (1 + yy) - xy * xy
    # The sign is right when crests are drawn together: there the surface is squeezed (fold below 1) at its highest.
    high = move[..., 2] > np.percentile(move[..., 2], 97)
    assert fold[high].mean() < 0.95, "the sideways movement pulls crests apart"
    # Foam where it folds, most of all; twice round the loop, so that the first picture knows of the last.
    edge = np.percentile(fold, 6.0)
    fresh = np.clip((edge - fold) / (edge - np.percentile(fold, 0.5)), 0, 1)
    foam, keep = np.zeros((N, N), np.float32), np.exp(-loop / FRAMES / FADE[index])
    for t in range(2 * FRAMES):
        soft = foam if index == 2 else .6 * foam + .1 * (np.roll(foam, 1, 0) + np.roll(foam, -1, 0) + np.roll(foam, 1, 1) + np.roll(foam, -1, 1))
        foam = np.maximum(soft * keep, fresh[t % FRAMES])
        lean[t % FRAMES, ..., 2] = foam
    lean[..., 2] = even(lean[..., 2])
    ranges = [float(np.abs(move[..., :2]).max()), float(np.abs(move[..., 2]).max()), float(np.percentile(np.abs(lean[..., :2]), 99.995))]
    code = np.concatenate([move[..., :2] / ranges[0], move[..., 2:] / ranges[1]], -1) * .5 + .5
    tilt = np.concatenate([np.clip(lean[..., :2] / ranges[2], -1, 1) * .5 + .5, lean[..., 2:]], -1)
    # What each halving of the texture (in space and in time, as volume textures are halved) takes from the slopes.
    lost, now, whole = [], lean[..., :2].astype(np.float64), float((lean[..., :2].astype(np.float64) ** 2).mean() * 2)
    for _ in range(9):
        lost.append(max(0.0, whole - float((now ** 2).mean() * 2)))
        for axis in (0, 1, 2):
            if now.shape[axis] > 1: now = .5 * (now.take(range(0, now.shape[axis], 2), axis) + now.take(range(1, now.shape[axis], 2), axis))
    for name, data in (("move", code[:, ::2, ::2]), ("lean", tilt)):
        if name == "move" and index == 2: continue     # (too short for the mesh to carry)
        M = data.shape[1]
        sheet = np.zeros((8 * M, 8 * M, 3), np.uint8)
        for t in range(FRAMES): sheet[(t // 8) * M:(t // 8 + 1) * M, (t % 8) * M:(t % 8 + 1) * M] = np.clip(np.round(data[t] * 255), 0, 255)
        Image.fromarray(sheet).save(OUT / f"T_Sea{'ABC'[index]}_{name}.png", optimize=True)
    print(f"{'ABC'[index]}: {L:.0f} m, height of waves {4 * move[..., 2].std():.2f} m, slopes' variance {whole:.4f}, sideways to {ranges[0]:.2f} m, up to {ranges[1]:.2f} m, "
          f"fold {fold.min():.2f} at least, foam spread evenly")
    return ranges, lost


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(8421)
    rows = [bake(i, rng) for i in range(3)]
    lace(rng)
    text = "// Written by Tools/planet/bake_sea.py. Square and loop of each size of waves; what a byte of its pictures means: sideways m, height m, slope.\n"
    text += "static const float2 SeaSquare[3] = {" + ", ".join(f"float2({s[0]:g},{s[1]:g})" for s in SIZES) + "};\n"
    text += "static const float3 SeaRange[3] = {" + ", ".join("float3(%.4f,%.4f,%.4f)" % tuple(r) for r, _ in rows) + "};\n"
    text += "// The variance of slope that is missing from each smaller picture of the texture.\n"
    text += "static const float SeaLost[27] = {" + ", ".join("%.5f" % v for _, lost in rows for v in lost) + "};\n"
    (ROOT / "Tools/planet/country_sea_tables.hlsl").write_text(text)
    print(text)
    rows = winds()
    text = "// Written by Tools/planet/bake_sea.py: wind in m/s; how high the long, middle and short waves stand over those of 12 m/s; height of the sea in m.\n"
    text += "constexpr float kSeaWinds[%d][5] = {\n" % len(rows) + "".join("\t{%g.f, %.4ff, %.4ff, %.4ff, %.3ff},\n" % (u, *r) for u, r in zip(WINDS, rows)) + "};\n"
    (ROOT / "Source/SpaceGame/Private/CountrySeaWinds.inl").write_text(text)
    print(text)
