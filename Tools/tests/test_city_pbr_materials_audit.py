#!/usr/bin/env python3
"""Offline UE 5.8 City PBR & Nanite Glass Audit (Meridian V11, NEXT and Mos Karris).

Verifies:
  1. Every ModularKit manifest under `Content/Data/ModularKits/*.json` has valid `/Game/` mesh &
     `/Game/Materials/` material paths across all 740+ modular parts.
  2. Full inventory coverage of both Meridian plans, Mos Karris and sidecar elevator
     cabs, including paired visual and collision GLBs for separately generated kits.
  3. Zero remaining `BLEND_Translucent` on Nanite StaticMesh conflicts after applying
     `Tools/unreal/polish_city_pbr_materials.py`'s deterministic glass/water policy.
  4. Physically grounded matte roughness (`RoughMin >= 0.72..0.80`, `Wetness == 0.0`) across all
     concrete, limestone, plaster, adobe, sandstone, wood & oxidized shanty metal materials.
  5. Warm sun-baked desert ochre/terracotta albedo (`R > G > B`, `R/B >= 1.95`, `MossAmount == 0.0`)
     on all Kharis / Mos Karran adobe & sandstone materials.

Usage:
    python3 Tools/tests/test_city_pbr_materials_audit.py --report
    python3 -m unittest Tools/tests/test_city_pbr_materials_audit.py -v
"""

from __future__ import annotations

import ast
import json
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "Tools" / "unreal"))

import polish_city_pbr_materials as pcp  # noqa: E402
import generated_city_inventory as generated  # noqa: E402
import import_modular_kits as kits  # noqa: E402

KITS_DIR = REPO_ROOT / "Content" / "Data" / "ModularKits"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
POLISH_SCRIPT = REPO_ROOT / "Tools" / "unreal" / "polish_city_pbr_materials.py"


def compute_city_pbr_audit_report(inv=None) -> dict[str, Any]:
    inv = inv or pcp.collect_city_mesh_inventory(REPO_ROOT, include_next=True)
    city_meshes = inv["city_meshes"]
    by_city = {}
    for city in ("meridian_v2.json", "meridian_next_v2.json", "mos_karran_v2.json"):
        entries = [e for e in city_meshes.values() if city in e["cities"]]
        by_city[city] = {
            "total": len(entries),
            "resolved": sum(e["manifest_found"] for e in entries),
            "generated": sum(e["manifest_source"].startswith("SourceAssets/") for e in entries),
            "unresolved": sorted(e["part_id"] for e in entries if not e["manifest_found"]),
        }

    before_nanite_translucent = 0
    after_nanite_translucent = 0
    policy_counts: Counter[str] = Counter()
    remap_targets: Counter[str] = Counter()

    # Instance-weighted Nanite preservation check across both flagship cities.
    inst_by_pkg: Counter[str] = Counter()
    for city_file in ("meridian_v2.json", "mos_karran_v2.json"):
        cdata = json.loads((PLACES_DIR / city_file).read_text(encoding="utf-8"))
        blocks = cdata.get("blocks") or []
        for inst in cdata.get("instances") or []:
            idx = inst[0]
            if 0 <= idx < len(blocks):
                inst_by_pkg[str(blocks[idx]).split(".")[0]] += 1

    translucent_inst_total = 0
    translucent_inst_kept_nanite = 0

    for pkg, entry in city_meshes.items():
        cls = entry["classification"]
        policy = cls["policy"]
        policy_counts[policy] += 1
        icnt = inst_by_pkg[pkg]

        if cls["translucent_slots"]:
            translucent_inst_total += icnt
            if entry["manifest_nanite"]:
                before_nanite_translucent += 1
            if cls["target_nanite_enabled"]:
                translucent_inst_kept_nanite += icnt
                # Check if any translucent slot remained unmapped on a Nanite mesh!
                for slot_name, _mi_short in cls["translucent_slots"]:
                    tgt = cls["slot_remaps"].get(slot_name, "")
                    tgt_short = tgt.rsplit("/", 1)[-1].split(".")[0]
                    if not tgt_short or tgt_short in pcp.TRANSLUCENT_GLASS_MI_NAMES:
                        after_nanite_translucent += 1
                    else:
                        remap_targets[tgt_short] += 1

    nanite_preserved_pct = (
        100.0 * translucent_inst_kept_nanite / translucent_inst_total
        if translucent_inst_total > 0
        else 100.0
    )

    return {
        "total_kit_rows": inv["total_kit_rows"],
        "by_city": by_city,
        "unique_city_meshes": len(city_meshes),
        "before_nanite_translucent_meshes": before_nanite_translucent,
        "after_nanite_translucent_conflicts": after_nanite_translucent,
        "policy_counts": dict(policy_counts),
        "remap_slot_targets": dict(remap_targets),
        "translucent_instances_total": translucent_inst_total,
        "translucent_instances_kept_nanite": translucent_inst_kept_nanite,
        "translucent_instances_kept_nanite_pct": round(nanite_preserved_pct, 2),
        "polished_pbr_mi_count": len(pcp.CITY_PBR_POLISH_SPECS),
        "opaque_arch_glass_mi_count": len(pcp.OPAQUE_ARCH_GLASS_INSTANCES),
    }


