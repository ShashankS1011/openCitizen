"""Checks the two ends of a measured terrain survey, including old captures."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from Tools.qa import field_report


class FieldReadyTests(unittest.TestCase):
    def report(self, start=1, retiring="retiring=0", end=1):
        sample = f"""[auto-qa] STREAM #385 elapsed=5.2 settled={start}
[auto-qa] COVER #385 trees=56439 {retiring} records=0 grouped=0 clumps=0 field=0.0 treeline=5699.7
[auto-qa] RIDGE #385 summit_view=1 above=345.00m patches=372 settled={end}
[auto-qa] VIEW #385 385_arden_valley_approach: 16.2 fps (avg 61.8 / p95 63.9 / p99 64.8 / max 65.0 ms) | g=3.2 r=61.8 gpu=61.4"""
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()) as output:
            log = Path(directory) / "field.runlog"
            log.write_text(sample)
            field_report.summarize([str(log)], require_equal_trees=True)
            return output.getvalue()

    def test_reject_stale_cells(self):
        with self.assertRaisesRegex(ValueError, "Unfinished cover transition"):
            self.report(retiring="retiring=33")

    def test_late_finish_does_not_repair_early_sample(self):
        with self.assertRaisesRegex(ValueError, "Unfinished cover transition"):
            self.report(start=0)

    def test_finish_still_required(self):
        with self.assertRaisesRegex(ValueError, "Unsettled"):
            self.report(end=0)

    def test_ready_and_pre_telemetry_captures(self):
        self.assertIn("56439", self.report())
        self.assertIn("56439", self.report(retiring=""))
