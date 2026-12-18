"""Small CPU tests for staged GPU profiling. No UE runtime or recordings required."""
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "qa"))
sys.path.insert(0, str(here))
import profile_gpu as gpu  # noqa: E402


def marker(stage=383, frame=5000, seq=1, state="requested"):
    return ("[2026.12.14-00.00.01:122][ 33]LogAutoQA: Display: [auto-qa-gpu] "
            f"AutoQA.MeasureEnd stage={stage} seq={seq} frames=84 elapsed_us=2432800 "
            f"game_frame={frame} wall_s=120.441605 capture={state}")


def table(frame=5000, unicode=False, stats=True, percent=True):
    group, cell = ("┃", "│") if unicode else ("|", "|")
    header = (["Draws", "Dsptch", "Prim", "Vert"] if stats else []) + (["Percent"] if percent else []) + ["Time"]

    def columns(fields):
        return cell.join(f" {x} " for x in fields)

    def row(own, total, name, depth):
        def cols(ms):
            fields = (["3", "2", "444", "222"] if stats else [])
            if percent:
                fields.append("23.5% ┊ ███" if unicode else "23.5%")
            return columns(fields + [f"{ms:.3f} ms"])
        return group.join(["", cols(own), cols(total), " " + "   " * depth + name.ljust(22) + " ", ""])

    data = [
        f"GPU Profile for Frame {frame} - Graphics pipeline 0 - GPU 0",
        "- Frame Time                    : 24.02ms",
        '- r.ProfileGPU.Root             : "*"',
        "- r.ProfileGPU.ThresholdPercent : 0.02%",
        "┏━━━━━━━━┳━━━━━━━━┳━━━━━━━┓" if unicode else "+--------------+-----------+------+",
        group.join(["", " Exclusive ", " Inclusive ", "         ", ""]),
        "┠─────╂─────┨ Events ┃" if unicode else "+-----+-----| Events |",
        group.join(["", columns(header), columns(header), "         ", ""]),
        "┠─────╂─────╂─────┨" if unicode else "+-----+-----+-----+",
        row(0, 23.61, "<root>", 0),
        row(.01, 23.61, f"Frame {frame}", 1),
        row(2.6, 14.6, "Scene", 2),
        row(12., 12., "BasePassParallel", 3),
        row(6., 6., "Fog | Water", 2),
        row(3., 3., "", 2),
        "┗━━━━━┻━━━━━━┻━━━━━━┛" if unicode else "+------+-------+---------+"
    ]
    return ["[2026.12.14-00.00.02:440][ 39]LogRHI: Display:     " + s + "\r\n" for s in data]


