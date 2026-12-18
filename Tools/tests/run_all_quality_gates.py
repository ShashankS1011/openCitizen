#!/usr/bin/env python3
"""Master Quality, Parity & Regression Gate Runner (< 10s parallel CPU execution).

`Tools/tests/run_all_quality_gates.py`

Discovers and executes all core SpaceGame quality/parity/city/outpost/ship/interior/
Permanent-Law-7/world-spacing unit test suites in parallel, runs the live UE 5.8
outpost & ship `.uasset` parity report, and prints a crisp per-suite summary table.

Usage:
    python3 Tools/tests/run_all_quality_gates.py
    python3 Tools/tests/run_all_quality_gates.py --jobs 8
"""

from __future__ import annotations

import argparse
import concurrent.futures
import glob
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
TESTS_DIR = REPO_ROOT / "Tools" / "tests"

# Ordered canonical core quality & parity gate suites (plus any discovered `test_v7_*_architect.py`)
CORE_SUITES_BASE: tuple[str, ...] = (
    "test_meridian_v11_city_blocks",
    "test_meridian_v11_transit_and_districts",
    "test_mos_karran_v4_city_blocks",
    "test_city_architectural_diversity",
    "test_city_interior_matcher",
    "test_city_ue58_asset_parity",
    "test_city_pbr_materials_audit",
    "test_ue58_performance_and_nanite_budget",
    "test_playable_city_wiring",
    "test_player_traversal_and_elevator_ux",
    "test_live_traffic_and_npc_safety",
    "test_outpost_interiors_audit",
    "test_outpost_natural_placement",
    "test_outpost_interior_variator",
    "test_outpost_visual_variety_and_elevators",
    "test_outpost_walk_nav_safety",
    "test_v7_fleet_shipyard_wiring",
    "test_v7_boarding_and_combat_wiring",
    "test_ships_v7_cockpit_and_interiors",
    "test_ships_v7_systems_and_damage_parity",
    "test_permanent_law_7_and_quality_gates",
    "test_planet_biome_and_prop_coherence",
    "test_world_site_spacing_and_blending",
    "test_live_lighting_standards",
    "test_prop_interaction_registry",
    "test_metahuman_anim_manifest",
    "test_phase_b_end_to_end_contracts",
    "test_metahuman_retarget_script",
    "test_v7_articulated_importer",
    "test_v7_articulation_batch",
    "test_v7_turret_articulation",
    "test_combat_and_cover_stances",
    "test_smart_object_contextual_anims",
    "test_phase_a_integrity_gates",
    "test_npc_living_world_density",
    "test_stage_phase_b_plugins",
    "test_gasp_clip_coverage",
    "test_metahuman_riglogic_mood_curves",
    "test_phase_b_integrity_gates",
    "test_ship_cockpit_mfd_sightlines",
    "test_planet_ground_microdetail",
    "test_stage_fab_gasp_and_lyra_clips",
    "test_combat_cover_anims",
    "test_phase_b_vs2_gates",
    "test_populate_gasp_databases_and_animbp",
    "test_ship_systems_showcase",
    "test_motion_matching_runtime",
    "test_space_ops_showcase",
    "test_eye_level_texel_density",
    "test_human_scale_prop_calibration",
    "test_combat_squad_tactics",
    "test_npc_social_and_reactions",
    "test_ship_crew_operations",
)


def discover_core_suites() -> list[str]:
    """Builds the ordered list of core quality gate suites including all `test_v7_*_architect.py`."""
    suites: list[str] = []
    v7_arch = sorted(
        Path(p).stem
        for p in glob.glob(str(TESTS_DIR / "test_v7_*_architect.py"))
    )
    for name in CORE_SUITES_BASE:
        if (TESTS_DIR / f"{name}.py").is_file() and name not in suites:
            suites.append(name)
        # Insert V7 ship architect suites right after outpost suites
        if name == "test_outpost_interior_variator":
            for v7s in v7_arch:
                if v7s not in suites:
                    suites.append(v7s)
    return suites


