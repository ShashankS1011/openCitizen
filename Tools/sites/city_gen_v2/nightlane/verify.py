"""Measure unplaced Night Lane GLBs independently of the geometry generator.

The complete audit tests physical support, door clearance, visual contact,
UVs, fixture orientation and attachment. Route tests are local to the kit.
Actual placement, terrain contact and public approach remain layout checks.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from Tools.qa.mesh_uv_report import measure, nanite_uv, sections
from Tools.unreal import import_meridian_night_lane as installer
from Tools.world.orbital_decks.clearance import intersects
from ..streets.survey import rays
from ..walkin_survey import read_triangles
from . import catalogue as cat

EPS = 0.00021


def faces(folder, key, solid=False):
    name = key + ("_c.glb" if solid else ".glb")
    return read_triangles((folder / name).read_bytes())


def require(test, reason, key):
    if not test:
        raise ValueError(f"{key}: {reason}")


def near(t, lo, hi):
    return t[np.all((t.min(1) <= hi) & (t.max(1) >= lo), axis=1)]


def ray_hit(t, origin, delta):
    """Short ray through the actual positions of a published GLB."""
    end = origin + delta
    lo, hi = np.minimum(origin, end), np.maximum(origin, end)
    local = near(t, lo - EPS, hi + EPS)
    return bool(len(rays(local, origin, end)))


def connected(t):
    # Contact test for split vertices, caps and intersecting solids.
    from ..mesh_contacts import groups

    labels = groups(t)
    return len(labels) and np.min(labels) == np.max(labels)


def meets(a, b):
    """Surface contact between two potentially large modules at one pivot."""
    from ..mesh_contacts import _touch

    def bounds(p):
        return p.min(axis=(0, 1)) - EPS, p.max(axis=(0, 1)) + EPS

    b = near(b, *bounds(a))
    if not len(b):
        return False
    a = near(a, *bounds(b))
    if not len(a):
        return False
    if len(a) > len(b):
        a, b = b, a
    lo, hi = a.min(1), a.max(1)
    step = max(1, 65536 // len(a))
    for k in range(0, len(b), step):
        p = b[k : k + step]
        x, y = np.nonzero(np.all((hi[:, None] + EPS >= p.min(1)) & (lo[:, None] <= p.max(1) + EPS), axis=2))
        for packet in range(0, len(x), 1024):
            sl = slice(packet, packet + 1024)
            if _touch(a[x[sl]], p[y[sl]], EPS).any():
                return True
    return False


def geometry(t, spec, key, solid=False):
    require(len(t) and np.isfinite(t).all(), "nonfinite or empty geometry", key)
    require(
        np.all(t >= np.asarray(spec["bounds_min"]) - EPS)
        and np.all(t <= np.asarray(spec["bounds_max"]) + EPS),
        "outside the reserved envelope",
        key,
    )
    # Duplicate triangles on visible surfaces fight under camera motion,
    # even if authored with different normals or materials.
    if not solid:
        p = np.rint(t.astype(float) * 100000.0).astype(np.int32)
        rank = np.lexsort((p[:, :, 0], p[:, :, 1], p[:, :, 2]))
        canonical = p[np.arange(len(p))[:, None], rank].reshape(-1, 9)
        require(len(np.unique(canonical, axis=0)) == len(t), "duplicate visual faces", key)


def access(t, spec, key):
    tests = 0
    for route in spec["routes"]:
        a, b = np.asarray(route["points"])
        radius = route["width_m"] * 0.5 - 0.001
        side = np.array((radius, 0.0, 0.0)) if a[1] != b[1] else np.array((0.0, radius, 0.0))
        lo = np.minimum(a, b) - side + [0.0, 0.0, 0.022]
        hi = np.maximum(a, b) + side + [0.0, 0.0, route["height_m"]]
        require(not intersects(t, lo, hi), "obstruction in advertised route", key)
        tests += 1
        if spec["family"] == "workshop":
            # Five centre stops and the two shoulders. Even the rear
            # exit of the relay must bear weight at the same datum.
            for offset in (-0.786, 0.0, 0.786):
                for p in np.linspace(0.042, 0.958, 5):
                    foot = a + (b - a) * p + offset * side
                    require(ray_hit(t, foot + [0.0, 0.0, 0.017], [0.0, 0.0, -0.034]), "missing floor", key)
    return tests


def support(t, spec, key):
    family = spec["family"]
    if family in ("workshop", "service", "upper"):
        h = spec["roof_m"]
        for line in (-0.37, 0.0, 0.37):
            s = np.array([spec["width_m"] * line, spec["depth_m"] * 0.473, h + 0.021])
            require(ray_hit(t, s, [0.0, 0.0, -0.092]), "roof missing at stack datum", key)
    if family == "cart":
        require(-0.052 <= t[..., 2].min() <= 0.001, "no visible ground contact", key)


def landing(t, spec, key):
    """Upper movement space if reached by a jump. These are guarded decks,
    independent of the ground passages advertised in the street graph.
    """
    if spec["family"] == "bridge":
        # In this family Y is the long axis. The upper guard closes both ends.
        length, centre, h = spec["span_m"], 0.0, cat.ROOF
        t = t[:, :, [1, 0, 2]]
    elif key in ("nl41_arcade", "nl41_balcony"):
        length, centre, h = spec["width_m"], -0.734, 0.2145
    else:
        return 0
    length = length * 0.5 - 0.581
    half_width = 0.36
    lo = np.array([-length, centre - half_width, h + 0.025])
    hi = np.array([length, centre + half_width, h + 1.97])
    require(not intersects(t, lo, hi), "blocked upper deck", key)
    for x in np.linspace(-length, length, 7):
        for y in (-0.29, 0.12, 0.29):
            eye = np.array([x, centre + y, h + 0.018])
            # The folded deck plates have narrow drainage breaks.
            require(ray_hit(t, eye, [0.0, 0.0, -0.078]), "gap under upper deck", key)
    return 1


def stack_planes(t, spec, key, feet, seats):
    """Reduce to actual contact surfaces so the stack matrix stays small."""
    if spec["family"] in ("upper", "roof"):
        feet[key] = t[t[:, :, 2].min(axis=1) < 0.002]
    if spec["family"] in ("upper", "service", "workshop"):
        height = spec["roof_m"]
        seats[key] = t[t[:, :, 2].max(axis=1) > height - 0.031] - [0.0, 0.0, height]


def stack_checks(feet, seats):
    """The layout uses front pivots, equal widths and non-increasing depths."""
    count = 0
    for key, faces in feet.items():
        fitting = installer.ENTRIES[key]
        for base, bearing in seats.items():
            host = installer.ENTRIES[base]
            if fitting["width_m"] != host["width_m"] or fitting["depth_m"] > host["depth_m"]:
                continue
            require(meets(faces, bearing), "detached upper module on " + base, key)
            count += 1
    return count


def lights(t, record):
    key = record["id"]
    count = 0
    for lamp in record["lights"]:
        p = np.asarray(lamp["point"])
        aim = np.asarray(lamp["aim"])
        axis = np.asarray(lamp["axis"])
        name = key + "/" + lamp["id"]
        require(ray_hit(t, p, -0.251 * aim), "no physical light support", name)
        for step in (-0.37, 0.0, 0.37):
            q = p + step * axis * lamp["width_m"]
            require(not ray_hit(t, q, 0.121 * aim), "emitter blocked by its own fixture", name)
        count += 1
    return count


def fittings(folder, spec, t):
    """Verify every compatible trim, including the non-preferred variants."""
    key = spec["id"]
    count = 0
    if spec["family"] in ("workshop", "service"):
        host = near(t, [-5.0, -0.18, 2.41], [5.0, 0.117, 3.924])
        for pid in spec["canopy_choices"]:
            awning = faces(folder, pid)
            rail = 0.5 * spec["width_m"] - 0.184
            for sign in (-1.0, 1.0):
                x = rail * sign
                a = near(awning, [x - 0.178, -0.188, 3.15], [x + 0.178, 0.0, 3.82])
                require(len(a) and meets(a, host), f"unseated canopy {pid}", key)
            count += 1
        for p in cat.words():
            if p["host"] == key:
                require(meets(faces(folder, p["id"]), host), "detached " + p["id"], key)
                count += 1
        for pid in spec["companions"]:
            require(meets(faces(folder, pid), t), "detached " + pid, key)
            count += 1
    return count


def glazing(folder, key, t):
    """Check the actual GLB charts, face winding and two street sightlines.

    The two rays originate from a neighbouring level and from the paving if
    the loft is mounted directly above a 4.32 m shop. No surrounding city
    geometry is assumed. Structural slats, rails and shelves can mask a pane.
    """
    expected = cat.BAYS[key]
    rear = 2 if key == "nl41_balcony" else 1
    seen = []
    for slot, index, xyz, uv in sections(folder / (key + ".glb")):
        if slot != cat.PANE:
            continue
        require(
            len(index) == len(expected) * 2 and len(xyz) == len(expected) * 4,
            "sealed two-triangle bay count changed",
            key,
        )
        points = (xyz.astype(float) * [1.0, 1.0, -1.0])[:, [0, 2, 1]]
        for i, (room, blind) in enumerate(expected):
            ix = index[2 * i : 2 * i + 2]
            require(np.array_equal(ix, 4 * i + np.array([[0, 1, 2], [0, 2, 3]])), "invalid chart order", key)
            frame = points[4 * i : 4 * i + 4]
            base = frame[0]
            u, v = frame[1] - base, frame[3] - base
            up = np.linalg.norm(v)
            width = np.linalg.norm(u)
            normal = np.cross(u, v) / (up * width)
            facing = 1 if i < rear else -1
            require(
                v[2] > 0.54 and normal[1] * facing > 0.99999 and width > 0.54,
                "backward or distorted aperture",
                key,
            )
            chart = uv[4 * i : 4 * i + 4].astype(float)
            step = np.array([width / 5.0, up / 3.1])
            target = (
                np.array([room, blind]) * 2
                + 0.5
                + np.array([[-0.5, 0.5], [0.5, 0.5], [0.5, -0.5], [-0.5, -0.5]]) * step / np.max([1.0, *step])
            )
            require(np.allclose(chart, target, atol=0.00001), "changed room scale or orientation", key)
            for packed in (nanite_uv(chart), chart.astype("f2").astype(float)):
                decoded = np.floor(packed * 0.5 + 0.125)
                require(np.all(decoded == np.asarray([room, blind])), "bad quantized room id", key)
            centre = base + 0.5 * (u + v)
            require(ray_hit(t, centre - 0.01 * normal, -0.29 * normal), "no real backing at bay", key)
            # Surface-level support is tested independently of the aperture
            # samples, so a loose luminous quad is never accepted as a window.
            fixed = np.abs(t[:, :, 1] - base[1]) > 0.00001
            require(meets(t[fixed.any(1)], frame[[[0, 1, 2], [0, 2, 3]]]), "floating glazing", key)
            exterior = t[((t[:, :, 1] - base[1]) * facing > 0.0005).any(1)]
            counts = []
            for height, reach, lean in ((1.64, 3.5, -0.41), (1.64 - cat.ROOF, 6.0, 0.62)):
                eye = centre + reach * normal + [lean, 0.0, height - centre[2]]
                n = 0
                for x in np.linspace(0.108, 0.892, 7):
                    for y in np.linspace(0.09, 0.91, 5):
                        probe = base + x * u + y * v + normal * 0.0009
                        n += int(not ray_hit(exterior, probe, eye - probe))
                counts.append(n)
            require(min(counts) >= 7, "blind support occludes too much of the aperture", key)
            seen.append(counts)
    require(len(seen) == len(expected), "missing sealed-bay section", key)
    return seen


def audit(directory: Path, full=True, progress=False):
    records = installer.validate(directory)
    totals, uv = Counter(), Counter()
    sightlines = {}
    visual_feet, visual_seats, proxy_feet, proxy_seats = {}, {}, {}, {}
    for record in records:
        key = record["id"]
        spec = installer.ENTRIES[installer.GLAZING.get(key, key)]
        t = faces(directory, key)
        geometry(t, spec, key)
        require(
            np.allclose(t.min((0, 1)), record["bounds_min"], atol=0.000059)
            and np.allclose(t.max((0, 1)), record["bounds_max"], atol=0.000059),
            "false emitted bounds",
            key,
        )
        if key in cat.BAYS:
            sightlines[key] = glazing(directory, key, t)
        totals["lamps"] += lights(t, record)
        totals["parts"] += 1
        totals["visual_triangles"] += len(t)
        if not record["glass"]:
            support(t, spec, key)
            totals["visual_routes"] += access(t, spec, key)
            totals["visual_decks"] += landing(t, spec, key)
            stack_planes(t, spec, key, visual_feet, visual_seats)
        if full:
            require(connected(t), "loose or buried visual group", key)
            totals["connected_parts"] += 1
            if not record["glass"]:
                totals["attachments"] += fittings(directory, spec, t)
        if record.get("collision_triangles"):
            c = faces(directory, key, True)
            geometry(c, spec, key, True)
            support(c, spec, key)
            totals["physical_routes"] += access(c, spec, key)
            totals["physical_decks"] += landing(c, spec, key)
            stack_planes(c, spec, key, proxy_feet, proxy_seats)
            totals["body_pairs"] += 1
            totals["proxy_triangles"] += len(c)
        for material, report in measure(directory / (key + ".glb")).items():
            require(
                not any(
                    report[s] for s in ("missing_uv", "flat_uv", "flat_xyz", "nanite_flat", "nanite_reversed")
                ),
                "degenerate positions or texture coordinates at " + material,
                key,
            )
            uv.update(report)
        if progress:
            print(key, len(t), flush=True)
    totals["visual_stacks"] = stack_checks(visual_feet, visual_seats)
    totals["physical_stacks"] = stack_checks(proxy_feet, proxy_seats)
    require(
        uv["nanite_distorted_m2"] < uv["area_m2"] * 1.0e-6, "excessive area lost to UV quantisation", cat.KIT
    )
    return dict(counts=dict(totals), uv=dict(uv), aperture_samples_of_35=sightlines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=installer.SOURCE)
    parser.add_argument("--quick", action="store_true", help="Omit triangle-contact tests")
    parser.add_argument("--progress", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.source, not args.quick, args.progress), indent=2))


if __name__ == "__main__":
    main()
