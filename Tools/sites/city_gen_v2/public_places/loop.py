"""A scenic ferry circuit in Crescent Bay with two walkable termini.

Plan coordinates are metres measured from the Crown Quay landing mark
along the local quay. Positive Y points inland and +X is the ship's bow.
At either landing the door faces inland. Boats turn in open water.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from ..coastal_service import FERRY, FREEBOARD, PLAN_RADIUS_M, tide
from ..next_routes import transform
from ..skyline import object_path
from ..walkin_survey import ROOT

FOLDER = "/Game/Art/Modular/PublicPlaces"
KIT = ROOT/"SourceAssets/generated/loc_kit/public_places"
GEOM = ROOT/"Content/Data/World/meridian_next_geometry.json"
QUAY = (28.24,-77.708)
EAST = (186.,-29.)
MALL_Y = 29.6
SLIPS = (QUAY,EAST)
NAME = ("Crown Quay","East Market")
GANGWAY = "pp01_bay_steps"
JETTY = "pp01_east_market"
DOOR = "pp01_tide_gate"
CABIN = "pp01_glasshouse"
ARCADE = "pp01_arcade"
STEP_SEC = .25
GATE_Y = 4.27
CAB_Y = 3.486
SHUT = 1.089
OPEN = 3.29
SEATS = "mkf_civic_planter_bench_4m"
# Seats face the water. The centre aisle continues through the cupola
# and the turn toward the public stair stays open.
SEATING = ((-6.12, 4.65,0.),(6.12,4.65,0.), (5.69,-4.42,0.))


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"


def station(dock,x,y):
    p = transform(dock["centre"],dock["yaw_deg"],(x,y,0.))
    # (Boat, steps and market of this bay keep the heights they were planned with. On the larger planet the sea stands 6 cm higher here.)
    p[2] = round(tide(*p[:2],PLAN_RADIUS_M),3)
    return p


def heights(dock):
    return tuple(round(station(dock,*q)[2]+FREEBOARD,3) for q in SLIPS)


def route(inbound=False):
    """Timed clamped splines through the two fairways. Do not auto-align
    heading with velocity when a launch is moving sideways at the slip.
    Interpolate the return heading continuously through -180 degrees.
    """
    if inbound:
        return [
            (0.,*EAST,0.),(4.,190.,-35.,-7.),(11.,220.,-56.,-41.),
            (17.,245.,-97.,-74.),(23.,246.,-155.,-110.),
            (29.,204.,-206.,-157.), (35.,130.,-224.,-179.),
            (42.,36.,-221.,-183.),(48.,-28.,-209.,-203.),
            (54.,-64.,-168.,-260.), (59.,-59.,-128.,-306.),
            (64.,-27.,-104.,-342.),(70.,17.5,-94.,-357.),
            (74.,27.79,-84.,-360.),(78.,*QUAY,-360.)]
    return [
        (0.,*QUAY,0.),(5.,32.,-88.,-12.),(10.,55.,-109.,-23.),
        (16.,99.,-118.,2.),(22.,148.,-108.,23.),
        (28.,178.,-76.,56.),(33.,185.,-44.,33.),(39.,*EAST,0.)]


def evaluate(inbound,step=STEP_SEC):
    keys = np.asarray(route(inbound))
    t = np.arange(0.,keys[-1,0]+step*.1,step)
    return CubicSpline(keys[:,0],keys[:,1:],bc_type="clamped")(t)


def schedule(dock,inbound):
    result = []
    for x,y,yaw in evaluate(inbound):
        p = station(dock,x,y)
        result.append(p+[round(dock["yaw_deg"]+yaw,5)])
    return result


def stop_frame(dock,which):
    return station(dock,*SLIPS[which]), dock["yaw_deg"]


def upper_deck(dock):
    # Clear the existing metre-high market wall on a shallow landing.
    return round(dock["centre"][2]+1.29,3)


def height_over_market(dock):
    return round(upper_deck(dock)-heights(dock)[1],3)


def compile_service(site,dock):
    assert dock["number"]==1 and abs(dock["ferry"]["end"]+QUAY[1]+11.8)<.003
    legs = [schedule(dock,i) for i in (0,1)]
    stool = site["blocks"][site["block_part_ids"].index(SEATS)]
    z = height_over_market(dock)
    seats = [[x,MALL_Y-EAST[1]+y,round(z+FREEBOARD,3),angle] for x,y,angle in SEATING]
    return dict(schema="crescent_bay_v1",boat=object_path(FERRY),
                stairs=package(GANGWAY),market=package(JETTY),gate=package(DOOR),gate_glass=package(DOOR+"_glass"),
                cabin=package(CABIN),glass=package(CABIN+"_glass"),
                arcade=package(ARCADE),origin=dock["centre"]+[dock["yaw_deg"]],
                bench=stool,seating=seats,
                leaf_shut=SHUT,leaf_open=OPEN,gate_y=GATE_Y,cabin_y=CAB_Y,
                departures=legs,interval_s=STEP_SEC,freeboard_m=FREEBOARD)


def main():
    import argparse
    import json
    from ..coastal_service import sailing_routes
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--site",type=Path,default=ROOT/"Content/Places/meridian_next_v2.json")
    ap.add_argument("--out",type=Path,help="Optional staging path for a candidate")
    args=ap.parse_args()
    site=json.loads(args.site.read_text())
    if site["name"] != "meridian_next_v2":
        raise ValueError("A harbour timetable can only be applied to Meridian NEXT")
    dock=next(d for c in json.loads(GEOM.read_text())["chunks"] for d in c.get("berths",()) if d["number"]==1)
    high=site["high_line"]
    high.update(harbour_traffic=sailing_routes(dock),scenic=compile_service(site,dock))
    (args.out or args.site).write_text(json.dumps(site,separators=(",",":"),allow_nan=False))
    print([len(leg) for leg in high["scenic"]["departures"]],"samples")

if __name__ == "__main__":
    main()
