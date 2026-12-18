"""Synthetic run folders for the offline review. No game installation required.

Optional browser smoke test with local Chrome and Playwright already installed
    SPACE_PERF_CHROME=1 python3 Tools/tests/test_performance_review.py
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))
try:
    import performance_review as app
finally:
    sys.path.pop(0)


LOG = """
LogInit: Command Line: -AutoQA -ResX=1280 -ResY=720 -vulkan -sm6 -TraceFieldCover -TraceExposure -AutoQAClips=3,36 -FullGrassM=465
LogCsvProfiler: Display: Metadata set : systemresolution.resx="1280"
LogCsvProfiler: Display: Metadata set : systemresolution.resy="720"
LogCsvProfiler: Display: Metadata set : systemresolution.resx="1920"
LogCsvProfiler: Display: Metadata set : systemresolution.resy="1080"
LogCsvProfiler: Display: Metadata set : gpu="Tesla T4"
[lighting] #383 sg.GlobalIlluminationQuality=3.00000 from=Scalability
[lighting] #383 r.Lumen.DiffuseIndirect.Allow=1.00000 from=Scalability
[auto-qa] PEOPLE #383 detailed=8 distant=24 visible=15 parts=91 rendered=30 within_12m=0 suspended=5
[auto-qa] STREAM #383 elapsed=5.23 settled=1
"""
VIEW = dict(id=383, name="383_arden_graze", file="383_arden_graze.png", frames=54,
            fps=11.19, frame_ms=89.4, p99_frame_ms=92.38, gpu_ms=89.03,
            render_ms=89.35, game_ms=3.25, draws=694., suite="grass_survey")
GPU = dict(stage=383,name=VIEW["name"],mean_ms=89.434,recorded_frame_ms=89.40,
           recorded_ms=89.03,frames=45,alignment="initialization clock",
           inclusive_ms={"Frame":89.434,"BasePass":75.,"Nanite::BasePass":22.},
           exclusive_ms={"BasePass":54.53,"MainPass":9.87,"Nanite::BasePass":2.3,
                         "LumenReflections":3.,"TemporalSuperResolution(%s)":4.6,
                         "Frame":.034,"Scene":15.1})


def put(path, data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data) if isinstance(data,dict) else data)


class Performance(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)/"Review"
        self.out = Path(temp.name)/"Sample/index.html"
        self.waves = {"alpha":"Alpha · Grouped","beta":"Beta · Individual"}
        put(self.root/"alpha/raw/auto_qa_metrics.json",dict(views=[VIEW,dict(id=4, skipped=True)]))
        put(self.root/"beta/auto_qa_metrics.json",dict(views=[dict(VIEW,fps=12.6)]))
        put(self.root/"alpha/auto_qa.log",LOG)
        put(self.root/"beta.runlog",LOG)
        put(self.root/"alpha/gpu_frame_cost.json",dict(queue="GPU0-Graphics0",views=[GPU]))

    def test_per_pass_sum_uses_only_exclusive_timers(self):
        data=app.collect(self.root,self.out,self.waves)
        self.assertEqual(len(data["views"]),2)
        a,b=data["views"]
        self.assertEqual(a["graphics"]["groups"],[54.53,9.87,2.3,3.,4.6,15.134])
        self.assertAlmostEqual(sum(a["graphics"]["groups"]),89.434)
        self.assertEqual(a["p99_frame_ms"],92.38)
        self.assertEqual(a["gpu_ms"],89.03)
        self.assertEqual(a["frames"],54)
        self.assertEqual(a["graphics"]["frames"],45)
        self.assertEqual(a["graphics"]["timers"][0],[0,"BasePass",54.53])
        self.assertFalse(any("%" in row[1] for row in a["graphics"]["timers"]))
        self.assertEqual(data["runs"][0]["trace"],"traced")
        self.assertEqual(data["runs"][1]["trace"],"plain")
        self.assertIsNone(b["graphics"])

    def test_measurements_and_missing_values(self):
        info=app.run_info(LOG)
        self.assertEqual(info["resolution"],"1920 × 1080")
        self.assertEqual(info["gpu"],"Tesla T4")
        self.assertEqual(info["backend"],"Vulkan SM6")
        live=app.conditions(info,383)
        self.assertEqual(live["npc"],[27,32])
        self.assertEqual(live["quality"],[3.,None,None])
        self.assertEqual(live["lumen"],1.)
        self.assertTrue(live["settled"])
        self.assertFalse(live["clip"])
        self.assertTrue(app.conditions(info,3)["clip"])
        self.assertIsNone(app.conditions(info,4)["npc"])
        none=app.run_info("")
        self.assertEqual(none["trace"],"unknown")
        self.assertEqual(none["resolution"],"")
        self.assertIsNone(app.conditions(none,3)["clip"])
        self.assertIsNone(app.conditions(none,3)["lumen"])
        changed=app.run_info(LOG.replace("-TraceFieldCover","-NoNpcs -trace=frame,gpu,bookmark"))
        self.assertEqual(changed["trace"],"traced")
        self.assertTrue(app.conditions(changed,3)["no_npcs"])

    def test_report_must_match_wave_and_be_non_overlapping(self):
        for edit in (dict(stage=6),dict(name="383_different"),dict(recorded_ms=87.),dict(frames=100),
                     dict(recorded_frame_ms=86.),dict(exclusive_ms={"Frame":41.}),
                     dict(exclusive_ms={"A":90.,"B":-.566})):
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                app.graphics(VIEW,dict(GPU,**edit),"GPU0-Graphics0")
        with self.assertRaises(ValueError):
            app.graphics(VIEW,GPU,"GPU0-Compute0")
        with self.assertRaises(ValueError):
            app.collect(self.root,self.out,{"../alpha":"Bad path"})
        with self.assertRaises(ValueError):
            app.collect(self.root,self.out,self.waves,focus="beta/999")

    def test_exact_assets_and_relative_links(self):
        shot=self.root/"early_alpha"/VIEW["file"]
        put(shot,"fixture")
        put(self.root/"alpha/raw/preview/383_arden_graze.jpg","fallback")
        put(self.root/"planet-review.html","gallery")
        put(self.root/"planet-shots.json",dict(shots=[
            dict(id="field-above",title="Arden at 28 metres",now="early_alpha/"+VIEW["file"])]))
        first,second=app.build(self.root,self.out,self.waves)["views"]
        self.assertEqual((self.out.parent/unquote(first["image"])).resolve(),shot.resolve())
        self.assertEqual(first["title"],"Arden at 28 metres")
        self.assertEqual(first["gallery"],"../Review/planet-review.html#field-above")
        self.assertIsNone(second["gallery"])
        self.assertIsNone(second["image"])
        self.assertIn("../Review/early_alpha/",self.out.read_text())
        shot.unlink()
        fallback=app.collect(self.root,self.out,self.waves)["views"][0]
        self.assertIn("raw/preview/",fallback["image"])
        self.assertIsNone(fallback["gallery"])

    def test_escaping_and_offline_document(self):
        label="Field </script><img src=x> & test"
        data=app.build(self.root,self.out,{"alpha":label})
        html=self.out.read_text()
        for token in (str(self.root.resolve()),"https://","http://","file://","</script><img","<script src="):
            self.assertNotIn(token,html)
        self.assertIn("connect-src 'none'",html)
        payload=json.loads(html.split('id="data">',1)[1].split("</script>",1)[0])
        self.assertEqual(payload["runs"][0]["label"],label)
        self.assertEqual(data["focus"],"alpha/383")

    def test_cli_waves_and_override(self):
        config=self.root/"runs.json"
        override=self.root/"alternate.json"
        put(config,dict(alpha="A"))
        put(override,dict(queue="GPU0-Graphics0",views=[dict(GPU,alignment="marker")]))
        args=[sys.executable,"-B",app.__file__,"--root",self.root,"--waves",config,"--wave","beta=Second",
              "--gpu","beta="+str(override),"--focus","beta/383","--output",self.out]
        subprocess.run(args,check=True,capture_output=True)
        payload=json.loads(self.out.read_text().split('id="data">')[1].split("</script>")[0])
        self.assertEqual(payload["focus"],"beta/383")
        self.assertTrue(payload["views"][1]["graphics"]["aligned"])
        self.assertEqual(payload["runs"][1]["label"],"Second")
        self.assertEqual(payload["runs"][1]["trace"],"traced")

    @unittest.skipUnless(os.environ.get("SPACE_PERF_CHROME"),"Optional local Playwright smoke test")
    def test_local_chrome_views_and_controls(self):
        from playwright.sync_api import sync_playwright
        app.build(self.root,self.out,self.waves)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True,args=[
                "--disable-gpu","--disable-background-networking","--disable-component-update"])
            try:
                for width,height in ((1440,960),(390,844)):
                    context=browser.new_context(offline=True,viewport={"width":width,"height":height})
                    tab=context.new_page()
                    tab.set_default_timeout(4000)
                    errors=[]
                    tab.on("pageerror",lambda e:errors.append(str(e)))
                    tab.on("request",lambda r:errors.append(r.url) if not r.url.startswith("file:") else None)
                    tab.goto(self.out.as_uri())
                    self.assertLessEqual(tab.evaluate("document.documentElement.scrollWidth"),width)
                    self.assertEqual(tab.locator("tbody tr").count(),2)
                    self.assertTrue(tab.locator("#blank").is_visible())
                    tab.locator(".legend button").first.click()
                    self.assertEqual(tab.locator("#panel[open] .scope").count(),1)
                    tab.keyboard.press("Escape")
                    tab.locator("#order").select_option("fps-")
                    tab.locator("#rows button").first.click()
                    self.assertEqual(tab.locator("#fps").inner_text(),"12.6")
                    self.assertEqual(tab.locator(".lanes i").count(),3)
                    tab.locator("#type").select_option("traced")
                    self.assertEqual(tab.locator("tbody tr").count(),1)
                    self.assertEqual(tab.locator(".stack button").count(),6)
                    tab.locator("#query").fill("missing")
                    self.assertTrue(tab.locator("#empty").is_visible())
                    tab.locator("#reset").click()
                    self.assertEqual(tab.locator("tbody tr").count(),2)
                    self.assertEqual(errors,[])
                    context.close()
            finally:
                browser.close()


if __name__=="__main__":
    unittest.main()
