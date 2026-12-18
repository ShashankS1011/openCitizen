"""Time the camera callbacks, including a full log wrap and a capped 700 ms stall."""
from datetime import datetime, timedelta
import unittest

from Tools.qa import orbit_frame_cost as orbit


class TestOrbitClock(unittest.TestCase):
    def setUp(self):
        rows = []
        self.data = dict(ok=True, complete=True, screenshots=0, failure_count=0, samples=rows)
        self.lines = ["[2026.12.15-08.19.10:000][  0]LogLoad: (Engine Initialization) Total time: 10.00 seconds"]

        def event(t, frame, msg):
            date = datetime(2026, 12, 15, 8, 19, 20) + timedelta(seconds=t)
            stamp = date.strftime("%Y.%m.%d-%H.%M.%S:%f")[:-3]
            self.lines.append(f"[{stamp}][{(960+frame)%1000:3d}]LogRaiderAir: Display: [raider-air] orbital ok {msg}")

        event(0, 0, "Wyvern over Arden after 11.22 s pre-roll, settled=1")
        gate = 0
        heights = (150000, *orbit.GATES, 35)
        for i in range(1, 1301):
            t = .04*i + (.66 if i >= 614 else 0.)
            row = dict(wall_s=t, wall_ms=700. if i == 614 else 40., flight_tick=i,
                       time_s=t - (.30 if i >= 614 else 0.), pilot=True, width=1920,
                       height=1080, fov_deg=90., camera_agl_m=heights[i//100],
                       sea_level_m=heights[i//100]+100., speed_mps=250., settled=i >= 70)
            if i % 100 == 0 and gate < len(orbit.GATES):
                row["gate_m"] = orbit.GATES[gate]
                gate += 1
                event(t, i, f"{gate:02d}_{row['gate_m']}m.png t {t:.3f} wall {t:.3f} eye")
            rows.append(row)
        event(t+.04, 1301, "1300 post-camera ticks, 0 bad seats/HUD, 0 stale eyes (peak 0.00 cm), 0 cuts")

    def measure(self):
        return orbit.measure(self.data, "\n".join(self.lines))

    def test_untrimmed_stall_and_endpoints(self):
        result = self.measure()
        self.assertEqual(result["seconds"], 52.66)
        self.assertEqual(result["fps"], round(1300/52.66, 2))
        self.assertEqual(sum(r["frames"] for r in result["legs"]), 1300)
        self.assertEqual(result["legs"][6]["max_ms"], 700.)
        self.assertEqual(result["worst"][0]["flight_tick"], 614)
        self.assertEqual(result["over_100"], 1)

    def test_stills(self):
        self.data["screenshots"] = len(orbit.GATES)
        with self.assertRaises(ValueError):
            self.measure()
        for k, h in enumerate(orbit.GATES, 1):
            self.data["samples"][k*100-1]["image"] = f"{k:02d}_{h}m.png"
        self.assertEqual(self.measure()["screenshots"], 12)

    def add_assist(self):
        for i,row in enumerate(self.data["samples"]):
            row.update(gear=max(0.,min(1.,(i-1250)/32.)), gear_requested=i>=1250,
                       hud=True, seated=True, auto_gear=True, ship_agl_m=27.4 if i>=1250 else row["camera_agl_m"])
            if i>=1250:
                row["speed_mps"]=32.

    def test_gear_allowed_in_recovery(self):
        self.add_assist()
        self.assertEqual(self.measure()["gear"]["frames"],50)

    def test_gear_cannot_mask_invalid_seat(self):
        self.add_assist()
        self.data["samples"][-3]["seated"]=False
        with self.assertRaisesRegex(ValueError,"pilot telemetry"):
            self.measure()

    def test_reject_early_gear_command(self):
        self.add_assist()
        self.data["samples"][700].update(gear_requested=True,ship_agl_m=28.,speed_mps=31.)
        with self.assertRaisesRegex(ValueError,"Unexpected gear"):
            self.measure()

    def test_reject_uncommanded_gear(self):
        self.add_assist()
        self.data["samples"][701]["gear"]=.21
        with self.assertRaisesRegex(ValueError,"without assist"):
            self.measure()

    def test_reject_incomplete_gear(self):
        self.add_assist()
        del self.data["samples"][450]["gear"]
        with self.assertRaisesRegex(ValueError,"pilot telemetry"):
            self.measure()

    def test_reject_stalled_gear(self):
        self.add_assist()
        for row in self.data["samples"]:
            row["gear"]=0.
        with self.assertRaisesRegex(ValueError,"failed to respond"):
            self.measure()

    def test_reject_wrong_clock(self):
        self.data["samples"][613]["wall_ms"] = 400.
        with self.assertRaises(ValueError):
            self.measure()

    def test_reject_wrong_gate_log(self):
        self.lines.pop(6)
        with self.assertRaises(ValueError):
            self.measure()

    def test_reject_missed_pilot(self):
        self.data["samples"][799]["pilot"] = False
        with self.assertRaises(ValueError):
            self.measure()
