"""Validate face transfers against real packages, including Linux case."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest

from Tools.unreal.fit_population_grooms import ROOT, fits
from Tools.unreal import import_hair_styles as crowns

MANIFESTS = Path(__file__).resolve().parents[2]/"Content"/"MetaHumans"


class TestResidentFits(unittest.TestCase):
    def test_runtime_object_names(self):
        paths = set()
        for path, face, groom, origin, _ in fits(MANIFESTS):
            face_id = face.split(".")[-1].removeprefix("SKM_MHC_").removesuffix("_FaceMesh")
            source = groom.split("/Grooms/")[0].split("/")[-1].removeprefix("MHC_")
            self.assertEqual(path, f"{ROOT}/GB_{face_id}_{source}_{groom.split('.')[-1]}")
            self.assertIn(f"/MHC_{source}/", origin)
            self.assertNotIn(path.casefold(), paths)
            paths.add(path.casefold())
        self.assertGreater(len(paths), 300)

    def test_more_styles(self):
        source = (MANIFESTS.parents[1]/"Source/SpaceGame/Private/SpaceMetaHuman.cpp").read_text()
        block = source[source.index("MoreCrowns(const bool"):source.index("bFemale ? Women : Men")]
        men, women = block.split("Women = Make(")
        self.assertEqual(tuple(re.findall(r'TEXT\("(Hair_\w+)"\)', men)), crowns.MEN)
        self.assertEqual(tuple(re.findall(r'TEXT\("(Hair_\w+)"\)', women)), crowns.WOMEN)
        heads = list(crowns.heads(MANIFESTS))
        self.assertEqual(len({h[0] for h in heads}), len(heads))
        self.assertGreater(len(heads), 12)

    def test_selection_by_head_and_style(self):
        manifest = json.loads((MANIFESTS/"crowd_sample_manifest.json").read_bytes())
        planned = Counter(row[1] for row in fits(MANIFESTS, "brows"))
        for head in manifest["characters"]:
            self.assertGreaterEqual(planned[head["face"]], 8)
            names = [head["folder"].casefold()]
            hair = list(fits(MANIFESTS, "hair", names))
            self.assertGreaterEqual(len(hair), 3)
            for _, target, groom, _, _ in hair:
                self.assertEqual(target, head["face"])
                self.assertNotRegex(groom, "UpdoBraids|Cornrows|PulledBack")
            beards = list(fits(MANIFESTS, "beard", names))
            self.assertEqual(bool(beards), head["gender"]=="male")
        for merchant in ("trader", "merchant"):
            self.assertEqual({row[4] for row in fits(MANIFESTS, heads=[merchant])}, {"hair"})

