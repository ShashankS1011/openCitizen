"""Find camera positions on the same public routes used to test the city."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math

import numpy as np
import shapely as s

from .precincts import components


class Skyline:
    """Select the high views from the open angles between retained towers."""

    def __init__(self, shapes, low, high):
        self.tree = s.STRtree(shapes)
        self.low, self.high = np.asarray(low), np.asarray(high)

    @classmethod
    def retained(cls, jobs):
        from ..quarters import renewal, survey
        catalog = json.loads(renewal.CATALOGUE.read_bytes())
        removed = {i for job in jobs for i in job['removed']}
        active, _ = survey.instances(survey.load())
        bounds = {k:r['extent'] for k,r in catalog.items()}
        towers, strips, low, high = [], [], [], []
        for i,(k,v) in enumerate(active):
            if i in removed or k not in bounds or len(v)<6:
                continue
            if (bounds[k][5]-bounds[k][2])*(v[8] if len(v)>8 else 1)<=10.:
                continue
            if 'bands' not in catalog[k]:
                towers.append((k,v))
                continue
            # A viaduct mesh is a batch up to 900 metres across. Its
            # bounding box can swallow a whole district, giving every
            # candidate sightline the same score, even inside a tower.
            for height, cuts in catalog[k]['bands'].items():
                if not cuts:
                    continue
                boxes = np.asarray(cuts)+np.tile(v[2:4],2)
                strips.extend(s.box(*boxes.T))
                low.extend([v[4]+float(height)]*len(cuts))
                high.extend([v[4]+bounds[k][5]]*len(cuts))
        shapes, feet, roofs = survey.obbs(towers, bounds)
        return cls([*shapes,*strips],np.r_[feet,low],np.r_[roofs,high])

    def open_eye(self, eye):
        near = self.tree.query(s.Point(eye[:2]), predicate='dwithin', distance=2.)
        return not any(self.low[i]-2. <= eye[2] <= self.high[i]+2. for i in near)

    def clear(self, eye, target):
        line = s.LineString([eye[:2],target[:2]])
        for i in self.tree.query(line):
            if self.high[i] < target[2] or self.low[i] > eye[2]:
                continue
            clip = line.intersection(self.tree.geometries[i])
            if clip.is_empty:
                continue
            ends = s.line_locate_point(line, s.points(s.get_coordinates(clip)), normalized=True)
            heights = eye[2] + ends*(target[2]-eye[2])
            if heights.min() <= self.high[i]+1. and heights.max() >= self.low[i]-1.:
                return False
        return True

    def view(self, aim, offset):
        # Keep the original angle on open ground so matched comparisons
        # remain valid. A visible centre alone may be a narrow gap between
        # two walls, so require a view onto the surrounding walks as well.
        r = min(25., .17*offset[2])
        targets = [aim + [x,y,0.] for x,y in ((r,0.),(-r,0.),(0.,r),(0.,-r))]
        x,y,z = offset
        best, result = -1, aim+offset
        for span in (1., .62, .29):
            for i in range(16):
                a = ((i+1)//2)*(-1 if i%2 else 1)*math.tau/16
                c, u = math.cos(a)*span, math.sin(a)*span
                eye = aim + [x*c-y*u, x*u+y*c, z]
                if not self.open_eye(eye):
                    continue
                score = 5*int(self.clear(eye, aim)) + sum(self.clear(eye,p) for p in targets)
                if score > best:
                    best, result = score, eye
                if best == 9:
                    return result
        if best < 0:
            # A dense group of towers may occupy the entire search ring.
            # Rise just above the obstructing roof at the preferred bearing.
            near = self.tree.query(s.Point(result[:2]), predicate='dwithin', distance=2.)
            result[2] = self.high[near].max()+4.
        return result


BY_ZONE = ("maritime_harbor", "neon_underworld", "east_foundry", "grand_starport",
           "hillside_oldtown", "capitol_civic", "midtown_residential")


def chapters(rows, sites):
    """Survey each distinct neighborhood when the river route is open.

    Connectivity alone gives a single camera set for all the mainland.
    Smaller studies retain their connected-component surveys.
    """
    if not {87,112} <= set(sites):
        return [(None, group) for group in components(rows, sites)]
    zones = {rows[i]["zone"] for i in sites}
    order = (*BY_ZONE, *sorted(zones - set(BY_ZONE)))
    return [(zone, sorted(i for i in sites if rows[i]["zone"] == zone))
            for zone in order if zone in zones]


def neighborhoods(jobs, drawings, rows):
    """Use the same sixteen opt-in QA stages for each district."""
    sites = {j['bid']:j for j in jobs}
    plans = {d['bid']:d for d in drawings}
    photos, paths, index = [], [], []
    skyline = Skyline.retained(jobs)
    for n, (zone, ids) in enumerate(chapters(rows, sites), 1):
        views, films, notes = apply([sites[k] for k in ids], [plans[k] for k in ids], skyline)
        for item in (*views, *films):
            item[0] += 1000*(n-1)
        for note in notes:
            note['district'] = n
            if zone:
                note['zone'] = zone
        photos.extend(views)
        paths.extend(films)
        index.extend(notes)
    return photos, paths, index


@dataclass(frozen=True)
class Segment:
    bid: int
    index: int
    name: str
    group: int
    points: tuple
    length: float
    form: str

    def section(self, start, span):
        """Clip by travelled distance. Keep corners and changes in grade."""
        path = np.asarray(self.points)
        knots = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        end = min(self.length, start+span)
        def at(d):
            return [float(np.interp(d, knots, v)) for v in path.T]
        return np.round([at(start), *path[(knots > start+.005) & (knots < end-.005)],
                         at(end)], 5).tolist()

    def upper(self, datum):
        """Look along a gallery. A path ending at the stair head has no upper walk."""
        best = None
        start = 0
        for i, p in enumerate(self.points):
            if p[2] < datum+4.:
                start = i+1
            elif i > start and abs(p[2]-self.points[start][2]) > .16:
                start = i
            elif i > start:
                points = self.points[start:i+1]
                span = sum(map(math.dist,points,points[1:]))
                if span >= 4. and (best is None or span > best.length):
                    best = Segment(self.bid,self.index,self.name,self.group,points,span,self.form)
        return best

    def approach(self, span):
        # The planner links *from* each door *to* the network. The
        # photographer travels the same polyline in the opposite direction.
        return self.section(0.,span)[::-1]

    def bend(self, span):
        trace = self.approach(span)
        beam = s.LineString([trace[0],trace[-1]])
        return max(beam.distance(s.Point(p)) for p in trace)


def segments(jobs, plans):
    for job in jobs:
        bid = job['bid']
        for i, (path, label) in enumerate(zip(job['walks'], job['labels'], strict=True)):
            if path[1] not in (14, 15, 16, 17, 18):
                continue
            points = tuple(zip(path[2::3], path[3::3], path[4::3]))
            length = sum(map(math.dist, points, points[1:]))
            if length > 3.5:
                yield Segment(bid, i, label, path[1], points, length, plans[bid]['form'])


def apply(jobs, drawings, skyline=None):
    """Three high views and ten street views, followed by three walkable shots.

    The sampler only uses the generated ground, destinations and gate pairs.
    No landmarks, specific lot coordinates or per-block camera lists.
    """
    plans = {t["bid"]: t for t in drawings}
    blocks = {job["bid"]: job for job in jobs}
    views, films, notes = [], [], []
    def photo(bid, eye, aim, fov, ground, subject, label):
        shot = 564+len(views)
        views.append([shot, bid, *(round(float(x), 5) for x in (*eye, *aim)), *([0]*6),
                      fov, round(float(ground), 5)])
        notes.append(dict(id=shot, bid=bid, subject=subject, route=label))

    center = np.mean([p['centre'] for p in drawings], axis=0)
    principal = min(drawings, key=lambda t: math.dist(t['centre'], center))
    busy = max(drawings, key=lambda t: (t['stairs'], t['shops'], t['wings']))
    open_air = max(drawings, key=lambda t: t['areas']['street'] + t['areas']['gardens'] + t['areas'].get('water',0.))
    for d, offset, name, fov in (
        (principal, (-188., -281., 242.), 'Street network', 73),
        (busy, (57., -49., 100.), 'Galleries and roofs', 69),
        (open_air, (-35., 57., 62.), 'Public ground', 75)):
        aim = np.asarray(d['centre'])+[0., 0., 5.]
        eye = skyline.view(aim, offset) if skyline else aim+offset
        photo(d['bid'], eye, aim, fov, -1., name, '')

    links = list(segments(jobs, plans))
    if not links:
        raise ValueError("No measured walks in district")
    used, occupied = set(), set()
    def pick(kind, walking):
        choices = []
        for seg in links:
            if seg.length < (11. if walking else 4.):
                continue
            if kind == 'Upper walk':
                if seg.group != 14:
                    continue
                seg = seg.upper(plans[seg.bid]['z'])
                if not seg:
                    continue
            height = max(p[2] for p in seg.points) - plans[seg.bid]['z']
            upstairs = height > 4.
            fits = {
                "Street walk": seg.group == 15 and seg.name.startswith(("avenue ", "lane ")),
                "Street crossing": seg.group == 18,
                "Upper walk": upstairs and seg.group == 14,
                "Shop interior": seg.group == 16 and not seg.name.endswith("arcade"),
                "Arcade": seg.group == 16 and seg.name.endswith("arcade"),
                "Garden walk": seg.group == 17 and seg.name.startswith("return "),
                "Market lane": seg.group == 15 and seg.name.startswith("lane "),
                "Work yard": seg.group == 15 and seg.form == "yard",
                "Square": seg.group == 15 and seg.form == "plaza",
                "Shopfronts": seg.group == 15 and seg.name.startswith("shop "),
                "Main walk": seg.group == 15 and seg.name.startswith("avenue "),
                "Steps": seg.group == 14 and upstairs and seg.name.endswith(" up")
                         and min(p[2] for p in seg.points) < plans[seg.bid]['z']+1.,
            }[kind]
            candidates = min(6, max(1, len(seg.points)-2))
            if not fits and kind != 'Street walk':
                continue
            score = (100*fits + 12*(seg.bid not in occupied) + 15*((seg.bid, seg.index) not in used)
                     + min(seg.length, 24.)*.19 + .25*candidates)
            if kind in ('Shopfronts','Upper walk'):
                # Prefer an unobstructed approach for the still. A walking
                # camera can turn corners, but must also reach the entrance.
                bend = seg.bend(13.6 if walking else 8.5)
                score += 32*(bend <= (.95 if walking else .42)) - min(5.,bend)
            choices.append((score, seg))
        if not choices and kind != 'Street walk':
            return pick('Street walk', walking)
        if not choices:
            raise ValueError("A camera walk needs at least eleven metres of connected pavement")
        chosen = max(choices, key=lambda x: x[0])[1]
        occupied.add(chosen.bid)
        used.add((chosen.bid, chosen.index))
        return chosen, kind

    for cur, kind in enumerate(("Main walk", "Work yard", "Street crossing", "Square",
                                "Market lane", "Shopfronts", "Upper walk", "Garden walk",
                                "Arcade", "Shop interior", "Street crossing", "Shopfronts", "Steps")):
        walking = cur >= 10
        seg, kind = pick(kind, walking)
        path = seg.points
        span = min(seg.length, 13.6 if walking else 8.5)
        if kind == "Steps":
            elevation = np.asarray([p[2] for p in path])
            lengths = np.r_[0., np.cumsum([math.dist(a, b) for a,b in zip(path,path[1:])])]
            start = lengths[np.argmax(elevation)]-span
        elif kind == "Upper walk":
            start = seg.length-span
        else:
            start = (seg.length-span)*(.45 if kind == "Street crossing" else .27)
        trace = (seg.approach(span) if kind == "Shopfronts"
                 else seg.section(float(np.clip(start, 0., seg.length-span)), span))
        a = np.asarray(trace[0])
        b = next((np.asarray(p) for p in trace[1:] if math.dist(a[:2], p[:2]) > 2.2),
                 np.asarray(trace[-1]))
        if kind == 'Shopfronts' and not walking and seg.bend(span) <= .42:
            b = np.asarray(trace[-1])
        if math.dist(a[:2], b[:2]) < 1.:
            raise ValueError(("Short line of sight", seg.bid, seg.name))
        target = b+[0., 0., 1.64+.051*math.dist(a,b)]
        if walking:
            job = blocks[seg.bid]
            coords = [v for pt in trace for v in pt]
            films.append([564+len(views), 8., *coords])
            job["walks"].append([seg.bid, 12, *coords])
            job["labels"].append(f"film {kind}")
        photo(seg.bid, a+[0., 0., 1.64], target, 82 if seg.group==16 else 77,
              a[2], kind, seg.name)
    return views, films, notes
