"""Verify that a screenshot never inherits the measurements of a shorter field."""
from pathlib import Path
import os
import unittest
from unittest.mock import patch

from Tools.qa import grass_measurements as g


class FieldChecks(unittest.TestCase):
    def setUp(self):
        self.cover = ("[2026.12.15-02.45.31:547][476]LogAutoQA: Display: [auto-qa] COVER #383 "
                      "trees=56439 cover=5999 agl=28.00 retiring=0 records=211 grouped=201 clumps=8760 "
                      "directInFrame=8 directLast=154m groupedTufts=8750")
        self.build = ("[auto-qa] stage 1/1 (#383 383_arden_graze) setup\n"
                      "[field-geometry] grassSites=384 target=8751 groupedTufts=8750 groups=201 "
                      "uploaded=201 centreTufts=8602 extent=7400m edge=6 exposedEdge=0\n")

    def test_counts_separate_tufts_and_instances(self):
        c=g.population(self.cover,383)
        self.assertEqual(c["clumps"],8760)
        self.assertEqual(c["records"],211)
        self.assertEqual(g.grouped(self.build,383,c)["centreTufts"],"8602")

    def test_shader_pair_requires_same_actual_full_vegetation(self):
        def pair(material,flags=None,tufts=700,gpu="T4",extent=7400):
            return (gpu,"Vulkan",{"r.nanite":1},material,flags or {},"fixed view",44,31),dict(
                trees=44,records=109,tufts=tufts,grouped=90,grouped_tufts=681,direct_in_frame=4,
                grouped_centres=108,radius_m=158,extent_m=extent)
        def run(other,b="flight_25"):
            with patch.object(g,"measure",side_effect=[pair("base"),other]):
                return g.compare_surface(None,"first_25",b,384)
        self.assertEqual(run(pair("low",{"ardenband":"5"}))[0]["tufts"],700)
        for bad in (pair("base"),pair("low",{"resx":"1280"}),pair("low",tufts=699),
                    pair("low",gpu="Other"),pair("low",extent=None)):
            with self.assertRaises(ValueError):
                run(bad)
        with self.assertRaises(ValueError):
            run(pair("low"),"flight_26")

    def test_placement_pair_checks_runtime_offsets_and_density(self):
        def pair(flags,moved,groups=90,material="ground"):
            return ("T4","Vulkan",{"r.nanite":1},material,flags,"fixed view",44,31),dict(
                trees=44,records=109,tufts=2000,grouped=groups,grouped_tufts=1981,direct_in_frame=4,
                grouped_centres=108,radius_m=158,extent_m=7400,moved_groups=moved)
        square=pair({"squaregrass":""},0)
        def run(other,control=square,b="new_26"):
            with patch.object(g,"measure",side_effect=[control,other]):
                return g.compare_placement(None,"first_26",b,384)
        self.assertEqual(run(pair({},90))[1]["moved_groups"],90)
        for bad in (pair({},0),pair({},None),pair({},91),pair({"squaregrass":""},88),
                    pair({},87,89),pair({},88,material="old"),pair({"ardenband":"5"},88)):
            with self.assertRaises(ValueError):
                run(bad)
        for bad in (pair({},0),pair({"squaregrass":""},None),pair({"squaregrass":""},1)):
            with self.assertRaises(ValueError):
                run(pair({},90),control=bad)
        with self.assertRaises(ValueError):
            run(pair({},90),b="new_25")

    def test_invalid_population(self):
        for bad in ["clumps=13","directInFrame=11","grouped=222","retiring=1","cover=110"]:
            key=bad.split("=")[0]
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                g.population(g.re.sub(r"\b"+key+r"=\d+",bad,self.cover),383)

    def test_reject_hidden_cuts_and_missing_batches(self):
        for a,b in [("extent=7400","extent=3070"),("uploaded=201","uploaded=200"),
                    ("exposedEdge=0","exposedEdge=3"),("target=8751","target=9123"),
                    ("#383 ","#382 "),("centreTufts=8602","centreTufts=0")]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                g.grouped(self.build.replace(a,b),383,g.population(self.cover,383))

    def test_setup_does_not_mix_cameras_or_retries(self):
        raw="[auto-qa] STREAM #383 elapsed=13.54 settled=1\n"
        self.assertEqual(g.setup_seconds(raw+raw.replace("383","385"),383),13.54)
        for bad in (raw+raw,raw.replace("settled=1","settled=0"),raw.replace("383","3830")):
            with self.assertRaises(ValueError):
                g.setup_seconds(bad,383)

    def test_only_measurement_window_is_counted(self):
        log=("[2026.12.15-02.45.21:123][476]LogAutoQA: Display: [auto-qa] STREAM #383 elapsed=35 settled=1\n"
             "[2026.12.15-02.45.26:300][540]LogAutoQA: Display: [auto-qa] VIEW #383 383_arden_graze\n")
        memory="\n".join(f"2026/12/15 02:45:{20+i*2}.111, {v}, 15360, 99"
                         for i,v in enumerate([12099,10573,10576,10572,13000]))
        self.assertEqual(g.samples(log,memory,383),(10576,3))
        self.assertEqual(g.samples(log,"",383),(None,0))
        with self.assertRaises(ValueError):
            g.samples(log+log,memory,383)

    def test_same_camera_and_settings(self):
        old=dict(extent_m=None,radius_m=158)
        new=dict(extent_m=None,radius_m=315)
        for a,b,name,sid in [("T4","other","full_24",384),("T4","T4","full_25",384),("T4","T4","full_24",385)]:
            with self.subTest(b=b,name=name,sid=sid),patch.object(g,"measure",side_effect=[(a,old),(b,new)]),self.assertRaises(ValueError):
                g.compare(Path("."),"ref_24",name,sid)
        with patch.object(g,"measure",side_effect=[(1,old),(1,new)]):
            self.assertEqual(g.compare(Path("."),"ref_24","full_24",384),[old,new])

    @unittest.skipUnless(os.environ.get("SPACE_GPU_TRACE_ROOT"),"Local Unreal Insights archives")
    def test_packaged_pair(self):
        root=Path(os.environ["SPACE_GPU_TRACE_ROOT"])
        if not (root/"fulltop04_24").is_dir():
            self.skipTest("Build 24 captures unavailable")
        a,b=g.compare(root,"fieldraw04_24","fulltop04_24",384)
        self.assertAlmostEqual(b["frame_ms"]-a["frame_ms"],8.72,2)
        self.assertEqual(a["tufts"],1120174)
        self.assertEqual(b["tufts"],4935637)
        self.assertEqual(b["setup_s"],101.39)
        self.assertEqual(b["direct_in_frame"],None)
        self.assertEqual(a["trees"],b["trees"])
        self.assertGreater(b["visibility_ms"]-a["visibility_ms"],7.)



