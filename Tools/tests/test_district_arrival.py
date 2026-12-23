"""Match only a real landing-pad replay from the same Meridian layout."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from Tools.qa.meridian_districts import verify_arrival


class Arrival(TestCase):
    def sample(self, **changes):
        data = dict(arrival_starts=3, arrival_doors="258/463", arrival_gates="85/241",
                    arrival_m=839.7, arrival_blocked=0, arrival_samples=1109, arrival_lost=0,
                    arrival_ok=1, layout="example", quarter_ok=1, level=3, mismatch=0, nulls=0)
        data.update(changes)
        note = " ".join(f"{k}={v}" for k, v in data.items())
        frame = dict(frames=180, skipped=False, note=note)
        with TemporaryDirectory() as name:
            path = Path(name)
            (path/"auto_qa_metrics.json").write_text(json.dumps(
                dict(suite="district_blocks", views=[frame])))
            return verify_arrival(path, "example", 463)

    def test_partial_reach_is_reported(self):
        self.assertEqual(self.sample(),
                         dict(distance=839.7, reachable=258, starts=3, samples=1109))

    def test_clean_full_sweep_cannot_mask_bad_pad_route(self):
        for k, v in dict(arrival_starts=0, arrival_doors="463/462", arrival_gates="0/241",
                         arrival_m="nan", arrival_blocked=1, arrival_samples=0, arrival_lost=1,
                         arrival_ok=0, layout="wrong", mismatch=1).items():
            with self.subTest(field=k), self.assertRaises(ValueError):
                self.sample(sweeps_blocked=0, floor_samples=204000, steps_lost=0,
                            zero_steps=0, **{k:v})

    def test_station_walks_count_once_with_their_actual_block(self):
        from Tools.qa.meridian_districts import replay_totals
        layout = dict(walks=[[8, 13], [5, 13], [5, 15]])
        audit = dict(bid=5, walk=1, ok=True, gaps=[], route_count=1, sweeps=8,
                     floor_samples=24, sweeps_blocked=0, steps_lost=0, zero_steps=0)
        rows = dict(blocks=[dict(bid=5)], route_count=4, sweeps=61, floor_samples=187,
                    usable_doors=2, stations=[audit])
        self.assertEqual(replay_totals(layout, rows), dict(
            route_count=5, sweeps=69, floor_samples=211, usable_doors=2))
        for bad in ([], [audit, audit], [dict(audit, bid=8)], [dict(audit, walk=2)],
                    [dict(audit, walk=0)], [dict(audit, steps_lost=1)]):
            with self.subTest(stations=bad), self.assertRaises(ValueError):
                replay_totals(layout, dict(rows, stations=bad))
