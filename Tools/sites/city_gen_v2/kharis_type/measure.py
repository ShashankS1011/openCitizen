"""Survey of the Rain House castings fitted to the original supports.

Recalculate only after a revision to the donor GLBs. Use the architecture's
own placement functions to locate the enamel signs. Match each physical
board, rosette and stroke to exact, oriented triangle positions in its own
material stream. This leaves the remaining artwork in a byte-for-byte frame,
including the handrails, canopy, old light brackets and service stations.
"""

from __future__ import annotations

from contextlib import ExitStack
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np

from ..rain_house import architecture, atelier, craft, waterworks, sky, kit
from .metalwork import load, ROOT, site_xyz


def records(key, base):
    host = load(base, key)
    jobs = []

    def capture(p, x, y, z, w, h, label, ink=None, paint=None, sub="", open_top=False):
        # Route the old sign into a separate local measuring mould.
        g = craft.Part(craft.new().mesh, p.pt, p.flip)
        craft.sign(g, x, y, z, w, h, label, ink, paint, sub, open_top)
        origin = np.asarray(p.pt(x, y, z))
        q = p.elevation(x, y, z)
        matrix = np.stack([q.pt(*v) - origin for v in np.eye(3)]).T
        anchor = dict(
            name=" ".join(label.split()),
            sub=" ".join(sub.split()),
            at=origin.round(6).tolist(),
            basis=matrix.round(8).tolist(),
            w=w,
            h=h,
        )
        streams = []
        for (slot, _), t in g.mesh.triangles().items():
            name = g.mesh.materials[slot][0]
            streams.append((name, t))
        jobs.append((anchor, streams))

    with ExitStack() as ctx:
        for m in (architecture, atelier, waterworks, sky):
            ctx.enter_context(patch.object(m, "sign", capture))
        graph = craft.new()
        graph.mesh.face = lambda *a, **kw: None
        kit.STATIC[key](graph)
    bucket = [{} for _ in jobs]
    for j, (attrs, indices) in enumerate(host.arrays):
        blocks = {}
        for k, (_, streams) in enumerate(jobs):
            for name, t in streams:
                if name != host.names[j]:
                    continue
                for raw in t:
                    blocks.setdefault((raw + 0.0).tobytes(), []).append(k)
        if not blocks:
            continue
        for i, t in enumerate(site_xyz(attrs)[indices]):
            hits = blocks.get((t + 0.0).tobytes())
            if hits:
                k = hits.pop()
                bucket[k].setdefault(j, []).append(i)
        missing = sum(map(len, blocks.values()))
        if missing:
            raise ValueError(f"{key} missing {missing} original faces on {host.names[j]}")
    for k, (info, streams) in enumerate(jobs):
        ranges = []
        for j, b in bucket[k].items():
            for v in np.split(b, np.nonzero(np.diff(b) > 1)[0] + 1):
                ranges.append([j, int(v[0]), int(v[-1]) + 1])
        if sum(q - p for i, p, q in ranges) != sum(len(t) for n, t in streams):
            raise ValueError(f"Unmapped corner on {key} {info['name']}")
        yield dict(info, ranges=ranges)


def layout(base=ROOT):
    out = {}
    for key in kit.STATIC:
        jobs = list(records(key, base))
        if jobs:
            out[key] = jobs
    return out


if __name__ == "__main__":
    Path(__file__).with_name("rain.json").write_text(
        json.dumps(layout(), sort_keys=True, separators=(",", ":")) + "\n"
    )