class PageChecks(unittest.TestCase):
    def setUp(self):
        self.cover=("[2026.12.15-05.39.33:762][1]LogAutoQA: Display: [auto-qa] COVER #383 "
                    "trees=56439 cover=620 agl=28.00 retiring=0 records=211 grouped=201 clumps=8760 "
                    "directInFrame=0 directLast=0m groupedTufts=8750 fieldMode=2 cards=250 roots=10")
        self.log=("[field-pages] enabled mode=2\n"
                  "[field-pages] mode=2 commit=2 pages=3 add=3 remove=0 groups=201 roots=10 tufts=8760 cards=250\n"
                  "[auto-qa] STREAM #383 elapsed=32.0 settled=1\n"+self.cover)
        self.opts=dict(ardengrasslod="2",ardenband="5",tracefieldcover="",norhithread="")
        self.mat="/Game/Planet/M_PlanetGround_Arden_SwardLow27.M_PlanetGround_Arden_SwardLow27"

    def test_live_banks_and_camera_match(self):
        c=g.population(self.log,383)
        g.streamed(self.log,383,c,self.opts,self.mat)
        self.assertEqual((c["roots"],c["cards"],c["clumps"]),(10,250,8760))
        for text in (self.log.replace("tufts=8760","tufts=30"),
                     self.log.replace("commit=2","commit=0"),
                     self.log.replace("settled=1","settled=1\n[field-pages] mode=2 commit=3"),
                     self.log.replace("cards=250","cards=249",1),
                     self.log.replace("enabled mode=2","enabled mode=1"),
                     self.log.replace("commit=2","absent"),
                     self.log+"returning to native scatter"):
            with self.assertRaises(ValueError):
                g.streamed(text,383,c,self.opts,self.mat)

    def test_reject_mixed_surface_and_fallback(self):
        c=g.population(self.log,383)
        for flags in (dict(fullframegrass=""),dict(fieldcontrol=""),dict(ardengrasslod="3"),
                      dict(fieldfrustum=""),dict(ardenband="4"),dict(ardenwalk="1")):
            with self.assertRaises(ValueError):
                g.streamed(self.log,383,c,self.opts|flags,self.mat)
        with self.assertRaises(ValueError):
            g.streamed(self.log,383,c,self.opts,self.mat.replace("SwardLow27","FieldLow24"))
        with self.assertRaises(ValueError):
            g.streamed(self.log,383,c|dict(cover=300),self.opts,self.mat)
        with self.assertRaises(ValueError):
            g.streamed(self.log,383,c|dict(roots=9),self.opts,self.mat)

    def test_flight_shader_evidence_is_scoped_to_lens(self):
        for plateau in (False,True):
            if plateau:
                material="M_PlanetGround_Arden_SwardPlateauWide28"
                ready="[SwardPlateau] mode=1 wide=wide bench=bench ready=1"
                assigned="[SwardPlateau] "+material+" assigned=1 live=1 restored=0"
            else:
                material="M_PlanetGround_Arden_AirField27"
                ready="[FlightGround] Air=2 ceiling=345.00"
                assigned="[FlightGround] Air assigned "+material+" remaining rise=317.00m"
            start="[auto-qa] stage 1/1 (#383 graze)"
            stop="[auto-qa] STREAM #383 elapsed=9.0"
            def verify(entries,hit=self.mat):
                return g.flight_assignment("\n".join(entries),383,hit,plateau=plateau)
            verify([ready,start,assigned,stop])
            verify([ready,start,stop],"/Game/Planet/"+material+"."+material)
            for invalid in ([ready,assigned,start,stop],[ready,start,stop,assigned],
                            [ready,start,stop],[start,assigned,stop],[start,ready,assigned,stop]):
                with self.assertRaises(ValueError):
                    verify(invalid)

    def test_live_binding_count_is_not_inherited_across_views(self):
        start="[auto-qa] stage 2/3 (#385 live)"
        end="[auto-qa] STREAM #385 elapsed=25.0"
        ready="[flight-surface] mode=1 ready=1"
        count="[flight-surface] survey #385 active=1 wide=0 bench=5 original=22"
        zero="[flight-surface] survey #385 active=0 wide=0 bench=0 original=0"
        def check(*records,mode=1):
            return g.live_assignment("\n".join(records),385,mode)
        check(ready,start,count,end)
        check(start,zero,end,mode=0)
        almost="\n".join([ready,start,count+" meadow=0",end])
        covered=almost.replace("meadow=0","meadow=5").replace("bench=5","bench=0")
        g.live_assignment(covered,385,1,meadow=True,required=True)
        g.live_assignment(almost,385,1,meadow=True)
        with self.assertRaises(ValueError):
            g.live_assignment(almost,385,1,meadow=True,required=True)
        with self.assertRaises(ValueError):
            g.live_assignment(covered,385,1)
        with self.assertRaises(ValueError):
            g.live_assignment("\n".join([ready,start,count,end]),385,1,meadow=True)
        for msg in (zero,count.replace("385","384"),count.replace("bench=5","bench=0"),
                    count+"\n"+count):
            with self.assertRaises(ValueError):
                check(ready,start,msg,end)
        with self.assertRaises(ValueError):
            check(ready,count,start,end)
        with self.assertRaises(ValueError):
            check(ready,start,count,end,mode=2)
        with self.assertRaises(ValueError):
            check(ready,start,count,end,mode=0)

    @unittest.skipUnless(os.environ.get("SPACE_GPU_TRACE_ROOT"),"Local Unreal Insights archives")
    def test_full_flight_trial(self):
        root=Path(os.environ["SPACE_GPU_TRACE_ROOT"])
        if not (root/"fieldair04_27").is_dir():
            self.skipTest("Build 27 captures unavailable")
        for sid in (383,384,385):
            a,b=g.compare_flight_material(root,"fieldbase04_27","fieldair04_27",sid)
            self.assertGreater(a["base_ms"]-b["base_ms"],7.)
            self.assertGreater(a["trees"],0)
            self.assertEqual(a["tufts"],b["tufts"])
        with self.assertRaises(ValueError):
            g.compare_flight_material(root,"fieldbase04_27","fieldbase04_27",383)

    def test_card_control_keeps_the_same_underlying_plants(self):
        def record(mode,trees=16,roots=10):
            return (("T4","Vulkan",{},self.mat,dict(ardengrasslod=str(mode)),
                     "fixed view",trees,50),dict(
                mode=mode,roots=roots,grouped=201,grouped_tufts=8750,tufts=roots+8750,radius_m=158))
        def compare(other,wave="card_27"):
            with patch.object(g,"measure",side_effect=[record(1),other]):
                return g.compare_lod(None,"field_27",wave,383)
        self.assertEqual(compare(record(2))[1]["mode"],2)
        for changed in (record(2,roots=8),record(2,trees=15),record(1)):
            with self.assertRaises(ValueError):
                compare(changed)
        with self.assertRaises(ValueError):
            compare(record(2),"card_28")

    def test_close_requires_shared_meadow_and_assignments(self):
        ready="[flight-surface] mode=2 ready=1\n[flight-surface] close=1"
        start="[auto-qa] stage 1/1 (#383 live)"
        survey="[flight-surface] survey #383 active=1 wide=0 bench=0 original=7 meadow=0 step=0 foot=1 rise=4"
        log="\n".join([ready,start,survey,"[auto-qa] STREAM #383 elapsed=10.0"])
        def check(text):
            g.live_assignment(text,383,2,meadow=True,close=True,require_close=True)
        check(log)
        idle=log.replace("foot=1 rise=4","foot=0 rise=0").replace("meadow=0","meadow=7")
        def isolate(text):
            g.live_assignment(text,383,2,meadow=True,required=True,close=True,inactive_close=True)
        isolate(idle)
        for key in ("step","foot","rise"):
            with self.assertRaises(ValueError):
                isolate(idle.replace(key+"=0",key+"=1"))
            with self.assertRaises(ValueError):
                isolate(idle.replace(" "+key+"=0",""))
        relief="[flight-surface] relief=1\n"+log
        g.live_assignment(relief,383,2,meadow=True,close=True,relief=True,require_relief=True)
        with self.assertRaises(ValueError):
            check(relief)
        with self.assertRaises(ValueError):
            g.live_assignment(relief.replace("foot=1","foot=0"),383,2,meadow=True,close=True,
                              relief=True,require_relief=True)
        for changed in (log.replace("close=1","close=0"),log.replace("foot=1 rise=4","foot=0 rise=0"),
                        log.replace(" step=0",""),log.replace(" rise=4"," rise=oops")):
            with self.assertRaises(ValueError):
                check(changed)
        with self.assertRaises(ValueError):
            g.live_assignment(log,383,2,meadow=True)
        c=g.population(self.log,383)
        opts=dict(self.opts,traceflightground="",ardenflightground="",ardenflightmeadow="",ardenflightclose="")
        for suffix in ("Step","Foot","Rise"):
            material=self.mat.replace("SwardLow27","Sward"+suffix+"31")
            g.streamed(self.log,383,c,opts,material)
            for key in ("ardenflightground","ardenflightmeadow","ardenflightclose"):
                with self.assertRaises(ValueError):
                    g.streamed(self.log,383,c,{k:v for k,v in opts.items() if k!=key},material)

    def test_live_field_requires_traced_full_control(self):
        def record(mode,extent,**opts):
            return (("T4","Vulkan",{},self.mat,dict(traceflightground="",**opts),
                     "fixed view",6,50),dict(mode=mode,radius_m=158,extent_m=extent))
        controlled=record(0,7400)
        live=record(1,None,ardengrasslod="1",ardenflightground="")
        with patch.object(Path,"read_text",return_value="log"),patch.object(g,"live_assignment") as verify:
            def pair(a,b):
                with patch.object(g,"measure",side_effect=[a,b]):
                    return g.compare_flight(Path("."),"field_29","live_29",383)
            self.assertEqual(pair(controlled,live)[1]["mode"],1)
            self.assertEqual([call.args[2] for call in verify.call_args_list],[0,1])
            for bad in (record(0,7399),record(0,7400,ardenflightground=""),record(2,7400)):
                with self.assertRaises(ValueError):
                    pair(bad,live)
            for bad in (record(1,None,ardengrasslod="1"),record(3,None,ardengrasslod="3",ardenflightground=""),
                        record(1,None,ardengrasslod="1",ardenflightground="",differentquality="1")):
                with self.assertRaises(ValueError):
                    pair(controlled,bad)

    def test_kilometre_cameras_use_real_height(self):
        for sid,height in [(389,1000),(390,400),(391,100)]:
            report=dict(id=sid,note=f"Arden camera={height}.00m above={height}.00m")
            self.assertEqual(g.terrain.lens(report,dict(agl=height)),f"{height} m")
            with self.assertRaises(ValueError):
                g.terrain.lens(report,dict(agl=height-100))
