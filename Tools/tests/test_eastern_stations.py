"""Probe exported station stairs, traffic clearance and real walk connections."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import assembly, station_yards
from Tools.sites.city_gen_v2.districts.crossings_traffic import Traffic
from Tools.sites.city_gen_v2.districts.station_yards import (
    datum,
    foundations,
    passages,
    places,
    quays,
)
from Tools.sites.city_gen_v2.districts.station_yards.outer import (
    CHANNEL,
    DELTA,
    KILN,
    LOFT,
    ROUTES,
    UPTOWN,
)
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.quarters.publish import read
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.east_foundry import INGRESS, ORIGIN
from Tools.sites.city_gen_v2.urban_blocks.verify.design import sample_floor
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def job(route):
    x, y, z = route.join
    return dict(
        bid=route.block,
        labels=[route.anchor],
        walks=[[route.block, 15, x, y, z, x, y + 1, z]],
        placements=[],
        activity=[dict(wealth=0.6, seediness=0.15, district="dock", trade="shipping")],
    )


class Surface(Triangles):
    def __init__(self, piece, path):
        x, y, z, yaw = piece.origin
        faces = read_triangles(path.read_bytes())
        # Reject double posts or duplicated panels on shared endpoints.
        if len(np.unique(faces.reshape(-1, 9).round(4), axis=0)) != len(faces):
            raise ValueError(f"Duplicate triangles in {path.name}")
        self.index_faces(faces @ matrix(yaw) + [x, y, z])

    def scene(self, walks):
        return self

    def who(self, face):
        return "station"


class EasternStations(unittest.TestCase):
    def test_exact_occupied_shop_not_a_nearby_footprint(self):
        j = job(UPTOWN)
        passages.joint(UPTOWN, j)
        with self.assertRaisesRegex(ValueError, "Missing signed"):
            passages.joint(UPTOWN, dict(j, labels=["shop shop7 street0.12"]))
        j["walks"][0][4] -= 0.001
        with self.assertRaisesRegex(ValueError, "Missing signed"):
            passages.joint(UPTOWN, j)

    def test_foundry_reuses_complete_street_survey(self):
        a, b = [[*np.round(ORIGIN.xy(*INGRESS[i]), 5), 17.64] for i in (-1, 0)]
        via = [*ORIGIN.xy(172.0, 74.0), 17.64]
        road = [113, 10, *a, *via, *b]
        reverse = [113, 10, *b, *via, *a]
        for row in (road, reverse):
            np.testing.assert_array_equal(quays.foundry([row]), [a, via, b])
        short = [113, 10, *a, *b]
        wrong = [113, 14, *a, *via, *b]
        close = [*road[:-1], b[-1] + 0.001]
        for walks in ([], [short], [wrong], [close], [road, reverse]):
            with self.assertRaisesRegex(ValueError, "Foundry"):
                quays.foundry(walks)

    def test_vehicle_clearance_includes_invisible_proxy_and_service_routes(self):
        traffic = Traffic(read(survey.GEOMETRY), survey.load("streets")["lanes"])
        for p in (LOFT, CHANNEL, KILN):
            x, y = p.centre
            for material in (-1, None):
                model = kit.studio()
                model.box(
                    x,
                    y,
                    p.top - 2.0,
                    0.2,
                    0.2,
                    0.2,
                    model.steel if material is None else material,
                    material == -1,
                )
                with self.assertRaisesRegex(ValueError, "headroom"):
                    foundations.envelope(traffic, p, model)
        model = kit.studio()
        model.box(0.0, 0.0, 0.0, 0.2, 0.2, 0.2, model.graphite, True)
        route = np.array([DELTA.world(0.0, i, -1.0) for i in (-5.0, 5.0)])
        with self.assertRaisesRegex(ValueError, "Moving service"):
            foundations.envelope(SimpleNamespace(routes=[route]), DELTA, model)

    def test_export_stage_stairs_decks_and_programmed_stops(self):
        jobs = [job(route) for route in ROUTES]
        with TemporaryDirectory() as root:
            path = Path(root)
            library = path / "meridian_works"
            library.mkdir()
            stage = station_yards.stage(path, jobs)
            self.assertEqual(len(stage["placements"]), 4)
            with self.assertRaisesRegex(ValueError, "already"):
                station_yards.stage(path, jobs)
            parts = {p["id"]: p for p in stage["parts"]}
            self.assertEqual(len(parts), 4)
            for j, route in zip(jobs, ROUTES, strict=True):
                self.assertEqual(j["placements"], [[p.part, list(p.origin)] for p in route.pieces])
                for piece in route.pieces:
                    self.check_piece(library, piece, j, parts[piece.part])
            stage["assemblies"] = jobs
            assembly.remove_crossings(stage)
            self.assertFalse(stage["parts"])
            self.assertFalse(stage["placements"])
            self.assertTrue(all(not j["placements"] for j in jobs))

    def check_piece(self, library, p, j, spec):
        self.assertTrue(2000 < spec["triangles"] < 35000)
        self.assertTrue(0 < spec["collision_triangles"] < spec["triangles"])
        visual = library / (p.part + ".glb")
        for metrics in measure(visual).values():
            self.assertFalse(
                {k: v for k, v in metrics.items() if k not in ("triangles", "area_m2") and v}
            )
        # The last risers meet existing municipal pavements. Test all
        # freestanding treads here. connect also tests both transitions on
        # the installed sidewalks and recheck repeats with roadside objects.
        if p is DELTA:
            through = np.array([p.world(*xyz) for xyz in p.stair.down()][:-2])
        else:
            through = np.array(p.crossing()[2:-2])
        scenes = [Surface(p, file) for file in (library / (p.part + "_c.glb"), visual)]
        for surface in scenes:
            passages.checked(surface, [Walk(0, 15, through, None)])
        # A few centimetres of exposed support on a step can clear a
        # walking capsule yet still protrude into the top of the tread.
        for flight in ([p.stair] if p is DELTA else [p.stair, p.opposite]):
            # Navigation samples now sit inside the step, away from a shared
            # edge. Independently probe the exact middle of each physical
            # tread, including the first and last on every flight.
            axis = (flight.x, flight.y, 0.0, flight.yaw)
            for start, level, _ in flight.flights():
                middle = np.array([
                    p.world(*datum.point(axis, start + (k - 0.5) * flight.going,
                                         0.0, level - k * flight.rise))
                    for k in range(1, flight.rise_count)
                ])
                for surface in scenes:
                    np.testing.assert_allclose(contact(surface, middle), 0.0, atol=0.002)
        count = 0
        for walks, labels, place in places.plan(p, j, through):
            self.assertEqual(place["walk"], walks[0].index)
            self.assertTrue(labels[0].startswith("visit station "))
            for surface in scenes:
                passages.checked(surface, walks)
            for branch, slot in zip(walks, place["slots"], strict=True):
                count += 1
                np.testing.assert_array_equal(branch.points[0], slot["approach"])
                self.assertIn(branch.points[-1].tolist(), through.tolist())
                if slot["use"] == "seat":
                    point = np.array(slot["point"]) + [0.0, 0.0, slot["seat_height"]]
                    h, _, _ = sample_floor(scenes[0], np.stack((point, point)))
                    self.assertAlmostEqual(h[0], point[2], places=4)
        self.assertEqual(count, {LOFT: 3, CHANNEL: 1}.get(p, 0))


if __name__ == "__main__":
    unittest.main()
