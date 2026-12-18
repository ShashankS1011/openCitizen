"""Project real place reports through the optional outpost lenses, without UE."""
from itertools import product
import json
import math
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / 'Source/SpaceGame/Private'
PLACES = ROOT / 'Content/Places'
QA = (PRIVATE / 'SpaceAutoQA.cpp').read_text()
VIEWS = (PRIVATE / 'SpaceOutpostViews.h').read_text()


def parse_locations():
    lens = r'\{\{([^}]+)\}, \{([^}]+)\}, (\d+)\.f\}'
    site = r'\{TEXT\("([^"]+)"\), FSpaceSystem::(\w+),\s*' + lens + r',\s*' + lens

    def layout(a, b, fov):
        return [tuple(map(float, s.split(','))) for s in (a, b)] + [float(fov)]

    for m in re.finditer(site, VIEWS):
        yield m[1], m[2], layout(*m.groups()[2:5]), layout(*m.groups()[5:8])


def subjects(place):
    for item in place.get('instances', ()):
        yield item[2:5]
    for route in place['walk_paths']:
        yield from route['points']
    for pad in place['pads']:
        x, y, z = pad['centre']
        size = pad['size_m']
        w, h = size if isinstance(size, list) else (size, size)
        for i, j in product([-.5, .5], repeat=2):
            yield x + i*w, y + j*h, z
    if place['name'] == 'tycho':
        # Monolithic geometry, without the block instances of the other six.
        yield from ((22, 0, 11.4), (60, 24, 45), (-10, 104, 8), (80, -85, 6))


def project(lens, points):
    """Normalised screen coordinates at 1920x1080, origin at the centre."""
    (x, y, z), (a, b, c), hfov = lens
    yaw = math.atan2(b-y, a-x)
    pitch = math.atan2(c-z, math.hypot(a-x, b-y))
    tangent = math.tan(math.radians(hfov * .5))
    for px, py, pz in points:
        along = (px-x)*math.cos(yaw) + (py-y)*math.sin(yaw)
        across = (py-y)*math.cos(yaw) - (px-x)*math.sin(yaw)
        depth = along*math.cos(pitch) + (pz-z)*math.sin(pitch)
        rise = (pz-z)*math.cos(pitch) - along*math.sin(pitch)
        yield across / (tangent * depth), rise * 16/9 / (tangent * depth), depth


class OutpostViewsTest(unittest.TestCase):
    def test_pairs_are_explicitly_opt_in(self):
        locations = list(parse_locations())
        self.assertEqual([entry[1] for entry in locations],
                         ['Home', 'Cinder', 'Vesper', 'Hale', 'Pelagos', 'Moon', 'Kharis'])
        rows = re.findall(r'\{(\d+), TEXT\("outpost_views"\), TEXT\("([^"]+)"\), TEXT\("([^"]+)"\)', QA)
        self.assertEqual([int(i) for i, *_ in rows], list(range(352, 366)))
        for idx, label, path in rows:
            self.assertTrue(label.startswith(idx + '_'))
            self.assertEqual(path, label + '.png')
            self.assertIn('case ' + idx + ':', QA)
        self.assertEqual(re.findall(r'\{(\d+), TEXT\("outposts"\)', QA),
                         ['20', '21', '22', '23', '24', '25'])

    def test_entire_site_in_frame_with_horizon(self):
        for asset, planet, approach, _ in parse_locations():
            with self.subTest(site=asset):
                place = json.loads((PLACES / (asset + '.json')).read_text())
                markers = list(subjects(place))
                # Include all seven pad corners/paths and the full tower
                # heights, not just the instance pivots on the terraces.
                if planet in ('Cinder', 'Vesper'):
                    markers.append((0, 354, place['bounds']['z'][1]))
                x, y, depth = zip(*project(approach, markers))
                self.assertGreater(min(depth), 60.)
                self.assertLess(max(map(abs, x)), .93)
                self.assertLess(max(map(abs, y)), .93)
                self.assertGreater(max(x) - min(x), 1.3)
                horizon = (*approach[1][:2], approach[0][2])
                sky = (1 - next(project(approach, [horizon]))[1]) * .5
                self.assertTrue(.09 < sky < .32, sky)

    def test_street_frames_retain_intended_landmarks(self):
        # A real eye at pedestrian height must see the landmark, with
        # space either side. Runtime traces test the actual sight line.
        marks = {
            'Home': [(2, 62, 7), (18, 40, 7)],
            'Cinder': [(0, 354, 34), (0, 354, 97.9)],
            'Vesper': [(0, 88, 21), (25, 93, 23)],
            'Hale': [(2, 0, 3), (34, -5, 3)],
            'Pelagos': [(44, 0, 6)],
            'Moon': [(22, 0, 11.4), (60, 24, 43), (9, 76, 5)],
            'Kharis': [(0, 22, 3), (15, 22, 5)],
        }
        for asset, planet, _, (foot, aim, fov) in parse_locations():
            with self.subTest(site=asset):
                lens = ((*foot[:2], foot[2]+1.66), aim, fov)
                self.assertGreater(math.dist(foot, aim), 20.)
                for x, y, depth in project(lens, marks[planet]):
                    self.assertGreater(depth, 10.)
                    self.assertLess(max(abs(x), abs(y)), .93, (x, y))


if __name__ == '__main__':
    unittest.main()
