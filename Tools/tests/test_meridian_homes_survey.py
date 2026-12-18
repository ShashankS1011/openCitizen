"""Contracts for the optional six real Meridian homes lenses."""
import json
import math
from pathlib import Path
import re
import unittest

from Tools.qa import auto_qa_runner as runner
from Tools.sites.city_gen_v2.homes import assembly,layout

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class HomesSurvey(unittest.TestCase):
    def test_cameras_and_sensor_footprints(self):
        raw=(PRIVATE/"SpaceHomesSurvey.h").read_text()
        rows=re.findall(r'\{TEXT\("(mn_\d+)"\),TEXT\("([a-z]+)"\),\{([-.0-9,]+)\},'
                        r'\{([-.0-9,]+)\},([.0-9]+)f,\{([-.0-9,]+)\},(\d+)\}',raw)
        self.assertEqual(len(rows),6)
        units=json.loads(layout.UNITS.read_bytes())["full_shells"]
        floors={u["unit_id"]:f for u,f in layout.addresses(units)}
        self.assertEqual([row[1] for row in rows],["step","step","block","block","deco","deco"])
        triggered=0
        for k,(address,style,eye,aim,fov,stand,index) in enumerate(rows,420):
            with self.subTest(k=k):
                pos,target,avatar=([float(v) for v in p.split(",")] for p in (eye,aim,stand))
                self.assertEqual(floors[address].style,style)
                self.assertTrue(65.<float(fov)<=98.)
                self.assertGreater(math.dist(pos,target),2.4)
                self.assertGreater(math.dist(pos[:2],avatar[:2]),1.3)
                floor=.020 if k==420 else layout.FLOOR
                self.assertAlmostEqual(pos[2]-floor,1.626,places=5)
                hits=[]
                for number,x,y,sign in assembly.doors(floors[address]):
                    if math.dist(avatar[:2],[x,y])<2.75:
                        hits.append(number)
                    self.assertIn(sign,(-1,1))
                self.assertEqual(hits,[int(index)] if int(index) else [])
                triggered+=len(hits)
        self.assertEqual(triggered,4)
        self.assertIn("FCollisionShape::MakeCapsule(34.f,88.f)",raw)
        self.assertIn("World->SweepSingleByChannel",raw)
        self.assertIn("Door->LeafA->GetRelativeLocation()",raw)
        self.assertNotIn("CommandSlidingDoor(",raw)

    def test_runner_requires_live_proof(self):
        expected=tuple(range(420,426))
        self.assertEqual(tuple(runner.ARRIVAL_PROBES["homes_survey"]),expected)
        cases=(PRIVATE/"SpaceAutoQA.cpp").read_text()
        matches=re.findall(r'\{(\d+), TEXT\("homes_survey"\), TEXT\("([^"]+)"\), TEXT\("([^"]+)"\)',cases)
        self.assertEqual(tuple(int(row[0]) for row in matches),expected)
        block=cases.split("case 420:",1)[1].split("case 410:",1)[0]
        self.assertIn("SpaceHomesSurvey::Address",block)
        self.assertIn("GAutoQA.bStageSkipped=true",block)
        self.assertIn("GAutoQA.HiddenForCanopy=Overlay",block)
        self.assertIn("Overlay->bShowHUD=false",block)
        for stage,slug,png in matches:
            self.assertTrue(slug.startswith(stage+"_"))
            self.assertEqual(slug+".png",png)
            result=dict(id=int(stage),fps=70.,p99_frame_ms=16.,
                        interaction={"probed":True,"passed":True},note="Meridian residences")
            self.assertEqual(runner.evaluate_view(result)[0],"FAIL")
            result["note"]+=" homes_survey=1"
            self.assertEqual(runner.evaluate_view(result)[0],"PASS")
            result["interaction"]["passed"]=False
            self.assertEqual(runner.evaluate_view(result)[0],"FAIL")
        self.assertEqual(runner.missing_arrival_probes([{"id":423}],"homes_survey",0),[420,421,422,424,425])
        self.assertEqual(sum(s[0]=="homes_survey" and s[-1]==(3,2) for s in runner.SUITE_SHEETS),1)


if __name__=="__main__":
    unittest.main()
