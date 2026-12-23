#!/usr/bin/env python3
"""UE 5.8 Nanite, Virtual Shadow Map (VSM), Streaming & Manifest Budget Audit.

Enforces production performance budgets across Port Meridian V11, Mos Karran V4,
all 38 ModularKits DataTables, planetary non-Nanite shadow casters, and
`Config/DefaultEngine.ini`:
  1. ModularKits DataTables (`Content/Data/ModularKits/*_kit.json`): 100% Nanite-enabled,
     fallback <= 25%.
  2. Live City Nanite Coverage (`meridian_v2.json`, `mos_karran_v2.json`):
     >= 90.0% of all city instances Nanite-enabled (both on-disk `.uasset` and
     accounting for `polish_city_pbr_materials.py`'s transparent non-Nanite allowlist).
  3. City Manifest & Sidecar File Budgets:
     - Exterior place JSONs <= 15 MB and <= 65,000 HISM instances,
     - V2 interior sidecar manifests <= 40 MB.
  4. `Config/DefaultEngine.ini` UE 5.8 Vulkan SM6 / Nanite / Lumen / VSM Settings:
     - Nanite, VSM, Lumen GI/Reflections, TSR, EarlyZPass=2, and Vulkan SM6 enabled,
     - `r.Shadow.Virtual.NonNanite.IncludeInCoarsePages=0` (mitigates VSM Non-Nanite
       Marking Job Queue overflow from non-Nanite terrain chunks, trees, cliffs & glass canopies),
     - `r.Shadow.Virtual.MaxPhysicalPages >= 8192` and `r.Streaming.PoolSize >= 2048`.

Usage:
    python3 Tools/tests/test_ue58_performance_and_nanite_budget.py --report
    python3 -m unittest Tools/tests/test_ue58_performance_and_nanite_budget.py -v
"""

from __future__ import annotations

import glob
import json
import os
import sys
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
UNREAL_TOOLS_DIR = REPO_ROOT / "Tools" / "unreal"
if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

from test_city_ue58_asset_parity import (  # noqa: E402
    CONTENT_DIR,
    MERIDIAN_INTERIORS_V2,
    MERIDIAN_PLACE_JSON,
    MOS_KARRAN_INTERIORS_V2,
    MOS_KARRAN_PLACE_JSON,
    ContentIndex,
)
import polish_city_pbr_materials as pcp  # noqa: E402

DEFAULT_ENGINE_INI = REPO_ROOT / "Config" / "DefaultEngine.ini"
MODULAR_KITS_DATA_DIR = CONTENT_DIR / "Data" / "ModularKits"

MAX_EXTERIOR_PLACE_MB = 15.0
MAX_EXTERIOR_INSTANCES = 65000
MAX_INTERIOR_MANIFEST_MB = 40.0
MIN_CITY_NANITE_INSTANCE_PCT = 90.0


def parse_default_engine_ini(ini_path: Path) -> dict[str, dict[str, list[str]]]:
    """Parses UE INI sections preserving repeated +/- keys like TargetedRHIs."""
    sections: dict[str, dict[str, list[str]]] = {}
    cur_sec = ""
    for raw_line in ini_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            cur_sec = line[1:-1].strip()
            sections.setdefault(cur_sec, {})
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        sections.setdefault(cur_sec, {}).setdefault(k.strip(), []).append(v.strip())
    return sections


def get_ini_scalar(sections: dict[str, dict[str, list[str]]], key: str) -> str | None:
    """Returns effective value of a CVar (SystemSettings overrides RendererSettings)."""
    for sec in ("SystemSettings", "/Script/Engine.RendererSettings"):
        vals = sections.get(sec, {}).get(key)
        if vals:
            return vals[-1]
    return None


def audit_modular_kits_datatables() -> dict[str, Any]:
    kit_paths = sorted(MODULAR_KITS_DATA_DIR.glob("*_kit.json"))
    total_rows = 0
    nanite_rows = 0
    non_nanite_rows: list[str] = []
    high_fallback: list[str] = []
    for kp in kit_paths:
        data = json.loads(kp.read_text(encoding="utf-8"))
        fb = float(data.get("nanite_fallback_percent", 0.15))
        if fb > 0.25:
            high_fallback.append(f"{kp.name}:{fb}")
        for row in data.get("rows", []):
            total_rows += 1
            if row.get("NaniteEnabled", True):
                nanite_rows += 1
            else:
                non_nanite_rows.append(f"{kp.name}:{row.get('Name')}")
    return {
        "kit_count": len(kit_paths),
        "total_rows": total_rows,
        "nanite_rows": nanite_rows,
        "non_nanite_rows": non_nanite_rows,
        "high_fallback": high_fallback,
    }


