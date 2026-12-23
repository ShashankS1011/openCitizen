"""Beam bearing, access, obstruction and export checks for the tenant lights."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import festoon
from Tools.sites.city_gen_v2.districts.festoon import fittings, layout
from Tools.sites.city_gen_v2.districts.grounds import Outside
from Tools.sites.city_gen_v2.urban_blocks import kit, spines
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, Face, Let, Project


def alley(*, pair=True, retained=False, trade="spark", width=6.8, columns=1):
    """Rotated and translated row. Both active storefronts look towards the public walk."""
    origin = Axis(61.0, -94.0, 22.0)
    town = Project(1, origin, None, 37, None)
    climate = NS(trade=trade, wealth=0.21, wear=0.81, industry=0.74, density=0.86)
    site = NS(axis=origin, climate=climate, space=lambda h: origin.box(-48.0, -36.0, 48.0, 33.0))
    walls = []
    for sign in [1, -1] if pair else [1]:
        beam = origin.subframe(0.0, sign * width / 2, 0.0 if sign > 0 else 180.0)
        w = columns * 4.0
        name = "shop" + str(sign)
        town.walls.append(Face(beam, w, 0, name, "arcade"))
        walls.append(beam.box(-w / 2, 0.0, w / 2, 3.0))
        for j in range(columns):
            axis = beam.subframe(4.0 * j - w / 2 + 2.0, 0.252)
            # A working splice bench takes a protected bulb even in the business district.
            tenant = "tn50_apothecary" if trade == "bourse" else "nl41_splice"
            address = Let("tn50_chart" if sign < 0 else tenant, axis, 0, "booth", name)
            town.fronts.append((address, 4.0, 3.0, 0.73))
    back = origin.box(-8.0, -8.0, 8.0, -width * 0.5) if retained else s.Polygon()
    street = NS(
        d=NS(site=site, parcel=NS(keep=back)), block=NS(town=town, wings=[]), street_wall=s.union_all(walls)
    )
    out = Outside(street, [])
    out.network = origin.box(-24.0, -0.5 * width + 0.35, 24.0, 0.5 * width - 0.35)
    return out


class LateShift(TestCase):
    def test_the_leases_determine_real_bearings(self):
        out = alley(columns=6)
        rows = festoon.plan(out)
        self.assertGreaterEqual(sum(not q.local for q in rows), 2)
        self.assertEqual(rows, festoon.plan(out))
        used = set()
        for i, r in enumerate(rows):
            self.assertTrue(all(r.envelope.distance(o.envelope) >= 1.98 for o in rows[:i]))
            for h in (r.a, r.b):
                self.assertIn(h.shop.beam, out.town.walls)
                p = s.Point(h.axis.x, h.axis.y)
                self.assertAlmostEqual(out.ground.street_wall.boundary.distance(p), 0.0, places=5)
                self.assertGreaterEqual(0.5 * h.shop.beam.length - abs(h.offset + h.shop.x), 0.35)
                self.assertGreater(abs(h.offset - h.shop.door), 0.85)
                self.assertNotIn(h.shop, used)
            used.update((r.a.shop, r.b.shop))
            if not r.local:
                self.assertTrue(r.a.faces(r.b) and r.b.faces(r.a))

    def test_no_sockets_on_dead_fronts_or_guessed_walls(self):
        self.assertFalse(festoon.plan(alley(pair=False)))
        out = alley()
        for change in (dict(level=1), dict(purpose="end"), dict(plot="other"), dict(length=3.5)):
            with self.subTest(change=change):
                o = alley()
                o.town.walls[:] = [replace(q, **change) for q in o.town.walls]
                self.assertFalse(festoon.plan(o))
        out.town.fronts[:] = [
            (replace(q, axis=q.axis.subframe(0.0, 0.025)), w, d, x) for q, w, d, x in out.town.fronts
        ]
        self.assertFalse(festoon.plan(out))
        out = alley(pair=False, retained=True)
        out.town.seed_at = lambda *args: 0.1
        runs = festoon.plan(out)
        self.assertEqual(len(runs), 1)
        self.assertTrue(runs[0].local)
        self.assertTrue(runs[0].envelope.disjoint(out.parcel.keep))

    def test_reject_unwalked_or_obstructed_airspace(self):
        out = alley()
        self.assertEqual([run.local for run in festoon.plan(out)], [False])
        out.network = s.Polygon()
        self.assertFalse(festoon.plan(out))
        out = alley()
        span = out.town.basis.line(-8.0, 0.0, 8.0, 0.0)
        mask = span.buffer(0.47)
        out.spans.append(NS(line=span))
        self.assertFalse(any(not q.local for q in festoon.plan(out)))
        out.spans.clear()
        out.stands.append(NS(canopy=mask))
        self.assertFalse(any(not q.local for q in festoon.plan(out)))
        out.stands.clear()
        out.ground.block.wings = [NS(flights=[], passages=[NS(core=out.network)])]
        self.assertFalse(festoon.plan(out))
        out.ground.block.wings = [NS(flights=[NS(recess=out.network)], passages=[])]
        self.assertFalse(festoon.plan(out))
        out.ground.block.wings = []
        out.t.space = lambda h: s.Polygon()
        self.assertFalse(festoon.plan(out))

    def test_clamps_above_shade_and_drops_in_front_of_it(self):
        out = alley()
        bounds = {"bounds_min": (-1.98, -1.525, 3.0), "bounds_max": (1.98, 0.0, 3.814)}
        for q, *_ in out.town.fronts:
            out.town.attachments.append(replace(q, role="awning", key="cape"))
        with patch.object(layout, "catalogue", return_value={"cape": bounds}):
            (run,) = festoon.plan(out)
            for h in (run.a, run.b):
                q = h.shop.tenant
                cape = q.axis.box(*bounds["bounds_min"][:2], *bounds["bounds_max"][:2])
                self.assertGreater(cape.distance(run.drop), 0.04)
                arm = kit.studio()
                fittings.arm(arm, h, arm.bronze)
                tri = np.concatenate(list(arm.mesh.triangles().values()))
                self.assertGreater(tri[:, :, 2].min(), 3.87)
                body = kit.studio()
                spines.arcade(body, h.shop.beam.length, 0)
                # A socket must penetrate the solid middle of the 421 mm
                # lintel, not merely touch an optional decorative rib.
                core = body.mesh.triangles()[(body.graphite, False)][:12]
                c, u = h.axis.rotation
                y = (tri[:, :, 1] - h.axis.y) * c - (tri[:, :, 0] - h.axis.x) * u
                self.assertGreater(float(y.max() - core[:, :, 1].min()), 0.04)
                self.assertLess(float(y.max()), core[:, :, 1].max())
            bounds["bounds_max"] = (1.98, 0.0, 3.99)
            self.assertFalse(festoon.plan(out))

    def test_loads_and_conductors_are_contiguous(self):
        lamps = [
            fittings.Lamp(0.245, 0.15, "reed", "warm", 30.0),
            fittings.Lamp(0.74, 0.15, "bead", "warm", 12.0),
        ]
        point = fittings.conductor(6.0, lamps, Random(2))
        self.assertEqual(point(0.0), (0.0, 0.0, layout.HEAD))
        self.assertEqual(point(1.0), (6.0, 0.0, layout.HEAD))
        for q in lamps:
            left = point(q.point - 0.001)[2]
            at = point(q.point)[2]
            right = point(q.point + 0.001)[2]
            self.assertLess(at, layout.HEAD - 0.06)
            self.assertGreater(left + right, 2.0 * at + 1.0e-5)

    def test_varied_styles_clear_foot_traffic_and_export_without_lights(self):
        seen = set()
        total = kit.studio()
        for i, trade in enumerate(("works", "spark", "bourse", "bazaar")):
            out = alley(trade=trade, width=10.86)
            if trade == "bourse":
                out.t.climate.wealth = 0.91
            (r,) = festoon.plan(out)
            for seed in (1, 3, 7, 11, 23):
                span = replace(r, seed=seed)
                seen.add(fittings.style(span, Random(seed)))
                m = kit.studio()
                fittings.cast(m, span)
                parts = m.mesh.triangles()
                self.assertFalse(m.lights)
                self.assertFalse(any(solid for _, solid in parts))
                tri = np.concatenate(list(parts.values()))
                self.assertLess(len(tri), 7600)
                self.assertGreater(tri[:, :, 2].min(), 2.78)
                self.assertLess(tri[:, :, 2].max(), layout.HEIGHT)
                self.assertTrue(s.contains_xy(span.envelope, *tri[:, :, :2].reshape(-1, 2).T).all())
            fittings.cast(total.moved(x=-16.0 * i), r)
        self.assertEqual(seen, {"coil", "prism", "reed", "cage"})
        with TemporaryDirectory() as path:
            name = "ub49_lot1_body"
            a = kit.export(total, name, Path(path))
            b = kit.export(total, name, Path(path))
            self.assertEqual(a["signature"], b["signature"])
            self.assertEqual(0, a["collision_triangles"])
            self.assertFalse(a["lights"])
            report = measure(Path(path) / (name + ".glb"))
            self.assertEqual(sum(rec["triangles"] for rec in report.values()), a["triangles"])
            for rec in report.values():
                for key in ("flat_xyz", "flat_uv", "half_flat", "nanite_flat"):
                    self.assertEqual(rec[key], 0)
