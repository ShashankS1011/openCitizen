"""Where people look who walk or stand in our captured clips: worked out from the clips and from what the game lifts their heads by (SpaceWalks::LiftOf)."""
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIPS = ROOT/"SourceAssets/captured/100style/walks.json"
SPINE = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]


def times(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz)


def nose_up(q):
    """The nose is the head bone's own Y: how far it points over the horizon, degrees."""
    x, y, z, w = q
    n = math.sqrt(x*x+y*y+z*z+w*w)
    return math.degrees(math.asin(max(-1., min(1., 2.*(y*z+x*w)/(n*n)))))


def looks(clip, lift=0.):
    """The middle of a clip. The game turns the neck about the body's own left-right line, .57 of it at its foot and the rest half-way up."""
    turns, out = clip["turns"], []
    for f in range(0, len(turns["head"]), 4):
        now = (0., 0., 0., 1.)
        for bone in SPINE:
            now = times(now, turns[bone][f])
            if share := {"neck_01": .57, "neck_02": .43}.get(bone):
                a = .5*math.radians(lift)*share
                now = times((math.sin(a), 0., 0., math.cos(a)), now)
        out.append(nose_up(now))
    return sorted(out)[len(out)//2]


@unittest.skipUnless(CLIPS.is_file(), "SourceAssets/captured/100style/walks.json is neither in the repository nor in the asset download")
class WalkHeads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clips = json.loads(CLIPS.read_text())
        header = (ROOT/"Source/SpaceGame/Private/SpaceWalks.h").read_text()
        source = (ROOT/"Source/SpaceGame/Private/SpaceWalks.cpp").read_text()
        usual = float(re.search(r"double Low = ([\d.]+);", header).group(1))
        cls.low, cls.most = {}, {}
        for row in re.findall(r"^\s*\{TEXT\(\"MH_Walk_.*$", source, re.M):
            walk, *stand = re.findall(r'"(MH_\w+)"', row)
            own = re.search(r'Loop"\), ([\d.]+), ([\d.]+)\}', row)
            for name in [walk, *stand]:
                cls.most[name], cls.low[name] = (float(own.group(1)), float(own.group(2))) if own else (1., usual)

    def test_every_clip_is_lifted(self):
        self.assertEqual(set(self.low), set(self.clips))

    def test_nobody_looks_at_the_ground_or_over_heads(self):
        for name, clip in self.clips.items():
            with self.subTest(name):
                # (What does not show of a clip is the ordinary walk, which looks 6 degrees down.)
                shown = self.most[name]*looks(clip, self.low[name])-6.*(1.-self.most[name])
                self.assertGreater(shown, -16.)
                self.assertLess(shown, 5.)

    def test_the_far_crowd_lifts_them_as_the_full_bodies_do(self):
        """Or the head jumps when somebody comes near enough to get their full body."""
        near = (ROOT/"Source/SpaceGame/Private/SpaceAnimInstance.cpp").read_text()
        far = (ROOT/"Source/SpaceGame/Private/SpaceWalks.cpp").read_text()
        lift = near[near.index("void LiftHead("):]
        lift = lift[:lift.index("\n\t}")]
        self.assertIn('Neck[] = {TEXT("neck_01"), TEXT("neck_02")}', lift)
        self.assertIn("Shares[] = {.57f, .43f}", lift)
        self.assertRegex(far, r'TEXT\("neck_01"\), \.57f\}.*TEXT\("neck_02"\), \.43f\}')
        self.assertIn("SpaceWalks::Lift(Pose, Clip.Loop.Get())", (ROOT/"Source/SpaceGame/Private/SpaceFarCrowd.cpp").read_text())

    def test_the_clips_themselves_still_hang(self):
        """Whoever mends the clips has to take the lift out."""
        self.assertLess(looks(self.clips["MH_Walk_Plain_Loop_F"]), -15.)


if __name__ == "__main__":
    unittest.main()
