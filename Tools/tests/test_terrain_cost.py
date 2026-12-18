"""CPU-only accounting, evidence, and presentation tests. No required local captures."""
import re
import unittest
from unittest.mock import patch
from Tools.qa import terrain_cost as t

REVIEW=t.ROOT/"Saved/Review"
QUEUE="GPU0-Graphics0"


def sample(k="raw",sid=383,later=False,us=20000):
    """Minimal paired QA and GPU records with independent frame counts."""
    fields=sid in t.ARDEN
    height=t.LENSES[sid][3] or 1.70
    name=t.LENSES[sid][0]
    note=(f"camera={height:.2f}m above={height:.2f}m settled=1" if fields else
          "world_tidewatch rise=0.00m camera=1 settled=1" if sid==360 else "Tidewatch on Pelagos")
    view=dict(id=sid,name=name,frames=32,frame_ms=33.33,gpu_ms=31.9,fps=30.,note=note)
    report=dict(stage=sid,name=name,frames=20,mean_ms=us/1000,
                recorded_frame_ms=33.33,recorded_ms=31.9,begin=1,end=3,
                exclusive_ms={"BasePass":1.,"Cloud":us/1000-1},alignment="initialization clock")
    info=dict(stream={sid:True}, light={sid:{"sg.shadowquality":3}},people={})
    count=20 if k in ("raw","plain") and sid!=385 else 0
    cover=(dict(records=count,cover=1000+count,trees=456,retiring=0,agl=height,grouped=0)
           if fields or later else {})
    surface=dict(trees=456,cover=1000,meshes=38) if sid==360 else None
    return dict(key=k,view=view,report=report,info=info,queue=QUEUE,
                cover=cover,surface=surface,later=later)


def capture(later=False):
    values=dict(raw=39700,zero=32500,plain=24000,nil=15000,
                sea=48000,bare=37000,simple=41000,neither=32000)
    result={}
    for k in t.LATER if later else t.WAVES:
        ids=t.ARDEN if k in t.FIELDS else t.PORT
        data={i:t.checked_row(**sample(k,i,later,values[k])) for i in ids}
        if not later and k=="simple":
            data[360]["population"]["cover"]-=91
        result[k]=dict(views=data,hw=("1920 × 1080","Test GPU","Vulkan SM6"),opts={},queue=QUEUE)
    return result


def render_sample(caps,partial=False,later=False):
    with patch.object(t,"wave",side_effect=lambda root,k,new: caps.get(k)):
        data=t.collect(REVIEW,partial,later)
    return t.render(REVIEW,data,photos=False)


class Algebra(unittest.TestCase):
    def test_signed_interaction_and_mass_balance(self):
        for us in (38500,40000,41500):
            d=t.effects(dict(raw=us,zero=31000,plain=21000,nil=12000))
            self.assertEqual(d["joint"],us-40000)
            self.assertEqual(d["grass"]+d["ground"]-d["joint"],d["combined"])
            self.assertEqual(d["base"]+d["grass_simple"]+d["ground_bare"]+d["joint"],us)
            self.assertEqual(d["grass"],us-31000)
            self.assertEqual(d["ground"],us-21000)

    def test_signed_zero_and_missing(self):
        d=t.effects(dict(raw=36000,zero=36000,plain=37500))
        self.assertEqual(d["grass"],0)
        self.assertEqual(d["ground"],-1500)
        self.assertIsNone(d["combined"])
        self.assertIsNone(d["joint"])
        self.assertEqual(t.value(None),"—")
        self.assertEqual(t.value(0),"0.00")
        self.assertIn("−",t.value(-1500,True))

    def test_tree_control_is_hiding_not_removing_cover(self):
        d=t.effects(dict(sea=60000,bare=39000,simple=51000,neither=35000),True)
        self.assertNotIn("grass",d)
        self.assertEqual((d["trees"],d["ground"],d["joint"],d["combined"]),(21000,9000,5000,25000))


