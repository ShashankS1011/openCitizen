"""Read the cook machine's source geometry, including variants absent from an artist checkout.

Run on the host with the GLBs that supplied the cooked static meshes. Only NumPy and
SciPy required here. Save cross sections and digests, never rewrite a mesh.
"""
from pathlib import Path
import hashlib
import json
import struct
import sys

import numpy as np
from scipy.spatial import ConvexHull, QhullError


def sections(path, cut, projection=False):
    """Horizontal contours of each shell. The hull includes internal courts and glazing.

    Skirts, roof overhangs and antennae cannot enlarge the ground-level measurement.
    Projection bounds used to protect a mesh are always the complete extents.
    """
    with path.open('rb') as fp:
        magic, version, _, length, kind = struct.unpack('<4sIII4s', fp.read(20))
        assert (magic, version, kind) == (b'glTF', 2, b'JSON'), path
        d = json.loads(fp.read(length))
        fp.seek(8, 1)
        blob = fp.read() if (cut or projection) else None
    assert len(d['nodes']) == 1 and set(d['nodes'][0]) <= {'mesh', 'name', 'extras'}, path
    prim = d['meshes'][0]['primitives']
    acc = [d['accessors'][p['attributes']['POSITION']] for p in prim]
    lo = np.min([a['min'] for a in acc], 0).astype(float)
    hi = np.max([a['max'] for a in acc], 0).astype(float)
    result = {'extent': [lo[0], -hi[2], lo[1], hi[0], -lo[2], hi[1]]}
    if not cut and not projection:
        return result

    def view(i, n):
        a = d['accessors'][i]
        v = d['bufferViews'][a['bufferView']]
        dtype = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
        return np.ndarray((a['count'], n), dtype=dtype, buffer=blob,
                          offset=v.get('byteOffset', 0) + a.get('byteOffset', 0),
                          strides=(v.get('byteStride', n*dtype.itemsize), dtype.itemsize))

    cuts = {k: [] for k in (1.75, 4.7, 9.3, 16.1, 28.1, 45.2)}
    patches = []
    altitude = []
    for part in prim:
        v = view(part['attributes']['POSITION'], 3)
        triangles = view(part['indices'], 1).reshape(-1, 3)
        for start in range(0, len(triangles), 65536):
            indices = triangles[start:start+65536]
            if not indices.size:
                continue
            if projection:
                # Conservative 50cm cells. Project each complete TRIS box. Join only
                # overlapping row intervals, never distinct viaducts in a chunk.
                tri = v[indices][:, :, (0, 2)] * [1, -1]
                altitude.append(np.floor(v[indices][:, :, 1].min(1)/2.)*2)
                patches.append(np.column_stack([np.floor(2*tri.min(1)), np.ceil(2*tri.max(1))]))
            if not cut:
                continue
            y = v[:, 1][indices]
            y0, y1 = y.min(1), y.max(1)
            for z, hits in cuts.items():
                face = v[indices[(y0 <= z) & (y1 > z)]]
                if not face.size:
                    continue
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    keep = (face[:, a, 1] > z) != (face[:, b, 1] > z)
                    p = face[keep, a]
                    q = face[keep, b]
                    t = ((z - p[:, 1])/(q[:, 1] - p[:, 1]))[:, None]
                    hits.append((p + (q-p)*t)[:, (0, 2)] * [1, -1])
    for z, hits in cuts.items():
        if hits:
            pts = np.unique(np.concatenate(hits).round(3), axis=0)
            if len(pts) > 2:
                try:
                    result[str(z)] = pts[ConvexHull(pts).vertices].tolist()
                except QhullError:
                    pass
    if projection:
        boxes = np.concatenate(patches).astype(np.int32)
        result['strips'] = strips(boxes.copy())
        levels = np.concatenate(altitude).astype(np.int32)
        result['bands'] = {str(int(z)): strips(boxes[levels == z]) for z in np.unique(levels)}
    return result


def strips(rect):
    """Quantized XY outer bounds by vertical stratum. Never erode the real mesh."""
    origin = rect[:, :2].min(0)
    rect -= np.tile(origin, 2)
    rect[:, 2:] = np.maximum(rect[:, 2:], rect[:, :2] + 1)
    m = np.zeros((rect[:, 3].max()+1, rect[:, 2].max()+1), dtype=np.int32)
    x, y, a, b = rect.T
    for i, j, count in ((x, y, 1), (a, b, 1), (x, b, -1), (a, y, -1)):
        np.add.at(m, (j, i), count)
    m.cumsum(axis=1, out=m)
    m.cumsum(axis=0, out=m)
    changes = np.diff(np.pad(m > 0, [(0, 0), (1, 0)]), axis=1)
    row, x = np.nonzero(changes)
    # Coalesce adjacent rows with the same span for compact vector geometry.
    spans = {}
    for j, x0, x1 in zip(row[::2].tolist(), x[::2].tolist(), x[1::2].tolist()):
        lines = spans.setdefault((x0, x1), [])
        if lines and lines[-1][1] == j:
            lines[-1][1] = j+1
        else:
            lines.append([j, j+1])
    rects = [[a, y0, b, y1] for (a, b), runs in spans.items() for y0, y1 in runs]
    return ((np.asarray(rects) + np.tile(origin, 2))*.5).tolist()


def is_viaduct(key):
    return key.startswith('hv37_skin') or key in ('hv37_corridor', 'hv37_foundry')


def probe(request, root):
    out = {}
    for key, entry in sorted(request.items()):
        path = root / entry['path']
        if not path.exists():
            print('MISSING', key, path)
            continue
        found = sections(path, entry['shell'], is_viaduct(key))
        found['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        found['path'] = entry['path']
        out[key] = found
    return out


if __name__ == '__main__':
    job = json.loads(Path(sys.argv[1]).read_bytes())
    data = probe(job, Path.cwd())
    Path(sys.argv[2]).write_text(json.dumps(data, sort_keys=True, separators=(',', ':')) + '\n')
    print(len(data), 'of', len(job), 'meshes')
