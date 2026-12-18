#!/usr/bin/env python3
"""Closed-Loop `ASpaceSite::BuildNav()` Walk-Navigation Safety Audit for All 65 Outposts.

`Tools/tests/test_outpost_walk_nav_safety.py`

Simulates Unreal Engine `ASpaceSite::BuildNav()`'s exact closed-loop walk-graph rule
(`SpaceSite.cpp:4668`: every `walks[]` polyline connects `Loop[i] -> Loop[(i + 1) % N]`
unconditionally with zero obstacle check!) across ALL 50 Arden outposts
(`Content/Places/arden_loc_01..50.json`), ALL 15 Kharis outposts
(`Content/Places/kharis_loc_01..15.json`), and ALL 68 `outpost_interiors_composer.py`
interior archetype layouts:

  1. Exact 65-outpost inventory (`50` Arden + `15` Kharis) and `_close_open_walk_polyline()`
     self-retracing loop-closure contract.
  2. Zero impossible vertical cliff drops (`|dZ| > 4.5 m` outside vertical elevator shafts),
     zero wrap-around mid-air diagonal jumps (`i == N - 1`, `|dZ| > 2.2 m` AND `horiz > 10.0 m`),
     and zero steep long mid-air diagonals (`|dZ| > 2.2 m`, `horiz > 10.0 m`, `slope > 0.40`)
     across ALL `11,149` interior AND exterior closed-loop edges on all 65 outposts (plus zero
     interior long diagonals of any slope).
  3. Zero closed-loop cliff drops or long diagonal jumps across all 17 x 4 = 68 composer
     interior layouts (`6,902` closed-loop edges).
  4. Zero open 2F/3F atrium-void crossings, zero 1F molten blast crucible / casting-pit
     crossings, and zero off-stair vertical drops across ALL 11 `oii_monumental_smelter_hall_36m`
     instances (`9` refinery sites: `arden_loc_40/41/42/45/46/49/50`, `kharis_loc_11/14`).
  5. Zero open 2F freight-bay void crossings across ALL `oii_cargo_loading_bay_24m` instances.

Usage:
    python3 -m unittest Tools/tests/test_outpost_walk_nav_safety.py -v
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
import unittest
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
SITES_DIR = REPO_ROOT / "Tools" / "sites"

if str(SITES_DIR) not in sys.path:
    sys.path.insert(0, str(SITES_DIR))

import outpost_interiors_composer as oic  # noqa: E402


ARDEN_SITE_IDS: tuple[str, ...] = tuple(f"arden_loc_{i:02d}" for i in range(1, 51))
KHARIS_SITE_IDS: tuple[str, ...] = tuple(f"kharis_loc_{i:02d}" for i in range(1, 16))
ALL_OUTPOST_IDS: tuple[str, ...] = ARDEN_SITE_IDS + KHARIS_SITE_IDS

EXPECTED_SMELTER_REFINERY_SITES: frozenset[str] = frozenset(
    {
        "arden_loc_40",
        "arden_loc_41",
        "arden_loc_42",
        "arden_loc_45",
        "arden_loc_46",
        "arden_loc_49",
        "arden_loc_50",
        "kharis_loc_11",
        "kharis_loc_14",
    }
)


def _walk_points(walk: Any) -> list[tuple[float, float, float]]:
    raw = walk["points"] if isinstance(walk, dict) else walk
    return [(float(p[0]), float(p[1]), float(p[2])) for p in raw]


def _is_elevator_shaft_vertical(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    elevators: list[dict[str, Any]],
) -> bool:
    """True when `(a, b)` is a legitimate vertical elevator shaft link inside `elevators[]`."""
    if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.35:
        return False
    for ev in elevators:
        cp = ev.get("cab_pos")
        if cp and math.hypot(a[0] - float(cp[0]), a[1] - float(cp[1])) < 1.5:
            return True
    return False


def _world_to_local(
    pt: tuple[float, float, float],
    ox: float,
    oy: float,
    oz: float,
    yaw_deg: float,
) -> tuple[float, float, float]:
    dx = pt[0] - ox
    dy = pt[1] - oy
    dz = pt[2] - oz
    rad = math.radians(-yaw_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    return (dx * c - dy * s, dx * s + dy * c, dz)


def _seg_enters_box(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    bmin: tuple[float, float, float],
    bmax: tuple[float, float, float],
    *,
    steps: int = 24,
    allow_smelter_3f_balcony: bool = False,
) -> tuple[float, float, float] | None:
    """Samples segment `a -> b` and returns the first point inside `(bmin, bmax)`, else None."""
    for step in range(steps + 1):
        t = step / float(steps)
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = a[2] + (b[2] - a[2]) * t
        if bmin[0] < x < bmax[0] and bmin[1] < y < bmax[1] and bmin[2] <= z <= bmax[2]:
            if allow_smelter_3f_balcony and abs(z - 8.0) < 0.08 and -6.2 <= x <= 2.2 and 5.6 <= y <= 9.4:
                continue
            return (round(x, 3), round(y, 3), round(z, 3))
    return None


class TestOutpostWalkNavSafety(unittest.TestCase):
    """Automated closed-loop `ASpaceSite::BuildNav()` safety audit across all 65 outposts."""

    site_docs: dict[str, dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.site_docs = {}
        for sid in ALL_OUTPOST_IDS:
            path = PLACES_DIR / f"{sid}.json"
            if path.is_file():
                cls.site_docs[sid] = json.loads(path.read_text(encoding="utf-8"))

    def test_01_all_65_outposts_present_and_close_polyline_helper_contract(self) -> None:
        """All 50 Arden + 15 Kharis outposts exist with finite walks, and loop closure works cleanly."""
        self.assertEqual(len(ALL_OUTPOST_IDS), 65)
        missing = [sid for sid in ALL_OUTPOST_IDS if sid not in self.site_docs]
        self.assertEqual(missing, [], f"Missing outpost JSONs: {missing}")

        for sid, doc in self.site_docs.items():
            walks = doc.get("walks", [])
            self.assertGreater(len(walks), 0, f"{sid} has no walks[]")
            for wi, w in enumerate(walks):
                pts = _walk_points(w)
                self.assertGreaterEqual(len(pts), 2, f"{sid} walk[{wi}] has < 2 points")
                for p in pts:
                    self.assertTrue(
                        all(math.isfinite(c) for c in p),
                        f"{sid} walk[{wi}] has non-finite point {p}",
                    )

        # Verify _close_open_walk_polyline() retraces open L/U/stair paths so Loop[-1] -> Loop[0] == P1 -> P0
        open_stair = [[-16.48, -8.8, 0.0], [-16.48, -1.6, 4.0], [6.0, 10.48, 4.0], [6.0, 12.0, 4.0]]
        closed = oic._close_open_walk_polyline(open_stair)
        self.assertEqual(len(closed), 6)
        self.assertEqual(closed[0], tuple(open_stair[0]))
        self.assertEqual(closed[-1], tuple(open_stair[1]))  # Wrap-around retraces P1 -> P0!

        # 2-point segments, collinear runs, and already-closed loops are preserved without bloat
        seg2 = [[0.0, 0.0, 0.0], [0.0, 4.0, 0.0]]
        self.assertEqual(oic._close_open_walk_polyline(seg2), [(0.0, 0.0, 0.0), (0.0, 4.0, 0.0)])
        collinear = [[0.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 4.0, 0.0]]
        self.assertEqual(len(oic._close_open_walk_polyline(collinear)), 3)
        already_closed = [[0.0, 0.0, 0.0], [4.0, 0.0, 0.0], [4.0, 4.0, 0.0], [0.0, 0.0, 0.0]]
        self.assertEqual(len(oic._close_open_walk_polyline(already_closed)), 4)

    def test_02_zero_cliff_drops_or_midair_diagonals_all_65_outposts(self) -> None:
        """Zero closed-loop cliff drops or mid-air wrap-around jumps across ALL interior + exterior edges on all 65 outposts."""
        interior_edges_checked = 0
        total_edges_checked = 0
        global_cliff_violations: list[str] = []
        wrap_midair_violations: list[str] = []
        steep_diag_violations: list[str] = []
        interior_diag_violations: list[str] = []

        for sid in ALL_OUTPOST_IDS:
            doc = self.site_docs[sid]
            pids = doc.get("block_part_ids", [])
            elevs = doc.get("elevators", [])

            # Build world AABB list of every interior room/corridor/hall module placed in this site
            mod_boxes: list[tuple[float, float, float, float, float, float]] = []
            for row in doc.get("instances", []):
                bi = int(row[0])
                if 0 <= bi < len(pids) and pids[bi] in oic.PART_SPECS:
                    mod_boxes.append(
                        oic._world_aabb(
                            pids[bi],
                            (float(row[2]), float(row[3]), float(row[4])),
                            float(row[5]),
                        )
                    )

            def _pt_in_interior(pt: tuple[float, float, float]) -> bool:
                x, y, z = pt
                for x0, y0, z0, x1, y1, z1 in mod_boxes:
                    if x0 - 0.5 <= x <= x1 + 0.5 and y0 - 0.5 <= y <= y1 + 0.5 and z0 - 0.5 <= z <= z1 + 0.5:
                        return True
                return False

            for wi, w in enumerate(doc.get("walks", [])):
                pts = _walk_points(w)
                n = len(pts)
                is_interior_walk = bool(mod_boxes) and all(_pt_in_interior(pt) for pt in pts)

                for i in range(n):
                    a = pts[i]
                    b = pts[(i + 1) % n]
                    total_edges_checked += 1
                    if _is_elevator_shaft_vertical(a, b, elevs):
                        continue

                    dz = abs(b[2] - a[2])
                    horiz = math.hypot(b[0] - a[0], b[1] - a[1])

                    # 1. Global zero-cliff invariant across ALL interior AND exterior closed-loop edges!
                    if dz > 4.5:
                        global_cliff_violations.append(
                            f"{sid} walk[{wi}] edge {i}->{(i+1)%n}: |dZ|={dz:.2f}m horiz={horiz:.2f}m ({a}->{b})"
                        )

                    # 2. Global zero wrap-around mid-air diagonal jump & zero steep long diagonal!
                    if dz > 2.2 and horiz > 10.0:
                        if i == n - 1:
                            wrap_midair_violations.append(
                                f"{sid} walk[{wi}] wrap {i}->0: |dZ|={dz:.2f}m horiz={horiz:.2f}m ({a}->{b})"
                            )
                        if dz / horiz > 0.40:
                            steep_diag_violations.append(
                                f"{sid} walk[{wi}] edge {i}->{(i+1)%n}: |dZ|={dz:.2f}m horiz={horiz:.2f}m slope={dz/horiz:.3f}"
                            )

                    # 3. Strict zero long diagonal of ANY slope inside interiors!
                    if is_interior_walk:
                        interior_edges_checked += 1
                        if dz > 2.2 and horiz > 10.0:
                            interior_diag_violations.append(
                                f"{sid} walk[{wi}] edge {i}->{(i+1)%n}: |dZ|={dz:.2f}m horiz={horiz:.2f}m ({a}->{b})"
                            )

        self.assertGreater(interior_edges_checked, 5000, "Expected > 5,000 interior closed-loop edges audited")
        self.assertGreater(total_edges_checked, 10000, "Expected > 10,000 total closed-loop edges audited")
        self.assertEqual(
            global_cliff_violations,
            [],
            "Global closed-loop cliff-drop edges found:\n" + "\n".join(global_cliff_violations[:10]),
        )
        self.assertEqual(
            wrap_midair_violations,
            [],
            "Wrap-around mid-air diagonal edges found:\n" + "\n".join(wrap_midair_violations[:10]),
        )
        self.assertEqual(
            steep_diag_violations,
            [],
            "Steep long mid-air diagonal edges found:\n" + "\n".join(steep_diag_violations[:10]),
        )
        self.assertEqual(
            interior_diag_violations,
            [],
            "Interior closed-loop long mid-air diagonal jumps found:\n" + "\n".join(interior_diag_violations[:10]),
        )

    def test_03_all_68_composer_variants_closed_loop_buildnav_safety(self) -> None:
        """All 17 composer archetypes x 4 variant_seeds produce 0 closed-loop cliff/diagonal edges."""
        checked_edges = 0
        violations: list[str] = []

        for arch in oic.ARCHETYPES + oic.SHELL_PROFILES:
            for vs in range(4):
                layout = oic.compose_outpost_interior(arch, variant_seed=vs)
                elevs = layout.get("elevators", [])
                for wi, poly in enumerate(layout["walks"]):
                    closed = oic._close_open_walk_polyline(poly)
                    n = len(closed)
                    for i in range(n):
                        a = closed[i]
                        b = closed[(i + 1) % n]
                        checked_edges += 1
                        if _is_elevator_shaft_vertical(a, b, elevs):
                            continue
                        dz = abs(b[2] - a[2])
                        horiz = math.hypot(b[0] - a[0], b[1] - a[1])
                        if dz > 4.5 or (dz > 2.2 and horiz > 10.0):
                            violations.append(
                                f"{arch}(vs={vs}) walk[{wi}] edge {i}->{(i+1)%n}: |dZ|={dz:.2f}m horiz={horiz:.2f}m"
                            )

        self.assertGreater(checked_edges, 6000)
        self.assertEqual(violations, [], "Composer closed-loop violations:\n" + "\n".join(violations[:10]))

    def test_04_all_smelter_halls_zero_atrium_void_and_crucible_pit_crossings(self) -> None:
        """Every `oii_monumental_smelter_hall_36m` across all refineries has 0 void/crucible/off-stair crossings."""
        smelter_sites_found: set[str] = set()
        smelter_instances_checked = 0
        smelter_edges_checked = 0
        violations: list[str] = []

        # Exact interior hazard volumes in `oii_monumental_smelter_hall_36m` local space:
        atrium_void = ((-15.25, -9.20, 3.80), (15.25, 9.20, 15.50))
        crucible_and_pit_boxes = (
            ("west_crucible", (-13.00, -6.40, -0.50), (-6.20, 7.70, 3.50)),
            ("east_crucible", (6.20, -6.40, -0.50), (13.00, 7.70, 3.50)),
            ("central_casting_pit", (-2.80, -0.50, -0.50), (2.80, 4.90, 3.50)),
        )

        for sid in ALL_OUTPOST_IDS:
            doc = self.site_docs[sid]
            pids = doc.get("block_part_ids", [])
            if "oii_monumental_smelter_hall_36m" not in pids:
                continue
            sidx = pids.index("oii_monumental_smelter_hall_36m")
            hall_rows = [r for r in doc.get("instances", []) if int(r[0]) == sidx]
            if not hall_rows:
                continue
            smelter_sites_found.add(sid)

            for hi, row in enumerate(hall_rows):
                smelter_instances_checked += 1
                ox, oy, oz, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])

                for wi, w in enumerate(doc.get("walks", [])):
                    pts = _walk_points(w)
                    lpts = [_world_to_local(p, ox, oy, oz, yaw) for p in pts]
                    if not any(
                        -18.5 <= q[0] <= 18.5 and -12.5 <= q[1] <= 12.5 and -0.5 <= q[2] <= 16.5
                        for q in lpts
                    ):
                        continue

                    n = len(lpts)
                    for i in range(n):
                        a = lpts[i]
                        b = lpts[(i + 1) % n]
                        smelter_edges_checked += 1

                        void_hit = _seg_enters_box(
                            a, b, atrium_void[0], atrium_void[1], allow_smelter_3f_balcony=True
                        )
                        if void_hit is not None:
                            violations.append(
                                f"{sid}[hall {hi}] walk[{wi}] edge {i}->{(i+1)%n} crosses 2F/3F atrium void at {void_hit}"
                            )

                        for label, bmin, bmax in crucible_and_pit_boxes:
                            pit_hit = _seg_enters_box(a, b, bmin, bmax)
                            if pit_hit is not None:
                                violations.append(
                                    f"{sid}[hall {hi}] walk[{wi}] edge {i}->{(i+1)%n} crosses {label} at {pit_hit}"
                                )

                        # Elevation changes inside the hall must ONLY occur inside elevator shaft (Y>=12)
                        # or on the West/East internal industrial staircases (|X| == 16.48).
                        if abs(b[2] - a[2]) > 0.20:
                            in_shaft = (a[1] >= 11.9 and b[1] >= 11.9)
                            on_stair = (abs(abs(a[0]) - 16.48) < 0.12 and abs(abs(b[0]) - 16.48) < 0.12)
                            if not (in_shaft or on_stair):
                                violations.append(
                                    f"{sid}[hall {hi}] walk[{wi}] edge {i}->{(i+1)%n} off-stair vertical jump {a}->{b}"
                                )

        self.assertTrue(
            EXPECTED_SMELTER_REFINERY_SITES.issubset(smelter_sites_found),
            f"Expected refinery sites {sorted(EXPECTED_SMELTER_REFINERY_SITES)}, found {sorted(smelter_sites_found)}",
        )
        self.assertGreaterEqual(smelter_instances_checked, 11)
        self.assertGreaterEqual(smelter_edges_checked, 900)
        self.assertEqual(violations, [], "Smelter hall walk safety violations:\n" + "\n".join(violations[:12]))

    def test_05_all_cargo_loading_bays_zero_2f_freight_void_crossings(self) -> None:
        """Every `oii_cargo_loading_bay_24m` across all ports has 0 closed-loop 2F freight-bay void crossings."""
        cargo_instances_checked = 0
        cargo_edges_checked = 0
        violations: list[str] = []
        cargo_void = ((-9.40, -7.45, 3.80), (9.40, 5.40, 7.90))

        for sid in ALL_OUTPOST_IDS:
            doc = self.site_docs[sid]
            pids = doc.get("block_part_ids", [])
            if "oii_cargo_loading_bay_24m" not in pids:
                continue
            cidx = pids.index("oii_cargo_loading_bay_24m")
            bay_rows = [r for r in doc.get("instances", []) if int(r[0]) == cidx]
            for bi, row in enumerate(bay_rows):
                cargo_instances_checked += 1
                ox, oy, oz, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
                for wi, w in enumerate(doc.get("walks", [])):
                    pts = _walk_points(w)
                    lpts = [_world_to_local(p, ox, oy, oz, yaw) for p in pts]
                    if not any(
                        -12.5 <= q[0] <= 12.5 and -8.5 <= q[1] <= 8.5 and -0.5 <= q[2] <= 8.5
                        for q in lpts
                    ):
                        continue
                    n = len(lpts)
                    for i in range(n):
                        a = lpts[i]
                        b = lpts[(i + 1) % n]
                        cargo_edges_checked += 1
                        hit = _seg_enters_box(a, b, cargo_void[0], cargo_void[1])
                        if hit is not None:
                            violations.append(
                                f"{sid}[cargo {bi}] walk[{wi}] edge {i}->{(i+1)%n} crosses 2F freight void at {hit}"
                            )

        self.assertGreaterEqual(cargo_instances_checked, 6)
        self.assertGreaterEqual(cargo_edges_checked, 500)
        self.assertEqual(violations, [], "Cargo bay 2F void violations:\n" + "\n".join(violations[:10]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
