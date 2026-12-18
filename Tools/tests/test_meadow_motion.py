"""Synthetic camera, occlusion and timing checks. No renderer, footage or game data."""

from importlib.util import find_spec
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest

DEPS = all(find_spec(name) is not None for name in ("numpy", "scipy", "PIL"))
if DEPS:
    import numpy as np
    from Tools.qa.meadow_capture import Pose, read_log, readbacks, Capture
    from Tools.qa.meadow_metrics import Frame, Transport, filmgrid, measure
    from Tools.qa.meadow_motion import report, same_course, pair_rows, page_events, compare


def plane(i, *, glow=1.0, speed=1.0, dt=0.05, ring=False, grain=0.0, spark=0.0, occ=False, pitch=0.0):
    # Exact smooth deterministic surface, moving camera and known incidence.
    W, H, S = 960, 540, 6
    radius = 640000.0
    at = (radius + 140.0, -1.87 * speed * (i - 1), 0.0)
    pose = Pose(i, i * dt, at, (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 88.0, 140.0)

    def axes(x, y):
        a = (x - W / 2) * pose.tx / (W / 2)
        b = (H / 2 - y) * pose.tx / (W / 2)
        return a, b

    # forward=-X, right=+Y, up=+Z. This surface remains fixed as the
    # camera moves. A strip of rock supplies an independent light reference.
    y, x = np.mgrid[:H, :W]
    a, b = axes(x + 0.5, y + 0.5)
    u, v = a * 140.0 + at[1], b * 140.0
    d = np.hypot(np.hypot(a, b), 1.0) * 140.0
    gray = (
        104.0
        + 21.0 * np.sin(u * 1.41 + v * 0.68)
        + 13.0 * np.cos(v * 1.74 - u * 0.97)
        + 19.0 * np.sin(0.18 * u - 0.33 * v)
        + 11.0 * np.sin(0.11 * u + 0.22 * v)
    )
    if pitch:
        # World-fixed two-direction grating with a short wavelength in pixels.
        f = 2.0 * np.pi / (pitch * 140.0 * pose.tx / (W / 2))
        gray = 110.0 + 22 * np.cos(f * (0.83 * u + 0.56 * v)) + 18 * np.sin(f * (0.33 * u + 0.94 * v))
    land = u > -91.0
    if ring:
        gray += np.where(land & (d >= 160) & (d < 175), 24.0, 0.0)
    if grain:
        gray += np.random.default_rng(i).normal(0, grain, gray.shape) * land
    if spark:
        gray += np.where(land & (u > 1.0) & (u < 19.0) & (v > 16.0) & (v < 30.0), spark, 0.0)
    gray = np.clip(np.round((gray + 14.025) * glow - 14.025), 0, 255).astype("uint8")
    xg, yg = filmgrid(W, H, S)
    a, b = axes(xg, yg)
    g = np.zeros((H // S, W // S, 8), "f")
    g[..., 0] = 140.0
    g[..., 1] = 1.0 / np.sqrt(1.0 + a * a + b * b)
    g[..., 2] = np.where(a * 140.0 + at[1] > -91.0, 0.85, 0.0)
    g[..., 3] = 0.62
    g[..., 4] = 0.99
    g[..., 6] = 1.0
    g[..., 7] = 1.916
    if occ:
        g[(a > 0.2) & (a < 0.41), 0] = 75.0
    return Frame(i, i * dt, gray, pose, g, S)


def controlled(center=None, other=None):
    center = center or {}
    other = other or {}
    a = plane(0, **other)
    b = plane(1, **center)
    c = plane(2, **other)
    return measure(b, a, c)


@unittest.skipUnless(DEPS, "Optional meadow motion checks need NumPy, SciPy and Pillow")
class Regression(unittest.TestCase):
    def test_register(self):
        a, _ = controlled()
        self.assertLess(a["fit_ratio"], 0.1)
        self.assertGreater(a["flow"], 5.0)
        self.assertLess(a["broad_flicker"], 0.5)
        self.assertLess(a["parallax"], 0.1)

    def test_static_short_grating_under_motion(self):
        # Translation by ~1 px, ~1.9 px and ~6.6 px per sample. The
        # fractional pixel phase should not itself look like shimmer.
        changed = []
        for speed in (0.15, 0.29, 1.0):
            args = dict(speed=speed, pitch=4.0)
            clean, _ = controlled(args, args)
            self.assertLess(clean["hf_flicker"], 0.35)
            self.assertLess(clean["hf_norm"], 0.05)
            noisy, _ = controlled(dict(**args, grain=15.0), args)
            self.assertGreater(noisy["hf_flicker"], 2.25)
            changed.append(noisy["hf_flicker"])
        self.assertLess(max(changed) - min(changed), 0.1)

    def test_light(self):
        b, _ = controlled(dict(glow=1.16))
        self.assertAlmostEqual(b["lighting_ev"], 2.4 * np.log2(1.16), delta=0.01)
        self.assertGreater(b["raw"], 15.0)
        self.assertEqual(b["method"], "bare")
        self.assertLess(abs(b["bias"]), 0.15)
        self.assertLess(b["patch99"], 0.25)

    def test_light_versus_change(self):
        g, _ = controlled(dict(grain=24.0), dict(grain=24.0))
        j, signals = controlled(dict(ring=True, glow=1.08))
        self.assertGreater(g["hf_flicker"], j["hf_flicker"] * 4)
        self.assertLess(g["broad_flicker"], 0.25 * j["broad_flicker"])
        band = max(signals, key=lambda a: abs(a["bias"]))
        self.assertEqual(band["lo"], 160)
        self.assertGreater(band["bias"], 20.0)
        self.assertGreater(band["sectors"], 7)
        self.assertGreater(band["share"], 0.9)

    def test_visibility(self):
        r, _ = controlled({}, dict(occ=True))
        self.assertGreater(r["rejected"], 500)
        self.assertLess(r["broad_flicker"], 1.0)

    def test_local(self):
        r, _ = controlled(dict(spark=32.0))
        self.assertGreater(r["patch"], 15.0)

    def test_gaps(self):
        a, b, c = [plane(i) for i in range(3)]
        c.id += 1
        c.t += 0.05
        r, bins = measure(b, a, c)
        out, _ = report([r], bins, Transport())
        self.assertEqual(out["timeline"]["with_gap"], 1)
        self.assertEqual(out["median_and_p95"]["samples"], 0)

    def test_stationary_artwork_has_no_motion_signal(self):
        a = plane(0, speed=0.0)
        b = plane(1, speed=0.0)
        c = plane(2, speed=0.0)
        r, _ = measure(b, a, c)
        self.assertEqual(r["speed"], 0.0)
        self.assertLess(r["hf_flicker"], 0.001)
        self.assertLess(r["patch99"], 0.001)

    def test_ring_transport(self):
        # The stripe stays a fixed slant range from the moving observer.
        a = plane(0, ring=True, speed=1.5)
        b = plane(1, ring=True, speed=1.5)
        transport = Transport()
        for i in range(2, 22):
            c = plane(i, ring=True, speed=1.5)
            measure(b, a, c, transport)
            a, b = b, c
        self.assertEqual(transport.finish(set()), [])
        rows = transport.finish(set(range(1, 21)))
        hit = max(rows, key=lambda r: r.get("contrast20", 0.0))
        self.assertTrue(160 <= hit["range_m"] < 175)
        self.assertAlmostEqual(hit["contrast20"], 24.0, delta=3.0)

    def test_timeline_and_missing_readback(self):
        camera = (
            "[meadow-film] frame={i} t=0.{i} at=640140.00000,0,0 "
            "forward=-1,0,0 up=0,0,1 fov=88.0 height=140.000\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "auto_qa.log"
            lines = "".join(camera.format(i=i) for i in range(4))
            log.write_text(lines + "[clip] no free readback for path/392/00001_000100000.jpg\n")
            p = read_log(log)
            np.testing.assert_allclose(p[0].right, [0.0, 1.0, 0.0])
            root = Path(tmp)
            movie = root / "raw/clips/392.mp4"
            movie.parent.mkdir(parents=True)
            movie.touch()
            (root / "sheet_84_descent.jpg").touch()
            meta = movie.with_suffix(".json")
            meta.write_text(json.dumps(dict(timing="native", frames=3, readbacks=3)))
            self.assertEqual(readbacks(movie, p), [0, 2, 3])
            self.assertEqual(Capture.open(root).source, movie.resolve())
            for raw in [lines + lines, lines.replace("frame=2", "frame=9"), lines.replace("t=0.3", "t=0.2")]:
                log.write_text(raw)
                with self.assertRaises(ValueError):
                    read_log(log)
            meta.write_text("[]")
            with self.assertRaises(ValueError):
                readbacks(movie, p)
            for timing, n in [("native", 4), ("constant", 3)]:
                meta.write_text(json.dumps(dict(timing=timing, frames=n, readbacks=n)))
                with self.assertRaises(ValueError):
                    readbacks(movie, p)

    def test_publish_association_prefers_engine_tick(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "t.log"
            log.write_text(
                "[2026.01.01-01.00.00:100][101] [meadow-film] frame=25\n"
                "[2026.01.01-01.00.00:166][101] [field-pages] mode=1 commit=14 uploaded=980 publish=65.31ms\n"
                "[2026.01.01-01.00.00:170][102] [meadow-film] frame=26\n"
            )
            (value,) = page_events(log)
            self.assertEqual(value["frame"], 25)
            self.assertTrue(value["same_tick"])
            self.assertEqual(value["mode"], 1)
            self.assertAlmostEqual(value["publish_ms"], 65.31)

    def test_different_fps_same_camera(self):
        def route(n, offset=0.0, fov=88.0, tilt=0.0):
            return {
                i: Pose(
                    i,
                    i / n,
                    (640500.0 - i / n * 100, offset, 0.0),
                    (-1.0, tilt, 0.0),
                    (0.0, 0.0, 1.0),
                    fov,
                    500.0 - 100 * i / n,
                )
                for i in range(n + 1)
            }

        a = route(24)
        self.assertLess(same_course(a, route(17))["peak_position_m"], 0.0001)
        for b in [route(17, offset=1.2), route(20, fov=91.0), route(14, tilt=0.2)]:
            with self.assertRaises(ValueError):
                same_course(a, b)

    def test_pair_report_preserves_warnings_and_unshared_ranges(self):
        def clip(medium, delta, drift):
            summary = dict(
                source=medium,
                medium=medium,
                width=960,
                height=540,
                spacing_px=6,
                timeline=dict(dt_ms=40.0, max_clock_drift_ms=drift),
            )
            rows = [
                dict(frame=i, t=i / 24.0, n=200, phase="low", gap=0, energy=20.0 + delta) for i in range(24)
            ]
            profile = [
                dict(range_m=d, frames=20, contrast20=3.0 + delta, grain20=-0.5)
                for d in (90, 110 + int(delta))
            ]
            return summary, rows, profile

        a = clip("movie", 0.0, 0.2)
        b = clip("sequence", 2.0, 86.0)
        with (
            tempfile.TemporaryDirectory() as tmp,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            out = Path(tmp)
            compare(out, a, b, {})
            data = json.loads((out / "comparison.json").read_text())
            self.assertEqual(len(data["warnings"]), 2)
            self.assertEqual(data["statistics"]["low"]["energy"]["paired_delta"], 2.0)
            self.assertEqual(len((out / "ranges.csv").read_text().splitlines()), 2)
            b[0]["width"] = 1280
            with self.assertRaises(ValueError):
                compare(out, a, b, {})

    def test_matching_windows_reject_gaps(self):
        def rows(n, change=0.0):
            return [
                dict(
                    frame=i,
                    t=i / n,
                    n=200,
                    phase="aerial",
                    gap=0.5 <= i / n < 0.75,
                    broad_flicker=float(int(i / n * 4)) + change,
                )
                for i in range(n)
            ]

        result = pair_rows(rows(24), rows(16, change=0.75))
        self.assertEqual([r["t"] for r in result], [0.0, 0.25, 0.75])
        for item in result:
            self.assertAlmostEqual(item["broad_flicker_delta"], 0.75)
        with self.assertRaises(ValueError):
            pair_rows(rows(24), rows(4))


if __name__ == "__main__":
    unittest.main()
