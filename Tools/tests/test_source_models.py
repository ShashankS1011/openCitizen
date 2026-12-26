"""A test skips only when what it names was never built."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from Tools.tests.source_models import needs_models


class SourceModels(unittest.TestCase):
    def outcome(self, *names):
        with TemporaryDirectory() as d:
            (Path(d)/"loc_kit/streets").mkdir(parents=True)

            class Case(unittest.TestCase):
                @needs_models(*names, root=Path(d))
                def test_it(self):
                    (Path(d)/"loc_kit/streets/kerb.glb").read_bytes()

            result = unittest.TestResult()
            unittest.defaultTestLoader.loadTestsFromTestCase(Case).run(result)
        return result

    def test_never_built_is_skipped_by_name(self):
        result = self.outcome("loc_kit/harbour")
        self.assertEqual((len(result.skipped), len(result.errors)), (1, 0))
        self.assertIn("loc_kit/harbour", result.skipped[0][1])

    def test_one_missing_file_of_a_built_kit_is_a_fault(self):
        result = self.outcome("loc_kit/streets")
        self.assertEqual((len(result.skipped), len(result.errors)), (0, 1))

    def test_one_of_two(self):
        self.assertEqual(len(self.outcome("loc_kit/streets", "loc_kit/harbour").skipped), 1)


if __name__ == "__main__":
    unittest.main()
