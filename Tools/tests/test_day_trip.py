"""The resident and the articulated chair must agree about ownership at every stop."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class TestDayTrip(unittest.TestCase):
    def test_visit_report(self):
        from Tools.qa.auto_qa_runner import evaluate_view, missing_arrival_probes, SUITE_SHEETS
        self.assertEqual(missing_arrival_probes([], "guest_flight", 0),[216,217,218])
        self.assertEqual(missing_arrival_probes([], "guest_flight", 217),[217])
        self.assertTrue(any(key == "guest_flight" and cols*rows >= 3
                            for key, _, _, (cols, rows) in SUITE_SHEETS))
        for case in (216,217,218):
            visit = dict(id=case, fps=50., p99_frame_ms=27., note="contact 1/1  seat free 1  memory 1",
                         interaction=dict(probed=True,passed=True))
            self.assertEqual(evaluate_view(visit)[0],"PASS")
            self.assertEqual(evaluate_view(dict(visit,note="memory 0"))[0],"FAIL")
            self.assertEqual(evaluate_view(dict(visit,interaction={}))[0],"FAIL")
            visit["interaction"]["passed"] = False
            self.assertEqual(evaluate_view(visit)[0],"FAIL")

    @unittest.skipUnless(shutil.which("c++"), "C++17 compiler unavailable")
    def test_trip(self):
        source = Path(__file__).with_name("day_trip.cpp")
        game = source.resolve().parents[2] / "Source/SpaceGame"
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "trip"
            subprocess.run(["c++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-I", game/"Private", "-I", game/"Public", source, "-o", exe], check=True)
            subprocess.run([exe], check=True)


if __name__ == "__main__":
    unittest.main()
