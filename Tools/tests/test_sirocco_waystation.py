"""Check Sirocco's authored contacts and capsule routes on the actual kit GLBs."""
import json
from pathlib import Path
import unittest

import numpy as np

from Tools.sites import kharis_outposts_builder as builder
from Tools.world.orbital_decks.clearance import Profile, Rise, intersects
from Tools.world.orbital_decks.deck_survey import MeshDirectory, local_triangles

ROOT = Path(__file__).resolve().parents[2]
PLACES = ROOT / "Content/Places"
SITE = "kharis_loc_06"
TRACK = "gw_gravel_dirt_track_16m"
PLAZA = "fs_bazaar_plaza_tile_8m"
BIG = "sh3_bazaar_canopy_vault_12m"
SMALL = "fs_awning_canopy_4m"


def swept(triangles, a, b, margin):
    """Conservative swept body, including the turn at both ends."""
    a, b = np.asarray(a[:2]), np.asarray(b[:2])
    length = np.linalg.norm(b-a)
    u = (b-a)/length if length else np.array((1., 0.))
    local = triangles.copy()
    local[:, :, :2] = (triangles[:, :, :2]-a) @ np.array([[u[0], -u[1]], [u[1], u[0]]])
    return intersects(local, [-margin, -margin, .075], [length+margin, margin, 2.16])


