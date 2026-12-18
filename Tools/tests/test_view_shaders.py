"""Check cook-time staging in a synthetic engine tree and the editor-only opt-in."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Tools.qa import stage_view_shaders as overlay


class ViewShaderTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.engine = self.root / "Engine"
        self.project = self.root / "game"
        self.project.mkdir()
        self.dest = self.project / "Intermediate/SpaceViewShaders"
        self.source = self.engine / "Shaders/Private"
        self.file = self.source / overlay.edits.GATHER
        self.file.parent.mkdir(parents=True)
        self.neighbour = self.file.parent / "Other/Shared.ush"
        self.neighbour.parent.mkdir()
        self.neighbour.write_bytes(b"\xef\xbb\xbfshared\r\n")
        self.file.write_bytes(b"hello position\n")
        self.data = {overlay.edits.GATHER: (hashlib.sha256(self.file.read_bytes()).hexdigest(),
                                            [("position", "view")])}
        active = patch.object(overlay.edits, "world_position_edits", return_value=self.data)
        active.start()
        self.addCleanup(active.stop)

    def stage(self):
        return overlay.stage(self.engine, ["gather"], self.project)

    def test_atomic_repeatable_and_standalone(self):
        digest = self.stage()
        self.assertEqual(digest, self.stage())
        folder = self.dest / digest
        entries = (folder / "sources.txt").read_bytes()
        self.assertEqual(digest, hashlib.sha1(entries).hexdigest())
        self.assertEqual(len(entries.splitlines()), 2)
        self.assertEqual(self.file.read_bytes(), b"hello position\n")
        self.assertEqual((folder / overlay.edits.GATHER).read_bytes(), b"hello view\n")
        self.assertEqual((folder / self.neighbour.relative_to(self.source)).read_bytes(),
                         self.neighbour.read_bytes())
        for row in entries.decode().splitlines():
            before, after, name = row.split()
            self.assertEqual(before, hashlib.sha1((self.source / name).read_bytes()).hexdigest())
            self.assertEqual(after, hashlib.sha1((folder / name).read_bytes()).hexdigest())
        self.neighbour.write_bytes(b"new")
        self.assertNotEqual(self.stage(), digest)

    def test_stale_or_ambiguous_edit_leaves_no_overlay(self):
        for raw in (b"hello new version", b"not found", b"position position"):
            self.file.write_bytes(raw)
            if raw != b"hello new version":
                self.data[overlay.edits.GATHER] = (hashlib.sha256(raw).hexdigest(), [("position", "view")])
            with self.assertRaises(ValueError):
                self.stage()
            self.assertEqual(list(self.dest.iterdir()), [])

    def test_detect_tampering(self):
        folder = self.dest / self.stage()
        (folder / overlay.edits.GATHER).write_bytes(b"stray")
        with self.assertRaises(ValueError):
            self.stage()

    def test_no_engine_writes(self):
        with self.assertRaises(ValueError):
            overlay.stage(self.engine, ["gather"], self.engine / "game")
        self.assertFalse((self.engine / "game").exists())

    def test_module_only_in_editor(self):
        info = json.loads((overlay.PROJECT / "SpaceGame.uproject").read_text())
        module = next(m for m in info["Modules"] if m["Name"] == "SpaceViewShaders")
        self.assertEqual((module["Type"], module["LoadingPhase"]), ("Editor", "PostConfigInit"))
        self.assertNotIn("SpaceViewShaders", (overlay.PROJECT / "Source/SpaceGame.Target.cs").read_text())
        self.assertIn("SpaceViewShaders", (overlay.PROJECT / "Source/SpaceGameEditor.Target.cs").read_text())
        self.assertNotIn("SpaceViewShaders", (overlay.PROJECT / "Source/SpaceGame/SpaceGame.Build.cs").read_text())


if __name__ == "__main__":
    unittest.main()