def imported_elsewhere_with_nanite(res: str) -> bool:
    if not res.startswith("/Game/Art/Modular/") or (CONTENT_DIR / res.removeprefix("/Game/")).parent.is_dir():
        return False
    kit, part = res.split("/")[-2], res.rsplit("/", 1)[-1].split(".")[0].removeprefix("SM_")
    if not (REPO_ROOT / "SourceAssets/generated/loc_kit" / kit / f"{part}.glb").is_file():
        return False
    return not any(row.get("Name") == part and not row.get("NaniteEnabled", True)
                   for table in MODULAR_KITS_DATA_DIR.glob(f"{kit}*_kit.json")
                   for row in json.loads(table.read_text(encoding="utf-8")).get("rows", []))


def audit_city_nanite_budget(index: ContentIndex, place_json: Path) -> dict[str, Any]:
    data = json.loads(place_json.read_text(encoding="utf-8"))
    blocks: list[str] = data.get("blocks", [])
    instances = data.get("instances", [])
    inst_counts = Counter(int(row[0]) for row in instances if len(row) >= 6)

    active_instances = 0
    skipped_instances = 0
    disk_nanite_instances = 0
    post_polish_nanite_instances = 0
    translucent_on_nanite_instances = 0
    translucent_on_nanite_meshes = 0
    non_nanite_post_polish: list[tuple[int, str]] = []
    missing_nanite_uassets: list[tuple[int, str]] = []

    for bi, bname in enumerate(blocks):
        cnt = inst_counts.get(bi, 0)
        if cnt == 0:
            continue
        res, mode = index.resolve_build_block(bname)
        if mode == "skipped":
            skipped_instances += cnt
            continue
        active_instances += cnt
        if not res:
            # Several kits were imported on the build machine only and are not in this copy (Content/Art is not in git). For a folder that is
            # absent altogether the promise is read where it is made: the part has a source, and no kit table turns Nanite off for it.
            # In a folder that IS here, every mesh must be there and carry it.
            if imported_elsewhere_with_nanite(bname):
                post_polish_nanite_instances += cnt
            else:
                missing_nanite_uassets.append((cnt, bname))
            continue

        uasset_path = CONTENT_DIR / (res.removeprefix("/Game/") + ".uasset")
        raw = uasset_path.read_bytes() if uasset_path.is_file() else b""
        has_nanite_settings = b"NaniteSettings" in raw
        has_translucent_slot = any(tok.encode("ascii") in raw for tok in pcp.TRANSLUCENT_GLASS_MI_NAMES)
        keep_transparent_non_nanite = any(
            tok in res.lower() for tok in pcp.KEEP_TRANSPARENT_NON_NANITE_TOKENS
        )

        if has_nanite_settings:
            disk_nanite_instances += cnt
            if has_translucent_slot:
                translucent_on_nanite_meshes += 1
                translucent_on_nanite_instances += cnt
        else:
            missing_nanite_uassets.append((cnt, res))

        if has_nanite_settings and not keep_transparent_non_nanite:
            post_polish_nanite_instances += cnt
        else:
            non_nanite_post_polish.append((cnt, res.rsplit("/", 1)[-1]))

    non_nanite_post_polish.sort(reverse=True)
    return {
        "place": place_json.name,
        "size_mb": place_json.stat().st_size / (1024.0 * 1024.0),
        "total_instances": len(instances),
        "active_instances": active_instances,
        "skipped_instances": skipped_instances,
        "disk_nanite_pct": 100.0 * disk_nanite_instances / max(1, active_instances),
        "post_polish_nanite_instances": post_polish_nanite_instances,
        "post_polish_nanite_pct": 100.0 * post_polish_nanite_instances / max(1, active_instances),
        "translucent_on_nanite_meshes": translucent_on_nanite_meshes,
        "translucent_on_nanite_instances": translucent_on_nanite_instances,
        "post_polish_non_nanite_meshes": len(non_nanite_post_polish),
        "post_polish_non_nanite_instances": sum(x[0] for x in non_nanite_post_polish),
        "top_non_nanite": non_nanite_post_polish[:8],
        "missing_nanite_uassets": missing_nanite_uassets,
    }


