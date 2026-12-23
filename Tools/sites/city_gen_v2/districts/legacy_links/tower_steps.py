"""Exterior pedestrians at the actual substituted plinths and twin stair returns.

The space survey must continue to reserve the original shell for construction.
Only walking can use the physically opened part of an approved, paired alias.
"""
from collections import defaultdict
from dataclasses import replace

import numpy as np
import shapely as s

from Tools.unreal import import_meridian_podia as receiver
from Tools.sites.city_gen_v2.quarters import survey, terrain
from Tools.sites.city_gen_v2.quarters.envelopes import _offset, _polygon, _union, _R
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.sites.city_gen_v2.districts._walk_scene import rotation

from .geometry import course_ok
from .openings import Route


def supplied(stairs):
    groups = defaultdict(dict)
    for record in stairs:
        bid, index = record['bid'], record['index']
        if (type(bid) is not int or type(index) is not int or index < 0 or index in groups[bid]):
            raise ValueError(('Invalid or repeated stair', bid, index))
        xyz = np.asarray(record['points'], float)
        if xyz.ndim!=2 or xyz.shape[1]!=3 or not course_ok(xyz):
            raise ValueError(('Invalid flight', bid, index))
        groups[bid][index] = xyz
    return groups


def fixed(plan):
    recorded = [Route('gate',i,p) for i,p in sorted(plan.get('flights',{}).items())]
    direct = {tuple(q.points[-1]) for q in recorded}
    for key, point, direction in plan.get('outlets',()):
        if point in direct:
            continue
        for offset in (1.72,1.21,.81,.52):
            xy = np.asarray(point[:2])+offset*direction
            if plan['reach'].contains(plan['axis'].local_geometry(s.Point(xy))):
                q = np.round([point, (*xy,plan['z']+.035)],5)
                recorded.append(Route('lobby',key,q))
                break
    return recorded


def _pose(key,row):
    return key, tuple(row[2:6]), tuple(row[6:]) or (0.,0.,1.)


def _scaled_shadows(city, active, protection, streets):
    """Only the street install's proven, same-anchor scale correction.

    Planning must preserve the *old* bounds for construction fallback. A
    walking proposal inside an installed tower may instead rely on the
    exact active obstacle. Require both poses in the unmodified survey,
    and never erase another real instance sharing a fallback transform.
    """
    result = set()
    for el in streets:
        pose = el['after']
        if len(pose) != 7 or pose[4:6] != [0.,0.] or not 0. < pose[6] < 1.:
            continue
        i, key = el['host'], el['part']
        raw = city['instances'][i]
        if (len(raw)==6 and city['block_part_ids'][raw[0]]==key
                and el['before']==raw[2:]==pose[:4]
                and active[i]==(key,raw[:2]+pose)
                and _pose(key,raw) in protection):
            result.add(_pose(key,raw))
    return result.difference(_pose(k,r) for k,r in active if _pose(k,r) in result)


class Fits:
    def __init__(self, atlas, files, towers):
        self.hosts = defaultdict(list)
        self.original = defaultdict(set)
        if not towers:
            return
        roots = {files[h.key].parent for h in towers}
        if len(roots)!=1:
            raise ValueError('Mixed podium kits')
        root, = roots
        receiver.check(root)
        city = atlas.site.city
        active, alternate = survey.instances(city)
        protection = {_pose(key,row) for key,row in alternate}
        self.shadows = _scaled_shadows(city,active,protection,survey.load('streets')['streets'])
        sources = {}
        for host in towers:
            key,row = active[host.address]
            if key != host.key or _pose(key,row) != _pose(key,[0,0,*host.pose]):
                raise ValueError(('Tower changed at address',host.address))
            if key not in sources:
                path = files[key+'_c']
                if path.parent != root:
                    raise ValueError(('Missing paired podium',key))
                sources[key] = read_triangles(path.read_bytes())
            matrix = rotation(row) * (row[8] if len(row)==9 else 1.)
            faces = sources[key] @ matrix + row[2:5]
            self.hosts[host.bid].append(faces)
            self.original[host.bid].add(_pose(key,row))
            raw = city['instances'][host.address]
            if city['block_part_ids'][raw[0]] == key and _pose(key,raw) in protection:
                self.original[host.bid].add(_pose(key,raw))

    def floor(self,t):
        if t.bid not in self.hosts:
            return t.walk, t._walls
        window, assets = t._window, t.atlas.assets
        low,high = t.z+terrain.STEP,t.z+terrain.HEAD
        layers = dict(window.layers(low,high,precise=True,physical=True))
        removed = self.original[t.bid] | self.shadows
        keep = [i for i in window.assets if _pose(*assets.site.rows[i]) not in removed]
        other = assets.layer(np.asarray(keep,int), low-terrain.GUARD, high+terrain.GUARD, True)
        structures = [terrain.footprint(f,t.z,t.site_plot,terrain.STEP-terrain.GUARD,
                                         terrain.HEAD+terrain.GUARD,_R) for f in self.hosts[t.bid]]
        layers['asset'] = _union([*other,*structures])
        walls = _offset(t.local(_union(layers.values())),_R)
        open_floor = _offset(t.surface,-_R).difference(_offset(t._ground_cut,_R+.0001))
        return _polygon(open_floor.difference(walls)), walls

    def entries(self,t,walk,closed,flights):
        entries = [e for e in t._entries(walk,closed) if e.index not in flights]
        if t.bid not in self.hosts:
            return entries
        used = {e.index for e in entries} | flights.keys()
        for p in t.landings:
            if (p.index in used or p.width < 2*_R or (t.bid,p.index) in t.atlas.blocked):
                continue
            # A full ray can extend beyond a legal turning point. A broad
            # exterior step rejection can also precede exact stair draping.
            pieces = [g for g in s.get_parts(walk.intersection(p.ray)) if g.length>.024]
            if not pieces:
                continue
            part = min(pieces,key=lambda g:g.distance(s.Point(p.x,p.y)))
            seed = part.interpolate(.5,normalized=True)
            if walk.contains(seed):
                entries.append(replace(p,seed=tuple(seed.coords[0])))
        return sorted(entries,key=lambda p:p.index)


def aprons(hosts):
    """Place the public route up to each exact outdoor end of a tower arcade."""
    for host in hosts:
        for j,point in enumerate(host.portals()):
            p = host.xyz(*point)
            delta = np.asarray(p[:2])-host.pose[:2]
            length = np.linalg.norm(delta)
            if length < 1.:
                raise ValueError(('Degenerate apron',host.address))
            yield 3_000_000+host.address*100+j,p,delta/length
