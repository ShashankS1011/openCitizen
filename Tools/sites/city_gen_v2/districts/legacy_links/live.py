"""Match ASpaceSite::BuildNav at exact city addresses and measured quarter knots.

An original street knot enters NavGrid only if it is not an intermediate grade
sample. The engine requires a nonempty neighbour list too. A non-wrapping short
edge on a real street or a graded street has that guarantee. Two-point passages,
long ungraded edges and wrap links can all be rejected by ClearWay at runtime.
"""

from collections import Counter
from math import dist

import numpy as np
from scipy.spatial import cKDTree

from Tools.sites.city_gen_v2.quarters import survey
from .geometry import clear
from .openings import Route


def old_nodes(data):
    replacements = {(r['name'], r['closed'], tuple(map(tuple, r['original']))): r['points']
                    for r in data['walkways']['approaches']}
    contacts = set()
    for layer in (None, *survey.LAYERS):
        for row in survey.load(layer).get('walk_paths', ()):
            raw = tuple(map(tuple, row['points']))
            key = row['name'], row.get('closed', True), raw
            if key in replacements:
                vertices = replacements[key]
                if len(vertices) >= 2:
                    # A grade can move the contact in Z. Interpolations along
                    # its slopes are deliberately excluded from the live grid.
                    xy = {p[:2] for p in raw}
                    contacts.update(tuple(p) for p in vertices if tuple(p[:2]) in xy)
            elif len(raw) > 2:
                for a, b in zip(raw, raw[1:]):
                    if .01 < dist(a, b) < 5.999:
                        contacts.update((a, b))
    return contacts


def quarter_nodes(data):
    """These exact vertices already have an approved way to a quarter gate."""
    rows = data['walks']
    return {tuple(rows[i][2+3*n:5+3*n]) for i,*points in data['walkways']['points'] for n in points}


class Forest:
    def __init__(self):
        self.parent = {}
        self.size = {}

    def root(self, key):
        if key not in self.parent:
            self.parent[key] = key
            self.size[key] = 1
        while self.parent[key] != key:
            self.parent[key] = self.parent[self.parent[key]]
            key = self.parent[key]
        return key

    def add(self, a, b):
        left, right = self.root(a), self.root(b)
        if left == right:
            return
        if self.size[left] < self.size[right]:
            left, right = right, left
        self.parent[right] = left
        self.size[left] += self.size.pop(right)

    def path(self, points):
        key = tuple(points[0])
        for point in points[1:]:
            self.add(key, tuple(point))

    def rooted(self, point):
        return self.root(tuple(point)) == self.root(None)


def seed(blocks, links, original, established):
    forest = Forest()
    for block in blocks:
        for kind, _, points in block['routes']:
            forest.path(points)
            if kind in ('gate', 'lobby', 'contact') and tuple(points[0]) in original:
                forest.add(None, tuple(points[0]))
    for link in links:
        forest.path(link['points'])
    for xy in established.intersection(forest.parent):
        forest.add(None, xy)
    return forest


def _tie(path, previous, world):
    """Use the genuine old knot as a portal, not an inferred weld.

    Some doors and stairs have two surveys over the same ground. A vertical
    zero-length hop isn't a walk. Trace the first leg on its existing bearing
    from the old address and meet the actual interior landing.
    """
    trial = path.copy()
    trial[0] = previous
    if clear(world.scene([trial]), world.occupants, trial):
        return trial


def contacts(world, blocks, forest, original):
    """Conservative alternative registration within one measured doorway."""
    if not original:
        return
    xyz = np.asarray(sorted(original))
    search = cKDTree(xyz)
    for block in blocks:
        for kind, key, points in list(block['routes']):
            if kind not in ('gate', 'lobby') or forest.rooted(points[0]):
                continue
            choices = search.query_ball_point(points[0], .29)
            for j in sorted(choices, key=lambda i: (dist(points[0],xyz[i]),i)):
                old = xyz[j]
                if dist(old[:2], points[0][:2]) > .06:
                    continue
                trial = _tie(np.asarray(points), old, world)
                if trial is not None:
                    block['routes'].append(Route('contact', key, trial).export())
                    forest.path(trial)
                    forest.add(None, tuple(points[-1]))
                    break


def attached(data, rows, index, original):
    """Prune by the complete graph after late collision checks, never by block ID."""
    forest = Forest()
    for row in rows:
        forest.path(zip_points(row))
    base = quarter_nodes(data)
    for key in base.intersection(forest.parent):
        forest.add(None, key)
    for i in index['gates'] + index['retained']:
        point = tuple(rows[i][2:5])
        if point in original:
            forest.add(None, point)
    return [forest.rooted(row[2:5]) for row in rows]


def zip_points(row):
    return list(zip(row[2::3],row[3::3],row[4::3], strict=True))


def retain(data, rows, tags, index, joined, stats, held, hints):
    """Retain components with explicit live graph contact. Never substitute a distance test."""
    original = old_nodes(data)
    selected = attached(data, rows, index, original)
    lookup = {}
    active, labels = [], Counter()
    for i, keep in enumerate(selected):
        if keep:
            lookup[i] = len(active)
            active.append(rows[i])
            labels[tags[i][0]] += 1
        else:
            held['no_live_' + tags[i][0]] += 1
            hints.pop(rows[i][0], None)
    additions = {name: [lookup[i] for i in group if i in lookup] for name, group in index.items()}
    links = [dict(row, route=lookup[row['route']]) for row in joined if row['route'] in lookup]
    stats.update(labels)
    stats['blocks'] = len({row[0] for row in active})
    stats['quarter_joins'] = sum(row['b'][0] < 0 for row in links)
    stats['old_contacts'] = sum(tuple(active[i][2:5]) in original
                                for i in additions['gates']+additions['retained'])
    served = [[new, rows[old][0], *tags[old]] for old, new in lookup.items() if tags[old][0] != 'lane']
    return active, additions, links, served
