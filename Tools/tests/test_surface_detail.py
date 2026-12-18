"""Repeatability checks for the ground-level AutoQA cameras. No UE required."""
import json
import math
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'Source/SpaceGame/Private'
PATHS = (SRC / 'SpaceSurfaceDetail.h').read_text()
QA = (SRC / 'SpaceAutoQA.cpp').read_text()


def parse_lenses():
    row = r'\{FSpaceSystem::(\w+), \{([^}]+)\}, ([\d.-]+), ([\d.]+), ([\d.-]+), (\d+)\.f(?:, TEXT\("([^"]+)"\))?\}'
    for world, station, az, height, pitch, fov, landmark in re.findall(row, PATHS):
        yield (world, tuple(map(float, station.split(','))), float(az),
               float(height), float(pitch), float(fov), landmark)


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


def dot(a, b):
    return sum(i*j for i, j in zip(a, b))


def unit(a):
    return tuple(i/math.hypot(*a) for i in a)


class SurfaceDetails(unittest.TestCase):
    def test_stages(self):
        rows = re.findall(r'\{(\d+), TEXT\("surface_detail"\), TEXT\("([^"]+)"\), '
                          r'TEXT\("([^"]+)"\), ([\d.]+), ([\d.]+), false, EMotionKind::None', QA)
        self.assertEqual([int(k) for k, *_ in rows], list(range(366, 382)))
        for k, label, path, settle, duration in rows:
            self.assertTrue(label.startswith(k + '_'))
            self.assertEqual(path, label + '.png')
            self.assertIn('case ' + k + ':', QA)
            self.assertGreater(float(settle), 2)
            if k == '368':
                self.assertGreater(float(duration), 6)
        self.assertEqual([item[0] for item in parse_lenses()],
                         ['Kharis']*6 + ['Home']*3 + ['Vesper']*2 + ['Cinder']*2 + ['Pelagos'])

    def test_river_relief_matches_original_frame(self):
        rows = re.findall(r'\{(\d+), TEXT\("river_detail"\), TEXT\("(\w+)"\)', QA)
        self.assertEqual(rows, [(str(i), f'{i}_arden_bank_{kind}')
                                for i, kind in enumerate(('left', 'right', 'slide'), 386)])
        self.assertIn('RiverBank = 376;', PATHS)
        self.assertIn('return Lenses[RiverBank - Dolly];', PATHS)
        self.assertIn('IsMoving(Spec.Id)', QA)
        for i, name in rows:
            self.assertIn(f'case {i}:', QA)
            self.assertIn(name + '.png', QA)

    def test_ground_fills_lower_frame_with_a_visible_horizon(self):
        for world, station, _, height, pitch, fov, landmark in parse_lenses():
            with self.subTest(world=world, station=station):
                if not landmark:
                    self.assertAlmostEqual(math.hypot(*station), 1, places=9)
                self.assertGreaterEqual(height, .20)
                self.assertLessEqual(height, 1.70)
                half_v = math.atan(math.tan(math.radians(fov/2)) * 9/16)
                down = math.radians(-pitch)
                near_ground = height / math.tan(half_v + down)
                self.assertTrue(.30 < near_ground < 3.0, near_ground)
                self.assertGreater(half_v, down)
                self.assertGreater(down, half_v * .29)

    def test_horizontal_stereo_offset_and_lateral_move(self):
        # At centimetre scale independently evaluating the ground under
        # each camera would pitch their epipolar lines apart on the dune.
        _, up, az, _, pitch, fov, _ = next(parse_lenses())
        east = unit(cross((0, 0, 1), up))
        north = cross(up, east)
        a, p = math.radians(az), math.radians(pitch)
        forward = tuple(x*math.sin(a) + y*math.cos(a) for x, y in zip(east, north))
        right = unit(cross(forward, up))
        optical = tuple(x*math.cos(p) + z*math.sin(p) for x, z in zip(forward, up))
        self.assertAlmostEqual(dot(optical, right), 0., places=11)
        self.assertAlmostEqual(dot(up, right), 0., places=11)
        baseline = float(re.search(r'BaselineM = ([\d.]+)', PATHS)[1])
        track = float(re.search(r'TrackM = ([\d.]+)', PATHS)[1])
        self.assertAlmostEqual(baseline, .12)
        self.assertAlmostEqual(track, 1.20)
        self.assertIn('CentreM + Right * OffsetM', PATHS)
        self.assertIn('Lenses[FMath::Max(0, Id - Dolly)]', PATHS)
        self.assertIn('Camera->SetActorLocation(GAutoQA.Surface.Move(', QA)
        # Full HD horizontal disparity for a point two metres ahead.
        delta_px = baseline * 960 / (2 * math.tan(math.radians(fov/2)))
        self.assertTrue(85 < delta_px < 100)

    def test_verges_face_the_real_gate_and_courtyard(self):
        for _, (x, y, _), az, _, _, fov, landmark in parse_lenses():
            if not landmark:
                continue
            place = json.loads((ROOT / 'Content/Places' / (landmark + '.json')).read_text())
            if landmark == 'mos_karran_v2':
                gate = place['fortified_perimeter_wall']['gates'][0]['centre']
                yards = json.loads((ROOT / 'Content/Data/Caravan.json').read_text())
                self.assertTrue(all(math.hypot(x-row[1], y-row[2]) > 4.
                                    for row in yards['instances']))
            else:
                gate = next(row[2:5] for row in place['instances']
                            if 'courtyard_arch_8m' in place['blocks'][row[0]] and row[3] < 0)
                self.assertTrue(any('gravel_dirt_track' in place['blocks'][row[0]]
                                    and 3 < math.hypot(x-row[2], y-row[3]) < 7
                                    for row in place['instances']))
            bearing = math.degrees(math.atan2(gate[0]-x, gate[1]-y))
            self.assertLess(abs(bearing-az), .12*fov)


if __name__ == '__main__':
    unittest.main()
