import json
from pathlib import Path
import shlex
from tempfile import TemporaryDirectory
import unittest
from Tools.aws_workstation import preview_tiles as preview


class PreviewCampaigns(unittest.TestCase):
    def test_isolation(self):
        slots = set()
        ports = set()
        for tile in preview.tiles():
            args = shlex.split(tile["cmd"])
            self.assertIn(f"SPACEGAME_BUILD_DIR={preview.ARCHIVE}", args)
            self.assertIn("-MeridianNext", args)
            self.assertIn("-MeridianStreetcars", args)
            self.assertIn("-MeridianArcades", args)
            self.assertIn("-MeridianStreets", args)
            self.assertNotIn("-HighportGarden", args)
            self.assertIn("-StarlingPost", args)
            self.assertIn("-rdgasynccompute=0", args)
            self.assertNotIn("-NewGame", args)
            self.assertNotIn("-NoNpcs", args)
            slots.update(a.partition("=")[2] for a in args if a.startswith("-SaveName="))
            ports.update(a.partition("=")[2] for a in args if a.startswith("-StartPort="))
        self.assertEqual(slots, {"next", "karris", "valehaven", "highport"})
        self.assertEqual(ports, {"Meridian", "MosKarris", "Highport"})

    def test_install_is_additive(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"apps.json"
            original = '{"env":{"PATH":"abc"},"apps":[{"name":"Existing game","cmd":"existing game"}]}\n'
            path.write_text(original)
            self.assertEqual(4, len(preview.install(path, False)))
            self.assertEqual(path.read_text(), original)
            self.assertEqual(4, len(preview.install(path, True)))
            self.assertEqual(path.with_name("apps.before-spacegame-v04.json").read_text(), original)
            updated = json.loads(path.read_text())
            self.assertEqual(updated["apps"][0], json.loads(original)["apps"][0])
            self.assertEqual(updated["env"], json.loads(original)["env"])
            self.assertEqual(preview.install(path, True), [])
            updated["apps"][-1]["cmd"] = "changed by player"
            path.write_text(json.dumps(updated))
            with self.assertRaises(ValueError):
                preview.install(path, True)
            self.assertEqual(json.loads(path.read_text()), updated)