class TestCityPbrMaterialsAudit(unittest.TestCase):
    inventory: dict[str, Any]
    report: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.inventory = pcp.collect_city_mesh_inventory(REPO_ROOT, include_next=True)
        cls.report = compute_city_pbr_audit_report(cls.inventory)

    def test_01_all_modular_kit_manifests_have_valid_ue_material_paths(self) -> None:
        kit_files = sorted(p for p in KITS_DIR.glob("*.json") if p.name != "hero_ships_manifest.json")
        self.assertGreaterEqual(len(kit_files), 35, "Expected >= 35 ModularKit JSON manifests")

        bad_entries: list[str] = []
        total_rows = 0
        total_slot_mappings = 0
        for kf in kit_files:
            data = json.loads(kf.read_text(encoding="utf-8"))
            rows = data.get("rows") or []
            for row in rows:
                total_rows += 1
                name = str(row.get("Name") or "")
                sm = str(row.get("StaticMesh") or "")
                dm = str(row.get("DefaultMaterial") or "")
                if not name or not sm.startswith("/Game/"):
                    bad_entries.append(f"{kf.name}:{name}: invalid StaticMesh={sm!r}")
                if dm and not dm.startswith("/Game/Materials/"):
                    bad_entries.append(f"{kf.name}:{name}: invalid DefaultMaterial={dm!r}")
                smap = row.get("MaterialSlotMappings") or {}
                for slot, mpath in smap.items():
                    total_slot_mappings += 1
                    ms = str(mpath or "")
                    if not ms.startswith("/Game/Materials/"):
                        bad_entries.append(f"{kf.name}:{name}[{slot}]: invalid MI={ms!r}")

        self.assertGreaterEqual(total_rows, 700)
        self.assertGreaterEqual(total_slot_mappings, 3000)
        self.assertEqual(bad_entries, [], f"Invalid ModularKit material paths:\n" + "\n".join(bad_entries[:20]))

    def test_02_port_meridian_and_mos_karran_mesh_inventory_coverage(self) -> None:
        meshes = self.inventory["city_meshes"]
        mer_meshes = [e for e in meshes.values() if "meridian_v2.json" in e["cities"]]
        next_meshes = [e for e in meshes.values() if "meridian_next_v2.json" in e["cities"]]
        mk_meshes = [e for e in meshes.values() if "mos_karran_v2.json" in e["cities"]]

        self.assertGreaterEqual(len(mer_meshes), 270, "Port Meridian V11 should reference >= 270 unique meshes")
        self.assertGreaterEqual(len(mk_meshes), 100, "Mos Karran V4 should reference >= 100 unique meshes")

        mer_matched = sum(1 for e in mer_meshes if e["manifest_found"])
        mk_matched = sum(1 for e in mk_meshes if e["manifest_found"])
        self.assertGreaterEqual(mer_matched, len(mer_meshes) - 2, "At most 2 bespoke landmark meshes outside ModularKits")
        self.assertEqual(mk_matched, len(mk_meshes), "100% of Mos Karran V4 meshes must resolve in ModularKits")
        self.assertGreaterEqual(len(next_meshes), 200)
        landmarks = REPO_ROOT / "SourceAssets/generated/cities/arden_meridian/meridian_landmarks_manifest.json"
        bespoke = {m["id"] for m in json.loads(landmarks.read_text())["landmarks"]}
        expected_landmarks = {"mer_concord_capitol_140m", "mer_concord_spire_540m"}
        self.assertTrue(expected_landmarks <= bespoke)
        for city in (mer_meshes, next_meshes):
            unresolved = {e["part_id"] for e in city if not e["manifest_found"]}
            self.assertFalse(unresolved - expected_landmarks, sorted(unresolved))
        for city, kit, minimum in (
            (mer_meshes, "meridian_seam_plazas_kit", 27),
            (mer_meshes, "urban_street_intersections_kit", 5),
            (mer_meshes, "urban_subway_network_kit", 4),
            (next_meshes, "urban_subway_network_kit", 4),
            (next_meshes, "meridian_next_chunks_kit", 44),
        ):
            matched = [e for e in city if e["culture"] == kit]
            self.assertGreaterEqual(len(matched), minimum, kit)
            self.assertTrue(all(e["manifest_slots"] and e["manifest_source"] for e in matched), kit)

        # Sidecar glass elevator cab must also be tracked in the audit inventory.
        has_glass_elev = any("mkl_glass_elevator_car_4m" in e["part_id"] for e in meshes.values())
        self.assertTrue(has_glass_elev, "Expected SM_mkl_glass_elevator_car_4m from city interior sidecars in inventory")

    def test_generated_rows_preserve_real_collision_and_slot_assignments(self):
        rows = [r for _, r in generated.generated_city_rows(REPO_ROOT, include_next=True)]
        self.assertGreaterEqual(len(rows), 82)
        for row in rows:
            pid = row["Name"]
            package = row["StaticMesh"].split(".")[0]
            self.assertEqual(row["CollisionMesh"], f"{package}_c.SM_{pid}_c")
            self.assertNotIn("default", row["MaterialSlotMappings"])
            finish = "Frontier" if row["Culture"] == "urban_subway_network_kit" else "Pristine"
            self.assertEqual(row["DefaultMaterial"], f"{kits.MI_ROOT}/MI_BrutalistConcrete_Temperate_{finish}")
        self.assertEqual(kits._default_mi_for_kit(kits._load_civic_plaza_statues_kit()),
                         f"{kits.MI_ROOT}/MI_PBR_LimestoneClad")
        result = kits.import_all(cultures=sorted({r["Culture"] for r in rows}), skip_ships=True,
                                 dry_run=True, write_manifests=False)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["total_collision_pairs"], len(rows))
        self.assertEqual(result["material_slots_mapped"], sum(len(r["MaterialSlotMappings"]) for r in rows))
        self.assertEqual(result["unmapped_slot_count"], 0)

    def test_generated_inventory_rejects_missing_pairs_corrupt_glbs_and_wrong_packages(self):
        key = "urban_subway_network_kit"
        relative = Path("SourceAssets/generated/loc_kit") / key
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            folder = project / relative
            shutil.copytree(REPO_ROOT / relative, folder)
            rows = list(generated.generated_city_rows(project, include_next=True))
            self.assertEqual(len(rows), 4)
            part = rows[0][1]["Name"]
            path = folder / f"{part}_c.glb"
            data = path.read_bytes()
            path.unlink()
            kit = kits._load_urban_kit(key, project)
            self.assertEqual(kit["collision_glbs_valid"], 3)
            self.assertFalse(kits.build_kit_ue_manifest(kit, project=project)["rows"][0]["CollisionMesh"])
            with self.assertRaisesRegex(ValueError, "GLB pair"):
                list(generated.generated_city_rows(project, include_next=True))
            path.write_bytes(data[:-4])
            with self.assertRaisesRegex(ValueError, "Invalid city mesh"):
                list(generated.generated_city_rows(project, include_next=True))
            path.write_bytes(data)
            places = project / "Content/Places"
            places.mkdir(parents=True)
            (places / "meridian_next_v2.json").write_text(json.dumps({
                "block_part_ids": [part],
                "blocks": [f"/Game/Art/Other/SM_{part}.SM_{part}"],
            }))
            inventory = pcp.collect_city_mesh_inventory(project, include_next=True)
            self.assertFalse(next(iter(inventory["city_meshes"].values()))["manifest_found"])

    def test_03_zero_remaining_translucent_on_nanite_conflicts_after_policy(self) -> None:
        self.assertGreater(self.report["before_nanite_translucent_meshes"], 100)
        self.assertEqual(
            self.report["after_nanite_translucent_conflicts"],
            0,
            "Every translucent slot on a Nanite city mesh must be either remapped to opaque Nanite glass/water or marked non-Nanite transparent",
        )
        self.assertGreaterEqual(
            self.report["translucent_instances_kept_nanite_pct"],
            90.0,
            f"Expected >= 90% of city translucent-glass instances to stay Nanite (got {self.report['translucent_instances_kept_nanite_pct']}%)",
        )

        # Spot-check key architectural vs walkable transparent classifications.
        meshes_by_pid = {e["part_id"]: e for e in self.inventory["city_meshes"].values()}

        # Exterior Meridian buildings & fountains stay Nanite with opaque reflective glazing/water.
        for pid, expected_target in (
            ("st2_arcade_townhouse_wide_20m", pcp.MI_ARCH_GLASS_CURTAINWALL),
            ("urb_dense_midrise_row_48m", pcp.MI_ARCH_GLASS_CURTAINWALL),
            ("fs_wall_window_shutter_4m", pcp.MI_ARCH_GLASS_WARM_DESERT),
            ("fs_street_lantern_post", pcp.MI_ARCH_GLASS_WARM_DESERT),
            ("mkhs_tiered_marble_fountain_6m", pcp.MI_WATER_BASIN_OPAQUE),
        ):
            self.assertIn(pid, meshes_by_pid, f"Expected {pid} in city inventory")
            cls = meshes_by_pid[pid]["classification"]
            self.assertEqual(cls["policy"], "remap_opaque_nanite_glass", f"{pid} should stay Nanite opaque glass")
            self.assertTrue(cls["target_nanite_enabled"])
            self.assertIn(expected_target, set(cls["slot_remaps"].values()), f"{pid} should map to {expected_target}")

        # Walkable see-through interiors, balustrades, conservatories & glass elevator stay crystal-clear non-Nanite.
        for pid in (
            "cdi_interior_city_cantina_bar_16m",
            "cdi_interior_medbay_clinic_16m",
            "mkhs_curved_brass_glass_balustrade_4m",
            "ard_botanical_conservatory_dome_18m",
            "mkl_glass_elevator_car_4m",
        ):
            self.assertIn(pid, meshes_by_pid, f"Expected {pid} in city inventory")
            cls = meshes_by_pid[pid]["classification"]
            self.assertEqual(cls["policy"], "keep_transparent_non_nanite", f"{pid} must stay see-through non-Nanite")
            self.assertFalse(cls["target_nanite_enabled"])

    def test_04_opaque_arch_glass_instances_physically_calibrated(self) -> None:
        self.assertEqual(
            set(pcp.OPAQUE_ARCH_GLASS_INSTANCES.keys()),
            {"MI_PBR_ArchGlass_CurtainWall", "MI_PBR_ArchGlass_WarmDesert", "MI_PBR_WaterBasin_Opaque"},
        )
        for name, spec in pcp.OPAQUE_ARCH_GLASS_INSTANCES.items():
            self.assertEqual(spec["blend_mode"], "BLEND_OPAQUE", f"{name} must be BLEND_OPAQUE for Nanite")
            self.assertTrue(spec["used_with_nanite"], f"{name} must enable used_with_nanite")
            sc = spec["scalars"]
            self.assertGreaterEqual(sc["Roughness"], 0.03)
            self.assertLessEqual(sc["Roughness"], 0.12)
            self.assertGreaterEqual(sc["Specular"], 0.85)
            tint = spec["vectors"]["GlassTint"]
            self.assertLessEqual(max(tint[:3]), 0.16, f"{name} glazing base albedo must stay dark reflective")
            if "Water" in name:
                self.assertEqual(sc["InteriorGlowStrength"], 0.0)
            else:
                self.assertGreater(sc["InteriorGlowStrength"], 0.10)

    def test_05_stone_concrete_limestone_plaster_adobe_roughness_matte_zero_wet_plastic(self) -> None:
        required_matte = {
            "MI_PBR_WarmPlaster": 0.78,
            "MI_PBR_AdobePlaster": 0.78,
            "MI_PBR_WarmSandstone": 0.76,
            "MI_PBR_SandstoneBlock": 0.76,
            "MI_FrontierAdobe_Arid_Frontier": 0.78,
            "MI_PBR_LimestoneClad": 0.74,
            "MI_PBR_ConcreteBrutalist": 0.76,
            "MI_BrutalistConcrete_Temperate_Pristine": 0.76,
            "MI_PBR_InteriorPlaster": 0.74,
            "MI_PBR_AsphaltPad": 0.74,
            "MI_PBR_CliffRock": 0.74,
            "MI_PBR_WarmWood": 0.72,
            "MI_PBR_WeatheredWood": 0.72,
        }
        for mi_name, min_r in required_matte.items():
            self.assertIn(mi_name, pcp.CITY_PBR_POLISH_SPECS, f"Missing matte polish spec for {mi_name}")
            sc = pcp.CITY_PBR_POLISH_SPECS[mi_name]["scalars"]
            self.assertGreaterEqual(sc["RoughMin"], min_r, f"{mi_name} RoughMin must be >= {min_r}")
            self.assertGreater(sc["RoughMax"], sc["RoughMin"], f"{mi_name} RoughMax must exceed RoughMin")
            self.assertLessEqual(sc["RoughMax"], 0.98)
            self.assertEqual(sc["Wetness"], 0.0, f"{mi_name} must have Wetness=0.0 (no wet-plastic gleam!)")
            self.assertEqual(sc["MetallicOverride"], 0.0, f"{mi_name} dielectric must have MetallicOverride=0.0")

        # Oxidized rusted shanty metal must be matte iron-oxide rather than shiny orange chrome.
        for metal_mi in ("MI_PBR_CorrugatedRust", "MI_PBR_RustyGrate"):
            sc = pcp.CITY_PBR_POLISH_SPECS[metal_mi]["scalars"]
            self.assertGreaterEqual(sc["RoughMin"], 0.56)
            self.assertLessEqual(sc["MetallicScale"], 0.75)
            self.assertEqual(sc["Wetness"], 0.0)

    def test_06_kharis_desert_adobe_and_sandstone_unmistakably_warm_ochre_zero_moss(self) -> None:
        desert_mis = (
            "MI_PBR_WarmPlaster",
            "MI_PBR_AdobePlaster",
            "MI_PBR_WarmSandstone",
            "MI_PBR_SandstoneBlock",
            "MI_FrontierAdobe_Arid_Frontier",
        )
        for mi_name in desert_mis:
            spec = pcp.CITY_PBR_POLISH_SPECS[mi_name]
            sc = spec["scalars"]
            self.assertEqual(sc["MossAmount"], 0.0, f"{mi_name} on dry Kharis desert must have MossAmount=0.0")
            self.assertEqual(sc["Wetness"], 0.0, f"{mi_name} on dry Kharis desert must have Wetness=0.0")
            r, g, b, _a = spec["vectors"]["PrimaryTint"]
            self.assertGreater(r, g, f"{mi_name} tint must be warm (R > G)")
            self.assertGreater(g, b, f"{mi_name} tint must be warm ochre/terracotta (G > B)")
            self.assertGreaterEqual(r, 0.84, f"{mi_name} must not be dark/cold grey")
            self.assertGreaterEqual(r / max(b, 1e-4), 1.95, f"{mi_name} warmth ratio R/B must be >= 1.95 (got {r/b:.2f})")

    def test_07_polish_script_emits_sentinel_and_has_valid_syntax(self) -> None:
        src = POLISH_SCRIPT.read_text(encoding="utf-8")
        ast.parse(src)
        self.assertIn('[script] done', src)
        self.assertIn("M_SpaceGame_ArchGlass_Opaque", src)
        self.assertIn("BLEND_OPAQUE", src)
        self.assertIn("used_with_nanite", src)
        self.assertIn("except ImportError", src)


