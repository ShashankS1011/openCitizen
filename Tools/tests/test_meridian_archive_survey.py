"""The four optional Archive Way photographs are grounded in the real city."""
from __future__ import annotations

import re
import unittest

import numpy as np

from Tools.qa import auto_qa_runner as runner
from Tools.sites.city_gen_v2.reading import publish as kit
from Tools.sites.city_gen_v2.streets import plan,survey
from Tools.tests.test_meridian_archive import _load

PRIVATE=plan.ROOT/"Source/SpaceGame/Private"


def _views():
    text=(PRIVATE/"SpaceArchiveSurvey.h").read_text()
    hits=re.findall(r"\{\{([.0-9, -]+)\}, \{([.0-9, -]+)\}, ([.0-9]+)f\}",text)
    return [(np.fromstring(a,sep=","),np.fromstring(b,sep=","),float(c))for a,b,c in hits]


class ArchiveSurvey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root,contents,_=_load()
        cls.city=kit.compose(root,contents)
        cls.site=cls.city.local(plan.LIBRARY,110.)

    def cast(self,start,stop,solid=False):
        low=np.minimum(start,stop)-.001
        high=np.maximum(start,stop)+.001
        hits=[]
        for index,t in self.city.src.query(self.site,low,high,solid):
            key=self.site["block_part_ids"][self.site["instances"][index][0]]
            for ratio in survey.rays(t.astype(float),start,stop):
                hits.append((float(ratio),key))
        return sorted(hits)

    def test_floors_and_sight_lines(self):
        views=_views()
        self.assertEqual(len(views),4)
        visible=(None,"ma01_tide","ma01_folio","ma01_packet")
        for i,(eye,aim,lens) in enumerate(views):
            with self.subTest(stage=i+410):
                self.assertTrue(55<=lens<=95)
                # Cast straight down to the existing, physical floor;
                # no geometry in this exhibition is allowed to support it.
                ray=self.cast(eye,eye-[.0,.0,2.],True)
                self.assertTrue(ray)
                self.assertNotIn(ray[0][1],kit.IDS)
                self.assertAlmostEqual(ray[0][0]*2.,1.626,places=3)
                # Primary subject must be in direct view through transparent
                # glazing, including planters, the olive and the stair railing.
                ray=self.cast(eye,aim)
                opaque=[key for _,key in ray if not key.endswith("_glass")]
                if i:
                    self.assertTrue(opaque)
                    self.assertEqual(opaque[0],visible[i])
                else:
                    self.assertFalse(opaque)
                    # Lens centre looks through the entrance. Also check
                    # the actual sign, above the centre of the image.
                    upper=self.cast(eye,np.array([.0,-9.916,5.811]))
                    self.assertTrue(upper)
                    self.assertEqual(upper[0][1],"ma01_cornice")

    def test_qa_contract(self):
        expected=tuple(range(410,414))
        self.assertEqual(runner.stage_plan("410-413"),expected)
        self.assertEqual(tuple(runner.ARRIVAL_PROBES["archive_survey"]),expected)
        cpp=(PRIVATE/"SpaceAutoQA.cpp").read_text()
        matches=re.findall(r'\{(\d+), TEXT\("archive_survey"\), TEXT\("([^"]+)"\), TEXT\("([^"]+)"\)',cpp)
        self.assertEqual(tuple(int(m[0]) for m in matches),expected)
        for stage,name,png in matches:
            self.assertTrue(name.startswith(stage+"_"))
            self.assertEqual(png,name+".png")
            candidate=dict(id=int(stage),fps=70.,p99_frame_ms=17.,
                           interaction={"probed":True,"passed":True},note="Arden Library")
            self.assertEqual(runner.evaluate_view(candidate)[0],"FAIL")
            candidate["note"]+=" archive_survey=1"
            self.assertEqual(runner.evaluate_view(candidate)[0],"PASS")
            candidate["interaction"]["passed"]=False
            self.assertEqual(runner.evaluate_view(candidate)[0],"FAIL")
        self.assertEqual(runner.missing_arrival_probes([{"id":410}],"archive_survey",0),[411,412,413])
        self.assertEqual(runner.missing_arrival_probes([],"all",0),[])
        self.assertEqual(sum(1 for x in runner.SUITE_SHEETS if x[0]=="archive_survey" and x[-1]==(2,2)),1)

    def test_live_asset_identity(self):
        header=(PRIVATE/"SpaceMeridianArchive.h").read_text()
        self.assertEqual(tuple(re.findall(r'TEXT\("(ma01_[a-z_]+)"\)',header)),kit.IDS)
        source=(PRIVATE/"SpaceMeridianArchive.cpp").read_text()
        self.assertIn(kit.FOLDER+"/SM_%s.SM_%s",source)
        self.assertIn('FParse::Param(FCommandLine::Get(), TEXT("MeridianArchive"))',source)
        for host in kit.HOSTS:
            self.assertIn(f'TEXT("{host}")',source)


if __name__=="__main__":
    unittest.main()
