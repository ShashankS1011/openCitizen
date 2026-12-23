"""Small city fixtures for ordinary Meridian construction without imported GLBs."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import shapely as s

from Tools.sites.city_gen_v2.districts import ground, survey
from Tools.sites.city_gen_v2.quarters.plan import Axis


def street(bid, *, accessible=True):
    floor = s.box(-30., -30., 30., 30.)
    gates = {i: SimpleNamespace(index=i, seed=(28.*sign, 0.), u=-sign, v=0., width=4.)
             for i, sign in enumerate((-1, 1))}
    site = SimpleNamespace(bid=bid, plot=floor, main=floor, space=lambda _: floor,
                           masks={}, doors=[], entries_used=gates if accessible else {})
    return SimpleNamespace(site=site)


class DistrictSurvey(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        geometry = Path(folder.name) / "city.json"
        self.observations = Path(folder.name) / "blocks.json"
        blocks, self.items = [], []
        for i, bid in enumerate((416, 417, 418, 113)):
            x = i * 80.
            blocks.append(dict(block_id=bid, district="maritime_harbor", z=5.,
                               poly=list(s.box(x - 30, -30, x + 30, 30).exterior.coords)[:-1]))
            self.items.append(dict(bid=bid, centre=[x, 0.], area=3600., z=5., zone="maritime_harbor",
                                   trade="tackle", high=1000., low=2000., fixed=1100.,
                                   reach=1900. if bid != 418 else 0., diameter=42., doors=2, rail=0.,
                                   avenue=15., hub=800., shore=110., coast=0.,
                                   adjacent=[[k, 20., 60.] for k in (416, 417) if abs(k - bid) == 1],
                                   entries=[[0, x - 30., 0., 5., 1., 0., 1., 1],
                                            [1, x + 30., 0., 5., -1., 0., 1., 1]]))
        geometry.write_text(json.dumps(dict(chunks=[dict(terraces=blocks)])))
        self.enterContext(patch.object(survey.city, "GEOMETRY", geometry))
        self.enterContext(patch.object(survey.habitat, "candidates",
                                       return_value={416: (52,), 417: (74,), 418: (98,), 113: ()}))
        self.lots = self.enterContext(patch.object(ground, "Lots", side_effect=self.lot))

    @staticmethod
    def lot(ids, candidates, *, folders=()):
        return SimpleNamespace(omitted={i: candidates[i] for i in ids}, parcel=street)

    def source(self, ids):
        self.observations.write_text(json.dumps(self.items))
        return survey.Source(ids, observations=self.observations)

    def test_citywide_brief_local_construction(self):
        single = self.source([416])
        self.items.reverse()
        together = self.source([418, 417, 113, 416])
        self.assertEqual(single.briefs, together.briefs)
        self.assertEqual(single.pairs, together.pairs)
        self.assertEqual(single.briefs[416]["opposite"], [(1, 417, 0)])
        self.assertEqual(single.omitted, {416: (52,)})
        self.assertEqual(together.omitted, {416: (52,), 417: (74,)})
        self.assertEqual(together.ids, (113, 416, 417, 418))
        self.assertIsNone(together.plan(113))  # Foundry
        self.assertIsNone(together.plan(418))  # protected edge
        a, b = single.plan(416), together.plan(416)
        self.assertEqual(a.spine, (0, 1))
        self.assertEqual(a.route, b.route)
        self.assertTrue(a.route.covers(a.heart))
        with self.assertRaisesRegex(ValueError, "not surveyed"):
            single.plan(417)

    def test_unsupported_parcel_cannot_silently_retire_buildings(self):
        source = self.source([416])
        with patch.object(source, "_parcel", return_value=street(416, accessible=False)):
            with self.assertRaisesRegex(ValueError, "no accessible public ground"):
                source.plan(416)

    def test_bad_or_partial_observations_rejected_before_construction(self):
        for ids in ((), (416, 416), (11111,), (True,)):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.source(ids)
        self.items.append(self.items[0])
        with self.assertRaisesRegex(ValueError, "duplicate observation"):
            self.source([416])
        self.items.pop()
        row = self.items.pop()
        with self.assertRaisesRegex(ValueError, "entire current Meridian city"):
            self.source([416])
        self.items.append(dict(row, centre=[30., 60.]))
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.source([416])
        self.lots.assert_not_called()


class ParcelProjection(unittest.TestCase):
    def test_shadow_snaps_in_rotated_local_frame(self):
        axis = Axis(-2657.4007, 342.6203, 27.)
        floor = s.box(-30., -30., 30., 30.)
        wall = s.box(-31.0018, -6.7096, 9.7777, 13.0078)
        block = SimpleNamespace(plot=floor, site_plot=axis.global_geometry(floor), doors=(),
                                local=axis.local_geometry, free=lambda *a, **kw: floor)
        lots = ground.Lots.__new__(ground.Lots)
        lots.loaded = SimpleNamespace(block=lambda bid: block)
        lots.halls = {}
        lots.styles, lots.omitted, lots.repairs = {416: None}, {}, defaultdict(list)
        # Two overlapping footprints exercise the union's snap grid.
        core = s.box(-9.25, -4., 3.99, 11.04)
        lots.actual = lots.retain = s.STRtree([axis.global_geometry(g) for g in (wall, core)])
        with patch.object(ground, "measure", return_value=block), \
                patch("Tools.sites.city_gen_v2.districts.quaysides.assess", return_value=()):
            parcel = lots.parcel(416)
        snapped = s.box(-30., -6.710, 9.778, 13.008)
        self.assertLess(parcel.keep.symmetric_difference(snapped).area, 1.e-9)
        self.assertEqual(parcel.base, parcel.keep)


if __name__ == "__main__":
    unittest.main()
