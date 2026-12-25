"""The build reads the cloud patch's number out of the file the patch writes. Both sides are held together here: on 24 Dec 2026 the patch
wrote a second line, the build read that line's last word and refused every build."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = (ROOT / "Source/SpaceGame/SpaceGame.Build.cs").read_text()


class CloudPatchSign(unittest.TestCase):
    def setUp(self):
        found = re.search(r'File\.ReadAllText\(Sign\), @"([^"]+)"\)', RULES)
        self.assertIsNotNone(found, "the build no longer looks for the number by its name")
        self.pattern = found.group(1)

    def number(self, text):
        found = re.search(self.pattern, text)
        return int(found.group(1)) if found else 1

    def test_reads_both_forms(self):
        first = "// Written by patch_cloud_steps.py of Space game.\n#define SPACE_GAME_CLOUDS 4\n"
        self.assertEqual(self.number(first), 4)
        self.assertEqual(self.number(first + '#define SPACE_GAME_CLOUDS_TEXT "311bd0d0a6"\n'), 4)
        self.assertEqual(self.number('#define SPACE_GAME_CLOUDS_TEXT "7"\n#define SPACE_GAME_CLOUDS 3\n'), 3)

    def test_the_patch_writes_what_the_build_reads(self):
        patch = ROOT / "Tools/engine/patch_cloud_steps.py"
        if not patch.exists():
            self.skipTest("the engine patches come with the private assets")
        text = patch.read_text()
        number = int(re.search(r"^NUMBER\s*=\s*(\d+)", text, re.M).group(1))
        line = re.search(r"return f'(// Written by[^']+)'", text).group(1)
        line = line.replace("\\n", "\n").replace("{NUMBER}", str(number)).replace("{TEXT}", "311bd0d0a6")
        self.assertEqual(self.number(line), number)
        oldest, newest = (int(re.search(rf"const int {n} = (\d+)", RULES).group(1)) for n in ("OldestCloudPatch", "CloudPatch"))
        self.assertTrue(oldest <= number <= newest)


if __name__ == "__main__":
    unittest.main()