class ProfileGpuTests(unittest.TestCase):
    def test_ascii_unicode_and_visibility(self):
        for unicode in (False, True):
            for stats in (False, True):
                for percent in (False, True):
                    with self.subTest(unicode=unicode, stats=stats, percent=percent):
                        result = gpu.parse_lines([marker(), *table(4999, unicode, stats, percent)], top=2)
                        c = result["captures"][0]
                        self.assertEqual(c["status"], "ok")
                        self.assertEqual((c["stage"], c["frames"], c["frame_delta"]), (383, 84, -1))
                        self.assertEqual((c["row_count"], c["unnamed_rows"]), (6, 1))
                        self.assertAlmostEqual(c["wait_ms"], .41)
                        self.assertAlmostEqual(c["exclusive_sum_ms"], 23.61)
                        self.assertEqual(c["threshold_percent"], .02)
                        self.assertEqual(c["top_inclusive"][0]["name"], "Scene")
                        self.assertEqual(c["top_inclusive"][0]["exclusive_ms"], 2.6)
                        self.assertEqual(c["top_exclusive"][0]["path"], "Frame 4999 > Scene > BasePassParallel")
                        self.assertEqual(c["top_exclusive"][1]["name"], "Fog | Water")

    def test_delayed_tables_with_other_queues_and_log_traffic(self):
        compute = table(4999)
        compute[0] = "LogRHI: Display: Compute pipeline 0 - GPU 0"
        stream = [marker(), *compute, "LogAutoQA: Display: [auto-qa] stage 2/2 (#384) setup",
                  marker(384, 5040, 2), *table(4999), *table(5040)]
        result = gpu.parse_lines(stream)
        self.assertEqual(result["unmatched_profiles"], 0)
        self.assertEqual([(c["stage"], c["profile_frame"]) for c in result["captures"]], [(383, 4999), (384, 5040)])

    def test_missing_table_does_not_poison_next_stage(self):
        result = gpu.parse_lines([marker(), marker(384, 5110, 2), *table(5110)])
        self.assertEqual([c["status"] for c in result["captures"]], ["frame_mismatch", "ok"])
        result = gpu.parse_lines([*table(), marker(), *table(100), *table(5000)])
        self.assertEqual(result["unmatched_profiles"], 2)
        self.assertEqual(result["captures"][0]["profile_frame"], 5000)

    def test_truncation_and_invalid_formats_fail_closed(self):
        cases = {
            "missing_table": [],
            "truncated_table": table()[:-1],
            "invalid_time": [s.replace("12.000 ms", "oops") for s in table()],
            "filtered_root": [s.replace("<root>", "Other") for s in table()],
            "missing_header": [s for s in table() if "Frame Time" not in s],
            "need_both_timings": [s.replace("Exclusive", "Unknown") for s in table()],
            "inconsistent_frame": [s.replace("24.02ms", "1.00ms") for s in table()],
            "line_limit": [*table()[:5], "x" * 20000],
            "request_expired": ["unrelated"] * (gpu._MAX_PENDING_LINES + 1),
        }
        for expected, lines in cases.items():
            with self.subTest(expected=expected):
                c = gpu.parse_lines([marker(), *lines])["captures"][0]
                self.assertEqual(c["status"], expected)
                self.assertNotIn("top_exclusive", c)

    def test_disabled_and_unsupported_captures(self):
        for state in ("periodic-conflict", "unavailable", "unsupported", "marker"):
            result = gpu.parse_lines([marker(state=state)])
            self.assertEqual(result["captures"][0]["status"], state)
        self.assertEqual(gpu.parse_lines(["[auto-qa-gpu] corrupt"])["malformed_markers"], 1)
        with self.assertRaises(ValueError):
            gpu.parse_lines([], top=101)
        with self.assertRaises(ValueError):
            gpu.parse_lines([marker()] * (gpu._MAX_CAPTURES + 1))

    def test_end_marker_window_in_insights_and_wrap(self):
        info = gpu.measurement_window("AutoQA.MeasureEnd stage=11 seq=4 frames=60 elapsed_us=2601345", "14.87")
        self.assertEqual(info["stage"], 11)
        self.assertAlmostEqual(info["start"], 12.268655)
        self.assertIsNone(gpu.measurement_window("FEngineLoop::Tick", 10.))
        with self.assertRaises(ValueError):
            gpu.measurement_window("AutoQA.MeasureEnd stage=11 seq=4 frames=60 elapsed_us=2601345", "nan")
        c = gpu.parse_lines([marker(frame=2**32), *table(0)])["captures"][0]
        self.assertEqual(c["frame_delta"], 0)

    def test_cli_and_oversized_startup_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "auto_qa.log"
            dst = Path(tmp) / "profile_gpu.json"
            src.write_text("\n".join(["x" * 50000, marker(), *table(unicode=True)]), encoding="utf-8")
            args = [str(src), "--output", str(dst), "--top", "1"]
            self.assertEqual(gpu.main(args), 0)
            result = json.loads(dst.read_text(encoding="utf-8"))
            self.assertEqual(result["oversize_lines"], 1)
            self.assertEqual(len(result["captures"][0]["top_exclusive"]), 1)
            src.write_text(marker())
            with redirect_stderr(io.StringIO()):
                self.assertEqual(gpu.main(args), 1)
                with self.assertRaises(SystemExit):
                    gpu.main([str(src), "--output", str(src)])
            self.assertEqual(src.read_text(), marker())


if __name__ == "__main__":
    unittest.main()
