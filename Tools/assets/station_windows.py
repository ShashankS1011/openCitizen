"""Rows of lit windows for the big hull pieces of the orbital stations.

From outside the stations were dark blocks: 300 m of tower with hardly a sign that anybody lives in it. This lays rooms on the
large flat walls: some windows in a row in one shallow frame, lit or dark together, a few with the blind half down. Only where the
wall is really flat, whole and open to space. The panes go into the slots that the pieces have already (warm light, shutter black,
gunmetal), so no material and no place file changes, and every station built from the kit gets them.

    python3 Tools/assets/station_windows.py [OUT_FOLDER]
Reads SourceAssets/generated/loc_kit/orbital_v6_megascale_kit and writes into its folder lived_in, from where the importer takes them."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

KIT = Path(__file__).resolve().parents[2]/"SourceAssets/generated/loc_kit/orbital_v6_megascale_kit"
FLOOR, WIDE, TALL, PITCH = 4.2, 1.5, .95, 2.15          # metres
WALLS = ("teal_slate_hull", "slate_armor", "gunmetal_dark")
LIT, DARK, FRAME = "orb5_emi_warm", "orb5_obsidian_shutter", "orb5_gunmetal_dark"
# How much of the free wall is lived in. The fuel spire and the trusses are machinery.
LIVED = {"twin_blade_spire_340m": .42, "ring_arc_90deg": .62, "ring_arc_90deg_hangar_cutout": .62, "central_axle_hub": .5,
         "ring_endcap_bulkhead": .5, "parallel_hangar_wings_260m": .34, "hangar_rim_collar": .45, "outrigger_arm_240m": .55, "rim_nacelle_pod": .4}
TYPES = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


class Piece:
    def __init__(self, path):
        raw = path.read_bytes()
        size = struct.unpack("<I", raw[12:16])[0]
        self.doc, self.data = json.loads(raw[20:20+size]), bytearray(raw[28+size:])
        assert len(self.doc["meshes"]) == 1
        self.parts = {self.doc["materials"][p["material"]]["name"]: p for p in self.doc["meshes"][0]["primitives"]}

    def read(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        assert "byteStride" not in view
        n = WIDTH[a["type"]]
        return np.frombuffer(bytes(self.data), TYPES[a["componentType"]], a["count"]*n, view.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, n)

    def triangles(self, name):
        p = self.parts[name]
        return self.read(p["attributes"]["POSITION"])[self.read(p["indices"]).reshape(-1, 3)].astype(float)

    def store(self, array, kind, like=None, target=None):
        self.data += b"\0"*(-len(self.data) % 4)
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": len(self.data), "byteLength": array.nbytes, **({"target": target} if target else {})})
        self.data += array.tobytes()
        code = {"<f4": 5126, "<u4": 5125, "|u1": 5121, "<u2": 5123}[array.dtype.str]
        new = {"bufferView": len(self.doc["bufferViews"])-1, "componentType": code, "count": array.size//WIDTH[kind], "type": kind}
        if like and like.get("normalized"):
            new["normalized"] = True
        if like is None or "min" in like:
            new |= {"min": array.reshape(-1, WIDTH[kind]).min(0).tolist(), "max": array.reshape(-1, WIDTH[kind]).max(0).tolist()}
        self.doc["accessors"].append(new)
        return len(self.doc["accessors"])-1

    def add(self, name, quads):
        """quads: n x 4 corners, seen from outside anticlockwise."""
        if name not in self.parts:      # (borrow the look of a slot from its neighbour in the kit: the importer goes by the name)
            self.doc["materials"].append({"name": name})
            some = next(iter(self.parts.values()))
            self.parts[name] = {"attributes": dict.fromkeys(some["attributes"]), "material": len(self.doc["materials"])-1, "indices": None}
            self.doc["meshes"][0]["primitives"].append(self.parts[name])
        p, q = self.parts[name], np.asarray(quads, float)
        n = np.cross(q[:, 1]-q[:, 0], q[:, 3]-q[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None]
        along = (q[:, 1]-q[:, 0])/np.linalg.norm(q[:, 1]-q[:, 0], axis=1)[:, None]
        flat = lambda v: np.repeat(v, 4, axis=0)
        length = np.linalg.norm(q[:, 1]-q[:, 0], axis=1)
        height = np.linalg.norm(q[:, 3]-q[:, 0], axis=1)
        uv = np.zeros((len(q), 4, 2))
        uv[:, 1:3, 0], uv[:, 2:, 1] = length[:, None], height[:, None]
        new = {"POSITION": q.reshape(-1, 3), "NORMAL": flat(n), "TANGENT": np.hstack([flat(along), np.ones((4*len(q), 1))])}
        old = 0
        for key in list(p["attributes"]):
            was = p["attributes"][key]
            before = self.read(was) if was is not None else None
            old = len(before) if before is not None else 0
            kind = self.doc["accessors"][was]["type"] if was is not None else {"POSITION": "VEC3", "NORMAL": "VEC3", "TANGENT": "VEC4"}.get(key, "VEC2")
            more = new.get(key)
            if more is None:
                more = uv.reshape(-1, 2) if key.startswith("TEXCOORD") else np.full((4*len(q), WIDTH[kind]), 255 if before is not None and before.dtype.kind == "u" else 1.)
            dtype = before.dtype if before is not None else np.dtype("<f4")
            both = more.astype(dtype) if before is None else np.vstack([before, more.astype(dtype)])
            p["attributes"][key] = self.store(both, kind, self.doc["accessors"][was] if was is not None else None, 34962)
        base = old+4*np.arange(len(q))[:, None]
        index = (base+np.array([[0, 1, 2, 0, 2, 3]])).reshape(-1)
        if p["indices"] is not None:
            index = np.concatenate([self.read(p["indices"]).reshape(-1), index])
        p["indices"] = self.store(index.astype("<u4"), "SCALAR", {}, 34963)

    def save(self, path):
        # Only what is still used goes out: the replaced arrays would double the file.
        used, data = {}, bytearray()
        for p in self.doc["meshes"][0]["primitives"]:
            for i in [*p["attributes"].values(), p["indices"]]:
                used.setdefault(i, None)
        accessors, views = [], []
        for i in used:
            a = dict(self.doc["accessors"][i])
            body = self.read(i).tobytes()
            data += b"\0"*(-len(data) % 4)
            view = {"buffer": 0, "byteOffset": len(data), "byteLength": len(body)}
            if "target" in self.doc["bufferViews"][a["bufferView"]]:
                view["target"] = self.doc["bufferViews"][a["bufferView"]]["target"]
            data += body
            a.pop("byteOffset", None)
            a["bufferView"] = len(views)
            views.append(view)
            used[i] = len(accessors)
            accessors.append(a)
        for p in self.doc["meshes"][0]["primitives"]:
            p["attributes"] = {k: used[v] for k, v in p["attributes"].items()}
            p["indices"] = used[p["indices"]]
        assert not self.doc.get("images"), "pictures inside would be lost"
        data += b"\0"*(-len(data) % 4)
        self.doc |= {"accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}
        text = json.dumps(self.doc, separators=(",", ":")).encode()
        text += b" "*(-len(text) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(text)+len(data))+struct.pack("<I4s", len(text), b"JSON")+text+struct.pack("<I4s", len(data), b"BIN\0")+data)


def covered(starts, ways, tris, reach):
    """Which rays meet a triangle within reach."""
    a, e, f = tris[:, 0], tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0]
    middle, size = tris.mean(1), np.linalg.norm(tris-tris.mean(1)[:, None], axis=2).max(1)
    hit = np.zeros(len(starts), bool)
    for i, (o, d) in enumerate(zip(starts, ways)):
        near = np.linalg.norm(middle-(o+d*reach*.5), axis=1) < size+reach*.5+.1
        if not near.any():
            continue
        A, E, F = a[near], e[near], f[near]
        h = np.cross(d, F)
        det = (E*h).sum(1)
        ok = abs(det) > 1e-9
        det = np.where(ok, det, 1.)
        s = o-A
        u = (s*h).sum(1)/det
        q = np.cross(s, E)
        v, t = (q@d)/det, (F*q).sum(1)/det
        hit[i] = (ok & (u > -1e-6) & (v > -1e-6) & (u+v < 1.+1e-6) & (t > 1e-3) & (t < reach)).any()
    return hit


def walls(tris):
    """Flat walls: (normal, distance, triangles) of everything upright that lies in one plane."""
    n = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
    area = np.linalg.norm(n, axis=1)/2
    keep = area > 1.
    tris, n = tris[keep], n[keep]/(2*area[keep, None])
    upright = abs(n[:, 1]) < .35
    tris, n = tris[upright], n[upright]
    planes = {}
    for t, m in zip(tris, n):
        planes.setdefault((*np.round(m, 2), round(float(m@t[0]), 1)), []).append((t, m))
    for group in planes.values():
        yield group[0][1], np.array([t for t, _ in group])


def rooms(piece, name, seed):
    dice = np.random.default_rng(seed)
    hull = np.vstack([piece.triangles(k) for k in piece.parts])
    lived = LIVED[name]
    lit, dark, frames = [], [], []
    for slot in WALLS:
        if "orb5_"+slot not in piece.parts:
            continue
        for n, group in walls(piece.triangles("orb5_"+slot)):
            right = np.cross([0., 1., 0.], n)
            right /= np.linalg.norm(right)
            up = np.cross(n, right)
            foot = group[0][0]
            flat = np.stack([(group-foot)@right, (group-foot)@up], axis=2)
            low, high = flat.min((0, 1)), flat.max((0, 1))
            if high[0]-low[0] < 4. or high[1]-low[1] < 2.2:
                continue

            def on(points):
                inside = np.zeros(len(points), bool)
                for t in flat:
                    s = [(t[(k+1) % 3, 0]-t[k, 0])*(points[:, 1]-t[k, 1])-(t[(k+1) % 3, 1]-t[k, 1])*(points[:, 0]-t[k, 0]) for k in range(3)]
                    inside |= np.all(np.array(s) >= -1e-6, axis=0) | np.all(np.array(s) <= 1e-6, axis=0)
                return inside
            base = foot[1]
            first = np.ceil((low[1]*up[1]+base+.6)/FLOOR)
            for floor in range(int(first), int((high[1]*up[1]+base-.6)/FLOOR)+1):
                y = (floor*FLOOR-base)/up[1]
                # Whole stretches of a floor are lived in, others are stores and pipes.
                busy, x = dice.random() < .8, low[0]+1.+dice.random()*2.
                while busy and x < high[0]-1.2:
                    count = int(dice.integers(3, 9))
                    if dice.random() > lived:
                        x += count*PITCH+2.
                        continue
                    xs = [x+PITCH*k+WIDE/2 for k in range(count)]
                    good = []
                    for c in xs:
                        w, h = WIDE/2+.3, TALL/2+.3
                        spots = np.array([(c+w*a, y+h*b) for b in (-1., -.5, -.25, 0., .25, .5, 1.) for a in np.linspace(-1., 1., 13)])      # (pipes are thin)
                        if c+w > high[0] or not on(spots).all():
                            good.append(False)
                            continue
                        # Free before it, and the wall right behind it: walls that lean a little are not all in one plane.
                        at, way = foot+spots[:, :1]*right+spots[:, 1:]*up+n*.05, np.repeat(n[None], len(spots), 0)
                        good.append(covered(at, -way, hull, .1).all() and not covered(at, way, hull, 3.).any())
                    # The longest whole run: a frame never bridges a gap.
                    runs, k = [], 0
                    while k < count:
                        j = k
                        while j < count and good[j]:
                            j += 1
                        if j-k >= 2:
                            runs.append((k, j))
                        k = max(j, k+1)
                    for k, j in runs:
                        def quad(x0, x1, y0, y1, out):
                            return [foot+a*right+b*up+n*out for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
                        burning = dice.random() < .72
                        for c in xs[k:j]:
                            on_ = burning and dice.random() < .9
                            top = y+TALL/2
                            if on_ and dice.random() < .18:      # (a blind)
                                dark.append(quad(c-WIDE/2, c+WIDE/2, top-TALL*.5, top, .05))
                                top -= TALL*.5
                            (lit if on_ else dark).append(quad(c-WIDE/2, c+WIDE/2, y-TALL/2, top, .05))
                        x0, x1, y0, y1, rim, deep = xs[k]-WIDE/2-.05, xs[j-1]+WIDE/2+.05, y-TALL/2-.05, y+TALL/2+.05, .2, .22
                        frames += [quad(x0-rim, x1+rim, y1, y1+rim, deep), quad(x0-rim, x1+rim, y0-rim, y0, deep), quad(x0-rim, x0, y0, y1, deep), quad(x1, x1+rim, y0, y1, deep)]
                        for c in xs[k:j-1]:
                            frames.append(quad(c+WIDE/2+.05, c+PITCH-WIDE/2-.05, y0, y1, .12))
                        # Edges of the frame, outward and into the row.
                        loop = [(x0-rim, y0-rim), (x1+rim, y0-rim), (x1+rim, y1+rim), (x0-rim, y1+rim)]
                        inner = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                        P = lambda s, out: foot+s[0]*right+s[1]*up+n*out
                        for m in range(4):
                            a, b, c_, d = loop[m], loop[(m+1) % 4], inner[m], inner[(m+1) % 4]
                            frames += [[P(a, 0.), P(b, 0.), P(b, deep), P(a, deep)], [P(d, 0.), P(c_, 0.), P(c_, deep), P(d, deep)]]
                    x = xs[-1]+WIDE/2+2.+dice.random()*5.
    return lit, dark, frames


def main():
    out = Path(sys.argv[1]) if sys.argv[1:] else KIT/"lived_in"
    out.mkdir(parents=True, exist_ok=True)
    table = {}
    for index, name in enumerate(LIVED):
        piece = Piece(KIT/f"orb6_mega_{name}.glb")
        lit, dark, frames = rooms(piece, name, 77+index)
        for slot, quads in ((LIT, lit), (DARK, dark), (FRAME, frames)):
            if quads:
                piece.add(slot, quads)
        piece.save(out/f"orb6_mega_{name}.glb")
        table[f"orb6_mega_{name}"] = {"triangles": 2*(len(lit)+len(dark)+len(frames)), "windows": len(lit)+len(dark),
                                      "slots": [s for s, q in ((LIT, lit), (DARK, dark), (FRAME, frames)) if q]}
        print(f"{name}: {len(lit)} lit, {len(dark)} dark, {2*(len(lit)+len(dark)+len(frames))} triangles more", flush=True)
    (out/"windows.json").write_text(json.dumps(table, indent=1)+"\n")


if __name__ == "__main__":
    main()