class Sirocco(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = json.loads((PLACES / f"{SITE}.json").read_text())
        cls.ids = cls.site["block_part_ids"]
        cls.meshes = MeshDirectory()

    def test_single_site_rebuild_and_anchor(self):
        spec = next(s for s in builder.KHARIS_SITES_15 if s["site_id"] == SITE)
        registry = builder.KharisRegistry()
        rebuilt = builder.build_small_trade_waystation(registry, spec).to_dict()
        self.assertEqual(builder.validate_kharis_site(rebuilt, spec, registry), [])
        self.assertEqual(rebuilt, self.site)
        summary = json.loads((PLACES / "kharis_sites_summary.json").read_text())
        stats = next(s for s in summary["sites"] if s["id"] == SITE)
        for key, value in self.site["counts"].items():
            if key in stats:
                self.assertEqual(value, stats[key], key)
        # Streaming uses the world manifest's placement seed and tangent
        # radius. These differ from the source builder's layout metadata.
        world = json.loads((PLACES / "kharis_world_manifest.json").read_text())
        anchor = next(s for s in world["sites"] if s["id"] == SITE)
        self.assertEqual((anchor["seed"], anchor["flat_radius_m"], anchor["blend_radius_m"]), (6406, 81.9, 45.))
        self.assertLess(self.site["bounds"]["max_r"], anchor["flat_radius_m"])
        self.assertEqual(self.site["pads"][0]["centre"], [60., 0., .08])
        self.assertEqual(self.site["player_spots"]["arrivals"]["point"], [45., 0., .1])
        self.assertEqual(len(self.site["walk_paths"]), 29)
        self.assertEqual(len(self.site["npc_spots"]), 12)

    def test_self_supporting_market_shades(self):
        self.assertNotIn("sh2_multilayer_catenary_canopy_8m", self.ids)
        shades = [r for r in self.site["instances"] if self.ids[r[0]] in (BIG, SMALL) and abs(r[2]) < 4.]
        self.assertCountEqual([self.ids[r[0]] for r in shades], [BIG, SMALL])
        for row in shades:
            name = self.ids[row[0]]
            for asset in (name, name+"_c"):
                if asset not in self.meshes.sources:
                    self.assertTrue(asset.endswith("_c") and name == BIG)
                    continue
                t = local_triangles(self.meshes.sources[asset], row)
                vertices = t.reshape(-1, 3)
                for x in (-1, 1):
                    for y in (-1, 1):
                        quadrant = (vertices[:, 0]-row[2])*x > 0.
                        quadrant &= (vertices[:, 1]-row[3])*y > 0.
                        foot = vertices[quadrant, 2].min()
                        self.assertLessEqual(foot, -.005, asset)
                        self.assertGreater(foot, -.08, asset)
                # Test every original path segment against the fitted masts,
                # lamp rigging, guy ropes and pegs with room to steer.
                low = t[t[:, :, 2].min(axis=1) <= 2.16]
                for path in self.site["walk_paths"]:
                    points = path["points"]
                    for a, b in zip(points, points[1:]):
                        self.assertFalse(swept(low, a, b, .80), (asset, path["name"], a, b))
                for spot in self.site["npc_spots"]:
                    self.assertFalse(swept(low, spot["point"], spot["point"], .80), spot["note"])
                self.assertFalse(intersects(t, [-1.55, -14., .075], [1.55, 17.9, 2.5]), asset)

    def test_courtyard_and_caravan_lanes(self):
        src = (ROOT / "Source/SpaceGame/Private/SpaceSite.cpp").read_text()
        code = src.split("double Lift = 38.;", 1)[1].split("LocCm.Z += Lift", 1)[0]
        self.assertRegex(code, r'if \(SiteKeyName == TEXT\("kharis_loc_06"\)\s*&& '
                         r'BlockNameStr.Contains\(TEXT\("gw_gravel_dirt_track_16m"\), '
                         r'ESearchCase::IgnoreCase\)\)\s*\{\s*Lift = 0\.;')
        tracks = [r for r in self.site["instances"] if self.ids[r[0]] == TRACK]
        self.assertEqual(len(tracks), 7)
        for row in tracks:
            self.assertEqual(row[4], 0.)
            t = local_triangles(self.meshes.sources[TRACK], row)
            self.assertLess(np.linalg.norm(t[:, :, :2], axis=2).max(), 81.9)
        # Test crown and both shoulders on the unrotated track. The frustum
        # and vertical edges must stay buried below the level sand.
        t = local_triangles(self.meshes.sources[TRACK], [0, 0, 0., 0., 0., 0.])
        outer = t[:, :, 2][abs(t[:, :, 1]) >= 2.5]
        self.assertLess(outer.max(), -.15)
        self.assertGreater(t[:, :, 2][abs(t[:, :, 1]) < .1].max(), .025)

        for row in self.site["instances"]:
            if self.ids[row[0]] != PLAZA:
                continue
            tile = local_triangles(self.meshes.sources[PLAZA], row).reshape(-1, 3)
            if row[2] and abs(row[3]) == 12.:
                self.assertLess(tile[abs(tile[:, 1]) > 15.8, 2].max(), -.02)
                self.assertGreater(tile[abs(tile[:, 1]) < 8.2, 2].max(), .01)
            else:
                collision = local_triangles(self.meshes.sources[PLAZA+"_c"], row)
                self.assertAlmostEqual(collision[:, :, 2].max(), .012, places=4)
            self.assertLess(tile[:, 2].max(), .06)

        # Measure the whole approach over real paving, checkpoints and
        # shade frames. A step profile includes the grade under road seams.
        parts = {TRACK, PLAZA, BIG, SMALL, "fs_courtyard_arch_8m", "sh2_salvage_rib_gate_8m"}
        lanes = dict(self.site, instances=[r for r in self.site["instances"] if self.ids[r[0]] in parts])
        for foot, top in (((0., -62.5, 0.), (0., 17.65, 0.)), ((-54.5, 0., 0.), (47.8, 0., 0.))):
            route = Rise(SITE, foot, top, 1.2, 0., 0.)
            for collision in (True, False):
                profile = Profile(self.meshes, lanes, route, collision)
                for side in (-.5, 0., .5):
                    probe = profile.sample(side, pitch=.09, terrain=lambda x, y: 0.)
                    self.assertLess(probe[:, 3].max(), .06)
                    self.assertLess(abs(np.diff(probe[:, 3])).max(), .06)
                    self.assertGreater((probe[:, 4]-probe[:, 3]).min(), 2.16)


if __name__ == "__main__":
    unittest.main()
