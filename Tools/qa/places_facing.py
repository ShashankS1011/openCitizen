#!/usr/bin/env python3
"""Whether people in the places' data look at what they are there for: rays from every standing or sitting place against the place's own
solid shapes (the built places' collision, the assembled ones' blocks). Prints each kind with how many look at it, away from it, or at nothing.
Usage: places_facing.py [-v] [place ...]     The places made of engine parts are looked over in the game instead (-PlaceFacing)."""
import collections, glob, json, math, os, struct, sys
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); G = R+'/SourceAssets/generated/'
KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def triangles(path):
    """In f, r, u metres."""
    raw = open(path, 'rb').read(); n, = struct.unpack_from('<I', raw, 12); j = json.loads(raw[20:20+n]); base = 28+n
    def read(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(KIND[a['componentType']]); w = WIDE[a['type']]
        off = base+v.get('byteOffset', 0)+a.get('byteOffset', 0); step = v.get('byteStride', t.itemsize*w)
        if step == t.itemsize*w: return np.frombuffer(raw, t, a['count']*w, off).reshape(-1, w)
        return np.stack([np.frombuffer(raw, t, w, off+k*step) for k in range(a['count'])])
    out = []
    def walk(i, m):
        o = j['nodes'][i]; l = np.eye(4)
        if 'matrix' in o: l = np.array(o['matrix'], float).reshape(4, 4).T
        else:
            x, y, z, w = o.get('rotation', [0, 0, 0, 1]); s = o.get('scale', [1, 1, 1])
            l[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])*np.array(s)
            l[:3, 3] = o.get('translation', [0, 0, 0])
        m = m@l
        if 'mesh' in o:
            for p in j['meshes'][o['mesh']]['primitives']:
                if p.get('mode', 4) != 4 or 'POSITION' not in p['attributes']: continue
                v = read(p['attributes']['POSITION']).astype(float); v = v@m[:3, :3].T+m[:3, 3]
                k = read(p['indices']).ravel().astype(int) if 'indices' in p else np.arange(len(v))
                out.append(np.stack([v[:, 2], -v[:, 0], v[:, 1]], 1)[k[:len(k)//3*3]].reshape(-1, 3, 3))
        for c in o.get('children', []): walk(c, m)
    for i in j['scenes'][j.get('scene', 0)]['nodes']: walk(i, np.eye(4))
    return np.concatenate(out) if out else np.zeros((0, 3, 3))

def ray(t, o, d, far):
    """How far to the first of them."""
    a, e, f = t[:, 0], t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]; h = np.cross(d, f); q = (e*h).sum(1)
    with np.errstate(all='ignore'):
        s = o-a; u = (s*h).sum(1)/q; k = np.cross(s, e); v = (k@d)/q; w = (f*k).sum(1)/q
    ok = (np.abs(q) > 1e-9) & (u >= 0) & (v >= 0) & (u+v <= 1) & (w > .02) & (w < far)
    return float(w[ok].min()) if ok.any() else far

BLOCKS = {}
def block(n):
    if n not in BLOCKS:
        p = [x for x in (G+'blocks/%s_c.glb' % n, G+'blocks/%s.glb' % n) if os.path.exists(x)]
        BLOCKS[n] = triangles(p[0]) if p else None
    return BLOCKS[n]

def solid(name, d):
    p = G+'%s/%s_collision.glb' % (name, name)
    if os.path.exists(p): return triangles(p), 0
    b = d.get('blocks') or []
    if not b or not isinstance(b[0], str) or b[0].startswith('/Game'): return None, 0
    out, gone = [], 0
    for i in d['instances']:
        t = block(b[i[0]])
        if t is None: gone += 1; continue
        c, s = math.cos(math.radians(i[5])), math.sin(math.radians(i[5])); m = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        out.append(t@m.T+np.array(i[2:5]))
    return (np.concatenate(out) if out else None), gone

def kind(role, pose):
    if pose == 'sit': return 'seat'
    if pose == 'lean': return 'lean'
    if (pose or '').startswith('serve') or role in ('bartender', 'barkeep', 'trader', 'merchant', 'water_merchant'): return 'counter, from behind it'
    if role in ('worker', 'mechanic', 'engineer', 'scientist', 'scrapper'): return 'work'
    return 'standing about'

if __name__ == '__main__':
    args = sys.argv[1:]; loud = '-v' in args; args = [a for a in args if a != '-v']
    sums = collections.defaultdict(collections.Counter); seen = skipped = 0
    for f in sorted(glob.glob(R+'/Content/Places/*.json')):
        n = os.path.basename(f)[:-5]
        if args and n not in args: continue
        try: d = json.load(open(f))
        except ValueError: continue
        spots = (d.get('npc_spots') or d.get('spots')) if isinstance(d, dict) else None
        if not isinstance(spots, list) or not spots: continue
        t, gone = solid(n, d)
        if t is None: skipped += 1; continue
        seen += 1
        lo, hi = t.min(1), t.max(1)
        for s in spots:
            if not isinstance(s, dict) or not s.get('point'): continue
            p = np.array(s['point'], float); w = np.array(s.get('facing') or [1, 0, 0], float); w[2] = 0; w /= max(1e-6, np.linalg.norm(w))
            k = kind(s.get('role'), s.get('pose'))
            near = t[(lo[:, 0] < p[0]+2.6) & (hi[:, 0] > p[0]-2.6) & (lo[:, 1] < p[1]+2.6) & (hi[:, 1] > p[1]-2.6) & (lo[:, 2] < p[2]+1.6) & (hi[:, 2] > p[2]+.2)]
            high = (.62, .9, 1.2) if k == 'seat' else (.4, .7, .95, 1.3)
            def least(turn):
                best = 2.5
                for a in turn:
                    c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); v = np.array([w[0]*c-w[1]*q, w[0]*q+w[1]*c, 0])
                    for u in high: best = min(best, ray(near, p+[0, 0, u], v, 2.5)) if len(near) else 2.5
                return best
            front, back = least((-25, 0, 25)), least((155, 180, 205))
            if k == 'seat': verdict = 'a wall in their face' if front < .3 and back > .9 else 'right'
            elif k == 'lean': verdict = 'back to it' if back < .6 else 'front to it' if front < .6 else 'nothing near'
            elif k == 'standing about': verdict = 'nose to a wall' if front < .45 else 'right'
            else: verdict = 'right' if front < 1.7 and not (back < .5 and front > 1.2) else 'BACK TO IT' if back < 1.2 else 'nothing near'
            sums[k][verdict] += 1
            if loud and verdict not in ('right', 'back to it'): print('%-22s %-22s %-13s front %.2f back %.2f  %s | %s %s' % (n, k, verdict, front, back, s.get('role'), [round(float(x), 1) for x in p], s.get('note', '')[:90]))
        if gone: print('%s: %d blocks without a shape' % (n, gone))
    print('%d places looked over, %d made of engine parts left out' % (seen, skipped))
    for k, c in sorted(sums.items()): print('%-26s %4d  %s' % (k, sum(c.values()), ', '.join('%s %d' % x for x in c.most_common())))
