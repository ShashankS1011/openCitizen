import copy
import unittest
from Tools.qa import pilot_frame_cost as pf


class FlightCost(unittest.TestCase):
    def setUp(self):
        self.data=dict(ok=True,complete=True,screenshots=6,failure_count=0,samples=[])
        trace=["[2026.12.15-08.19.10:000][  0]LogLoad: (Engine Initialization) Total time: 10.00 seconds"]

        def event(t,frame,content):
            ms=int(round(1000*t))
            trace.append(f"[2026.12.15-08.19.{20+ms//1000:02d}:{ms%1000:03d}][{(952+frame)%1000:3d}]LogRaiderAir: Display: [raider-air] meadow ok {content}")
        event(0,0,"Wyvern over Arden after 11.22 s pre-roll, settled=1")
        for name,time,height in zip(pf.PHOTO,(2,13,21,23,27,33),(1000,400,100,65,34,37)):
            self.data["samples"].append(dict(time_s=time,camera_agl_m=height,width=1920,height=1080,fov_deg=90,image=name))
            event(time,25*time,f"{name} t {time:.2f} eye {height:.2f} m, ship")
        self.data["samples"].append(dict(time_s=36,camera_agl_m=37,width=1920,height=1080,fov_deg=90))
        event(36.04,901,"900 post-camera ticks, 0 bad seats/HUD, 0 stale eyes (peak 0.00 cm), 0 cuts")
        self.log="\n".join(trace)

    def test_counter_wrap_and_queue(self):
        summary=pf.flight(self.log,self.data)
        self.assertEqual(summary["frames"],900)
        self.assertEqual(summary["legs"][0]["fps"],25.)
        self.assertEqual(summary["legs"][-1]["frames"],75)
        def trace():
            for j in range(500,1400):
                start=.04*j
                for depth,name in enumerate(("Frame","Scene","BasePass")):
                    yield dict(ThreadName="GPU0-Graphics0",TimerName=name,StartTime=start,EndTime=start+.04,
                               Duration=.04,Depth=depth)
        costs=pf.trace_cost(summary,trace())
        self.assertEqual(len(costs),7)
        for leg in costs:
            self.assertEqual(leg["mean_ms"],40.)
            self.assertEqual(leg["exclusive_ms"]["BasePass"],40.)
        with self.assertRaises(ValueError):
            pf.trace_cost(summary,[])

    def test_simulation_time_cap_requires_an_independent_gpu_stall(self):
        # One 1.4 s queue stall, clamped to .4 s. Keep the six original
        # gate timestamps between the game log and camera samples.
        import datetime as dt
        sparse={round(s["time_s"]*25):s for s in self.data["samples"]}
        dense=[]
        for i in range(1,901):
            row=dict(sparse.get(i,self.data["samples"][-1]))
            current=i*.04
            if i<=25:
                current*=.64
            row.update(time_s=current,frame_ms=1000*(current-(dense[-1]["time_s"] if dense else 0.)))
            dense.append(row)
        take=dict(self.data,samples=dense)
        def delay(line):
            stamp=dt.datetime.strptime(line[1:24],pf.STAMP)
            if stamp.second<22:
                return line
            later=stamp+dt.timedelta(seconds=1)
            return "["+later.strftime(pf.STAMP)[:23]+line[24:]
        log="\n".join(map(delay,self.log.splitlines()))
        with self.assertRaises(ValueError):
            pf.flight(log,take)
        for bad in [[(24.,25.4)],[(20.64,21.44)],[(20.64,22.04),(20.9,21.4)]]:
            with self.assertRaises(ValueError):
                pf.flight(log,take,long_frames=bad)
        report=pf.flight(log,take,long_frames=[(20.64,22.04)])
        self.assertTrue(report["clamped_and_verified"])
        self.assertEqual(report["legs"][0]["pauses_ms"],[1400.])
        self.assertAlmostEqual(report["elapsed_s"],37.04)
        self.assertAlmostEqual(report["fps"],900/37.04,places=2)

    def test_clock_rejects_skips_and_clipped_wall_steps(self):
        rows=[dict(flight_tick=i+1,wall_s=.05*(i+1),wall_ms=50.) for i in range(100)]
        raw=pf.post_actor_clock(rows,100)
        self.assertEqual(raw["p99_ms"],50.)
        for k,v in (("flight_tick",3),("wall_s",.42),("wall_ms",40.)):
            wrong=copy.deepcopy(rows)
            wrong[23][k]=v
            with self.assertRaises(ValueError):
                pf.post_actor_clock(wrong,100)
        with self.assertRaises(ValueError):
            pf.post_actor_clock(rows[:-1],100)

    def test_clock_or_gate_corruption(self):
        for log in [self.log+" fatal error:",self.log.replace("900 post-camera","899 post-camera"),
                    self.log.replace("06_level","06_lift"),self.log.replace("0 cuts","1 cuts"),
                    self.log.replace("eye 100.00","eye 106.00"),self.log.replace("08.19.33","08.19.34"),
                    self.log.replace(" t 13.00"," t 13.50"),self.log+self.log]:
            with self.assertRaises(ValueError):
                pf.flight(log,self.data)
        for field,val in (("width",1280),("fov_deg",73.),("time_s",-1.)):
            broken=copy.deepcopy(self.data)
            broken["samples"][-1][field]=val
            with self.assertRaises(ValueError):
                pf.flight(self.log,broken)