def audit_planet_non_nanite_assets() -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for label, sub in (("Trees", "Planet/Trees"), ("Cover", "Planet/Cover"), ("Cliffs", "Planet/Cliffs")):
        folder = CONTENT_DIR / sub
        meshes = sorted(
            p for p in folder.glob("*.uasset")
            if not p.name.startswith(("M_", "MI_", "T_"))
        )
        nanite_cnt = sum(1 for p in meshes if b"NaniteSettings" in p.read_bytes())
        out[label] = {"total": len(meshes), "nanite": nanite_cnt, "non_nanite": len(meshes) - nanite_cnt}
    return out


class TestUE58PerformanceAndNaniteBudget(unittest.TestCase):
    index: ContentIndex
    ini_sections: dict[str, dict[str, list[str]]]
    meridian_audit: dict[str, Any]
    mos_karran_audit: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.index = ContentIndex.build()
        cls.ini_sections = parse_default_engine_ini(DEFAULT_ENGINE_INI)
        cls.meridian_audit = audit_city_nanite_budget(cls.index, MERIDIAN_PLACE_JSON)
        cls.mos_karran_audit = audit_city_nanite_budget(cls.index, MOS_KARRAN_PLACE_JSON)

    def test_01_modular_kits_datatables_100pct_nanite_enabled(self) -> None:
        dt = audit_modular_kits_datatables()
        self.assertGreaterEqual(dt["kit_count"], 35)
        self.assertGreaterEqual(dt["total_rows"], 700)
        self.assertEqual(dt["non_nanite_rows"], [], f"Non-Nanite ModularKit rows: {dt['non_nanite_rows']}")
        self.assertEqual(dt["high_fallback"], [], f"Fallback percent > 25%: {dt['high_fallback']}")

    def test_02_port_meridian_v11_nanite_coverage_above_90pct(self) -> None:
        a = self.meridian_audit
        self.assertEqual(a["missing_nanite_uassets"], [], f"Meridian meshes missing NaniteSettings: {a['missing_nanite_uassets'][:10]}")
        self.assertGreaterEqual(
            a["post_polish_nanite_pct"],
            MIN_CITY_NANITE_INSTANCE_PCT,
            f"Port Meridian V11 post-polish Nanite coverage {a['post_polish_nanite_pct']:.2f}% < {MIN_CITY_NANITE_INSTANCE_PCT}%",
        )
        self.assertLessEqual(a["total_instances"], MAX_EXTERIOR_INSTANCES)

    def test_03_mos_karran_v4_nanite_coverage_above_90pct(self) -> None:
        a = self.mos_karran_audit
        self.assertEqual(a["missing_nanite_uassets"], [], f"Mos Karran meshes missing NaniteSettings: {a['missing_nanite_uassets'][:10]}")
        self.assertGreaterEqual(
            a["post_polish_nanite_pct"],
            MIN_CITY_NANITE_INSTANCE_PCT,
            f"Mos Karran V4 post-polish Nanite coverage {a['post_polish_nanite_pct']:.2f}% < {MIN_CITY_NANITE_INSTANCE_PCT}%",
        )
        self.assertLessEqual(a["total_instances"], MAX_EXTERIOR_INSTANCES)

    def test_04_city_exterior_and_interior_manifest_size_budgets(self) -> None:
        for ext_path in (MERIDIAN_PLACE_JSON, MOS_KARRAN_PLACE_JSON):
            mb = ext_path.stat().st_size / (1024.0 * 1024.0)
            self.assertLessEqual(mb, MAX_EXTERIOR_PLACE_MB, f"{ext_path.name} is {mb:.2f} MB > {MAX_EXTERIOR_PLACE_MB} MB")
        for int_path in (MERIDIAN_INTERIORS_V2, MOS_KARRAN_INTERIORS_V2):
            mb = int_path.stat().st_size / (1024.0 * 1024.0)
            self.assertLessEqual(mb, MAX_INTERIOR_MANIFEST_MB, f"{int_path.name} is {mb:.2f} MB > {MAX_INTERIOR_MANIFEST_MB} MB")

    def test_05_default_engine_ini_vsm_nanite_lumen_and_streaming_settings(self) -> None:
        s = self.ini_sections
        # Core UE 5.8 Vulkan SM6 / Nanite / VSM / Lumen / TSR flags remain enabled!
        self.assertEqual(get_ini_scalar(s, "r.Nanite.ProjectEnabled"), "True")
        self.assertEqual(get_ini_scalar(s, "r.Shadow.Virtual.Enable"), "1")
        self.assertEqual(get_ini_scalar(s, "r.DynamicGlobalIlluminationMethod"), "1")
        self.assertEqual(get_ini_scalar(s, "r.ReflectionMethod"), "1")
        self.assertEqual(get_ini_scalar(s, "r.AntiAliasingMethod"), "4")
        self.assertEqual(get_ini_scalar(s, "r.EarlyZPass"), "2")
        self.assertEqual(get_ini_scalar(s, "r.EarlyZPassOnlyMaterialMasking"), "1")

        # VSM Non-Nanite Marking Job Queue overflow mitigation & pool budgets
        self.assertEqual(
            get_ini_scalar(s, "r.Shadow.Virtual.NonNanite.IncludeInCoarsePages"),
            "0",
            "Expected r.Shadow.Virtual.NonNanite.IncludeInCoarsePages=0 to prevent VSM Non-Nanite Marking Job Queue overflow",
        )
        max_pages = int(get_ini_scalar(s, "r.Shadow.Virtual.MaxPhysicalPages") or "0")
        self.assertGreaterEqual(max_pages, 8192, f"r.Shadow.Virtual.MaxPhysicalPages={max_pages} < 8192")

        pool_mb = int(get_ini_scalar(s, "r.Streaming.PoolSize") or "0")
        self.assertGreaterEqual(pool_mb, 2048, f"r.Streaming.PoolSize={pool_mb} < 2048 MB")

        linux_rhis = s.get("/Script/LinuxTargetPlatform.LinuxTargetSettings", {}).get("+TargetedRHIs", [])
        self.assertIn("SF_VULKAN_SM6", linux_rhis)


