"""The lit windows of the orbital stations: whole pieces, nothing of the old hull lost, every pane in front of a wall and in no other part."""
import unittest

import numpy as np

from Tools.assets import station_windows as made


@unittest.skipUnless((made.KIT/"lived_in/windows.json").exists(), "the station pieces are not here")
class StationWindows(unittest.TestCase):
    def test_the_old_hull_is_still_there(self):
        for name in made.LIVED:
            old, new = (made.Piece(folder/f"orb6_mega_{name}.glb") for folder in (made.KIT, made.KIT/"lived_in"))
            for slot in old.parts:
                before, after = old.triangles(slot), new.triangles(slot)
                self.assertTrue(np.array_equal(before, after[:len(before)]), f"{name} {slot}")

    def test_the_pieces_keep_their_size(self):
        for name in made.LIVED:
            boxes = []
            for folder in (made.KIT, made.KIT/"lived_in"):
                piece = made.Piece(folder/f"orb6_mega_{name}.glb")
                points = np.vstack([piece.triangles(s).reshape(-1, 3) for s in piece.parts])
                boxes.append((points.min(0), points.max(0)))
            self.assertLess(abs(np.array(boxes[0])-np.array(boxes[1])).max(), .3, name)

    def test_windows_look_outward_and_nothing_stands_before_them(self):
        for name in made.LIVED:
            old, new = (made.Piece(folder/f"orb6_mega_{name}.glb") for folder in (made.KIT, made.KIT/"lived_in"))
            panes = new.triangles(made.LIT)[len(old.triangles(made.LIT)) if made.LIT in old.parts else 0:][::2]
            way = np.cross(panes[:, 1]-panes[:, 0], panes[:, 2]-panes[:, 0])
            way /= np.linalg.norm(way, axis=1)[:, None]
            hull = np.vstack([old.triangles(s) for s in old.parts])
            self.assertGreater(len(panes), 4, name)
            self.assertFalse(made.covered(panes.mean(1), way, hull, 2.5).any(), name)
            self.assertTrue(made.covered(panes.mean(1), -way, hull, .2).all(), f"{name}: a window without a wall behind it")


if __name__ == "__main__":
    unittest.main()
