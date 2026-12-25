"""People who got up off the belly were turned end for end in one frame, and body_check did not see it: it left people on the ground out."""
import pathlib, shutil, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURES = pathlib.Path(__file__).resolve().parent / 'fixtures'


def check(name):
    return subprocess.run([sys.executable, str(ROOT / 'Tools/qa/body/body_check.py'), str(FIXTURES / name), '--only', 'flipped'], capture_output=True, text=True, cwd=ROOT)


@unittest.skipUnless(shutil.which('clang++'), 'body_check is built with clang++')
class Flipped(unittest.TestCase):
    def test_turned_end_for_end_on_the_ground(self):
        found = check('bodytape_flipped.bin')  # (half a second of the round of 24 December that had it)
        self.assertEqual(found.returncode, 1, found.stdout + found.stderr)
        self.assertIn('person 93242', found.stdout)
        self.assertIn('(1 flipped)', found.stdout)

    def test_the_same_person_only_lying_there(self):
        found = check('bodytape_lying.bin')
        self.assertEqual(found.returncode, 0, found.stdout + found.stderr)
        self.assertNotIn('flipped)', found.stdout)


if __name__ == '__main__':
    unittest.main()
