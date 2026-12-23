#!/usr/bin/env python3
"""Do plants stand on a settlement's paving? Walks every paved piece of every place with authored clearings, by the rule of
SpaceSite.cpp (boxes, their drawn-in edges, the joints between them) and PlanetActor.cpp (the ragged fringe outside a box).
check_paving_clear.py [--old] [place.json ...]      --old: without the joints. Ends with 1 if more than 0.5 % of a place's paving is open.
check_paving_clear.py --city <base.json> <quarters.json> [folder of parts ...]      a terraced city, by its own rule (see city()); needs numpy."""
import json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAVING = re.findall(r'TEXT\("(\w+)"\)', re.search(r"Paving\[\] = \{(.*?)\};", (ROOT / "Source/SpaceGame/Private/SpaceSite.cpp").read_text(), re.S)[1])


def sizes():
    """Each piece's true box, x y z from .. to, from the kits' own register (metres, z up)."""
    out = {}
    def walk(o):
        if isinstance(o, dict):
            if o.get("bounds_min") and o.get("bounds_max") and "id" in o: out[o["id"]] = (o["bounds_min"], o["bounds_max"])
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(json.load(open(ROOT / "SourceAssets/generated/modular_master_registry.json")))
    return out


def boxes(d):
    pads = []
    for p in d.get("pads", []):
        c = p.get("centre") or p.get("center") or p.get("centre_m") or p.get("position")
        s = p.get("size_m") or p.get("size")
        if c and s:
            s = s if isinstance(s, list) else [s, s]
            pads.append((c[0], c[1], max(s[0] / 2, 4), max(s[-1 if len(s) < 2 else 1] / 2, 4)))
    terrace = any("terrace_field" in k for k in d)
    out = []
    for b in d.get("clear_boxes", []):
        yaw = 0.0
        if isinstance(b, list):
            if len(b) < 6: continue
            c, h, yaw = b[:3], b[3:6], b[6] if len(b) > 6 else 0.0
        elif "min" in b:
            c = [(b["min"][i] + b["max"][i]) / 2 for i in range(3)]; h = [abs(b["max"][i] - b["min"][i]) / 2 for i in range(3)]; yaw = b.get("yaw_deg", 0.0)
        elif isinstance(b.get("centre"), list) and isinstance(b.get("extent"), list): c, h, yaw = b["centre"], [abs(x) for x in b["extent"]], b.get("yaw_deg", 0.0)
        else: continue
        gx, gy = h[0], h[1]
        pad = next((p for p in pads if (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 <= 16), None)
        if pad: gx, gy = min(gx, pad[2] + .35), min(gy, pad[3] + .35)
        elif not terrace and h[0] < 28 and h[1] < 28:
            gx, gy = max(h[0] - 1.4, min(h[0], 2.0)), max(h[1] - 1.4, min(h[1], 2.0))
        out.append((c[0], c[1], gx, gy, math.radians(yaw)))
    return out


def open_share(x, y, near):
    """The chance that a plant is let stand here (the fringe's own noise left out)."""
    keep = 1.0
    for cx, cy, hx, hy, a in near:
        dx, dy = x - cx, y - cy
        u, v = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
        off = math.hypot(max(0, abs(u) - hx), max(0, abs(v) - hy))
        if off <= 0: return 0.0
        s = min(off / 1.45, 1.0); keep *= s * s * (3 - 2 * s)
    return keep


def upward(path):
    """The faces of a glb that look up, in the plan's frame (metres, z up)."""
    import struct
    import numpy as np
    b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); start = 28 + n; out = []
    def read(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype({5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]])
        c = {"SCALAR": 1, "VEC3": 3}[a["type"]]; at = start + v.get("byteOffset", 0) + a.get("byteOffset", 0); step = v.get("byteStride", t.itemsize * c)
        return np.ndarray((a["count"], c), t, b, at, (step, t.itemsize)).astype(float if t.kind == "f" else int)
    def walk(i, m):
        o = j["nodes"][i]; l = np.eye(4)
        if "matrix" in o: l = np.array(o["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = o.get("rotation", (0, 0, 0, 1))
            l[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(o.get("scale", (1, 1, 1)))
            l[:3, 3] = o.get("translation", (0, 0, 0))
        m = m @ l
        if "mesh" in o:
            for q in j["meshes"][o["mesh"]]["primitives"]:
                v = read(q["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3]; v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
                out.append(v[read(q["indices"]).ravel()].reshape(-1, 3, 3) if "indices" in q else v.reshape(-1, 3, 3))
        for k in o.get("children", ()): walk(k, m)
    for r in j["scenes"][j.get("scene", 0)]["nodes"]: walk(r, np.eye(4))
    f = np.concatenate(out); no = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); l = np.linalg.norm(no, axis=1)
    return f[(no[:, 2] > .7 * l) & (l > .04)]


def city(base, quarters, folders):
    """A terraced city has whole boxes, not drawn in; each holds only 60 m above and below the ground at its own middle. Its stairs, pads
    and courtyards also clear by their own mesh, 1.5 m wider (left out here, so the count is on the safe side). Every face that looks up
    and lies within reach of a plant, no higher than 1.2 m over the ground, is sampled once in a square metre."""
    import numpy as np
    b, q = json.load(open(base)), json.load(open(quarters)); t = b["terrace_field"]; w, h, res = t["grid_w"], t["grid_h"], t["grid_res_m"]
    field, mask = (np.array(t[k], float).reshape(h, w) for k in ("heights_m", "weights"))
    def at(x, y, a=field):
        u = np.clip((x - t["origin_x_m"]) / res, 0, w - 1.001); v = np.clip((y - t["origin_y_m"]) / res, 0, h - 1.001); i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
        return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v
    c = np.array([[*k["min"], *k["max"]] for k in b["clear_boxes"]], float); x, y = (c[:, 0] + c[:, 3]) / 2, (c[:, 1] + c[:, 4]) / 2
    mid = np.where(at(x, y, mask) > .05 * 255, at(x, y), (c[:, 2] + c[:, 5]) / 2)
    gone = {r[0] for r in q.get("renewal", {}).get("rows", ())}; moved = {r[0]: r[3] for r in q.get("fixture_refits", ())}; rows = []
    for i, r in enumerate(b["instances"]):
        if i in gone or len(r) < 6: continue
        r = list(r)
        if i in moved:
            if not moved[i]: continue
            r[2:2 + len(moved[i])] = moved[i]
        rows.append((b["block_part_ids"][r[0]], r))
    rows += [(q["block_part_ids"][r[0]], r) for r in q["instances"]]
    files = {}
    for d in [ROOT / "SourceAssets/generated", *map(Path, folders)]:
        for p in d.rglob("*.glb"): files[p.stem] = p
    kinds = {}
    for k, r in rows: kinds.setdefault(k, []).append(r)
    total = left = 0.; none = {}; worst = []; rng = np.random.default_rng(1)
    for k, places in kinds.items():
        if k not in files: none[k] = len(places); continue
        f = upward(files[k])
        if not len(f): continue
        for r in places:
            a, p, o = (math.radians(v) for v in (*r[5:8], 0, 0, 0)[:3]); ca, sa, cp, sp, co, so = math.cos(a), math.sin(a), math.cos(p), math.sin(p), math.cos(o), math.sin(o)
            turn = np.array([[ca * cp, ca * sp * so - sa * co, ca * sp * co + sa * so], [sa * cp, sa * sp * so + ca * co, sa * sp * co - ca * so], [-sp, cp * so, cp * co]]) * (r[8] if len(r) > 8 else 1)
            g = f @ turn.T + r[2:5]; e = g.reshape(-1, 3); low = (e[:, 2] - at(e[:, 0], e[:, 1])).reshape(-1, 3).min(1) < 1.2; g = g[low]
            if not len(g): continue
            u, v = g[:, 1] - g[:, 0], g[:, 2] - g[:, 0]; area = abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) / 2; n = np.clip(np.ceil(area).astype(int), 1, 4000); i = np.repeat(np.arange(len(g)), n)
            m, l = rng.random((2, len(i))); over = m + l > 1; m, l = np.where(over, 1 - m, m), np.where(over, 1 - l, l); s = g[i, 0] + u[i] * m[:, None] + v[i] * l[:, None]
            ground = at(s[:, 0], s[:, 1]); s_low = (s[:, 2] - ground < 1.2) & (s[:, 2] - ground > -6); s, ground, size = s[s_low], ground[s_low], (area / n)[i][s_low]
            if not len(s): continue
            free = np.ones(len(s), bool)
            for z in np.flatnonzero((c[:, 0] <= s[:, 0].max()) & (c[:, 3] >= s[:, 0].min()) & (c[:, 1] <= s[:, 1].max()) & (c[:, 4] >= s[:, 1].min())):
                free &= ~((s[:, 0] >= c[z, 0]) & (s[:, 0] <= c[z, 3]) & (s[:, 1] >= c[z, 1]) & (s[:, 1] <= c[z, 4]) & (abs(ground - mid[z]) < 60))
            total += size.sum(); left += size[free].sum()
            if free.any(): worst.append((size[free].sum(), f"{k} at {s[free, 0].mean():.0f} {s[free, 1].mean():.0f}, {(s[free, 2] - ground[free]).mean():.1f} m over the ground"))
    print(f"{Path(quarters).stem}: {len(rows)} pieces, {total:.0f} m2 within reach of plants, {left:.0f} m2 open in {len(worst)} pieces")
    for a, k in sorted(worst, reverse=True)[:12]: print(f"   {a:.0f} m2 of {k}")
    if none: print(f"   no model found for {len(none)} kinds ({sum(none.values())} pieces):", ", ".join(sorted(none)[:12]))
    return left / max(total, 1) > .005


def main():
    if "--city" in sys.argv:
        a = sys.argv[sys.argv.index("--city") + 1:]; return int(city(a[0], a[1], a[2:]))
    args = [a for a in sys.argv[1:] if a != "--old"]; old = "--old" in sys.argv
    size, unknown, missed = sizes(), set(), {}
    bad = seen = 0
    for path in [Path(a) for a in args] or sorted((ROOT / "Content/Places").glob("*.json")):
        try: d = json.load(open(path))
        except ValueError: continue
        if not isinstance(d, dict) or not d.get("clear_boxes") or not d.get("instances") or "block_part_ids" not in d: continue
        if any("terrace_field" in k for k in d): continue # (those have a rule of their own)
        ids, clear, floors = d["block_part_ids"], boxes(d), []
        for i in d["instances"]:
            if not isinstance(i, list) or len(i) < 6: continue
            name = str(ids[i[0]])
            if name not in size:
                if any(k in name for k in PAVING): unknown.add(name)
                continue
            lo, hi = size[name]
            if i[4] + lo[2] > 2.6: continue
            if any(k in name for k in PAVING): floors.append((name, i, lo, hi))
            elif hi[2] - max(lo[2], -.3) < .7 and min(hi[0] - lo[0], hi[1] - lo[1]) > 2.4 and not re.search("gravel|dirt", name): missed[name] = missed.get(name, 0) + 1
        if not floors: continue
        if not old:
            for _, i, lo, hi in floors:
                a = math.radians(i[5]); mx, my = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
                clear.append((i[2] + mx * math.cos(a) - my * math.sin(a), i[3] + mx * math.sin(a) + my * math.cos(a), (hi[0] - lo[0]) / 2 - .1, (hi[1] - lo[1]) / 2 - .1, a))
        total = left = 0; worst = (0, "")
        for name, i, lo, hi in floors:
            a = math.radians(i[5]); mine = n = 0; reach = math.hypot(max(-lo[0], hi[0]), max(-lo[1], hi[1]))
            near = [b for b in clear if math.hypot(b[0] - i[2], b[1] - i[3]) < math.hypot(b[2], b[3]) + reach + 2]
            for s in range(25):
                for q in range(25):
                    u, v = lo[0] + (hi[0] - lo[0]) * (s + .5) / 25, lo[1] + (hi[1] - lo[1]) * (q + .5) / 25
                    mine += open_share(i[2] + u * math.cos(a) - v * math.sin(a), i[3] + u * math.sin(a) + v * math.cos(a), near); n += 1
            total += n; left += mine
            if mine / n > worst[0]: worst = (mine / n, f"{name} at {i[2]:.0f} {i[3]:.0f}")
        seen += 1; share = left / total
        if share > .005: bad += 1; print(f"{path.stem:34s} {len(floors):4d} paved pieces, {100 * share:5.1f} % open to plants; worst {100 * worst[0]:.0f} % of {worst[1]}")
    print(f"{seen} places with paving walked, {bad} with plants on it")
    if unknown: print("no size known for:", ", ".join(sorted(unknown)))
    if missed: print("flat and on the ground, but not in the list of paving:", ", ".join(f"{k} ({v})" for k, v in sorted(missed.items())))
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
