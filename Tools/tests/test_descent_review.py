"""The descent player must follow the recorded flight, including skipped instants."""
import os
from pathlib import Path
import unittest
from Tools.qa import descent_review as player


class DescentTests(unittest.TestCase):
    def setUp(self):
        self.data = [
            (0, 0., 1051.751), (1, .52, 1000), (2, 11., 400), (3, 13.82, 225),
            (4, 14., 158), (5, 16., 100), (6, 20., 46), (7, 22., 20),
            (8, 29.3, 7.5), (9, 35.98, 7.5)]
        self.meta = dict(timing="native", frames=10, readbacks=10, duration=35.98)

    def run_track(self, data, meta):
        rows = [f"[meadow-film] frame={i} t={t} at=0,0,1 fov=88.0 height={h}" for i,t,h in data]
        return player.track("\n".join(rows), meta)

    def test_native_semantic_height_and_first_hover(self):
        track, chapters = self.run_track(self.data, self.meta)
        self.assertEqual(chapters, list(range(1,9)))
        self.assertEqual(track[chapters[-1]], [29.3,7.5])
        self.assertEqual(track[3], [13.82,225])

    def test_game_rate_counts_frames_between_readbacks_including_wrap(self):
        seconds=[(i*.05,100.) for i in range(61)]
        def rows(index):
            return "\n".join(f"[date][{n:3}]LogAutoQA: [meadow-film] frame={i} t={seconds[i][0]:.6f}"
                             for i,n in enumerate(index))
        ticks=[(989+2*i)%1000 for i in range(len(seconds))]
        self.assertEqual(player.rates(rows(ticks),seconds,200),[40.]*61)
        for bad in (ticks[:-1],ticks[:10]+ticks[9:10]+ticks[11:],list(reversed(ticks))):
            with self.assertRaises(ValueError):
                player.rates(rows(bad),seconds,200)
        with self.assertRaises(ValueError):
            player.rates(rows(ticks),seconds,90)

    def test_field_counts_follow_commits_and_reject_inconsistent_modes(self):
        def census(groups,roots,tufts,cards):
            return (f"[field-pages] mode=2 commit=5 pages=4 add=1 remove=2 groups={groups} "
                    f"roots={roots} tufts={tufts} cards={cards} uploaded=5 fieldLast=61m publish=1.27ms")
        def pose(i):
            return f"[meadow-film] frame={i} t={i/20} at=0,0,1 fov=88.0 height=100."
        text="\n".join([census(0,0,0,0),pose(0),census(8,2,71,22),census(9,3,80,23),pose(1),pose(2)])
        self.assertEqual(player.residency(text,"2",3),[[0,0,0,0,0.],[9,3,80,23,2.54],[9,3,80,23,0.]])
        for s in (text.replace("mode=2","mode=1"),text.replace("tufts=71","tufts=1"),
                  text.replace("frame=1","frame=2"),text[text.index("[meadow-film]"):]):
            with self.assertRaises(ValueError):
                player.residency(s,"2",3)

    def test_nonmonotone_mixed_and_retimed_flights_rejected(self):
        for data in (self.data[:-1], [self.data[0]]+self.data, self.data*2,
                     self.data[:2]+[(2,.30,400)]+self.data[3:],
                     [(0,0.,900.)]+self.data[1:]):
            with self.assertRaises(ValueError):
                self.run_track(data, self.meta)
        for changed in (dict(duration=36.), dict(readbacks=11), dict(timing="constant")):
            with self.assertRaises(ValueError):
                self.run_track(self.data, self.meta | changed)

    @unittest.skipUnless(os.environ.get("SPACE_GPU_TRACE_ROOT"),"Requires a recorded flight")
    def test_glide27_recording(self):
        root = Path(os.environ["SPACE_GPU_TRACE_ROOT"])
        if not (root/"glide04_27/raw/clips/392.mp4").exists():
            self.skipTest("Build 27 video unavailable")
        result = player.manifest(root, "glide04_27")
        self.assertEqual(len(result["frames"]), 769)
        self.assertEqual(result["chapters"][4], 404)
        self.assertEqual(result["frames"][-1][1], 7.5)
        self.assertAlmostEqual(result["fps"], 21.2, delta=.1)


if __name__ == "__main__":
    unittest.main()
