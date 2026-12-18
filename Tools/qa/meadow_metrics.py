"""Motion-compensated luma and transition diagnostics for the #392 descent.

Project known camera positions onto locally rebuilt terrain. Moving objects,
foliage and streaming changes are not exactly represented by that surface.
"""

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, uniform_filter


def avg(v):
    return float(v.mean()) if v.size else 0.0


def rms(v):
    return max(0.0, avg(v * v)) ** 0.5


def pct(v, n):
    return float(np.percentile(v, n)) if v.size else 0.0


def median(v):
    return float(np.median(v)) if v.size else 0.0


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sample(img, x, y, step=2.0, order=1):
    return map_coordinates(
        img, [y / step - 0.5, x / step - 0.5], order=order, prefilter=False, mode="nearest", output=np.float32
    )


def filmgrid(w, h, step):
    y, x = np.mgrid[: h // step, : w // step]
    return ((x + 0.5) * step, (y + 0.5) * step)


def pyramid(img):
    # Common, antialiased bandwidth in both directions. Preserve the true
    # local energy of original pixels instead of decimating the grain.
    a, b, c, d = (img[y::2, x::2].astype("f") for x, y in ((0, 0), (1, 0), (0, 1), (1, 1)))
    mean = (a + b + c + d) * 0.25
    power = (a * a + b * b + c * c + d * d) * 0.25

    def blur(x, s):
        return gaussian_filter(x, s, mode="nearest", truncate=2.7)

    low = blur(mean, 2.5)
    return low, mean, img, np.sqrt(np.maximum(0.0, blur(power, 2.5) - low * low))


def occupancy(g, z):
    """Approximate the optical opacity used in install_sward. No erosion map."""
    mu = np.clip(g[..., 1], 0.025, 1.0)
    den, pasture, h, forest = (g[..., j] for j in [2, 3, 4, 5])
    under = sstep(0.27, 1.17, forest)
    bias = (
        0.85
        * np.clip((z - 40.0) / 445.0, 0.0, 1.0)
        * (0.30 + 1.53 * under)
        * (0.264 + 0.736 * pasture)
        * (den + 0.044 * under)
    )
    base = 0.018 + np.maximum(0.10, mu)
    p = den * base / (base + bias)
    w = h * h * (1.0 / (mu * mu) - 1.0)
    return -np.expm1(
        -p * ((1.0 - pasture) * 0.165 * np.sqrt(1.0 + 0.859 * w) + pasture * 1.47 * np.sqrt(1.0 + 0.475 * w))
    )


class Frame:
    def __init__(self, id, t, img, pose, grid, step):
        self.id = id
        self.t = t
        self.pose = pose
        self.step = step
        self.h, self.w = img.shape
        self.pyr = pyramid(img)
        self.x, self.y = filmgrid(self.w, self.h, step)
        x, y = self.x, self.y
        self.margin = (x >= 18) & (x <= self.w - 18) & (y >= 18) & (y <= self.h - 18)
        self.obs = self.watch(x, y)
        a = (x - self.w * 0.5) * (2 * pose.tx / self.w)
        b = (self.h * 0.5 - y) * (2 * pose.tx / self.w)
        ray = pose.forward + pose.right * a[..., None] + pose.up * b[..., None]
        self.z = grid[..., 0]
        self.mu = grid[..., 1]
        self.d = self.z * np.sqrt(1.0 + a * a + b * b)
        self.height = pose.height
        self.cell = grid[..., 7]
        self.land = (
            self.margin
            & (self.z > 0.0)
            & (self.d < 6500)
            & (self.d > 10)
            & (self.mu > 0.04)
            & (grid[..., 6] > 0.9)
        )
        self.cover = occupancy(grid, self.d)
        self.grass = self.land & (self.cover > 0.38) & (grid[..., 5] < 0.31)
        self.bare = self.land & (self.cover < 0.025) & (grid[..., 5] < 0.12) & (self.mu > 0.14)
        self.p = pose.at + ray * self.z[..., None]
        # Approximate the visible tips, bounded at grazing incidence. The
        # ground itself is always the anchor for the occlusion tests.
        lift = self.cover * np.clip(0.14 + 0.12 * (0.72 - self.mu), 0.08, 0.24)
        lift_z = np.minimum(lift / np.maximum(0.095, self.mu), 1.5) * self.z / np.maximum(0.1, self.d)
        self.ps = self.p - ray * lift_z[..., None]

    def watch(self, x, y):
        # Sample both short wavelengths with quintic B-splines and no
        # prefilter. Their smoothing kernel has the same variance at every
        # subpixel offset. A bilinear lookup on a decimated image can make
        # a fixed 4 px texture flicker as the camera crosses pixel centres.
        low, mean, img, energy = self.pyr
        broad = sample(low, x, y)
        middle = sample(mean, x, y, order=5)
        fine = sample(img, x, y, step=1.0, order=5)
        return broad, middle - broad, fine - middle, sample(energy, x, y)


def correct(obs, k):
    # Relative gain in the upper sRGB segment. 14.025 is 255 times 0.055.
    return ((obs[0] + 14.025) * k - 14.025, obs[1] * k, obs[2] * k, obs[3] * k)


def smooth_delta(mask, diff, width):
    den = uniform_filter(mask.astype("f"), width, mode="constant")
    delta = uniform_filter(np.where(mask, diff, 0.0).astype("f"), width, mode="constant") / np.maximum(
        0.01, den
    )
    return np.where(den > 0.38, delta, 0.0)


class Registration:
    def __init__(self, a, b):
        w, h = a.w, a.h
        good = a.land
        tx, ty, z = b.pose.project(a.p, w, h)
        visible = (z > 0.1) & (tx > 18) & (tx < w - 18) & (ty > 18) & (ty < h - 18)
        ref = sample(b.z, tx, ty, b.step)
        # Back-project the measured neighbour into the central view.
        ratio = ref / np.maximum(1.0, z)
        v = b.pose.at + (a.p - b.pose.at) * ratio[..., None]
        sx, sy, _ = a.pose.project(v, w, h)
        self.reproj = np.hypot(sx - a.x, sy - a.y)
        self.dist = np.linalg.norm(a.p - b.pose.at, axis=2)
        x, y, _ = b.pose.project(a.ps, w, h)
        self.parallax = np.hypot(tx - x, ty - y)
        self.swap = abs(sample(b.cell, tx, ty, b.step) - a.cell) > 0.01
        self.uncertain = (self.reproj > 0.85) | (abs(ratio - 1.0) > 0.025) | (ref <= 0)
        self.common = good & visible & ~self.uncertain & (self.parallax < 1.1)
        self.overlap = good & visible
        self.lost = self.overlap & ~self.common
        self.flow = np.hypot(x - a.x, y - a.y)
        self.raw = b.watch(x, y)
        static = a.bare & self.common
        self.count = int(static.sum())
        self.method = "bare" if self.count >= max(80, 0.01 * int(self.common.sum())) else "all"
        light_mask = static if self.method == "bare" else self.common
        l0, l1 = a.obs[0], self.raw[0]
        self.k = median((l0[light_mask] + 14.025) / (l1[light_mask] + 14.025)) if light_mask.any() else 1.0
        self.ev = 2.4 * np.log2(max(0.05, self.k))
        self.obs = correct(self.raw, self.k)
        self.unwarped = correct(b.obs, self.k)
        self.delta = a.obs[0] - self.obs[0]
        self.raw_delta = a.obs[0] - l1
        self.range_delta = a.d - self.dist


def temporal(a, p, n, alpha):
    # alpha is the distance from previous to centre in the triplet,
    # accounted for in both interpolation and independent-noise scaling.
    scale = 1.0 / np.sqrt(1.0 + alpha**2 + (1.0 - alpha) ** 2)
    return [(z - (1.0 - alpha) * s - alpha * t) * scale for z, s, t in zip(a.obs, p.obs, n.obs)]


def score(a, p, n, alpha, mask):
    m = (p.common & n.common) & mask
    if m.sum() < 30:
        return dict(n=int(m.sum()))
    h = a.obs[2][m]
    low = a.obs[0][m]
    mid = a.obs[1][m]
    d = temporal(a, p, n, alpha)
    rot = p.obs[1][m]
    naive = rms(mid - p.unwarped[1][m])
    o = dict(
        n=int(m.sum()),
        flow=median(p.flow[m]),
        broad_y=avg(low),
        raw=avg(p.raw_delta[m]),
        bias=avg(p.delta[m]),
        bias50=median(p.delta[m]),
        ev=p.ev,
        energy=avg(a.obs[3][m]),
        grain_change=avg((a.obs[3] - p.obs[3])[m]),
        grain_flicker=rms(d[3][m]),
        hf_flicker=rms(d[2][m]),
        mid_flicker=rms(d[1][m]),
        broad_flicker=rms(d[0][m]),
        hf_norm=rms(d[2][m]) / max(1.0, rms(h)),
        motion_mid=rms(mid - rot),
        raw_mid=naive,
        fit_ratio=(rms(mid - rot) / naive if naive > 0.05 else 0.0),
        jump10=float(np.mean(abs(p.delta[m]) >= 10.0)),
        p95=pct(abs(p.delta[m]), 95),
    )
    o.update(
        mu=median(a.mu[m]),
        swap=float(np.mean((p.swap | n.swap)[m])),
        parallax=pct(p.parallax[m], 90),
        rev_px=pct(p.reproj[m], 90),
    )
    return o


BINS = np.array(
    [
        10.0,
        25.0,
        40.0,
        55.0,
        70.0,
        85.0,
        100.0,
        115.0,
        130.0,
        145.0,
        160.0,
        175.0,
        190.0,
        205.0,
        220.0,
        235.0,
        250.0,
        275.0,
        300.0,
        335.0,
        370.0,
        410.0,
        460.0,
        530.0,
        620.0,
        730.0,
        880.0,
        1100.0,
        1450.0,
        1900.0,
        2600.0,
        3800.0,
        6500.0,
    ]
)


def range_signals(a, p, n, alpha):
    # Group on the same world point's range halfway across the step.
    # Coherence across azimuth sectors resists spurious counts from a tree.
    m = a.grass & (p.common & n.common)
    d = (a.d + p.dist) * 0.5
    i = np.searchsorted(BINS, d[m], side="right") - 1
    ok = (i >= 0) & (i + 1 < len(BINS))
    ix = i[ok]
    if len(ix) < 30:
        return []

    def choose(x):
        return x[m][ok]

    def sums(x):
        return np.bincount(ix, weights=x, minlength=len(BINS))

    total = sums(np.ones(len(ix)))
    j = np.minimum(11, (12 * choose(a.x) / a.w).astype(int))
    sec = ix * 12 + j

    def sect(x):
        return np.bincount(sec, weights=x, minlength=12 * len(BINS)).reshape(-1, 12)

    vals = choose(p.delta)
    count = sect(np.ones_like(vals))
    means = sect(vals) / np.maximum(1, count)
    good = count >= 3
    delta = choose(p.range_delta)
    tf = temporal(a, p, n, alpha)
    stats = dict(
        n=total,
        d=sums(choose(d)),
        dd=sums(delta),
        mu=sums(choose(a.mu)),
        y=sums(choose(a.obs[0])),
        raw=sums(choose(p.raw_delta)),
        bias=sums(vals),
        pop10=sums((abs(vals) > 10.0).astype(float)),
        hp2=sums(choose(tf[2]) ** 2),
        mid2=sums(choose(tf[1]) ** 2),
        lp2=sums(choose(tf[0]) ** 2),
        grain=sums(choose(a.obs[3])),
        dgrain=sums(choose(a.obs[3] - p.obs[3])),
        swap=sums(choose(p.swap).astype(float)),
        normal2=sums(choose(a.obs[2]) ** 2),
    )
    rows = []
    for j in np.flatnonzero(total >= 30):
        row = {k: float(v[j] / total[j]) for k, v in stats.items()}
        row.update(n=int(total[j]), lo=int(BINS[j]), hi=int(BINS[j + 1]), frame=a.id, t=a.pose.t)
        for k in ("hp", "mid", "lp", "normal"):
            row[k] = row.pop(k + "2") ** 0.5
        row["sectors"] = int(good[j].sum())
        row["share"] = (
            float(np.mean((means[j, good[j]] * np.sign(row["bias"])) >= 2.5)) if row["sectors"] > 0 else 0.0
        )
        rows.append(row)
    return rows


def measure(a, b, c, transport=None):
    # a is the central image. The pair is previous b -> a, the triplet
    # spans b, a and c. Detect hitches independently of image statistics.
    dt = a.t - b.t
    dt2 = c.t - a.t
    if min(dt, dt2) <= 0:
        raise ValueError("Non-increasing frame time")
    alpha = dt / (dt + dt2)
    p = Registration(a, b)
    n = Registration(a, c)
    m = a.grass & (p.common & n.common)
    result = dict(
        frame=a.id,
        t=a.pose.t,
        pts=a.t,
        dt_ms=dt * 1000,
        next_ms=dt2 * 1000,
        missing=int(a.id - b.id - 1 + c.id - a.id - 1),
        height=a.height,
        available=int(a.grass.sum()),
        overlap=int((p.overlap & a.grass).sum()),
        rejected=int((p.lost & a.grass).sum()),
        method=p.method,
        controls=p.count,
        lighting_ev=p.ev,
    )
    result["speed"] = np.linalg.norm(a.pose.at - b.pose.at) / dt
    result.update(score(a, p, n, alpha, a.grass))
    ctl = score(a, p, n, alpha, a.bare)
    for k in (
        "n",
        "bias",
        "raw",
        "hf_flicker",
        "mid_flicker",
        "broad_flicker",
        "hf_norm",
        "grain_flicker",
        "fit_ratio",
    ):
        result["bare_" + k] = ctl.get(k, "")
    if m.sum() >= 30:
        # Robust local means. 5x5 cells at 8 px follow a 40px patch.
        d = p.delta
        near = smooth_delta(m, np.clip(d, -32.0, 32.0), max(3, round(40 / a.step)) | 1)
        broad = smooth_delta(m, np.clip(d, -32.0, 32.0), max(9, round(180 / a.step)) | 1)
        coherent = np.where(m, near - broad, 0.0)
        pos = np.unravel_index(np.argmax(abs(coherent)), m.shape)
        result.update(
            patch=coherent[pos],
            peak_x=a.x[pos],
            peak_y=a.y[pos],
            peak_d=a.d[pos],
            coherent10=float(np.mean(abs(coherent[m]) >= 10)),
            patch99=pct(abs(coherent[m]), 99),
        )
    if transport is not None:
        transport.append(a, p, n)
    ranges = range_signals(a, p, n, alpha)
    return result, ranges


class Transport:
    def __init__(self, pitch=5, stop=700):
        assert stop % pitch == 0
        self.pitch = pitch
        self.size = stop // pitch
        self.index = np.arange(self.size)
        self.rows = []

    def append(self, a, p, n):
        # Keep windows with genuine translation across slant distances.
        # Suppress outlier events here only. motion.csv reports the full steps.
        d = 0.5 * (a.d + p.dist)
        choose = (
            a.grass
            & p.common
            & n.common
            & (abs(p.range_delta) > 0.16)
            & (abs(p.range_delta) <= self.pitch * 1.45)
            & (d < self.size * self.pitch)
            & (a.mu > 0.055)
        )
        if not choose.any():
            return
        bin = (d[choose] / self.pitch).astype(int)

        def agg(values):
            return np.bincount(bin, weights=values, minlength=self.size)

        ds = p.range_delta[choose]
        brightness = np.clip(p.delta[choose], -34.0, 34.0)
        texture = np.clip((a.obs[3] - p.obs[3])[choose], -22.0, 22.0)
        rows = np.stack(
            [
                agg(np.ones_like(ds)),
                agg(ds * ds),
                agg(ds * brightness),
                agg(ds * texture),
                agg(abs(ds)),
                agg(ds),
            ]
        )
        self.rows.append((a.id, rows))

    def finish(self, usable):
        good = [r for id, r in self.rows if id in usable]
        if not good:
            return []
        counts, energy, luma, tex, span, signed = np.sum(good, axis=0)
        frames = np.sum(np.stack([r[0] for r in good]) >= 12, axis=0)
        mask = (counts >= 220) & (energy > 28.0) & (frames >= 16)
        # Least-squares estimate of brightness or grain change per metre
        # along matched world points, including both signs of dD.
        slope = np.stack([luma, tex]) / np.maximum(0.001, energy)
        width = max(1, int(20 / self.pitch))
        result = []
        for j in np.flatnonzero(mask):
            v = dict(
                range_m=int(j * self.pitch),
                n=int(counts[j]),
                frames=int(frames[j]),
                mean_step=span[j] / counts[j],
                inward=-signed[j] / span[j],
                y_per_m=slope[0, j],
                grain_per_m=slope[1, j],
            )
            if j >= width and j + width <= self.size and mask[j - width : j + width].all():
                # Finite-distance contrast at this slant versus its two neighbours.
                # A smooth linear trend integrates to zero. Negative = dark band.
                centre = (slope[:, j - width : j].sum(1) - slope[:, j : j + width].sum(1)) * 0.5 * self.pitch
                v.update(contrast20=centre[0], grain20=centre[1])
            result.append(v)
        return result
