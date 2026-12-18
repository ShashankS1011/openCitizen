"""Validate the powered readers, surveyed sockets and alternate render-only tiles."""

import copy
import json
import math
import unittest
from collections import Counter

import numpy as np

from ..qa import auto_qa_runner as runner
from ..sites.city_gen_v2 import next_tickets as tickets
from ..sites.city_gen_v2.concourse import portals, publish, stations
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import ROOT, read_triangles
from ..unreal import import_meridian_ribbons as importer


class Concourse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks = json.loads(publish.ground.DEFAULT_SPEC.read_bytes())["chunks"]
        cls.boards = [c["departure_signs"] for c in cls.chunks if c.get("departure_signs")]
        cls.gates = json.loads((ROOT/"Content/Places/meridian_next_v2.json").read_bytes())["high_line"]["transfers"]

    def test_actual_readers(self):
        readers = self.gates.copy()
        flanks = Counter()
        inventory = Counter()
        for signs in self.boards:
            for item in signs:
                k = item["mount"]
                inventory[k] += 1
                if k == "portal":
                    self.assertEqual(item["name"], tickets.NAMES[tickets.CIRCUIT[int(item["code"])-1]].upper())
                    continue
                if k == "map":
                    continue
                if k == "kiosk":
                    flanks[portals.flank(signs, item)] += 1
                gate = min(readers, key=lambda r: math.dist(r["reader"][:2], item["base"][:2]))
                delta = np.array(gate["reader"]) - item["base"]
                self.assertLess(math.hypot(*delta[:2]), .002)
                self.assertIn(round(delta[2], 3), {"kiosk": (1.38, 1.4), "subway": (1.02,), "tram": (1.1,)}[k])
                self.assertEqual(item["name"], tickets.SHORT[gate["to"]])
                number, line = item["service"].split(None, 1)
                self.assertEqual(int(number), tickets.CIRCUIT.index(gate["to"])+1)
                self.assertEqual(line, gate["label"].partition(" to ")[0].upper())
                readers.remove(gate)
        self.assertFalse(readers)
        self.assertEqual(inventory, dict(subway=75, tram=65, kiosk=32, portal=15, map=2))
        self.assertEqual(flanks, {-1: 13, 1: 13, 0: 6})

    def test_header_sockets(self):
        banks = [b for s in self.boards for b in stations.rows(s)]
        self.assertEqual(len(banks), 28)
        moved = copy.deepcopy(banks[0][0])
        moved[0]["base"][1] += .015
        with self.assertRaises(ValueError):
            list(stations.rows(moved))
        for signs, positions, pitch in banks:
            mesh = publish.ChunkMesh(publish.ground.SLOTS)
            a = copy.deepcopy(signs)
            for k, x in zip(a, positions):
                k.update(base=[x, 0., 0.], yaw_deg=0.)
            p = stations.Foundry(mesh, publish.ground.SLOT_IDX, a[0], (0., 0., 0.))
            stations.gallery(p, a, positions, pitch)
            groups = mesh.triangles()
            self.assertFalse(any(solid for _,solid in groups))
            v = np.concatenate(list(groups.values())).reshape(-1,3)
            # The 2 m head-clear opening is wider than a 68 cm walking
            # capsule between each pair. No decorative trim crosses it.
            for left, right in zip(positions, positions[1:]):
                passage = v[(v[:,0] > left+.165) & (v[:,0] < right-.165)]
                self.assertGreater(right-left-.33,.68)
                self.assertGreater(passage[:,2].min(),2.)

    def test_kiosks_under_columns(self):
        path, = (ROOT / "SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3").glob("*maglev_transfer*glb")
        halls = read_triangles(path.read_bytes())
        for side in (-1, 1):
            shell = halls - [13.8*side,-2.55,0.]
            # Height/position from the new shuttle drawing. Include the
            # extents of the outer rolled edge, not just the text centre.
            for x in [-.682, 0., .682]:
                for z in (2.52, 2.633, 2.74):
                    point = np.array([side*.328+x, -.044, z])
                    eye = np.array([0., -2.3, 1.63])
                    self.assertEqual(len(rays(shell, eye, point)), 0)
            for x in (-.456, .456):
                pt = np.array([x+.153*side, .177, 2.037])
                self.assertTrue(len(rays(shell, pt, pt+[0.,0.,.121])))

    def test_tile_sources(self):
        rows = importer.check(receipt_only=True)
        self.assertEqual(len(rows), 11)
        for r in rows:
            i = 17 if r["id"] == "th01_pier" else int(r["id"][-2:])
            for old,key in [(True,"removed"),(False,"placed")]:
                groups = publish.group(self.chunks[i], old)
                self.assertEqual(sum(map(len,groups.values())),r[key])
                self.assertFalse(any(solid for _,solid in groups))

    def test_runner_verifies_loaded_meshes(self):
        self.assertEqual(list(runner.ARRIVAL_PROBES["concourse_survey"]),list(range(472,476)))
        row = dict(id=473,fps=60.,p99_frame_ms=18.,
                   interaction={"probed":True,"passed":True},note="Meridian entrance fittings")
        self.assertEqual(runner.evaluate_view(row)[0], "FAIL")
        row["note"] += " station_fit=1"
        self.assertEqual(runner.evaluate_view(row)[0], "PASS")
        row["interaction"]["passed"] = False
        self.assertEqual(runner.evaluate_view(row)[0], "FAIL")


if __name__ == "__main__":
    unittest.main()
