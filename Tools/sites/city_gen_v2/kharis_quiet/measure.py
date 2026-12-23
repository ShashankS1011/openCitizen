"""Find the words which the Rain House writes straight onto its boards.

kharis_type.measure knows the framed signs only. This replays the same builders,
catches every other line of text with its frame, and matches its triangles to the
installed source. Run as a module after a change of the originals; writes loose.json.
"""

from __future__ import annotations

from contextlib import ExitStack
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ....world.orbital_decks.parts import Part
from ..kharis_type.metalwork import ROOT, load, site_xyz
from ..rain_house import architecture, atelier, craft, kit, sky, waterworks

DOC = Path(__file__).with_name("loose.json")


def records(key, base=ROOT):
    host = load(base, key)
    jobs = []
    write = Part.text

    def capture(p, text, x, y, z, width, height, slot):
        g = craft.Part(craft.new().mesh, p.pt, p.flip)
        write(g, text, x, y, z, width, height, slot)
        at = np.asarray(p.pt(x, y, z))
        # Reader's right, up, and out of the board towards the reader.
        right, up = (np.asarray(p.pt(x + i, y, z + k)) - at for i, k in ((1, 0), (0, 1)))
        out = np.cross(right, up)
        info = dict(name=" ".join(text.split()), at=at.round(6).tolist(), w=width, h=height,
                    basis=np.stack([right, up, out]).T.round(8).tolist())
        jobs.append((info, [(g.mesh.materials[s][0], t) for (s, _), t in g.mesh.triangles().items()]))

    with ExitStack() as ctx:
        # The framed signs are measured already.
        for m in (architecture, atelier, waterworks, sky):
            if hasattr(m, "sign"):
                ctx.enter_context(patch.object(m, "sign", lambda *a, **kw: None))
        ctx.enter_context(patch.object(Part, "text", capture))
        graph = craft.new()
        graph.mesh.face = lambda *a, **kw: None
        kit.STATIC[key](graph)
    where = {}
    for i, (attrs, tri) in enumerate(host.arrays):
        for n, t in enumerate(site_xyz(attrs)[tri]):
            where.setdefault((host.names[i], (t + 0.0).tobytes()), []).append((i, n))
    for info, streams in jobs:
        hits = {}
        for name, tris in streams:
            for t in tris:
                found = where.get((name, (t + 0.0).astype("<f4").tobytes()))
                if not found:
                    raise ValueError(f"{key}: {info['name']} is not in the installed mesh as written here")
                i, n = found.pop()
                hits.setdefault(i, []).append(n)
        ranges = [[i, int(v[0]), int(v[-1]) + 1] for i, b in hits.items()
                  for v in np.split(np.sort(b), np.nonzero(np.diff(np.sort(b)) > 1)[0] + 1)]
        yield dict(info, ranges=ranges)


if __name__ == "__main__":
    out = {k: rows for k in kit.STATIC if (rows := list(records(k)))}
    DOC.write_text(json.dumps(out, sort_keys=True, separators=(",", ":")) + "\n")
    for k, rows in out.items():
        print(k, [r["name"] for r in rows])
