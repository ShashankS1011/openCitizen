"""A before-and-after comparison cannot silently change pose or camera chapter."""

import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase

from Tools.qa import meridian_gallery as gallery


class Aligned(TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.view = [564, 61, 0.0, 1.0, 2.0, 4.0, 5.0, 6.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 77, 0.41]
        self.current = self.run_data("current", 4, self.view)
        self.before = self.run_data("earlier", 3, self.view)

    def run_data(self, name, chapter, view):
        work = self.root / name
        folder = work / "captures"
        folder.mkdir(parents=True)
        (work / "architecture").mkdir()
        pose = [view[0] + (chapter - 1) * 1000, *view[1:]]
        d = json.dumps(dict(name=name, survey=[pose])).encode()
        (work / "architecture/meridian_next_quarters_v1.json").write_bytes(d)
        (work / "route").write_text(f"game -QuarterDistrict={chapter}")
        notes = [dict(id=view[0], bid=61, subject="Seat", district=chapter)]
        (work / "views.json").write_text(json.dumps(notes))
        image = folder / "street.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(8) + struct.pack(">II", 1920, 1080))
        row = dict(
            id=view[0],
            file=image.name,
            suite="district_blocks",
            skipped=False,
            frames=30,
            note=f"layout={hashlib.sha1(d).hexdigest()} plot=61 quarter_ok=1 level=3 nulls=0 mismatch=0",
            fps=23.4,
            gpu_ms=40.0,
            draws=1000,
            p95_frame_ms=46.0,
        )
        (folder / "auto_qa_metrics.json").write_text(json.dumps(dict(views=[row])))
        return work

    def publish(self, before):
        return gallery.chapter(
            self.current,
            self.current / "captures",
            before / "captures",
            4,
            [564],
            "Works",
            self.root / "guide",
            [],
            compare=("Before", "After"),
            before_work=before,
            before_district=3,
        )

    def test_same_pose_after_renumbering(self):
        (entry,) = self.publish(self.before)
        self.assertNotEqual(entry["build"], entry["controlBuild"])
        self.assertTrue((self.root / "guide" / entry["before"]).is_file())

    def test_reject_shifted_camera_lens_and_floor(self):
        for index in (1, 2, 4, 5, 7, 9, 13, 14, 15):
            with self.subTest(index=index):
                pose = list(self.view)
                pose[index] += 0.01
                earlier = self.run_data("shift" + str(index), 3, pose)
                with self.assertRaisesRegex(ValueError, "camera changed"):
                    self.publish(earlier)
        self.assertFalse((self.root / "guide").exists())

    def test_reject_wrong_chapter_and_old_digest(self):
        launch = self.before / "route"
        launch.write_text("game -QuarterDistrict=4")
        with self.assertRaisesRegex(ValueError, "District"):
            self.publish(self.before)
        launch.write_text("game -QuarterDistrict=3")
        layout = self.before / "architecture/meridian_next_quarters_v1.json"
        layout.write_text(layout.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "verified"):
            self.publish(self.before)