class Evidence(unittest.TestCase):
    def test_labels_and_identity(self):
        s=sample()["view"]
        with self.assertRaises(ValueError):
            t.index([s,s],"id",t.ARDEN,"raw")
        with self.assertRaisesRegex(ValueError,"label"):
            t.index([{**s,"name":t.LENSES[382][0]}],"id",t.ARDEN,"plain")
        with self.assertRaises(ValueError):
            t.index([{**s,"id":"383"}],"id",t.ARDEN,"raw")

    def test_queue_checks_exclusive_sum_and_metadata(self):
        for overrides in (dict(name="bad"),dict(recorded_ms=45),dict(recorded_frame_ms=1),
                          dict(exclusive_ms={"BasePass":19}),dict(alignment="unknown"),dict(end=1.005),
                          dict(frames=3),dict(frames=34),dict(frames=None),dict(mean_ms=float("nan"))):
            args=sample()
            args["report"].update(overrides)
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                t.checked_row(**args)
        for q in ("GPU0-Compute0","",None):
            with self.assertRaises(ValueError):
                t.checked_row(**{**sample(),"queue":q})

    def test_actual_qa_fps_and_untraced_frames(self):
        row=t.checked_row(**sample())
        self.assertEqual((row["fps"],row["qa"],row["n"],row["us"]),(30.,32,20,20000))
        args=sample()
        args["report"]=None
        row=t.checked_row(**args)
        self.assertIsNone(row["us"])
        self.assertEqual(t.timing(row,"frames"),"— / 32")
        args["view"]["frames"]=0
        self.assertIsNone(t.checked_row(**args))

    def test_rejects_unstable_or_absent_controls(self):
        cases=[("view","frames",0),("view","skipped",True),("view","hygiene",{"missing_packages":1}),
               ("view","note","camera=28.00m above=10.00m"),("cover","retiring",1),
               ("cover","records",0),("cover","agl",100.0),("info","stream",{383:False}),
               ("info","light",{})]
        for section,k,val in cases:
            args=sample()
            args[section][k]=val
            with self.subTest(section=section,k=k), self.assertRaises(ValueError):
                t.checked_row(**args)
        args=sample("zero")
        args["cover"]["records"]=77
        with self.assertRaisesRegex(ValueError,"grass-off"):
            t.checked_row(**args)

    def test_measured_ground_dispatch(self):
        views={383:{"frames":64}}
        grid=f"[texels] #383 ground={t.GRID}\n"
        real=f"[texels] #383 ground={t.MEADOW}\n"
        t.verify_material("plain",views,grid)
        t.verify_material("raw",views,real)
        for log in (real,"",grid+grid):
            with self.assertRaises(ValueError):
                t.verify_material("nil",views,log)

    def test_population_evidence_and_retiring(self):
        line="[auto-qa] SURFACE #360 under_eye=1 pending=0 meshes=99 trees=777 cover=432\n"
        self.assertEqual(t.surfaces(line)[360]["cover"],432)
        with self.assertRaisesRegex(ValueError,"incomplete"):
            t.surfaces(line.replace("pending=0","pending=1"))
        c="[auto-qa] COVER #24 trees=456 cover=875 agl=1.69 retiring=0 records=721 grouped=0\n"
        self.assertEqual(t.get_cover(c)[24]["retiring"],0)
        with self.assertRaises(ValueError):
            t.get_cover(c.replace(" retiring=0",""))
        for bad in ({},{"trees":456,"retiring":13,"records":0}):
            with self.assertRaises(ValueError):
                t.checked_row(**{**sample("bare",24,True),"cover":bad})

    def test_ground_and_tree_switches(self):
        opts=dict(autoqa="",rdgasynccompute="0",nonpcs="",nosound="",referencegroundcost="",
                  referencenotrees="",autoqashotdir="/qa/AutoQA_pelnil04_24",tracefile="/qa/pelnil04_24.utrace")
        info=dict(flags=opts,trace="traced",gpu="T4",resolution="1920 × 1080",backend="Vulkan SM6")
        common=t.validate_flags("neither",info,"",True)
        self.assertNotIn("referencenotrees",common)
        self.assertNotIn("referencegroundcost",common)
        for key in ("referencegroundcost","referencenotrees","nonpcs","tracefile"):
            controls=opts.copy()
            controls.pop(key)
            with self.assertRaises(ValueError):
                t.validate_flags("neither",{**info,"flags":controls},"",True)

    def test_port_camera_boolean_is_not_height(self):
        row=t.checked_row(**sample("sea",360))
        self.assertEqual(row["height"],"80 m site")
        self.assertEqual(t.lens(dict(id=360,note="camera=1"),{}),"Height unreported")
        self.assertEqual(t.lens(dict(id=24,note="camera=1"),{}),"On foot")

    def test_match_uses_camera_population_illumination_and_queue(self):
        for k,x in (("light",{}),("height","60 m"),("records",4),("align","marker"),("place",("other",))):
            caps=capture()
            caps["plain"]["views"][383][k]=x
            with self.subTest(key=k), self.assertRaises(ValueError):
                render_sample(caps)
        for k,x in (("queue","GPU1-Graphics0"),("hw",("1280 × 720","T4","Vulkan")),("opts",{"flag":""})):
            caps=capture()
            caps["zero"][k]=x
            with self.assertRaises(ValueError):
                render_sample(caps)


