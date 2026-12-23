"""Sitting down at a table from the aisle: the turn on the stool, checked frame by frame."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CODE = r"""
#include <cstdio>
#include "SpaceBenchFeet.h"
using namespace SpaceBench;
int main()
{
	for (double Scale : {.94,1.,1.07}) for (double Turned : {-106.,-90.,-74.,74.,90.,106.}) for (int Way=0; Way<2; ++Way)
	{
		FState M;
		const FMark Stand{100.,0.,0.,0.};
		const bool Ok=Way ? M.Settle(Stand,Scale,Turned) : M.Enter({104.,3.,0.,176.},Stand,Scale,true);
		if (!Way) { M.Turned=Turned; }
		printf("run %d %g %g %d\n",Ok,Scale,Turned,Way);
		for (int I=0; I<900 && !M.Done(); ++I)
		{
			auto P=M.Sample(); P.Feet=Footsteps(M,P);
			const auto At=[&](const FSole& F) { auto G=FState::Rotate({F.Fwd*Scale,F.Side*Scale},P.Root.Yaw); return FSole{G.Fwd+P.Root.Fwd,G.Side+P.Root.Side,F.Height}; };
			const auto L=At(P.Feet.Left), R=At(P.Feet.Right);
			printf("%d %.3f %.3f %.3f %d %.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f\n",int(M.Mode),P.Root.Fwd,P.Root.Side,P.Root.Yaw,P.Feet.Active,
				L.Fwd,L.Side,L.Height,R.Fwd,R.Side,R.Height,P.Feet.Left.Yaw,P.Feet.Right.Yaw,P.Contact);
			M.Tick(1./60.,I>400);
		}
	}
}
"""


@unittest.skipUnless(shutil.which("clang++"), "needs clang++")
class StoolSwivel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            source = pathlib.Path(folder) / "swivel.cpp"
            source.write_text(CODE)
            subprocess.run(["clang++", "-std=c++20", "-Wall", "-Wextra", "-Werror", f"-I{ROOT}/Source/SpaceGame/Public",
                            f"-I{ROOT}/Source/SpaceGame/Private", str(source), "-o", f"{folder}/swivel"], check=True)
            out = subprocess.run([f"{folder}/swivel"], check=True, capture_output=True, text=True).stdout
        cls.runs = []
        for line in out.splitlines():
            parts = line.split()
            if parts[0] == "run":
                cls.runs.append((parts[1:], []))
            else:
                cls.runs[-1][1].append([float(p) for p in parts])

    def test_every_run_sits_faces_the_table_and_leaves_by_the_aisle(self):
        self.assertEqual(len(self.runs), 36)
        for (ok, _, turned, _), rows in self.runs:
            self.assertEqual(ok, "1")
            seated = [r for r in rows if r[0] == 3]
            self.assertTrue(seated)
            for r in seated:
                self.assertLess(abs(r[1]) + abs(r[2]) + abs(r[3]), 1e-6)
            self.assertAlmostEqual(rows[-1][3], float(turned), delta=1.0)

    def test_nothing_jumps(self):
        for head, rows in self.runs:
            for a, b in zip(rows, rows[1:]):
                self.assertLess(abs(b[1] - a[1]) + abs(b[2] - a[2]), 5.5, (head, a, b))
                self.assertLess(abs(b[3] - a[3]), 4.6, (head, a, b))
                self.assertTrue(a[4] and b[4], (head, a))
                for f in (5, 8):
                    self.assertLess(((b[f] - a[f]) ** 2 + (b[f + 1] - a[f + 1]) ** 2) ** .5, 9.5, (head, a, b))
                    # Walking up and stepping off keep the quicker steps the benches use.
                    self.assertLess(abs(b[f + 2] - a[f + 2]), 4.5 if a[0] in (1, 5) else 1.5, (head, a, b))

    def test_boots_stay_put_and_take_turns(self):
        for head, rows in self.runs:
            for a, b in zip(rows, rows[1:]):
                if a[0] not in (2, 4) or b[0] != a[0]:
                    continue
                moving = [((b[f] - a[f]) ** 2 + (b[f + 1] - a[f + 1]) ** 2) ** .5 > .05 for f in (5, 8)]
                self.assertFalse(all(moving), (head, a))
                for f, moves in zip((5, 8), moving):
                    if not moves:
                        self.assertLess(a[f + 2], 2.5, (head, a))  # it lifts a little before it travels
                self.assertLess(max(abs(a[11]), abs(a[12])), 32.01)
                self.assertGreater(((a[5] - a[8]) ** 2 + (a[6] - a[9]) ** 2) ** .5, 17., (head, a))


if __name__ == "__main__":
    unittest.main()
