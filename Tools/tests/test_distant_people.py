"""Somebody in the distance is the same person as close up: sex, head, skin, hair and beard.

The game itself asks for thousands of people and compares each pair (SpaceMetaHuman::AuditStreetFigures, "[far-pairs]" in the log
of the faces film). Here is what can be known without it."""
import ast
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
BUILD = (ROOT/"Tools/blender/build_street_wear.py").read_text(encoding="utf8")
GAME = (ROOT/"Source/SpaceGame/Private/SpaceMetaHuman.cpp").read_text(encoding="utf8")
FIGURES = ROOT/"SourceAssets/generated/street_wear"


def value(name):
    for node in ast.parse(BUILD).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(name)


def fold(path, start):
    text = (ROOT/path).read_text(encoding="utf8")
    return re.search(re.escape(start)+r'"""(.*?)"""', text, re.S).group(1)


class DistantPeople(unittest.TestCase):
    def test_every_body_two_people_share_has_the_other_head(self):
        crowd = {m for m in re.findall(r'TEXT\("(\w+?)_Head02"\)', GAME) if not m.startswith("Heavyset")}
        self.assertEqual(crowd, set(value("TWICE")))
        # (Measured from MetaHuman heads, so they come with the private assets and not with the repository.)
        if not (ROOT/"SourceAssets/reference/tailoring").is_dir():
            self.skipTest("The private assets are not here")
        for form in value("TWICE"):
            self.assertTrue((ROOT/f"SourceAssets/reference/tailoring/{form}_Head02.npy").exists(), form)

    def test_near_and_far_crowd_fold_the_same_hair_away(self):
        self.assertEqual(fold("Tools/unreal/import_street_wear.py", "FOLD = "), fold("Tools/unreal/import_far_crowd.py", "fold = custom_node(mat, "))

    def test_the_numbers_for_beards_are_the_same_everywhere(self):
        beards, words = value("BEARDS"), fold("Tools/unreal/import_street_wear.py", "FOLD = ")
        self.assertEqual({k: v[1] for k, v in beards.items()}, {"beard": 16, "moustache": 32})
        self.assertIn("(bBeard ? 16.f : 0.f)+(bLip ? 32.f : 0.f)", GAME)
        self.assertIn("worn - 32. * lip - 16. * chin", words)
        cuts = value("CUTS")
        # A cut may lie above the two numbers of the beards, never on them, and has to leave room for the 16 that says "beard".
        self.assertFalse(set(cuts.values()) & {v[0] for v in beards.values()})
        self.assertLess(max(cuts.values()), 16)
        self.assertIn("of.x > 8.5 && of.x < 10.5 ?", words)
        self.assertIn("if (cut > 10.5 && of.x == 6. && of.y == 7.) { off = false; }", words)

        def shown(piece, worn):
            """The formula, in words that run here."""
            lip = worn >= 31.5
            chin = worn-32*lip >= 15.5
            cut = worn-32*lip-16*chin
            first, last = piece
            if 8.5 < first < 10.5:
                return chin if first == 9 else lip
            return (cut > 10.5 and piece == (6, 7)) or not (first > .5 and first != cut and last != cut)
        for cut in value("CUTS").values():
            for chin in (0, 16):
                for lip in (0, 32):
                    worn = cut+chin+lip
                    self.assertEqual([c for c in value("CUTS").values() if shown((c, c), worn)], [cut])
                    self.assertEqual((shown((9, 9), worn), shown((10, 10), worn)), (bool(chin), bool(lip)))
                    # (The hair drawn up at the back is that of the sleek cut and of the updo; the knot has it too.)
                    self.assertEqual(shown((cuts["sleek"], cuts["updo"]), worn), cut in (cuts["sleek"], cuts["updo"], cuts["knot"]))

    def test_old_figures_never_get_a_number_they_do_not_know(self):
        self.assertIn('TEXT("Bearded")', GAME)
        self.assertIn('"Bearded"', (ROOT/"Tools/unreal/import_street_wear.py").read_text(encoding="utf8"))

    def test_nobody_gets_round_the_place_that_takes_the_heavy_builds_out(self):
        # (That it holds for thousands of people is asked in the game: SpaceMetaHumanBuildTest.cpp and the audit.)
        self.assertEqual(len(re.findall(r"\bPickRole\(", GAME)), 2, "PickRole and its one caller, ResolveRole")
        way_out = GAME[GAME.index("FRoleAssets* ResolveRole("):]
        way_out = way_out[:way_out.index("\n\t}\n")]
        self.assertIn('BodyPath.Contains(TEXT("Heavyset"))', way_out)
        self.assertIn("crowd_average_%s_%s", way_out)
        for sex in ("male", "female"):
            for head in ("01", "02"):
                self.assertIn(f'TEXT("crowd_average_{sex}_{head}")', GAME)

    def test_built_figures_come_in_pairs(self):
        roles = {p.stem for p in FIGURES.glob("*.json")}
        if not roles:
            self.skipTest("The figures are on the machine that builds them")
        forms = tuple(f.lower() for f in value("TWICE"))
        for role in sorted(r for r in roles if r.endswith(forms)):
            self.assertIn(role+"_head02", roles)
            one, two = (json.loads((FIGURES/f"{r}.json").read_text(encoding="utf8")) for r in (role, role+"_head02"))
            self.assertLess(abs(one["height_cm"]-two["height_cm"]), 4., role)


if __name__ == "__main__":
    unittest.main()
