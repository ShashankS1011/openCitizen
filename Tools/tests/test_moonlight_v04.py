import json
from pathlib import Path
import shlex
from tempfile import TemporaryDirectory
import unittest

from Tools.qa import moonlight_v04 as tile


class PlaytestTests(unittest.TestCase):
    def setUp(self):
        self.source = {"env":{"PATH":"/custom"}, "apps":[
            {"name":"SpaceGame v0.3 (World)", "cmd":str(tile.LAUNCHER)+" 1920 1080", "wait-all":True},
            {"name":"Desktop","image-path":"local.png"}]}
        self.before = json.dumps(self.source).encode()

    def test_isolated_live_launch(self):
        raw = tile.update(self.before, 1)
        data = json.loads(raw)
        self.assertEqual(data["apps"][:-1], self.source["apps"])
        self.assertEqual(data["env"], self.source["env"])
        self.assertEqual(tile.update(raw, 1), raw)
        new = json.loads(tile.update(raw, 2))
        self.assertEqual(len(new["apps"]), 3)
        argv = shlex.split(new["apps"][-1]["cmd"])
        self.assertIn("-ArdenGrassLOD=2", argv)
        self.assertIn(f"SPACEGAME_BUILD_DIR={tile.BUILD}", argv)
        self.assertIn(f"-UserDir={tile.PROFILE}", argv)
        self.assertIn("-SaveName=space_v04", argv)
        self.assertNotIn("-NoNpcs", argv)
        self.assertNotIn("-AutoQA", argv)
        self.assertFalse(new["apps"][-1]["elevated"])
        for bad in (0,3,4):
            with self.assertRaises(ValueError):
                tile.update(self.before,bad)

    def test_custom_settings_untouched(self):
        new = json.loads(tile.update(self.before, 1))
        new["apps"][-1]["audio"] = "manual"
        with self.assertRaises(ValueError):
            tile.update(json.dumps(new).encode(), 1)

    def test_verified_backup_and_concurrent_edit(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"apps.json"
            path.write_bytes(self.before)
            after = tile.update(self.before, 2)
            backup = tile.install(path, self.before, after)
            self.assertEqual(backup.read_bytes(), self.before)
            self.assertEqual(path.read_bytes(), after)
            with self.assertRaises(RuntimeError):
                tile.install(path, self.before, tile.update(self.before, 1))
            self.assertEqual(path.read_bytes(), after)
            self.assertFalse(list(path.parent.glob(".v04-*")))


if __name__ == "__main__":
    unittest.main()