class Page(unittest.TestCase):
    def test_port_unchecked_variation_is_explicit(self):
        text=render_sample(capture())
        self.assertIn("Unchecked",text)
        self.assertIn("Approximate",text)
        self.assertIn("Δ 91",text)
        self.assertIn("Observed Δ ms",text)
        self.assertIn("No grass in range",text)
        self.assertIn("20 / 32 frames",text)
        self.assertIn("30.00 FPS",text)

    def test_absent_port_reference_is_optional(self):
        caps=capture()
        del caps["simple"]
        text=render_sample(caps)
        self.assertIn("Only the original ground",text)
        self.assertNotIn("pelplain04_23b",text)
        self.assertNotIn("Observed Δ",text)

    def test_missing_control_does_not_create_zero(self):
        caps=capture()
        caps["nil"]["views"][383]=None
        with self.assertRaisesRegex(ValueError,"nil #383"):
            render_sample(caps)
        text=render_sample(caps,partial=True)
        self.assertIn("Missing trace data for nil #383",text)
        self.assertIn("needs four matched",text)
        self.assertIn("Missing view",text)

    def test_later_requires_matching_tree_and_cover_populations(self):
        for prop in ("trees","cover","retiring","records"):
            caps=capture(True)
            caps["bare"]["views"][360]["population"][prop]+=1
            with self.assertRaisesRegex(ValueError,"populations"):
                render_sample(caps,later=True)
        caps=capture(True)
        del caps["neither"]
        with self.assertRaisesRegex(ValueError,"neither #360"):
            render_sample(caps,later=True)

    def test_later_is_explicit_and_not_blended_with_earlier_pair(self):
        text=render_sample(capture(True),later=True)
        self.assertIn("pelnil04_24",text)
        self.assertNotIn("pelagos04_23b",text)
        self.assertNotIn("Unchecked",text)
        self.assertIn("456 trees · 1,000 cover instances · 0 retiring",text)
        self.assertIn("On foot · 1.70 m above terrain",text)
        self.assertEqual(text.count('class="treeview"'),2)
        self.assertEqual(text.count('class="waterfall"'),7)
        self.assertIn("Trees on simple ground",text)

    def test_offline_document(self):
        text=render_sample(capture())
        self.assertIn("connect-src 'none'",text)
        self.assertNotRegex(text,r'(src|href)="(?!#)')
        self.assertNotIn("http",text.replace("http-equiv",""))
        self.assertEqual(text.count('aria-pressed="true"'),1)
        self.assertEqual(text.count('class="camera cols"'),5)
        self.assertEqual(text.count('class="waterfall"'),5)
        self.assertIn("track joint reverse",text)

    @unittest.skipUnless(all((REVIEW/w/"gpu_frame_cost.json").is_file() for w in t.WAVES.values()),
                         "the complete local 23b traces are optional")
    def test_real_23b(self):
        d=t.collect(REVIEW)
        self.assertFalse(d["partial"])
        row=d["groups"][2]
        self.assertEqual(row["stage"],383)
        self.assertEqual(row["rows"]["raw"]["us"],80981)
        self.assertEqual(row["rows"]["raw"]["qa"],60)
        self.assertEqual(row["rows"]["raw"]["n"],50)
        self.assertEqual(row["delta"],dict(grass=15681,ground=40576,combined=56588,joint=-331,
                                            base=24393,grass_simple=16012,ground_bare=40907))
        self.assertTrue(d["groups"][4]["empty"])
        text=t.render(REVIEW,d)
        self.assertIn("Δ 2,319",text)
        self.assertIn("6 nearby NPCs",text)
        self.assertIn("#24 lacks population",text)
        self.assertIn("50 / 60 frames",text)
        self.assertIn("+15.68",text)
        self.assertIn("−0.331",text)
        self.assertNotRegex(text,r'url\((?!data:image/)')
        self.assertTrue(all(v.startswith("data:image/jpeg;base64,") for v in re.findall(r"url\(([^)]+)\)",text)))


if __name__=="__main__":
    unittest.main()

