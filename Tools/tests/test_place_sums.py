"""Places fitted to one exact version of another file: the sum they hold has to be that file's sum today.

The game leaves such a place out when the sums differ (SpacePlaceSum.h). Whoever changes the other file has to make
the place again, so this looks at every sum in Content and at every sum written into the C++.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[2]
PLACES=ROOT/"Content/Places"
ROOMS=PLACES/"CityInteriors"
SOURCE=ROOT/"Source"
SUM=re.compile(r"[0-9a-fA-F]{40}")
# The rooms the game finds for a site (FSpaceCityInteriorManifest::ResolveSidecarPath).
MANIFEST={"meridian_next_v2":"meridian_next_v2_interior_manifest_v2.json",
          "mos_karran_v2":"mos_karran_medina_v1_interior_manifest_v2.json"}
# Lists of downloads or pictures. The game never compares these.
NOT_COMPARED={"staged_fab_manifest.json"}
# The only C++ that may work out a sum by itself. Everything else goes through SpacePlaceSum.h, which reports a difference.
OWN_REPORT={"SpacePlaceSum.h","SpaceWardStreets.cpp","SpaceMeridianQuarters.cpp","SpaceViewShaders.cpp"}


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def sums(value,trail=()):
    """Every field that is, or is named like, a SHA-1."""
    if isinstance(value,dict):
        for key,item in value.items():
            if isinstance(item,str) and (key.endswith("sha1") or SUM.fullmatch(item)):
                yield (*trail,key),item,value
            else:
                yield from sums(item,(*trail,key))
    elif isinstance(value,list):
        for item in value:
            if isinstance(item,(dict,list)):
                yield from sums(item,trail)


def matched_file(path,trail,doc):
    key=trail[-1]
    if key=="interiors_sha1":
        return ROOMS/MANIFEST[doc["site"]]
    if key=="host_sha1":
        return PLACES/(doc["host"]+".json")
    if key=="caravan_sha1":
        return ROOT/"Content/Data/Caravan.json"
    if key=="frontier_sha1":
        return PLACES/"frontier_works_v1.json"
    if key=="sha1" and path.name=="frontier_works_v1.json":
        return PLACES/(trail[-2]+".json")
    if key=="plan" and path.name=="meridian_next_people_streets_v1.json":
        return PLACES/"meridian_next_quarters_v1.json"
    return None


def pairs():
    word=re.compile(rb'sha1"|"[0-9a-fA-F]{40}"')
    for folder in (PLACES,ROOT/"Content/Data"):
        for path in sorted(folder.rglob("*.json")):
            if path.name in NOT_COMPARED:
                continue
            raw=path.read_bytes()
            if word.search(raw):
                yield from ((path,trail,value,matched_file(path,trail,doc)) for trail,value,doc in sums(json.loads(raw)))


class PlaceSums(unittest.TestCase):
    def test_every_sum_is_the_sum_of_its_file_today(self):
        found=0
        for path,trail,value,target in pairs():
            with self.subTest(place=path.name,field="/".join(trail)):
                self.assertIsNotNone(target,"a new kind of sum: say in matched_file which file it belongs to")
                self.assertTrue(target.is_file(),target)
                self.assertEqual(value.lower(),sha1(target),f"{target.name} has changed: make {path.name} again, or the game leaves it out")
                found+=1
        self.assertGreaterEqual(found,19)

    def test_sums_written_into_the_code(self):
        known={sha1(PLACES/name):name for name in ("frontier_works_v1.json","frontier_margins_v1.json","meridian_next_v2.json",
                                                  "meridian_next_quarters_v1.json")}
        found=0
        for path in sorted((*SOURCE.rglob("*.cpp"),*SOURCE.rglob("*.h"))):
            for value in re.findall(r'"([0-9a-fA-F]{40})"',path.read_text(encoding="utf-8",errors="replace")):
                with self.subTest(source=path.name,value=value):
                    self.assertIn(value.lower(),known,"no place file has this sum any more")
                found+=1
        self.assertGreaterEqual(found,5)

    def test_a_difference_is_always_reported(self):
        for path in sorted((*SOURCE.rglob("*.cpp"),*SOURCE.rglob("*.h"))):
            if "HashBuffer(" in path.read_text(encoding="utf-8",errors="replace"):
                self.assertIn(path.name,OWN_REPORT,"compare through SpacePlaceSum::Same, so that the log says what was left out")
        self.assertIn('Error, TEXT("[places] REFUSED',(SOURCE/"SpaceGame/Private/SpacePlaceSum.h").read_text())


if __name__=="__main__":
    unittest.main()
