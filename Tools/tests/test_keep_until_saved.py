"""The old asset must survive an import that fails, one that is never saved and a script that dies."""
import tempfile
import unittest
from pathlib import Path

from Tools.unreal import keep_until_saved as ks

NAME = "/Game/Art/SM_wall"


class KeepUntilSaved(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.content, self.aside = Path(self.folder.name) / "Content", Path(self.folder.name) / "Kept"
        self.stem = self.content / "Art/SM_wall"
        self.stem.parent.mkdir(parents=True)
        for ending in (".uasset", ".ubulk"):
            self.file(ending).write_bytes(b"old" + ending.encode())
        ks._open.clear()
        ks._recovered.clear()

    def file(self, ending):
        return self.stem.with_name("SM_wall" + ending)

    def take(self):
        return ks.take(NAME, self.content, self.aside)

    def delete(self):
        for ending in ks.ENDINGS:
            self.file(ending).unlink(missing_ok=True)

    def assert_old(self):
        self.assertEqual(self.file(".uasset").read_bytes(), b"old.uasset")
        self.assertEqual(self.file(".ubulk").read_bytes(), b"old.ubulk")
        self.assertFalse(self.file(".uexp").exists())

    def copies(self):
        return [p for p in self.aside.rglob("*") if p.is_file()]

    def test_failed_import(self):
        kept = self.take()
        self.delete()
        self.file(".uexp").write_bytes(b"half")
        kept.put_back("test")
        self.assert_old()
        self.assertEqual(self.copies(), [])

    def test_never_saved(self):
        self.take()
        self.delete()
        self.assertEqual(ks.settle_all(), [NAME])
        self.assert_old()

    def test_saved(self):
        kept = self.take()
        self.delete()
        self.assertEqual(len(self.copies()), 2)
        self.file(".uasset").write_bytes(b"new")
        self.assertTrue(kept.settle())
        self.assertEqual(self.file(".uasset").read_bytes(), b"new")
        self.assertFalse(self.file(".ubulk").exists())
        self.assertEqual(self.copies(), [])

    def test_only_the_raw_import_was_written(self):
        kept = self.take()
        self.delete()
        self.file(".uasset").write_bytes(b"raw")
        kept.imported()
        self.assertFalse(kept.settle())
        self.assert_old()

    def test_editor_died_after_the_raw_import(self):
        kept = self.take()
        self.delete()
        self.file(".uasset").write_bytes(b"raw")
        kept.imported()
        ks._open.clear()
        ks._recovered.clear()
        ks.take("/Game/Art/SM_other", self.content, self.aside)
        self.assert_old()
        self.assertEqual(self.copies(), [])

    def test_editor_died(self):
        self.take()
        self.delete()
        ks._open.clear()
        ks._recovered.clear()
        ks.take("/Game/Art/SM_other", self.content, self.aside)
        self.assert_old()

    def test_nothing_there_before(self):
        self.delete()
        kept = self.take()
        self.file(".uasset").write_bytes(b"half")
        kept.put_back("test")
        self.assertFalse(self.file(".uasset").exists())

    def test_twice_in_one_script(self):
        self.take()
        self.delete()
        self.file(".uasset").write_bytes(b"second")
        self.take()
        self.delete()
        ks.settle_all()
        self.assertEqual(self.file(".uasset").read_bytes(), b"second")


if __name__ == "__main__":
    unittest.main()