def _run_unittest_suite(suite_name: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    cmd = [sys.executable, "-m", "unittest", f"Tools/tests/{suite_name}.py", "-v"]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    elapsed = time.perf_counter() - t0
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")

    # Parse unittest summary: "Ran N tests in X.XXXs" + FAIL/ERROR lines
    m_ran = re.search(r"Ran\s+(\d+)\s+tests?\s+in\s+[0-9.]+s", combined)
    total_tests = int(m_ran.group(1)) if m_ran else 0
    m_fail = re.search(r"failures=(\d+)", combined)
    m_err = re.search(r"errors=(\d+)", combined)
    m_skip = re.search(r"skipped=(\d+)", combined)
    n_fail = int(m_fail.group(1)) if m_fail else 0
    n_err = int(m_err.group(1)) if m_err else 0
    n_skip = int(m_skip.group(1)) if m_skip else 0
    n_pass = max(0, total_tests - n_fail - n_err - n_skip)

    failed_names = re.findall(r"^(?:FAIL|ERROR):\s+([^\s]+)", combined, flags=re.MULTILINE)
    return {
        "suite": suite_name,
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "total": total_tests,
        "passed": n_pass,
        "failed": n_fail,
        "errors": n_err,
        "skipped": n_skip,
        "elapsed_s": elapsed,
        "failed_names": failed_names,
        "tail": combined.strip().splitlines()[-12:] if proc.returncode != 0 else [],
    }


def _run_parity_report() -> tuple[int, str, float]:
    t0 = time.perf_counter()
    script = TESTS_DIR / "test_ue58_outposts_and_ships_parity.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--report"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    elapsed = time.perf_counter() - t0
    return proc.returncode, (proc.stdout or "").strip(), elapsed


def main() -> int:
    ap = argparse.ArgumentParser(description="Run all SpaceGame quality, parity & regression gates in parallel.")
    ap.add_argument("--jobs", type=int, default=min(8, max(2, os.cpu_count() or 4)), help="Parallel worker count")
    args = ap.parse_args()

    t_start = time.perf_counter()
    suites = discover_core_suites()

    results_by_suite: dict[str, dict[str, Any]] = {}
    parity_rc = 0
    parity_out = ""
    parity_s = 0.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        fut_suites = {pool.submit(_run_unittest_suite, s): s for s in suites}
        fut_parity = pool.submit(_run_parity_report)

        for fut in concurrent.futures.as_completed(fut_suites):
            res = fut.result()
            results_by_suite[res["suite"]] = res
        parity_rc, parity_out, parity_s = fut_parity.result()

    total_elapsed = time.perf_counter() - t_start

    # Print crisp per-suite table
    print("=" * 88)
    print("SPACEGAME MASTER QUALITY & UE 5.8 PARITY REGRESSION GATE")
    print("=" * 88)
    print(f"{'SUITE':44s} {'STATUS':8s} {'PASS/TOT':10s} {'TIME':8s}")
    print("-" * 88)

    sum_pass = sum_tot = sum_fail = sum_err = suites_pass = 0
    failures: list[dict[str, Any]] = []
    for s in suites:
        r = results_by_suite[s]
        status = "PASS" if r["ok"] else "FAIL"
        if r["ok"]:
            suites_pass += 1
        else:
            failures.append(r)
        sum_pass += r["passed"]
        sum_tot += r["total"]
        sum_fail += r["failed"]
        sum_err += r["errors"]
        ratio = f"{r['passed']}/{r['total']}"
        print(f"{s:44s} {status:8s} {ratio:10s} {r['elapsed_s']:6.2f}s")

    print("-" * 88)
    print(
        f"{'TOTAL (' + str(suites_pass) + '/' + str(len(suites)) + ' suites PASS)':44s} "
        f"{('PASS' if not failures else 'FAIL'):8s} "
        f"{(str(sum_pass) + '/' + str(sum_tot)):10s} "
        f"{total_elapsed:6.2f}s (wall)"
    )
    print("=" * 88)

    if failures:
        print("\nFAILED / ERRORED SUITES:")
        for r in failures:
            print(f"  * {r['suite']}: failed={r['failed']} errors={r['errors']} -> {r['failed_names']}")

    if parity_out:
        print(f"\n[UE 5.8 Outposts & Ships Parity Report ({parity_s:.2f}s)]")
        for line in parity_out.splitlines():
            print(f"  {line}")

    return 0 if (not failures and parity_rc == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
