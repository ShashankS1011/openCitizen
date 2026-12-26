"""Conservative, three-dimensional exclusions for retained facade work."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import _walk_scene as old, casings, fixture_refits
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from . import faces, lower


@dataclass
class Slot:
    building: casings.Shell
    bid: int
    ordinal: int
    bay: faces.Bay
    origin: np.ndarray
    axes: np.ndarray
    corners: np.ndarray

    @classmethod
    def at(cls, shell, bid, ordinal, bay):
        turn = old.rotation([0,0,*shell.pose])
        origin = bay.plane.host([bay.mid,bay.sill,0.])@turn + shell.pose[:3]
        return cls(shell,bid,ordinal,bay,origin,bay.plane.rotation@turn,
                   bay.corners()@turn+shell.pose[:3])

    def intersects(self, triangles, *, on_backing=False):
        # Reject even a near miss detected by a local triangle AABB.
        local = (triangles-self.origin)@self.axes.T
        if on_backing:
            # Other details may share the terrain mesh. Exclude only solid
            # material at or behind the measured face of this road panel.
            local = local[local[:,:,2].max(1)>.001]
        b = self.bay
        low = [-b.span*.5-.024,-.024,-.035]
        high = [b.span*.5+.024,b.rise+.024,b.depth+.032]
        return np.any((local.min(1)<=high).all(1)&(local.max(1)>=low).all(1))


def legs(plan, jobs):
    """All permanent walking surfaces, approaches and standing addresses."""
    for r in [*plan['walks'], *plan.get('survey_walks',())]:
        yield np.asarray(r[2:],float).reshape(-1,3)
    for r in plan.get('walkways',{}).get('approaches',()):
        yield np.asarray(r['points'],float)
    for job in jobs:
        for place in job.get('activity',()):
            for slot in place['slots']:
                yield np.asarray([slot['approach'],slot['point']],float)
    for layer in (None,*survey.LAYERS):
        source = survey.load(layer)
        for q in source.get('walk_paths',()):
            pts = q['points']
            yield np.asarray(pts+pts[:int(q.get('closed',True))],float)
        for key in ('npc_spots','player_spots'):
            for spot in source.get(key,()):
                if 'point' in spot:
                    yield np.asarray([spot['point'],spot['point']],float)


def pedestrians(tree, low, high, paths):
    """Reserve an extra 18 cm laterally beyond the 34 cm standing capsule."""
    blocked = set()
    lines = np.concatenate([np.stack((a[:-1],a[1:]),axis=1) for a in paths if len(a)>1])
    for i in range(0,len(lines),4096):
        section = lines[i:i+4096]
        row,col = tree.query(s.linestrings(section[:,:,:2]),predicate='dwithin',distance=.52)
        z = section[row,:,2]
        exposed = (z.max(1)+2.18>low[col]) & (z.min(1)-.24<high[col])
        blocked.update(map(int,col[exposed]))
    return blocked


def placements(assets, plan, jobs, supports, refits, *, folders=()):
    removed = {q[0] for q in plan['renewal']['rows']}
    fixtures = plan.get('fixture_refits') or fixture_refits.records((j['bid'] for j in jobs), folders=folders)
    yield from old.retained(assets,removed,plan.get('concourse_floors',()),
                            refits or plan.get('span_refits',()),fixtures)
    names = plan['block_part_ids']
    for r in plan['instances']:
        yield names[r[0]],r,'quarter'
    for key, pose in supports:
        yield key,[0,0,*pose],'support'


def neighbors(assets, rows, slots, tree, low, high, blocked):
    """Index all render shells, including decorative parts with no collision."""
    extents = {}
    scales = old.calibration(assets)
    events = defaultdict(list)
    poses = []
    for key,pose,label in rows:
        files = [assets.files[p] for p in (key,key+'_c') if p in assets.files]
        if not files:
            if old.display_only(key):
                continue
            raise FileNotFoundError(key)
        if key not in extents:
            bounds = [assets.bounds(p) for p in files]
            extents[key] = np.array([np.min([q[0] for q in bounds],0),
                                     np.max([q[1] for q in bounds],0)])
            if key in scales:
                extents[key] *= scales[key]
            extents[key] = extents[key].ravel()
        if key in scales or 'bollard' in key or '_curb_' in key:
            pose = list(pose)
            if len(pose)==9 and pose[8]>1.05:
                pose[8]=1.
            if key in scales:
                z = assets.bounds(files[0])[0,2]
                if abs(z)>.005:
                    pose[4] += z*(pose[8] if len(pose)==9 else 1.)*(1-scales[key][2])
        poses.append((key,pose,label))
    shapes,z0,z1 = survey.obbs([(k,r) for k,r,_ in poses],extents)
    ix,jx = tree.query(shapes,predicate='dwithin',distance=.12)
    where = (z0[ix]<high[jx]+.12)&(z1[ix]>low[jx]-.12)
    for i,j in zip(ix[where],jx[where]):
        key,pose,label = poses[i]
        if j in blocked or label==f'base[{slots[j].building.row}]':
            continue
        events[key].append((i,j))
    for key, pairs in sorted(events.items()):
        for k in (key,key+'_c'):
            if k not in assets.files or all(j in blocked for _,j in pairs):
                continue
            geom = Triangles()
            geom.index_faces(assets.proxy(assets.files[k]))
            for i,j in pairs:
                if j in blocked:
                    continue
                _,pose,label = poses[i]
                turn = old.rotation(pose)*(pose[8] if len(pose)==9 else 1.)
                if key in scales:
                    turn = scales[key][:,None]*turn
                slot = slots[j]
                points = (slot.corners-pose[2:5])@np.linalg.inv(turn)
                pad = .11*np.linalg.norm(np.linalg.inv(turn),axis=0)
                ids = geom.box(points.min(0)-pad,points.max(0)+pad)
                bearing = label==f'ground[{slot.building.row}]'
                if len(ids) and slot.intersects(geom.tri[ids]@turn+pose[2:5],on_backing=bearing):
                    blocked.add(int(j))


def fit(plan, jobs, *, folders, supports=(), refits=(), plans=()):
    assets = Sources(folders)
    rows = list(placements(assets,plan,jobs,supports,refits,folders=folders))
    by_label = {tag:(k,row) for k,row,tag in rows if tag.startswith('base[')}
    from .. import podia
    replaced = podia.changed(jobs)
    slots = []
    for job in jobs:
        bid = job['bid']
        for shell in casings.plots().get(bid,()):
            if shell.key in replaced:
                continue
            active = by_label.get(f'base[{shell.row}]')
            if not active or active[0]!=shell.key or tuple(active[1][2:])!=shell.pose:
                continue
            if not faces.supports(shell.key):
                continue
            carrier = casings.carrier(shell.key,tuple(folders))
            if not carrier or carrier.resolve()!=assets.files[shell.key].resolve():
                continue
            assets.watch(carrier)
            for i,bay in enumerate(faces.survey(shell.key,tuple(folders))):
                slots.append(Slot.at(shell,bid,i,bay))
    if plans:
        from . import roadface
        slots.extend(roadface.lots(assets,rows,plans))
    if not slots:
        return [],{}
    slots.sort(key=lambda q: q.bay.style in lower.STYLES)
    primary = len(slots)
    layouts = lower.expand(slots)
    corners = np.stack([q.corners for q in slots])
    low = corners[:,:,2].min(1)
    high = corners[:,:,2].max(1)
    shapes = s.convex_hull(s.multipoints(corners[:,:,:2]))
    tree = s.STRtree(shapes)
    blocked = pedestrians(tree,low,high,legs(plan,jobs))
    count = sum(j<primary for j in blocked)
    neighbors(assets,rows,slots,tree,low,high,blocked)
    clips = sum(j<primary for j in blocked)-count
    recovered = lower.decide(slots,layouts,blocked)
    slots = slots[:primary] + recovered
    blocked = {j for j in blocked if j<primary}
    if layouts:
        # Optional assemblies follow all primary proposals. They cannot
        # consume the space of a successful original or a street return.
        shapes = s.convex_hull(s.multipoints(np.stack([q.corners[:,:2] for q in slots])))
        tree = s.STRtree(shapes)
        low = [q.corners[:,2].min() for q in slots]
        high = [q.corners[:,2].max() for q in slots]
    # Different faces can meet on a concave corner. Keep the first candidate
    # only where the two full envelopes are demonstrably separate.
    for i,shape in enumerate(shapes):
        if i in blocked:
            continue
        for j in tree.query(shape,predicate='intersects'):
            if j>i and high[j]>low[i] and high[i]>low[j]:
                if slots[i].building==slots[j].building and slots[i].bay.plane==slots[j].bay.plane:
                    continue
                blocked.add(int(j))
    if list(assets.changed()):
        raise ValueError('Host meshes changed during facade survey')
    accepted = [v for i,v in enumerate(slots) if i not in blocked]
    stats = dict(total=len(slots),walks=count,clashes=clips,corners=len(blocked)-count-clips,
                 screens=sum(q.bay.style in lower.STYLES for q in accepted),
                 recovered=sum(j not in blocked for j in range(primary,len(slots))))
    return accepted,stats
