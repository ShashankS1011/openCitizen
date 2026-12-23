"""Optional pedestrian extension after street furniture and the ordinary quarter graph.

grade builds a serializable proposal. This may be saved to a gzip sidecar and
replayed against a changed collision set. Only install the fresh replay result.
The regular walk rows, sections, activity IDs and resident grades are preserved.
"""
from collections import Counter

from . import opportunities, parcels, streets, tower_steps
from .geometry import Geometry
from .lanes import lanes as _lanes, reachable
from .openings import openings as _openings
from .verify import addresses, approved, graph, install, replay, select


def grade(work, data, *, folders=(), bids=None, scope='neighbourhood', hints=True, progress=None, towers=(), stairs=()):
    packets = parcels.packets(work, data, folders, bids, hints=hints, towers=towers, stairs=stairs)
    world = Geometry(data, folders)
    blocks = fit_blocks(world, packets, hints=hints, progress=progress)
    contacts, measures = streets.link(data, world, blocks, scope=scope, progress=progress) if scope else ([], {})
    world.check()
    return dict(version=1, input=addresses(data), blocks=blocks, streets=contacts, connections=measures)


def stage(work, data, *, folders=(), bids=None, scope='neighbourhood', hints=True, progress=None, towers=(), stairs=()):
    proposal = grade(work, data, folders=folders, bids=bids, scope=scope, hints=hints, progress=progress, towers=towers, stairs=stairs)
    return replay(data, proposal, folders=folders, progress=progress)


def fit_blocks(world, packets, *, hints=True, progress=None):
    blocks = []
    for i, packet in enumerate(packets):
        held = Counter()
        active = []
        plan = parcels.unpack(packet)
        if plan['gates'] or plan.get('flights'):
            probes = _openings(world, plan, held)
            placed = tower_steps.fixed(plan)
            if placed:
                probes.extend(approved(world, placed, held, Counter()))
            if any(p.kind == 'gate' for p in probes):
                connectors = _lanes(world, plan, probes, held)
                active = reachable([*probes, *connectors], held)
            else:
                held['no_cleared_stair'] += 1
        else:
            held['no_surveyed_entry'] += 1
        record = dict(bid=plan['bid'], held=dict(held), routes=[r.export() for r in active])
        if hints and active:
            record['opportunity'] = opportunities.detect(plan, active)
        blocks.append(record)
        if progress:
            progress('grade', i+1, plan['bid'])
    return blocks
