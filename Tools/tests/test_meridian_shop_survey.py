"""The eight optional retail photographs prove concrete poses and contacts."""
import json
import math
from pathlib import Path
import re
import unittest

from Tools.qa import auto_qa_runner as runner
from Tools.sites.city_gen_v2.shops import layout

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class ShopsSurvey(unittest.TestCase):
    def test_installed_addresses(self):
        source=(PRIVATE/"SpaceShopsSurvey.h").read_text()
        city=json.loads(layout.BASE.read_bytes())
        plans={p.host:p for p in layout.assign(city)}
        markets={n:(frame,style)for n,frame,style in layout.halls(city)}
        rows=re.findall(r'\{(\d+),\{([-.0-9,]+)\},([.0-9]+),TEXT\("([a-z_]+)"\),\{([^}]*)\}\}',source)
        self.assertEqual([int(a) for a,*_ in rows],[6021,6022,5222,8875,50642])
        for address,raw,angle,run,stock in rows:
            host=int(address)
            pose=tuple(float(v)for v in raw.split(","))+(float(angle),)
            if host in plans:
                fitted=plans[host]
                self.assertEqual(fitted.frame,pose)
                self.assertFalse(fitted.closed)
                self.assertEqual(layout.RUNS[fitted.run],run)
                self.assertEqual(re.findall(r'TEXT\("([a-z]+)"\)',stock),[layout.TRADE[k]for k in fitted.trades])
            else:
                self.assertEqual(markets[host],(pose,run.removeprefix("hall_")))
                self.assertFalse(stock)
        self.assertIn("World->SweepSingleByChannel",source)
        self.assertIn("FCollisionShape::MakeCapsule(34.f,88.f)",source)
        self.assertIn("GetInstanceTransform(I,Pose,true)",source)
        self.assertIn("Optics==2",source)
        self.assertIn("Id==447",source)

    def test_lenses(self):
        src=(PRIVATE/"SpaceShopsSurvey.h").read_text()
        entries=re.findall(r'\{(\d),\{([-.0-9,]+)\},\{([-.0-9,]+)\},([.0-9]+)f,\{([-.0-9,]+)\}\}',src)
        self.assertEqual([int(v[0])for v in entries],[0,0,1,1,2,3,4,4])
        for n,(index,eye,aim,angle,player)in enumerate(entries,440):
            e,t,w=([float(v)for v in q.split(",")] for q in (eye,aim,player))
            contact=.0 if int(index)==4 else .14 if n in (440,441,445) else .22
            self.assertAlmostEqual(e[2]-contact,1.626,places=4)
            self.assertAlmostEqual(w[2],contact,places=4)
            self.assertTrue(68.<float(angle)<96.)
            self.assertGreater(math.dist(e,t),1.55)
            self.assertGreater(math.dist(e[:2],w[:2]),1.4)
            self.assertLess(sum((t[j]-e[j])*(w[j]-e[j]) for j in range(2)),0.)

    def test_probes(self):
        expected=tuple(range(440,448))
        self.assertEqual(tuple(runner.ARRIVAL_PROBES["shop_survey"]),expected)
        src=(PRIVATE/"SpaceAutoQA.cpp").read_text()
        matches=re.findall(r'\{(\d+), TEXT\("shop_survey"\), TEXT\("([^"]+)"\), TEXT\("([^"]+)"\)',src)
        self.assertEqual(tuple(int(row[0]) for row in matches),expected)
        section=src.split("case 440:",1)[1].split("case 420:",1)[0]
        self.assertIn("SpaceShopsSurvey::Installed",section)
        self.assertIn("GAutoQA.bStageSkipped=true",section)
        self.assertIn("GAutoQA.HiddenForCanopy=Overlay",section)
        self.assertIn("Overlay->bShowHUD=false",section)
        self.assertNotIn("SetActorHidden",section)
        for stage,slug,png in matches:
            self.assertTrue(slug.startswith(stage+"_"))
            self.assertEqual(slug+".png",png)
            view=dict(id=int(stage),fps=70.,p99_frame_ms=16.,
                      interaction={"probed":True,"passed":True},note="Meridian street shops")
            self.assertEqual(runner.evaluate_view(view)[0],"FAIL")
            view["note"]+=" shop_survey=1"
            self.assertEqual(runner.evaluate_view(view)[0],"PASS")
            view["interaction"]["passed"]=False
            self.assertEqual(runner.evaluate_view(view)[0],"FAIL")
        self.assertEqual(runner.missing_arrival_probes([{"id":443}],"shop_survey",0),[440,441,442,444,445,446,447])
        self.assertEqual(sum(s[0]=="shop_survey" and s[-1]==(4,2) for s in runner.SUITE_SHEETS),1)


if __name__=="__main__":
    unittest.main()
