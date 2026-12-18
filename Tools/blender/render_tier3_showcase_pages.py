#!/usr/bin/env python3
"""Render paginated 4-view Tier-3 studio showcase contact sheets on AWS Blender 5.2.1.

Usage (AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/render_tier3_showcase_pages.py \
    --sync-out SourceAssets/generated/tier3_showcase -- --group wave1_and_4a
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
if str(LOC_KIT) not in sys.path:
    sys.path.insert(0, str(LOC_KIT))

import tier3_qa_gate as qa  # noqa: E402

GEN = PROJECT / "SourceAssets" / "generated"
OUT_DIR = GEN / "tier3_showcase"

SHOWCASE_PAGES: dict[str, list[tuple[str, list[Path]]]] = {
    "wave1a_arch": [
        (
            "wave1a_arch_p1_living_dining.jpg",
            [
                GEN / "arch_interior_furniture" / "arch_bunk_metal_tenement.glb",
                GEN / "arch_interior_furniture" / "arch_bookshelf_tall.glb",
                GEN / "arch_interior_furniture" / "arch_cafe_bistro_table.glb",
                GEN / "arch_interior_furniture" / "arch_dining_table_set.glb",
            ],
        ),
        (
            "wave1a_arch_p2_commercial_civic.jpg",
            [
                GEN / "arch_interior_furniture" / "arch_checkout_pos_counter.glb",
                GEN / "arch_interior_furniture" / "arch_retail_shelf_aisle.glb",
                GEN / "arch_interior_furniture" / "arch_server_rack_bay.glb",
                GEN / "arch_interior_furniture" / "arch_wall_terminal_screen.glb",
            ],
        ),
        (
            "wave1a_arch_p3_industrial_bath.jpg",
            [
                GEN / "arch_interior_furniture" / "arch_industrial_gantry_workbench.glb",
                GEN / "arch_interior_furniture" / "arch_stockroom_pallet_rack.glb",
                GEN / "arch_interior_furniture" / "arch_bath_shower_glass.glb",
                GEN / "arch_interior_furniture" / "arch_restroom_stall.glb",
            ],
        ),
        (
            "wave1a_arch_p4_kharis_exec.jpg",
            [
                GEN / "arch_interior_furniture" / "arch_kharis_low_table_cushions.glb",
                GEN / "arch_interior_furniture" / "arch_exec_desk_walnut.glb",
                GEN / "arch_interior_furniture" / "arch_wardrobe_closet.glb",
                GEN / "arch_interior_furniture" / "arch_bath_toilet_modern.glb",
            ],
        ),
    ],
    "wave1b_int": [
        (
            "wave1b_int_p1_frontier_heroes.jpg",
            [
                GEN / "loc_kit" / "micro_kit_frontier" / "mkf_padded_booth_table_4m.glb",
                GEN / "loc_kit" / "micro_kit_frontier" / "mkf_tool_workbench_4m.glb",
                GEN / "loc_kit" / "micro_kit_frontier" / "mkf_street_kiosk_counter_4m.glb",
                GEN / "loc_kit" / "micro_kit_frontier" / "mkf_crew_bunk_pod_4m.glb",
            ],
        ),
        (
            "wave1b_int_p2_civic_lounge.jpg",
            [
                GEN / "loc_kit" / "micro_kit_frontier" / "mkf_holo_bounty_jukebox.glb",
                GEN / "loc_kit" / "micro_kit_living_civic" / "mkl_lounge_sofa_curved.glb",
                GEN / "loc_kit" / "micro_kit_living_civic" / "mkl_holo_directory_kiosk.glb",
                GEN / "loc_kit" / "micro_kit_living_civic" / "mkl_vending_dispenser_unit.glb",
            ],
        ),
        (
            "wave1b_int_p3_work_and_consoles.jpg",
            [
                GEN / "loc_kit" / "micro_kit" / "mk_int_tactical_console.glb",
                GEN / "loc_kit" / "micro_kit" / "mk_int_wall_cabinet.glb",
                GEN / "loc_kit" / "micro_kit" / "mk_int_ergo_chair.glb",
                GEN / "loc_kit" / "micro_kit_living_civic" / "mkl_personal_workstation_desk.glb",
            ],
        ),
    ],
    "wave1b_ext_more": [
        (
            "wave1b_ext_p2_civic_high_society.jpg",
            [
                GEN / "loc_kit" / "micro_kit_urban_streetscape" / "mkst_neighborhood_holo_map_kiosk_3m.glb",
                GEN / "loc_kit" / "micro_kit_urban_streetscape" / "mkst_tall_civic_streetlamp_7m.glb",
                GEN / "loc_kit" / "micro_kit_high_society" / "mkhs_illuminated_arch_portal_4m.glb",
                GEN / "loc_kit" / "micro_kit_high_society" / "mkhs_brass_wayfinding_monolith_3m.glb",
            ],
        ),
        (
            "wave1b_ext_p3_underworld_and_balustrade.jpg",
            [
                GEN / "loc_kit" / "micro_kit_high_society" / "mkhs_curved_brass_glass_balustrade_4m.glb",
                GEN / "loc_kit" / "micro_kit_underworld_grunge" / "mku_worn_holo_menu_board_2m.glb",
                GEN / "loc_kit" / "micro_kit_underworld_grunge" / "mku_oil_drum_spill_cluster_2m.glb",
                GEN / "loc_kit" / "micro_kit_underworld_grunge" / "mku_metal_milk_crate_stack_1m.glb",
            ],
        ),
    ],
    "wave4a_more": [
        (
            "wave4a_p1_hangar_armory.jpg",
            [
                GEN / "loc_kit" / "micro_kit_hangar_armory" / "mkh_ammo_magazine_crate_bank.glb",
                GEN / "loc_kit" / "micro_kit_hangar_armory" / "mkh_mobile_power_apu_cart.glb",
                GEN / "loc_kit" / "micro_kit_hangar_armory" / "mkh_armor_workbench_station.glb",
                GEN / "loc_kit" / "micro_kit_hangar_armory" / "mkh_deployable_cover_barricade.glb",
            ],
        ),
        (
            "wave4a_p2_transit_systems.jpg",
            [
                GEN / "loc_kit" / "micro_kit_transit_systems" / "mktr_platform_bench_and_shelter_6m.glb",
                GEN / "loc_kit" / "micro_kit_transit_systems" / "mktr_ticket_holo_kiosk_2m.glb",
                GEN / "loc_kit" / "micro_kit_transit_systems" / "mktr_station_escalator_bank_8m.glb",
                GEN / "loc_kit" / "micro_kit_transit_systems" / "mktr_panoramic_turbolift_car_4m.glb",
            ],
        ),
        (
            "wave4a_p3_vertical_and_intercom.jpg",
            [
                GEN / "loc_kit" / "micro_kit_vertical_and_maritime" / "mkvm_armored_service_door_intercom_3m.glb",
                GEN / "loc_kit" / "micro_kit_vertical_and_maritime" / "mkvm_open_mezzanine_catwalk_6m.glb",
                GEN / "loc_kit" / "micro_kit_vertical_and_maritime" / "mkvm_enclosed_glass_skybridge_8m.glb",
                GEN / "loc_kit" / "micro_kit_vertical_and_maritime" / "mkvm_dock_shore_power_pedestal_2m.glb",
            ],
        ),
    ],
}


def _parse_args() -> argparse.Namespace:
    raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--groups", default="wave1a_arch,wave1b_int,wave1b_ext_more,wave4a_more")
    p.add_argument("--samples", type=int, default=24)
    return p.parse_args(raw)


def main() -> int:
    args = _parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    for g in groups:
        pages = SHOWCASE_PAGES.get(g, [])
        for fname, glbs in pages:
            existing = [p for p in glbs if p.exists()]
            if not existing:
                print(f"[Tier3Sheets] SKIP {fname} (no GLBs found)", flush=True)
                continue
            out_jpg = OUT_DIR / fname
            qa.render_contact_sheet(existing, out_jpg, samples=args.samples)
            print(f"[Tier3Sheets] Rendered {out_jpg.name} ({len(existing)} props)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
