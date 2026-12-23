"""The room fittings without words: the same boards, no text, and the game asks for each of them."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/unreal"))

from Tools.sites.city_gen_v2.kharis_craft import craft
from Tools.sites.city_gen_v2.kharis_craft.build import KIT, pieces
from Tools.sites.city_gen_v2.kharis_quiet import rooms
import import_kharis_quiet_rooms as installer


class QuietRooms(unittest.TestCase):
    def test_kit(self):
        old = {p["id"]: p for p in json.loads((KIT / "kharis_craft_manifest.json").read_text())["parts"]}
        for p in installer.validate():
            self.assertEqual(p["materials"], old["kh01_" + p["id"].rsplit("_", 1)[1]]["materials"])

    def test_no_word_is_left_out(self):
        found = set()
        real, name = craft.Part.text, ""

        def note(part, words, *rest):
            found.add((name, words))
        craft.Part.text = note
        try:
            for name, make in pieces():
                make(craft.piece())
        finally:
            craft.Part.text = real
        # The door plaques keep their names for now; the date stall has its twin in kharis_quiet.
        found = {(n, w) for n, w in found if not n.startswith("plate_") and n != "scales"}
        self.assertEqual({n for n, _ in found}, set(rooms.NAMES))
        self.assertEqual({w for _, w in found}, set(rooms.PICTURES))

    def test_the_game_asks_for_them(self):
        code = (ROOT / "Source/SpaceGame/Private/SpaceMedinaCraft.cpp").read_text()
        names = re.search(r"static void Quieten.*?\{(TEXT.*?)\}\)", code, re.S)[1]
        self.assertEqual(set(re.findall(r'TEXT\("(\w+)"\)', names)), set(rooms.NAMES))


if __name__ == "__main__":
    unittest.main()
