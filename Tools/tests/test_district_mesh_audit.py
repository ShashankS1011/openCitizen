"""Small production GLBs and real capsule checks, independent of the city asset library."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import shapely as s

from Tools.sites.city_gen_v2.districts import _walk_scene, mesh_audit as audit
from Tools.sites.city_gen_v2.urban_blocks.fabrication import CONCRETE, plate


def source():
    rows = {k: dict(centre=[8*k, 0], area=150., adjacent=[[n, 1., 2.] for n in (k-1, k+1)])
            for k in range(1, 5)}
    rows[4]["area"] = audit.MAX_AREA + 1

    def plan(bid):
        site = SimpleNamespace(bid=bid, district="harbor", z=0., entries_used={0: None})
        return SimpleNamespace(site=site, key="arcade", parcel=SimpleNamespace(restored=(),quays=()))

    return SimpleNamespace(rows=rows, buildable=(4, 3, 2, 1), plan=plan, omitted={})


def floor(mesh):
    plate(mesh, s.box(-3., -3., 3., 3.), -.25, 0., CONCRETE, solid=True)


def build(district):
    town = SimpleNamespace(validate=lambda: [], stairs=[], entries=[])
    block = SimpleNamespace(prefix=f"ub49_lot{district.site.bid}_", district=district,
                            street=SimpleNamespace(cast=floor), outside=None, wings=(), town=town)
    return SimpleNamespace(block=block)


def walks(ground):
    block = ground.block
    bid = block.district.site.bid
    x = bid * 8.
    return dict(bid=bid, removed=[bid], placements=[[block.prefix+"base", [x, 0., 0., 0.]]],
                walks=[[bid, 15, x-2., 0., 0., x, 0., 0.]], labels=["entrance 0"])


class MeshAudit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        catalogue = self.work/"catalogue.json"
        catalogue.write_text("{}")
        self.enterContext(patch.object(audit.renewal, "CATALOGUE", catalogue))
        self.enterContext(patch.object(audit.city, "files", side_effect=lambda *roots:
                                      {p.stem: p for root in roots for p in root.glob("*.glb")}))
        self.enterContext(patch.object(_walk_scene, "calibration", return_value={}))
        self.retained = self.enterContext(patch.object(_walk_scene, "retained", return_value=[]))
        self.enterContext(patch.object(audit.construction, "full", side_effect=build))
        self.shared = self.enterContext(patch.object(audit.construction, "shared", return_value=[]))
        self.jobs = self.enterContext(patch.object(audit.journeys, "document", side_effect=walks))

    def inspect(self, ids, graph=True):
        rows, info = audit._inspect(source(), ids, self.work, (), (1, 2, 3, 4, 5), [[101]], graph)
        self.assertFalse(list(self.work.glob("mesh-audit-*")))
        self.assertFalse(list(self.work.rglob("*.glb")))
        return rows, info

    def test_grouping_preserves_neighbours_on_replay(self):
        self.assertEqual(audit.batches(source(), 3), [[1, 2, 3], [4]])
        self.assertEqual(audit.batches(source(), 2, [2]), [[1, 2]])
        self.assertEqual(audit.batches(source(), 2, [4]), [[4]])
        for size, only in ((0, None), (2, []), (3, [55])):
            with self.subTest(size=size, only=only), self.assertRaises(ValueError):
                audit.batches(source(), size, only)

    def test_retirement_overlay_is_checked_and_does_not_reassign_ownership(self):
        original = [dict(removed=[1]), dict(removed=[3])]
        batch = audit._context(original, (1, 3, 7))
        self.assertEqual(batch[0]["removed"], [1, 7])
        self.assertEqual(original[0]["removed"], [1])
        with self.assertRaises(ValueError):
            audit._context(original, (1, 7))
        with self.assertRaises(ValueError):
            audit._context([*original, original[0]], (1, 3, 7))

    def test_real_export_and_collision_use_the_same_city_retirements(self):
        self.shared.return_value = [("ub49_shared_ground", floor)]
        rows, info = self.inspect([1, 2])
        self.assertEqual(len(info), 1)
        self.assertEqual(info[0]["parts"], 3)  # Two lot-specific exports and one common fixture.
        self.assertGreater(info[0]["bytes"], 0)
        self.assertEqual([r["ok"] for r in rows], [True, True], rows)
        for r in rows:
            self.assertEqual((r["edges"], r["sweeps"], r["usable_walks"]), (1, 1, 1))
            self.assertGreater(r["floor_samples"], 1)
        self.assertEqual([call.args[1:] for call in self.retained.call_args_list],
                         [({1, 2, 3, 4, 5}, (), (), ()), ({1, 2, 3, 4, 5}, [[101]], (), ())])

    def test_floor_failure_keeps_label_and_location(self):
        def off_edge(g):
            job = walks(g)
            job["walks"].append([job["bid"], 15, 8., 0., 0., 8., 6., 0.])
            job["labels"].append("quay return")
            return job

        self.jobs.side_effect = off_edge
        (row,), _ = self.inspect([1])
        self.assertFalse(row["ok"])
        self.assertEqual(row["stage"], "collision")
        self.assertEqual(row["failed_walks"], [1])
        self.assertEqual(row["failures"][0]["label"], "quay return")
        self.assertEqual(row["failures"][0]["to_xyz"], [8., 6., 0.])
        audit.renewal.encoded(row)

    def test_disconnected_path_can_pass_physics_but_fail_the_graph(self):
        def disjoint(g):
            job = walks(g)
            job["walks"].append([job["bid"], 15, 7., 1., 0., 9., 1., 0.])
            job["labels"].append("sill")
            return job

        self.jobs.side_effect = disjoint
        (row,), _ = self.inspect([1])
        self.assertEqual((row["stage"], row["ok"], row["usable_walks"]), ("graph", False, 2))
        self.assertIn("Unconnected", row["error"])
        (optional,), _ = self.inspect([1], graph=False)
        self.assertTrue(optional["ok"])
        self.assertNotIn("edges", optional)

    def test_journey_error_isolated_and_temporary_files_removed(self):
        def broken(g):
            if g.block.district.site.bid == 2:
                raise ValueError("missing approach")
            return walks(g)

        self.jobs.side_effect = broken
        (clear, failed), groups = self.inspect([1, 2])
        self.assertTrue(groups[0]["split"])
        self.assertTrue(clear["ok"])
        self.assertEqual(clear["batch"], [1])
        self.assertFalse(failed["ok"])
        self.assertEqual(failed["stage"], "journeys")
        self.assertIn("missing approach", failed["error"])

    def test_disk_budget_splits_groups_before_replay_without_losing_a_lot(self):
        with tempfile.TemporaryDirectory(dir=self.work) as temp:
            folder = Path(temp)
            audit._stage(source(), dict(bid=1), folder, {})
            one_lot = sum(p.stat().st_size for p in folder.glob("*.glb"))
        with patch.object(audit, "MAX_BYTES", one_lot + 1):
            rows, groups = self.inspect([1, 2])
        self.assertEqual([r["ok"] for r in rows], [True, True], rows)
        self.assertTrue(groups[0]["split"])
        self.assertEqual([r["batch"] for r in rows], [[1], [2]])
        self.assertEqual([g["parts"] for g in groups[1:]], [1, 1])

    def test_joint_exception_cannot_be_hidden_by_individual_retries(self):
        verify = audit.verify_walks.verify

        def joint_error(scene, **kwargs):
            if len(scene["blocks"]) > 1:
                raise ValueError("overlap between neighbours")
            return verify(scene, **kwargs)

        with patch.object(audit.verify_walks, "verify", side_effect=joint_error):
            rows, _ = self.inspect([1, 2])
        self.assertFalse(any(row["ok"] for row in rows))
        for row in rows:
            self.assertEqual(row["stage"], "collision")
            self.assertIn("overlap between neighbours", row["error"])

    def test_checkpoint_resumes_only_completed_batches_and_rejects_changes(self):
        city = self.work/"city.json"
        city.write_text(json.dumps(dict(chunks=[dict(terraces=[dict(block_id=i) for i in range(1, 5)])],
                                        concourse_floors=[])))
        self.enterContext(patch.object(audit.city, "GEOMETRY", city))
        self.enterContext(patch.object(audit.city, "source", return_value=city))
        self.enterContext(patch.object(audit, "Source", return_value=source()))
        key = self.enterContext(patch.object(audit, "_fingerprint", return_value="first revision"))
        out = self.work/"audit.json"

        def batch(_, group, *args):
            return [dict(bid=i, ok=True) for i in group], [dict(ids=group)]

        with patch.object(audit, "_inspect", side_effect=[batch(None, [1, 2, 3]), KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                audit.run(out, size=3)
        self.assertEqual(json.loads(out.read_bytes())["totals"]["attempted"], 3)
        with patch.object(audit, "_inspect", side_effect=batch) as inspect:
            report = audit.run(out, size=3, resume=True)
        self.assertEqual(inspect.call_count, 1)
        self.assertEqual(inspect.call_args.args[1], [4])
        self.assertEqual((report["status"], report["totals"]["ok"]), ("complete", 4))
        self.assertEqual(json.loads(out.read_bytes())["blocks"], report["blocks"])
        key.return_value = "different inputs"
        with self.assertRaisesRegex(ValueError, "Changed inputs"):
            audit.run(out, size=3, resume=True)


if __name__ == "__main__":
    unittest.main()
