"""CPU-only hierarchy tests. Set SPACE_GPU_TRACE_ROOT=Saved/Review for real 23b validation."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE if (HERE/"gpu_frame_cost.py").is_file() else HERE.parent/"qa"))
try:
    import gpu_frame_cost as gpu
    import performance_review as review
finally:
    sys.path.pop(0)


QUEUE = "GPU0-Graphics0"
VIEW = dict(name="inlet", id=360, frames=20, frame_ms=58., gpu_ms=56.)


def frame(begin):
    """Test same names in different passes and a zero-self-time parent."""
    events = []
    def visit(name, own, *children):
        nonlocal begin
        t0 = begin
        event = dict(TimerName=name, ThreadName=QUEUE, Depth=str(len(stack)))
        events.append(event)
        stack.append(name)
        for child in children:
            visit(*child)
        stack.pop()
        begin += own / 1000
        event.update(StartTime=f"{t0:.9f}", EndTime=f"{begin:.9f}", Duration=f"{begin-t0:.9f}")
    stack = []
    visit("Frame", 1.,
          ("Scene", 0.,
           ("BasePass", 9., ("NaniteBasePass", 0., ("Nanite::BasePass", 3., ("Nanite::ShadeBinning", 1.)))),
           ("NaniteBasePass", 0., ("Nanite::EmitDepthTargets", 1.)),
           ("Nanite::VisBuffer", 0.,
            ("Nanite::DrawGeometry", 0.,
             ("MainPass", 3., ("NodeAndClusterCull", 1.), ("NodeAndClusterCull", 2.)),
             ("PostPass", 1., ("NodeAndClusterCull", .5)))),
           ("ShadowDepths", 2., ("Nanite::DrawGeometry", 0., ("MainPass", 2., ("NodeAndClusterCull", 1.)))),
           ("RenderDeferredLighting", 0., ("Lights", 0., ("DirectLighting", 2.,
              ("BatchedLights", 2.), ("UnbatchedLights", 1., ("%s", 0., ("ShadowProjectionOnOpaque", 1.)))))),
           ("LumenSceneLighting%s", 1., ("DirectLighting", 2.)),
           ("LumenSceneUpdate:", .5, ("Nanite::RasterizeLumenCards", .5, ("NodeAndClusterCull", 1.))),
           ("Hair", .5, ("HairInterpolation", .5)),
           ("PostProcessing", .5, ("TemporalSuperResolution(sg.AntiAliasingQuality=%d)", 1.)),
           ("VolumetricCloudShadow", .5),
           ("SingleLayerWater", .5, ("SLW::LumenReflections", .75)),
           ("Odd › custom/timer", .25, ("Odd › custom/timer", .25)),
           ("MainPass", 1.)))
    return events


def analysis():
    rows = [event for i in range(7) for event in frame(100.+.1*i)]
    return gpu.analyze(rows, [(100.,101.,"marker",VIEW)])[0]


def paths(nodes):
    out=[]
    for parent,name,own,group in nodes:
        path = (out[parent][0] if parent>=0 else ()) + (name,)
        out.append((path,own,group))
    return out


class Attribution(unittest.TestCase):
    def setUp(self):
        self.row=analysis()
        self.metrics=review.graphics(VIEW,self.row,QUEUE)
        self.h=self.metrics["hierarchy"]

    def test_original_name_groups_and_api_preserved(self):
        duration,incl,own=gpu.frame_cost(frame(0.))
        self.assertAlmostEqual(sum(own.values()),duration)
        self.assertAlmostEqual(self.row["mean_ms"],duration*1000)
        self.assertEqual(self.row["frames"],5)
        self.assertEqual(self.row["exclusive_ms"]["MainPass"],6.)
        self.assertEqual(self.row["inclusive_ms"]["MainPass"],10.)
        flat={key:value for key,value in self.row.items() if key!="scope_paths_ms"}
        self.assertEqual(review.graphics(VIEW,flat,QUEUE),
                         {k:v for k,v in self.metrics.items() if k!="hierarchy"})
        self.assertEqual(self.metrics["groups"][1],6.)
        self.assertEqual(len(self.metrics["groups"]),len(review.PASS_NAMES))
        self.assertIsNone(review.graphics(VIEW,None,QUEUE))

    def test_every_interval_once(self):
        g=self.h["groups"]
        for i,t in [(review.BASE,9.),(review.SHADING,4.),(review.VISIBILITY,7.5),
                    (review.NANITE,1.),(review.SHADOWS,6.),(review.LIGHTS,5.),
                    (review.LUMEN,5.75),(review.HAIR,1.),(review.TSR,1.),
                    (review.WATER,.5),(review.CLOUDS,.5),(review.OTHER,3.)]:
            with self.subTest(group=review.FUNCTIONS[i][0]):
                self.assertAlmostEqual(g[i],t)
        self.assertAlmostEqual(sum(g),self.row["mean_ms"])
        self.assertAlmostEqual(sum(n[2] for n in self.h["nodes"]),self.row["mean_ms"])

    def test_repeated_path_merges_and_untimed_ancestors_survive(self):
        rows=paths(self.h["nodes"])
        self.assertIn((("Frame","Scene"),0.,review.OTHER),rows)
        self.assertIn((("Frame","Scene","Odd › custom/timer","Odd › custom/timer"),.25,review.OTHER),rows)
        node=[(t,k) for p,t,k in rows if p[-1]=="NodeAndClusterCull"]
        self.assertCountEqual(node,[(3.,review.VISIBILITY),(.5,review.VISIBILITY),
                                    (1.,review.SHADOWS),(1.,review.LUMEN)])
        main=[(t,k) for p,t,k in rows if p[-1]=="MainPass"]
        self.assertCountEqual(main,[(3.,review.VISIBILITY),(2.,review.SHADOWS),(1.,review.OTHER)])

    def test_nested_owners_and_ambiguous_names(self):
        cases=[
            (review.OTHER,["NodeAndClusterCull","MainPass"]),
            (review.OTHER,["StochasticLighting"]),
            (review.SHADOWS,["ShadowDepths","RenderVirtualShadowMaps","Nanite::DrawGeometry","PostPass"]),
            (review.SHADOWS,["VirtualShadowMapMarkPages","FVirtualShadowMapArray::BeginMarkPages"]),
            (review.SHADOWS,["DirectLighting","Lights","ShadowProjectionOnOpaque"]),
            (review.LUMEN,["DiffuseIndirectAndAO","LumenScreenProbeGather","Integrate"]),
            (review.HAIR,["VisibilityCommands","HairGuideInterpolation"]),
            (review.HAIR,["DirectLighting","HairStrands::TransmittanceMask"]),
            (review.CLOUDS,["CaptureConvolveSkyEnvMap","RenderCloud","Capture"]),
            (review.VISIBILITY,["Nanite::VisBuffer","Nanite::DrawGeometry","PostPass","InstanceCulling"]),
        ]
        for owner, names in cases:
            with self.subTest(names=names):
                self.assertEqual(review.path_group(["Frame","Scene",*names]),owner)

    def test_invalid_tree_never_silently_falls_back(self):
        for index,column,bad in [(0,0,0),(0,1,"Scene"),(1,0,1),(3,0,-1),(2,0,True),
                                 (2,1,""),(2,2,-.5),(2,3,float("nan")),(2,2,None),
                                 (2,3,"1.0"),(3,3,4.1),(2,0,0)]:
            r=deepcopy(self.row)
            r["scope_paths_ms"][index][column]=bad
            with self.subTest(index=index,column=column,bad=bad),self.assertRaises(ValueError):
                review.graphics(VIEW,r,QUEUE)
        for replacement in (None,[],{},[["Frame",1]],self.row["scope_paths_ms"]*2):
            with self.assertRaises(ValueError):
                review.graphics(VIEW,dict(self.row,scope_paths_ms=replacement),QUEUE)

    def test_reconciles_both_marginals_even_when_total_is_preserved(self):
        r=deepcopy(self.row)
        r["inclusive_ms"]["Scene"]+=.05
        with self.assertRaisesRegex(ValueError,"inclusive_ms"):
            review.graphics(VIEW,r,QUEUE)
        r=deepcopy(self.row)
        r["exclusive_ms"]["ShadowDepths"]+=.1
        r["exclusive_ms"]["MainPass"]-=.1
        with self.assertRaisesRegex(ValueError,"exclusive_ms"):
            review.graphics(VIEW,r,QUEUE)
        r=deepcopy(self.row)
        r["scope_paths_ms"][2][1]="New name"
        with self.assertRaisesRegex(ValueError,"disagree"):
            review.graphics(VIEW,r,QUEUE)


class RealExports(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("SPACE_GPU_TRACE_ROOT"),"Optional 23b Insights exports")
    def test_arden_and_pelagos(self):
        root=Path(os.environ["SPACE_GPU_TRACE_ROOT"])
        expected={
            383:(50,80.981,46.381,12.406,2.526,2.292,6.048,.447,.223),
            360:(13,71.053,13.980,28.198,2.108,5.222,5.723,.462,1.885),
            24: (21,59.695,18.565,3.118,.413,3.515,6.153,7.136,3.905)}
        hits=set()
        for name in ("fieldraw04_23b","pelagos04_23b"):
            folder=root/name
            views=json.loads((folder/"raw/auto_qa_metrics.json").read_text())["views"]
            intervals=gpu.windows((folder/"auto_qa.log").read_text().splitlines(),views)
            measured=gpu.analyze(gpu.events(root/(name+"_gpu.csv.gz")),intervals,QUEUE)
            original=json.loads((folder/"gpu_frame_cost.json").read_text())["views"]
            self.assertEqual(len(measured),len(views))
            self.assertEqual(len(original),len(views))
            for view,r,old in zip(views,measured,original):
                with self.subTest(stage=view["id"]):
                    self.assertTrue(all(r[k]==v for k,v in old.items()))
                    h=review.graphics(view,r,QUEUE)["hierarchy"]
                    self.assertAlmostEqual(sum(h["groups"]),r["mean_ms"],delta=.00051)
                    if view["id"] not in expected:
                        continue
                    hits.add(view["id"])
                    frames,ms,*values=expected[view["id"]]
                    self.assertEqual((r["frames"],r["mean_ms"]),(frames,ms))
                    for index,v in zip((review.BASE,review.VISIBILITY,review.SHADING,review.SHADOWS,
                                        review.LUMEN,review.LIGHTS,review.HAIR),values):
                        self.assertAlmostEqual(h["groups"][index],v,delta=.00051)
                    for path,cost,owner in paths(h["nodes"]):
                        if "ShadowDepths" in path:
                            self.assertEqual(owner,review.SHADOWS)
                        elif "Nanite::VisBuffer" in path:
                            self.assertEqual(owner,review.VISIBILITY)
                        elif "Nanite::BasePass" in path:
                            self.assertEqual(owner,review.SHADING)
        self.assertEqual(hits,set(expected))


if __name__=="__main__":
    unittest.main()
