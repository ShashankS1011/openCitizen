"""Synthetic UE Insights traces with known queue wall and exclusive pass costs."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"qa"))
try:
    import gpu_frame_cost as gpu
finally:
    sys.path.pop(0)


QUEUE = "GPU0-Graphics0"
COMPUTE = "GPU0-Compute0"
INIT = "[2026.12.14-23.59.58:000][  0]LogLoad: (Engine Initialization) Total time: 8.00 seconds"


def stamp(time, message, frame=501):
    return f"[2026.12.15-00.00.{time}][{frame:3d}]LogAutoQA: Display: {message}"


def view(stage=383, frames=40, ms=50.):
    return dict(id=stage, name=f"{stage}_meadow", frames=frames, frame_ms=ms, gpu_ms=8.25)


def scope(name, begin, end, depth, thread=QUEUE):
    return dict(ThreadName=thread, TimerName=name, StartTime=f"{begin:.9g}", EndTime=f"{end:.9g}",
                Duration=f"{end-begin:.9f}", Depth=str(depth))


def marker(stage=383, seq=1, end=20., n=40, us=2_000_000, thread="GameThread"):
    return scope(f"AutoQA.MeasureEnd stage={stage} seq={seq} frames={n} elapsed_us={us}",
                 end, end+.01, 4, thread)


def tree(t):
    # Repeated names, a hole in Scene, and top-level unscoped time.
    # Frame=10, Scene=8, BasePass=4, mesh instances=1+1 and FX=2 ms.
    def event(label, begin, end, depth):
        return scope(label, t+begin*.001, t+end*.001, depth)
    return [event("Frame", 0, 10, 0), event("Scene", 1, 9, 1),
            event("BasePass", 1, 5, 2), event("Mesh, batch", 1, 2, 3),
            event("Mesh, batch", 3, 4, 3), event("FX", 6, 8, 2)]


def write_csv(path, rows):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "wt", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class FrameMatching(unittest.TestCase):
    def test_same_frame_hint_beats_inspection_delay(self):
        log = [INIT, stamp("09:002", "[auto-qa] PEOPLE #383", frame=500),
               stamp("09:700", "[auto-qa] PEOPLE #384"),
               stamp("10:000", "[auto-qa] PEOPLE #383"), stamp("10:002", "[auto-qa] MEMORY #383"),
               stamp("10:145", "[auto-qa] VIEW #383")]
        a,b,method,_ = gpu.windows(log, [view()])[0]
        self.assertEqual(method, "initialization clock")
        self.assertAlmostEqual(a, 18.35)
        self.assertAlmostEqual(b, 19.65)
        old = gpu.windows([log[0], log[-1]], [view()])[0]
        self.assertAlmostEqual(old[1]-b, .145)

    def test_earlier_diagnostic_log_and_exact_trace_marker(self):
        log = [INIT, stamp("10:000", "[auto-qa-gpu] "+marker()["TimerName"]+" game_frame=501"),
               stamp("10:004", "[auto-qa] PEOPLE #383"), stamp("10:145", "[auto-qa] VIEW #383")]
        self.assertAlmostEqual(gpu.windows(log,[view()])[0][1],19.65)
        a,b,method,_ = gpu.windows(log,[view()],[marker(end=19.99)])[0]
        self.assertEqual(method,"marker")
        self.assertAlmostEqual(a,18.14)
        self.assertAlmostEqual(b,19.84)

    def test_marker_sequence_includes_skipped_and_repeated_stages(self):
        views = [view(), dict(id=99,skipped=True,frames=0), view()]
        marks = [marker(seq=3,end=24.), marker(seq=1,end=20.)]
        ranges = gpu.windows([], views, marks, require_markers=True)
        self.assertEqual([round(x[1],3) for x in ranges],[19.85,23.85])
        with self.assertRaises(ValueError):
            gpu.windows([], views, [marks[0], marks[0]])

    def test_reject_wrong_sequence_duration_count_thread_and_clock(self):
        invalid = [marker(seq=0),marker(seq=2),marker(stage=1),marker(us=2_001_000),marker(n=39),
                   marker(thread=COMPUTE),marker(end=float("nan")),
                   dict(marker(), TimerName=marker()["TimerName"].replace("AutoQA.", "AutoQAx"))]
        for row in invalid:
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    gpu.windows([INIT,stamp("10:145","[auto-qa] VIEW #383")],
                                [view()], [row], require_markers=True)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            gpu.windows([], [view(),view(384)], [marker(),marker(stage=384,seq=2,end=20.3)])

    def test_duration_rounding_scales_with_frame_count(self):
        # 1,200 frames at exactly 60 fps round to 16.67 ms in AutoQA JSON.
        a,b,*_ = gpu.windows([], [view(frames=1200,ms=16.67)],
                             [marker(n=1200,us=20_000_000,end=35.)])[0]
        self.assertAlmostEqual(a,15.08)
        self.assertAlmostEqual(b,34.92)
        with self.assertRaisesRegex(ValueError,"Too few steady"):
            gpu.windows([INIT,stamp("10:145","[auto-qa] VIEW #383")],[view(frames=15,ms=16.67)])


class QueueScopes(unittest.TestCase):
    def test_export_edges_and_other_queues(self):
        rows = tree(1.)[:2]+tree(2.)+[scope("Frame",.5,4.,0,COMPUTE)]+tree(3.)[:2]
        frames = list(gpu.complete_frames(rows, QUEUE))
        self.assertEqual(len(frames),1)
        self.assertEqual(frames[0][0],2.)
        self.assertEqual(len(frames[0][2]),6)

    def test_window_edges_exclusive_and_inclusive(self):
        rows = [scope("Before",.9,.91,0)]
        for t in (1.,1.1,1.2,1.3,1.4,1.5):
            rows.extend(tree(t))
            rows.append(scope("Async",t,t+.01,1,COMPUTE))
        rows.append(scope("After",1.6,1.61,0))
        result = gpu.analyze(rows, [(1.005,1.505,"marker",view())])[0]
        self.assertEqual((result["frames"],result["mean_ms"],result["median_ms"]),(4,10.,10.))
        self.assertEqual(result["recorded_ms"],8.25)
        self.assertEqual(result["recorded_frame_ms"],50.)
        self.assertEqual(result["exclusive_ms"],
                         {"Frame":2., "Scene":2., "BasePass":2., "Mesh, batch":2., "FX":2.})
        self.assertEqual(result["inclusive_ms"],
                         {"Frame":10., "Scene":8., "BasePass":4., "Mesh, batch":2., "FX":2.})
        with self.assertRaisesRegex(ValueError,"only 3 whole frames"):
            gpu.analyze(rows,[(1.105,1.505,"marker",view())])

    def test_duration_preserves_rounded_submicrosecond_work(self):
        rows = [scope("Frame", 120.,120.01,0), scope("Tiny",120.,120.0000004,1)]
        self.assertEqual(rows[1]["StartTime"],rows[1]["EndTime"])
        seconds,incl,own = gpu.frame_cost(rows)
        self.assertAlmostEqual(seconds,.01)
        self.assertAlmostEqual(incl["Tiny"],.0000004,places=10)
        self.assertAlmostEqual(sum(own.values()),seconds)
        for row in rows:
            del row["Duration"]
        self.assertAlmostEqual(gpu.frame_cost(rows)[2]["Frame"],.01)

    def test_same_name_overlap_missing_parent_and_outside_children(self):
        root=tree(1.)[0]
        errors = [
            [root],
            [root,scope("Missing",1.001,1.002,2)],
            [root,scope("Straddle",1.009,1.015,1)],
            [root,scope("Pass",1.001,1.004,1),scope("Pass",1.003,1.005,1)],
            [root,scope("Pass",1.001,1.004,1),scope("Child",1.003,1.005,2)],
            [root,scope("Bad",1.002,1.001,1)],
            [root,dict(tree(1.)[1],Duration="nan")],
            [root,dict(tree(1.)[1],Duration="1.0")],
        ]
        for frame in errors:
            with self.subTest(frame=frame):
                with self.assertRaises(ValueError):
                    gpu.frame_cost(frame)

    def test_compressed_export_and_strict_marker_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"auto_qa.log").write_text("")
            (root/"raw").mkdir()
            (root/"raw/auto_qa_metrics.json").write_text(json.dumps({"views":[view()]}))
            events,marks,out=root/"gpu.csv.gz",root/"cpu.csv",root/"cost.json"
            rows=[]
            for i in range(6):
                rows.extend(tree(18.3+.15*i))
            write_csv(events, rows)
            write_csv(marks, [marker()])
            cmd=[sys.executable,"-B",gpu.__file__,root,events,"--markers",marks,"--output",out]
            proc=subprocess.run(cmd,capture_output=True,text=True,check=True)
            self.assertIn("RHI busy 8.25 ms",proc.stdout)
            result=json.loads(out.read_text())
            self.assertEqual(result["queue"],QUEUE)
            self.assertEqual(result["views"][0]["frames"],4)
            self.assertEqual(result["views"][0]["exclusive_ms"]["Mesh, batch"],2.)
            marks.write_text("TimerName,ThreadName\n")
            with self.assertRaisesRegex(ValueError,"Missing TimingInsights"):
                list(gpu.events(marks))


if __name__ == "__main__":
    unittest.main()
