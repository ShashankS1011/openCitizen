"""Locate exterior walking vertices on proved retained blocks before or after install."""
from collections import defaultdict
from . import verify


def public_knots(data, batch, bids=None, *, offset=None):
    """Return per-block exterior vertices in site metres and their source references.

    Each entry contains xyz, point (exact walkways point ID if installed) and
    refs [(role, global row, knot on that row, original ID)]. A lane bends at
    real obstacle corners. Joining a new entrance to a vertex always requires a
    fresh, independently measured leg. Street kerbs and interior room knots are
    deliberately excluded. Pass the pre-install len(walks) as offset if other
    walks have since been appended.
    """
    extra, rows = batch['rows'], data['walks']
    if (batch['version'] != 1 or
            batch['proof'] != verify.digest([extra, batch['index']])):
        raise ValueError('Unverified retained walking batch')
    if not extra:
        return {}
    if offset is None:
        offset = len(rows)-len(extra) if rows[-len(extra):] == extra else len(rows)
    installed = offset != len(rows)
    if installed:
        if offset < 0 or rows[offset:offset+len(extra)] != extra:
            raise ValueError('Walking batch does not match installed rows')
    elif verify._installation(data) != batch['input']:
        raise ValueError('Layout changed after replay')
    roles = {i:(kind,key) for i,_,kind,key in batch['served']}
    wanted = None if bids is None else set(bids)
    groups = defaultdict(dict)
    needs = set()
    for i,row in enumerate(extra):
        bid = row[0]
        if wanted is not None and bid not in wanted:
            continue
        kind, source = roles.get(i, ('lane', -1))
        last = (len(row)-2)//3 - 1
        if kind == 'lane':
            keys = range(last+1)
        elif kind in ('gate', 'lobby', 'contact'):
            keys = (last,)
        elif kind in ('room', 'counter'):
            keys = (0,)
        elif kind == 'through':
            keys = (0,last)
        elif kind == 'street':
            continue
        else:
            raise ValueError(('Unknown public address', kind))
        for k in keys:
            xyz = tuple(row[2+3*k:5+3*k])
            needs.add(xyz)
            hit = groups[bid].setdefault(xyz, dict(xyz=xyz, refs=[]))
            hit['refs'].append((kind,offset+i,k,source))
    labels = {}
    count = 0
    for route,*indices in data['walkways']['points']:
        row = rows[route]
        for k in indices:
            xyz = tuple(row[2+3*k:5+3*k])
            if xyz in needs:
                labels[xyz] = count
            count += 1
    if installed and labels.keys() != needs:
        raise ValueError('Missing public knot in installed wayfinding table')
    return {bid:[dict(hit, point=labels.get(key)) for key,hit in group.items()]
            for bid,group in groups.items()}
