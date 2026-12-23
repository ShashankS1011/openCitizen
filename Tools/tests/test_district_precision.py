"""Staged geometry can only narrow a measured box when the export matches."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from Tools.sites.city_gen_v2.districts import habitat
from Tools.sites.city_gen_v2.quarters import _envelope_geometry, envelopes, renewal


class PhysicalSections(unittest.TestCase):
    def test_staged_pier_collision_follows_the_selected_pair(self):
        import numpy as np
        import shapely as s
        from Tools.sites.city_gen_v2.quarters import existing, survey, terrain

        host = "th01_pier"
        rows = [(host, [0, 0, 100., 40., 8., 0.])]
        with TemporaryDirectory() as tmp:
            old, new = Path(tmp) / "old", Path(tmp) / "stage"
            old.mkdir()
            folder = new / "tern_house"
            folder.mkdir(parents=True)
            for kit in old, folder:
                for suffix in (".glb", "_c.glb"):
                    (kit / (host + suffix)).touch()
            override = terrain.paired(rows, survey.files(old, new))
            self.assertEqual(override, {host: folder / (host + "_c.glb")})
            with patch.object(existing, "meshes", return_value=[np.array([
                    [[0., 0., 3.], [1., 0., 3.], [0., 1., 3.]]])]) as read:
                index = _envelope_geometry.Chunks(rows, overrides=override)
                found = index.faces(s.box(99., 39., 102., 42.))
                read.assert_called_once_with(override[host])
                np.testing.assert_array_equal(found[0, 0], [100., 40., 11.])
            override[host].unlink()
            with self.assertRaisesRegex(ValueError, "Mixed ground"):
                terrain.paired(rows, survey.files(old, new))

    def test_physical_bands_follow_selected_precision(self):
        for flag in (False, True):
            with self.subTest(precise=flag):
                layers = Mock(return_value={})
                site = SimpleNamespace(z=5., atlas=SimpleNamespace(precise=flag),
                                       _window=SimpleNamespace(layers=layers), local=lambda shape: shape)
                self.assertTrue(envelopes.Block._fixed(site, .15, 2.31).is_empty)
                layers.assert_called_once_with(5.15, 5. + 2.31, precise=flag, physical=True)

    def test_last_override_must_match_the_original_digest(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            old, new = root / "old", root / "current"
            (old / "kit").mkdir(parents=True)
            new.mkdir()
            file = old / "kit" / "blade.glb"
            file.write_bytes(b"installed")
            (new / file.name).write_bytes(b"unmeasured")
            original = dict(path="unused", sha256=hashlib.sha256(file.read_bytes()).hexdigest())
            catalogue = root / "inventory.json"
            catalogue.write_text(json.dumps(dict(blade=original)))
            with patch.object(renewal, "CATALOGUE", catalogue):
                first = habitat.measured_catalogue((new, old))["blade"]
                last = habitat.measured_catalogue((old, new))["blade"]
                self.assertEqual(_envelope_geometry.checked(first), file)
                self.assertIsNone(_envelope_geometry.checked(last))
                self.assertEqual(habitat.measured_catalogue()["blade"], original)
                with self.assertRaises(FileNotFoundError):
                    habitat.measured_catalogue((root / "missing",))