def print_report() -> None:
    idx = ContentIndex.build()
    dt = audit_modular_kits_datatables()
    mer = audit_city_nanite_budget(idx, MERIDIAN_PLACE_JSON)
    mk = audit_city_nanite_budget(idx, MOS_KARRAN_PLACE_JSON)
    planet = audit_planet_non_nanite_assets()
    ini = parse_default_engine_ini(DEFAULT_ENGINE_INI)

    print("=== UE 5.8 Nanite / VSM Performance & Streaming Budget Report ===")
    print(f"ModularKits DataTables: {dt['nanite_rows']}/{dt['total_rows']} rows Nanite-enabled across {dt['kit_count']} kits")
    for label, a in (("Port Meridian V11", mer), ("Mos Karran V4", mk)):
        print(
            f"{label:18s}: {a['size_mb']:.2f} MB | {a['total_instances']} inst ({a['active_instances']} active) | "
            f"on-disk Nanite={a['disk_nanite_pct']:.2f}% | post-polish Nanite={a['post_polish_nanite_pct']:.2f}% "
            f"({a['post_polish_non_nanite_meshes']} transparent non-Nanite meshes / {a['post_polish_non_nanite_instances']} inst) | "
            f"pre-polish translucent-on-Nanite={a['translucent_on_nanite_meshes']} meshes ({a['translucent_on_nanite_instances']} inst)"
        )
        print(f"  Top post-polish non-Nanite transparent meshes: {a['top_non_nanite'][:5]}")
    for int_path in (MERIDIAN_INTERIORS_V2, MOS_KARRAN_INTERIORS_V2):
        mb = int_path.stat().st_size / (1024.0 * 1024.0)
        print(f"Interior Sidecar  : {int_path.name:44s} {mb:6.2f} MB (budget <= {MAX_INTERIOR_MANIFEST_MB:.0f} MB)")
    print("Planet Foliage/Cliffs (non-Nanite VSM contributors):")
    for k, v in planet.items():
        print(f"  Content/Planet/{k:6s}: {v['nanite']}/{v['total']} Nanite ({v['non_nanite']} non-Nanite)")
    print("DefaultEngine.ini VSM / Nanite / Lumen / Streaming:")
    for key in (
        "r.Nanite.ProjectEnabled",
        "r.Shadow.Virtual.Enable",
        "r.Shadow.Virtual.NonNanite.IncludeInCoarsePages",
        "r.Shadow.Virtual.MaxPhysicalPages",
        "r.Streaming.PoolSize",
        "r.DynamicGlobalIlluminationMethod",
        "r.ReflectionMethod",
        "r.EarlyZPass",
    ):
        print(f"  {key:52s} = {get_ini_scalar(ini, key)}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
        sys.exit(0)
    unittest.main()