def print_report() -> None:
    rep = compute_city_pbr_audit_report()
    print("=== Offline UE 5.8 City PBR Lookdev & Nanite Glass Audit Report ===")
    for city, stats in rep["by_city"].items():
        print(f"{city}  {stats['resolved']}/{stats['total']} kit meshes, {stats['generated']} from verified GLBs")
        if stats["unresolved"]:
            print("    Outside kit tables  " + ", ".join(stats["unresolved"]))
    print(f"ModularKits indexed rows                    : {rep['total_kit_rows']}")
    print(f"Unique city meshes (Meridian + Mos Karran)  : {rep['unique_city_meshes']}")
    print(f"Translucent-on-Nanite meshes BEFORE polish  : {rep['before_nanite_translucent_meshes']}")
    print(f"Translucent-on-Nanite conflicts AFTER policy: {rep['after_nanite_translucent_conflicts']}")
    print(f"Glass policy split                          : {rep['policy_counts']}")
    print(f"Opaque Nanite remap slot targets            : {rep['remap_slot_targets']}")
    print(
        f"Translucent-glass instances kept Nanite     : "
        f"{rep['translucent_instances_kept_nanite']}/{rep['translucent_instances_total']} "
        f"({rep['translucent_instances_kept_nanite_pct']:.2f}%)"
    )
    print(f"New Nanite-native opaque glazing MIs        : {rep['opaque_arch_glass_mi_count']}")
    print(f"Polished matte/warm-desert PBR MIs          : {rep['polished_pbr_mi_count']}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
        sys.exit(0)
    unittest.main()
