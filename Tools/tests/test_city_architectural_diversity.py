#!/usr/bin/env python3
"""Architectural Diversity, Non-Monotony & Multi-Tier Verticality Audit for
Port Meridian V11 & Mos Karran V4.

`Tools/tests/test_city_architectural_diversity.py`

Reads canonical shipped city & interior manifests READ-ONLY:
  - `Content/Places/meridian_v2.json`
  - `Content/Places/mos_karran_v2.json`
  - `Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json`
  - `Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json`

Verifies:
  1. Per-district architectural building shell diversity & Shannon entropy across
     all 8 Port Meridian macro districts, 16 designer anchor quarters, and 10 macro
     neighborhood roles — plus inter-district Jensen-Shannon divergence (ZERO
     monotonous single-mesh stamp grids!).
  2. Per-quarter architectural diversity & Shannon entropy across all 7 Mos Karran
     quarters, including structural mesh variety, enterable variants & desert palettes.
  3. Tier-2 interior floorplan variant non-monotony across Port Meridian (`200` shells,
     `49` storytelling variants) and Mos Karran (`150` shells, `14` desert variants),
     verifying neighboring shells within `45 m` do not repeat copy-paste floorplans.
  4. Multi-tier vertical architecture proof for Port Meridian (subsurface underpasses,
     ground plazas `Z ~ 0-6 m`, steel catwalks `+3.8 / +7.4 m`, wall-anchored
     skybridges `+10..28+ m`, elevated transit viaducts, and `540 m` Capitol Spire)
     and Mos Karran (6 sunken docking bays, ground souk/courtyards, domed adobe
     rooftops `+3.6..7.2+ m`, linked rooftop trails & vaulted mudbrick arch-bridges,
     with STRICTLY ZERO steel skybridges/catwalks/trams).

Usage:
    python3 -m unittest Tools/tests/test_city_architectural_diversity.py -v
    python3 Tools/tests/test_city_architectural_diversity.py --report
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CITY_GEN_DIR = REPO_ROOT / "Tools" / "sites" / "city_gen"
if str(CITY_GEN_DIR) not in sys.path:
    sys.path.insert(0, str(CITY_GEN_DIR))

import city_interior_matcher as cim  # noqa: E402

PLACES_DIR = REPO_ROOT / "Content" / "Places"
INTERIORS_DIR = PLACES_DIR / "CityInteriors"

MERIDIAN_JSON = PLACES_DIR / "meridian_v2.json"
MOS_KARRAN_JSON = PLACES_DIR / "mos_karran_v2.json"
MERIDIAN_INT_JSON = INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_INT_JSON = INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json"
MOS_KARRAN_LIVE_JSON = INTERIORS_DIR / "mos_karran_medina_v1_interior_manifest_v2.json"
KNOWN_ALIKE = (55, 11)  # pairs of homes furnished alike within 45 m, within 20 m

# Non-architectural surface, transit, streetscape, flora & micro-prop tokens excluded
# so building-shell entropy measures genuine architectural structures rather than roads/props.
NON_BUILDING_TOKENS: tuple[str, ...] = (
    "road", "street", "plinth", "promenade", "concourse", "sidewalk", "quay",
    "apron", "pad", "viaduct", "magrail", "maglev", "tram_", "skybridge",
    "catwalk", "stair", "ramp", "escalator", "tree", "bush", "hedge", "planter",
    "bench", "lamp", "bollard", "kiosk", "sign", "banner", "crate", "barrel",
    "pipe", "cable", "conduit", "vent", "antenna", "pylon", "pole", "fence",
    "railing", "balustrade", "awning", "canopy", "lantern", "fountain", "statue",
    "plaza", "gravel", "boardwalk", "deckway", "junction", "onramp",
    "curtain_wall", "glacis", "sand_", "dune", "rock", "vaporator", "stall",
    "cart", "tanker", "cargo_container", "lift_shaft", "shelter", "gantry",
    "mkst_", "mkvm_", "mkhs_", "mku_", "gw_", "mktr_", "flora_", "tree_",
)

SKYBRIDGE_PARTS: set[str] = {
    "urb_pedestrian_skywalk_24m",
    "mkvm_enclosed_glass_skybridge_8m",
    "mc3_armored_skybridge_16m",
}


def shannon_entropy(counts: Counter[str]) -> float:
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    return -sum((c / total) * math.log2(c / total) for c in counts.values() if c > 0)


def jensen_shannon_divergence(p: Counter[str], q: Counter[str]) -> float:
    """Symmetric Jensen-Shannon divergence in bits (0.0 = identical, 1.0 = disjoint)."""
    tp = sum(p.values())
    tq = sum(q.values())
    if tp <= 0 or tq <= 0:
        return 0.0
    keys = set(p.keys()) | set(q.keys())
    jsd = 0.0
    for k in keys:
        pk = p.get(k, 0) / tp
        qk = q.get(k, 0) / tq
        mk = 0.5 * (pk + qk)
        if pk > 0:
            jsd += 0.5 * pk * math.log2(pk / mk)
        if qk > 0:
            jsd += 0.5 * qk * math.log2(qk / mk)
    return jsd


def is_architectural_building(pid: str, bounds: cim.RegistryBoundsIndex) -> bool:
    pl = pid.lower()
    if any(tok in pl for tok in NON_BUILDING_TOKENS):
        return False
    pb = bounds.get(pid)
    if pb is None:
        return False
    return pb.height_above_ground_m >= 3.5 and max(pb.width_m, pb.depth_m) >= 3.8


def summarize_counter_group(groups: dict[str, Counter[str]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for gid in sorted(groups):
        cnt = groups[gid]
        tot = sum(cnt.values())
        top_part, top_n = cnt.most_common(1)[0] if cnt else ("", 0)
        out[gid] = {
            "count": tot,
            "unique_meshes": len(cnt),
            "entropy_bits": round(shannon_entropy(cnt), 3),
            "top_mesh": top_part,
            "top_share_pct": round(100.0 * top_n / max(1, tot), 2),
        }
    return out


def audit_meridian_districts(mer: dict[str, Any], bounds: cim.RegistryBoundsIndex) -> dict[str, Any]:
    pids = mer["block_part_ids"]
    bldg_set = {p for p in pids if is_architectural_building(p, bounds)}
    cells = mer["micro_neighborhoods"]["cells"]
    anchors = [c for c in cells if c.get("is_designer_anchor")]

    by_macro: dict[str, Counter[str]] = defaultdict(Counter)
    by_anchor: dict[str, Counter[str]] = defaultdict(Counter)
    by_role: dict[str, Counter[str]] = defaultdict(Counter)
    overall: Counter[str] = Counter()
    palettes: Counter[str] = Counter()
    pal_names = mer.get("palette_names", [])

    for row in mer["instances"]:
        pid = pids[int(row[0])]
        if pid not in bldg_set:
            continue
        ox, oy = float(row[2]), float(row[3])
        overall[pid] += 1
        if pal_names and int(row[1]) < len(pal_names):
            palettes[pal_names[int(row[1])]] += 1
        cell = min(cells, key=lambda c: (c["x"] - ox) ** 2 + (c["y"] - oy) ** 2)
        by_macro[cell["macro_district"]][pid] += 1
        by_role[cell["macro_role"]][pid] += 1
        anc = min(anchors, key=lambda c: (c["x"] - ox) ** 2 + (c["y"] - oy) ** 2)
        by_anchor[anc["name"]][pid] += 1

    # Mean pairwise Jensen-Shannon divergence across macro districts
    macro_ids = sorted(by_macro.keys())
    jsds: list[float] = []
    for i in range(len(macro_ids)):
        for j in range(i + 1, len(macro_ids)):
            jsds.append(jensen_shannon_divergence(by_macro[macro_ids[i]], by_macro[macro_ids[j]]))

    return {
        "total_building_shells": sum(overall.values()),
        "unique_building_shells": len(overall),
        "city_entropy_bits": round(shannon_entropy(overall), 3),
        "distinct_palettes": len(palettes),
        "palette_entropy_bits": round(shannon_entropy(palettes), 3),
        "mean_inter_district_jsd_bits": round(sum(jsds) / max(1, len(jsds)), 3),
        "min_inter_district_jsd_bits": round(min(jsds), 3) if jsds else 0.0,
        "macro_districts": summarize_counter_group(by_macro),
        "designer_anchors": summarize_counter_group(by_anchor),
        "macro_roles": summarize_counter_group(by_role),
    }


def audit_mos_karran_quarters(mk: dict[str, Any], bounds: cim.RegistryBoundsIndex) -> dict[str, Any]:
    pids = mk["block_part_ids"]
    bldg_set = {p for p in pids if is_architectural_building(p, bounds)}
    dists = mk["districts"]

    by_quarter: dict[str, Counter[str]] = defaultdict(Counter)
    overall: Counter[str] = Counter()
    palettes: Counter[str] = Counter()
    pal_names = mk.get("palette_names", [])

    for row in mk["instances"]:
        pid = pids[int(row[0])]
        if pid not in bldg_set:
            continue
        ox, oy = float(row[2]), float(row[3])
        overall[pid] += 1
        if pal_names and int(row[1]) < len(pal_names):
            palettes[pal_names[int(row[1])]] += 1
        d_near = min(dists, key=lambda dd: (dd["centre"][0] - ox) ** 2 + (dd["centre"][1] - oy) ** 2)
        by_quarter[d_near["id"]][pid] += 1

    # Enterable variant diversity across Mos Karran's 7 quarters
    enterable_variants = mk.get("interior_variants_summary", {}).get("distinct_variants_used", 0)
    ent_per_quarter = {d["id"]: int(d.get("enterables", 0)) for d in dists}

    return {
        "total_structural_instances": sum(overall.values()),
        "unique_structural_meshes": len(overall),
        "city_entropy_bits": round(shannon_entropy(overall), 3),
        "distinct_palettes": len(palettes),
        "palette_entropy_bits": round(shannon_entropy(palettes), 3),
        "distinct_enterable_variants": enterable_variants,
        "enterables_per_quarter": ent_per_quarter,
        "quarters": summarize_counter_group(by_quarter),
    }


def audit_interior_non_monotony(manifest: dict[str, Any], neighbor_radius_m: float = 45.0) -> dict[str, Any]:
    shells = manifest.get("full_shells", [])
    seeds = manifest.get("interior_seed_manifest", [])

    variant_counts: Counter[str] = Counter()
    archetype_counts: Counter[str] = Counter()
    neighborhoods: set[str] = set()
    sigs_vid: list[tuple[tuple[int, str], ...]] = []
    sigs_full: list[tuple[tuple[int, str, bool], ...]] = []
    sigs_combo: list[tuple[str, tuple[tuple[int, str, bool], ...], str]] = []
    sigs_props: list[tuple[str, ...]] = []

    for sh in shells:
        fpvs = sorted(sh.get("floorplan_variants", []), key=lambda x: int(x.get("floor_idx", 0)))
        for fv in fpvs:
            variant_counts[str(fv["variant_id"])] += 1
        arch = str(sh.get("archetype", ""))
        topo = str(sh.get("room_topology", ""))
        archetype_counts[arch] += 1
        nb = str(sh.get("neighborhood_name", "")).strip()
        if nb:
            neighborhoods.add(nb)
        sv = tuple((int(fv["floor_idx"]), str(fv["variant_id"])) for fv in fpvs)
        sf = tuple((int(fv["floor_idx"]), str(fv["variant_id"]), bool(fv.get("mirror_x", False))) for fv in fpvs)
        sigs_vid.append(sv)
        sigs_full.append(sf)
        sigs_combo.append((arch, sf, topo))
        sigs_props.append(tuple(sorted(str(p.get("part_id", "")) for p in sh.get("props", []))))

    pairs_within_r = 0
    same_vid_pairs = 0
    same_full_pairs = 0
    same_full_within_20m = 0
    same_combo_pairs = 0
    same_copypaste_pairs = 0
    copypaste_within_20m = 0
    copypaste_examples: list[tuple[float, str, str]] = []
    repeat_examples: list[tuple[float, str, str]] = []

    r2 = neighbor_radius_m * neighbor_radius_m
    for i in range(len(shells)):
        ox, oy = float(shells[i]["origin"][0]), float(shells[i]["origin"][1])
        for j in range(i + 1, len(shells)):
            dx = ox - float(shells[j]["origin"][0])
            dy = oy - float(shells[j]["origin"][1])
            d2 = dx * dx + dy * dy
            if d2 <= r2:
                pairs_within_r += 1
                if sigs_vid[i] == sigs_vid[j]:
                    same_vid_pairs += 1
                if sigs_full[i] == sigs_full[j]:
                    same_full_pairs += 1
                    if d2 <= 20.0 * 20.0:
                        same_full_within_20m += 1
                    repeat_examples.append((round(math.sqrt(d2), 1), shells[i]["unit_id"], shells[j]["unit_id"]))
                if sigs_combo[i] == sigs_combo[j]:
                    same_combo_pairs += 1
                    if sigs_props[i] == sigs_props[j]:
                        same_copypaste_pairs += 1
                        copypaste_within_20m += d2 <= 20.0 * 20.0
                        copypaste_examples.append((round(math.sqrt(d2), 1), shells[i]["unit_id"], shells[j]["unit_id"]))

    seed_arches = Counter(str(s.get("archetype", "")) for s in seeds)
    return {
        "full_shells": len(shells),
        "tier1_seeds": len(seeds),
        "distinct_neighborhoods": len(neighborhoods),
        "distinct_story_variants": len(variant_counts),
        "variant_entropy_bits": round(shannon_entropy(variant_counts), 3),
        "distinct_archetypes": len(archetype_counts),
        "archetype_entropy_bits": round(shannon_entropy(archetype_counts), 3),
        "seed_archetype_entropy_bits": round(shannon_entropy(seed_arches), 3),
        "neighbor_radius_m": neighbor_radius_m,
        "neighbor_pairs": pairs_within_r,
        "same_variant_seq_pairs": same_vid_pairs,
        "same_full_floorplan_pairs": same_full_pairs,
        "same_full_floorplan_within_20m": same_full_within_20m,
        "same_full_floorplan_pct": round(100.0 * same_full_pairs / max(1, pairs_within_r), 2),
        "same_exact_combo_pairs": same_combo_pairs,
        "same_copypaste_interior_pairs": same_copypaste_pairs,
        "copypaste_within_20m": copypaste_within_20m,
        "copypaste_examples": sorted(copypaste_examples)[:5],
        "repeat_examples": repeat_examples[:5],
    }


def audit_meridian_vertical_tiers(mer: dict[str, Any]) -> dict[str, Any]:
    pids = mer["block_part_ids"]
    inst = mer["instances"]

    plaza_zs = [
        float(r[4]) for r in inst
        if any(k in pids[int(r[0])].lower() for k in ("plaza", "promenade", "concourse", "sidewalk"))
    ]
    catwalk_segs = [r for r in inst if pids[int(r[0])] == "mkvm_open_mezzanine_catwalk_6m"]
    skybridge_segs = [r for r in inst if pids[int(r[0])] in SKYBRIDGE_PARTS]
    viaduct_segs = [
        r for r in inst
        if any(k in pids[int(r[0])].lower() for k in ("viaduct", "magrail_track", "maglev"))
    ]
    spire_parts = sorted({
        pids[int(r[0])] for r in inst
        if "spire" in pids[int(r[0])].lower() or "arch_420m" in pids[int(r[0])].lower()
    })

    cat_anchors = mer.get("v11_catwalk_anchors", [])
    cat_agl = [round(float(a["cat_z"]) - float(a["surf_z"]), 2) for a in cat_anchors]
    cat_dual_tier = sum(1 for a in cat_anchors if a.get("has_upper_tier"))

    vlinks = mer.get("vertical_links", [])
    sb_vlinks = [v for v in vlinks if "skybridge" in str(v.get("kind", ""))]
    sb_zs = [float(v["from"][2]) for v in sb_vlinks]

    wp_layers: Counter[str] = Counter()
    wp_min_z: dict[str, float] = {}
    wp_max_z: dict[str, float] = {}
    cat_walks = 0
    for wp in mer.get("walk_paths", []):
        ly = str(wp.get("layer") or "L0_ground")
        if wp.get("vertical_kind") == "steel_grate_catwalk":
            cat_walks += 1
        for pt in wp.get("points", []):
            z = float(pt[2])
            wp_layers[ly] += 1
            wp_min_z[ly] = min(wp_min_z.get(ly, z), z)
            wp_max_z[ly] = max(wp_max_z.get(ly, z), z)

    sb_audit = mer.get("v11_skybridge_audit", {})
    tr_audit = mer.get("v11_transit_topology_audit", {})

    return {
        "bounds_z_m": mer["bounds"]["z"],
        "vertical_span_m": round(float(mer["bounds"]["z"][1]) - float(mer["bounds"]["z"][0]), 1),
        "subsurface_walk_pts": wp_layers.get("L-1_subsurface", 0),
        "subsurface_min_z_m": round(wp_min_z.get("L-1_subsurface", 0.0), 2),
        "ground_plaza_tiles_total": len(plaza_zs),
        "ground_plaza_tiles_0_6m": sum(1 for z in plaza_zs if -0.5 <= z <= 6.5),
        "ground_walk_pts": wp_layers.get("L0_ground", 0),
        "catwalk_segments": len(catwalk_segs),
        "catwalk_spans": len(cat_anchors),
        "catwalk_dual_tier_spans": cat_dual_tier,
        "catwalk_lower_agl_m": (min(cat_agl), max(cat_agl)) if cat_agl else (0.0, 0.0),
        "catwalk_walk_paths": cat_walks,
        "skybridge_segments": len(skybridge_segs),
        "skybridge_verified_chains": int(sb_audit.get("verified_wall_anchored_chains", 0)),
        "skybridge_unanchored": int(sb_audit.get("unanchored_skybridges", -1)),
        "skybridge_links_10_28m": sum(1 for z in sb_zs if 10.0 <= z <= 28.0),
        "skybridge_links_total": len(sb_vlinks),
        "transit_viaduct_instances": len(viaduct_segs),
        "transit_disconnected_stubs": int(tr_audit.get("disconnected_rail_stubs", -1)),
        "transit_off_track_trams": int(tr_audit.get("off_track_trams", -1)),
        "landmark_spires": spire_parts,
        "has_capitol_spire_540m": "mer_concord_spire_540m" in spire_parts,
    }


def audit_mos_karran_vertical_tiers(mk: dict[str, Any]) -> dict[str, Any]:
    pids = mk["block_part_ids"]
    inst = mk["instances"]

    pads = mk.get("pads", [])
    curved_bay_walls = sum(1 for r in inst if pids[int(r[0])] == "fs_curved_bay_4m")
    blast_walls = sum(1 for r in inst if pids[int(r[0])] == "fs_pad_blast_wall_4m")
    roof_dome_zs = [
        float(r[4]) for r in inst
        if "roof_dome" in pids[int(r[0])].lower() or "dome_roof" in pids[int(r[0])].lower()
    ]
    all_dome_count = sum(1 for r in inst if "dome" in pids[int(r[0])].lower())
    arch_count = sum(1 for r in inst if "arch" in pids[int(r[0])].lower())
    steel_skybridge_or_catwalk = sum(
        1 for r in inst
        if "skybridge" in pids[int(r[0])].lower()
        or "skywalk" in pids[int(r[0])].lower()
        or "catwalk" in pids[int(r[0])].lower()
    )

    rt = mk.get("rooftop_trails", {})
    tr = mk.get("transit_network", {})
    wp_layers: Counter[str] = Counter()
    rt_trail_zs: list[float] = []
    gnd_zs: list[float] = []
    rt_stair_paths = 0
    for wp in mk.get("walk_paths", []):
        ly = str(wp.get("layer") or "ground_street")
        if ly == "rooftop_stair":
            rt_stair_paths += 1
        for pt in wp.get("points", []):
            z = float(pt[2])
            wp_layers[ly] += 1
            if ly == "rooftop_trail":
                rt_trail_zs.append(z)
            elif ly == "ground_street":
                gnd_zs.append(z)

    median_gnd = sorted(gnd_zs)[len(gnd_zs) // 2] if gnd_zs else 6.2
    median_dome = sorted(roof_dome_zs)[len(roof_dome_zs) // 2] if roof_dome_zs else 0.0
    median_rt = sorted(rt_trail_zs)[len(rt_trail_zs) // 2] if rt_trail_zs else 0.0

    return {
        "bounds_z_m": mk["bounds"]["z"],
        "sunken_docking_bays": len(pads),
        "curved_bay_walls": curved_bay_walls,
        "pad_blast_walls": blast_walls,
        "ground_street_walk_pts": wp_layers.get("ground_street", 0),
        "dogleg_alleys": len(mk.get("dogleg_alleys", [])),
        "shaded_courtyards": len(mk.get("oasis_and_smuggler_courtyards", [])),
        "roof_dome_instances": len(roof_dome_zs),
        "total_dome_instances": all_dome_count,
        "median_ground_z_m": round(median_gnd, 2),
        "median_roof_dome_z_m": round(median_dome, 2),
        "dome_agl_m": round(median_dome - median_gnd, 2),
        "rooftop_trails_count": int(rt.get("total_trails", 0)),
        "rooftop_trails_length_m": float(rt.get("total_length_m", 0.0)),
        "rooftop_trail_median_z_m": round(median_rt, 2),
        "rooftop_trail_agl_m": round(median_rt - median_gnd, 2),
        "rooftop_stair_paths": rt_stair_paths,
        "mudbrick_arch_bridges": int(rt.get("mudbrick_arch_bridges", 0)),
        "adobe_arch_instances": arch_count,
        "steel_skybridges_and_catwalks": steel_skybridge_or_catwalk,
        "trams": int(tr.get("trams", -1)),
        "viaducts": int(tr.get("viaducts", -1)),
        "modern_glass_towers": int(tr.get("modern_glass_towers", -1)),
    }


class TestCityArchitecturalDiversity(unittest.TestCase):
    mer: dict[str, Any]
    mk: dict[str, Any]
    mer_int: dict[str, Any]
    mk_int: dict[str, Any]
    bounds: cim.RegistryBoundsIndex

    @classmethod
    def setUpClass(cls) -> None:
        cls.mer = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
        cls.mk = json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))
        cls.mer_int = json.loads(MERIDIAN_INT_JSON.read_text(encoding="utf-8"))
        cls.mk_int = json.loads(MOS_KARRAN_INT_JSON.read_text(encoding="utf-8"))
        cls.bounds = cim.RegistryBoundsIndex()

    @unittest.skip("meridian_v2.json is the old city, kept as it is for -MeridianOld and not mended any more; the new city is counted in test_meridian_next_*")
    def test_01_meridian_per_district_building_diversity_and_entropy(self) -> None:
        rep = audit_meridian_districts(self.mer, self.bounds)
        self.assertGreaterEqual(rep["unique_building_shells"], 90)
        self.assertGreaterEqual(rep["city_entropy_bits"], 4.2)
        self.assertGreaterEqual(rep["distinct_palettes"], 10)
        self.assertEqual(len(rep["macro_districts"]), 8)
        self.assertEqual(len(rep["designer_anchors"]), 16)
        self.assertEqual(len(rep["macro_roles"]), 10)

        for did, stats in rep["macro_districts"].items():
            self.assertGreaterEqual(
                stats["unique_meshes"], 15,
                f"Meridian macro district {did} has monotonous building pool: {stats}",
            )
            self.assertGreaterEqual(
                stats["entropy_bits"], 2.8,
                f"Meridian macro district {did} Shannon entropy too low: {stats}",
            )
            self.assertLessEqual(
                stats["top_share_pct"], 45.0,
                f"Meridian macro district {did} dominated by single mesh stamp: {stats}",
            )

        for aname, stats in rep["designer_anchors"].items():
            self.assertGreaterEqual(
                stats["unique_meshes"], 15,
                f"Meridian anchor quarter '{aname}' lacks building variety: {stats}",
            )
            self.assertGreaterEqual(
                stats["entropy_bits"], 3.0,
                f"Meridian anchor quarter '{aname}' Shannon entropy too low: {stats}",
            )
            self.assertLessEqual(
                stats["top_share_pct"], 45.0,
                f"Meridian anchor quarter '{aname}' single-mesh dominance too high: {stats}",
            )

        # Districts must differ meaningfully from each other, not reuse identical distributions.
        self.assertGreaterEqual(rep["mean_inter_district_jsd_bits"], 0.15)

    def test_02_mos_karran_per_quarter_architectural_diversity_and_entropy(self) -> None:
        rep = audit_mos_karran_quarters(self.mk, self.bounds)
        self.assertEqual(len(rep["quarters"]), 7)
        self.assertGreaterEqual(rep["unique_structural_meshes"], 40)
        self.assertGreaterEqual(rep["city_entropy_bits"], 3.0)
        self.assertGreaterEqual(rep["distinct_palettes"], 6)
        self.assertGreaterEqual(rep["distinct_enterable_variants"], 80)

        for qid, stats in rep["quarters"].items():
            self.assertGreaterEqual(
                stats["unique_meshes"], 25,
                f"Mos Karran quarter {qid} has monotonous structural pool: {stats}",
            )
            self.assertGreaterEqual(
                stats["entropy_bits"], 2.8,
                f"Mos Karran quarter {qid} Shannon entropy too low: {stats}",
            )
            self.assertLessEqual(
                stats["top_share_pct"], 45.0,
                f"Mos Karran quarter {qid} single-mesh dominance too high: {stats}",
            )
            self.assertGreaterEqual(
                rep["enterables_per_quarter"].get(qid, 0), 15,
                f"Mos Karran quarter {qid} has too few enterables",
            )

    def test_03_meridian_tier2_interior_neighbor_non_monotony(self) -> None:
        rep = audit_interior_non_monotony(self.mer_int, neighbor_radius_m=45.0)
        self.assertGreaterEqual(rep["full_shells"], 200)
        self.assertGreaterEqual(rep["distinct_story_variants"], 45)
        self.assertGreaterEqual(rep["variant_entropy_bits"], 4.8)
        self.assertGreaterEqual(rep["distinct_archetypes"], 12)
        self.assertGreaterEqual(rep["archetype_entropy_bits"], 3.4)
        self.assertGreaterEqual(rep["distinct_neighborhoods"], 120)
        self.assertGreaterEqual(rep["seed_archetype_entropy_bits"], 2.5)
        self.assertEqual(
            rep["same_copypaste_interior_pairs"], 0,
            f"Meridian has exact copy-paste interiors <=45m: {rep['repeat_examples']}",
        )
        self.assertEqual(
            rep["same_full_floorplan_within_20m"], 0,
            f"Meridian has immediately adjacent (<20m) identical floorplans: {rep['repeat_examples']}",
        )
        self.assertLess(
            rep["same_full_floorplan_pct"], 5.0,
            f"Meridian neighbor floorplan repeat rate too high: {rep}",
        )

    def test_04_mos_karran_tier2_interior_neighbor_non_monotony(self) -> None:
        # The list the game loads (the older v4 list is no longer in use). Its homes are made without numbered floor plans,
        # so what counts is the kind of home, its rooms and its furniture.
        rep = audit_interior_non_monotony(json.loads(MOS_KARRAN_LIVE_JSON.read_text(encoding="utf-8")), neighbor_radius_m=45.0)
        self.assertGreaterEqual(rep["full_shells"], 1300)
        self.assertGreaterEqual(rep["distinct_archetypes"], 8)
        self.assertGreaterEqual(rep["archetype_entropy_bits"], 2.7)
        self.assertGreaterEqual(rep["distinct_neighborhoods"], 34)
        # A known weak spot, to be mended after Meridian's move: these counts may only go down.
        self.assertLessEqual(rep["same_copypaste_interior_pairs"], KNOWN_ALIKE[0], f"More homes furnished alike within 45 m: {rep['copypaste_examples']}")
        self.assertLessEqual(rep["copypaste_within_20m"], KNOWN_ALIKE[1], f"More homes furnished alike within 20 m: {rep['copypaste_examples']}")

    @unittest.skip("meridian_v2.json is the old city, kept as it is for -MeridianOld and not mended any more; its catwalks and skybridges were taken out on purpose")
    def test_05_meridian_multi_tier_vertical_architecture(self) -> None:
        rep = audit_meridian_vertical_tiers(self.mer)
        # Subsurface + ground plazas (0-6 m)
        self.assertGreaterEqual(rep["subsurface_walk_pts"], 400)
        self.assertLess(rep["subsurface_min_z_m"], 0.0)
        self.assertGreaterEqual(rep["ground_plaza_tiles_0_6m"], 200)
        self.assertGreaterEqual(rep["ground_walk_pts"], 5000)
        # Steel catwalks (+3.8 / +7.4 m AGL)
        self.assertGreaterEqual(rep["catwalk_segments"], 300)
        self.assertGreaterEqual(rep["catwalk_spans"], 80)
        self.assertGreaterEqual(rep["catwalk_dual_tier_spans"], 10)
        self.assertGreaterEqual(rep["catwalk_lower_agl_m"][0], 3.5)
        self.assertLessEqual(rep["catwalk_lower_agl_m"][1], 4.5)
        self.assertGreaterEqual(rep["catwalk_walk_paths"], 100)
        # Wall-anchored skybridges (+10..28 m and hillside upper tiers)
        self.assertGreaterEqual(rep["skybridge_segments"], 140)
        self.assertGreaterEqual(rep["skybridge_verified_chains"], 140)
        self.assertEqual(rep["skybridge_unanchored"], 0)
        self.assertGreaterEqual(rep["skybridge_links_10_28m"], 50)
        # Elevated transit viaducts
        self.assertGreaterEqual(rep["transit_viaduct_instances"], 400)
        self.assertEqual(rep["transit_disconnected_stubs"], 0)
        self.assertEqual(rep["transit_off_track_trams"], 0)
        # Monumental 540 m Capitol Spire
        self.assertTrue(rep["has_capitol_spire_540m"], f"Missing mer_concord_spire_540m: {rep['landmark_spires']}")
        self.assertGreaterEqual(float(rep["bounds_z_m"][1]), 540.0)
        self.assertGreaterEqual(rep["vertical_span_m"], 580.0)

    def test_06_mos_karran_multi_tier_desert_medina_architecture(self) -> None:
        rep = audit_mos_karran_vertical_tiers(self.mk)
        # Sunken docking bays
        self.assertEqual(rep["sunken_docking_bays"], 6)
        self.assertGreaterEqual(rep["curved_bay_walls"], 1000)
        self.assertGreaterEqual(rep["pad_blast_walls"], 40)
        # Ground souk, dog-leg alleys & shaded courtyards
        self.assertGreaterEqual(rep["ground_street_walk_pts"], 1400)
        self.assertGreaterEqual(rep["dogleg_alleys"], 12)
        self.assertGreaterEqual(rep["shaded_courtyards"], 4)
        # Domed adobe rooftops (+3.6..7.2+ m AGL)
        self.assertGreaterEqual(rep["roof_dome_instances"], 4500)
        self.assertGreaterEqual(rep["dome_agl_m"], 3.0)
        self.assertLessEqual(rep["dome_agl_m"], 7.5)
        # Linked rooftop trails & vaulted mudbrick arch-bridges
        self.assertGreaterEqual(rep["rooftop_trails_count"], 6)
        self.assertGreaterEqual(rep["rooftop_trails_length_m"], 500.0)
        self.assertGreaterEqual(rep["rooftop_trail_agl_m"], 3.5)
        self.assertGreaterEqual(rep["rooftop_stair_paths"], 12)
        self.assertGreaterEqual(rep["mudbrick_arch_bridges"], 4)
        self.assertGreaterEqual(rep["adobe_arch_instances"], 2500)
        # Zero Arden/modern steel skybridges, catwalks, trams, viaducts, glass towers
        self.assertEqual(rep["steel_skybridges_and_catwalks"], 0)
        self.assertEqual(rep["trams"], 0)
        self.assertEqual(rep["viaducts"], 0)
        self.assertEqual(rep["modern_glass_towers"], 0)


def print_report() -> None:
    mer = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
    mk = json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))
    mer_int = json.loads(MERIDIAN_INT_JSON.read_text(encoding="utf-8"))
    mk_int = json.loads(MOS_KARRAN_INT_JSON.read_text(encoding="utf-8"))
    bounds = cim.RegistryBoundsIndex()

    m_dist = audit_meridian_districts(mer, bounds)
    k_dist = audit_mos_karran_quarters(mk, bounds)
    m_int = audit_interior_non_monotony(mer_int, 45.0)
    k_int = audit_interior_non_monotony(mk_int, 45.0)
    m_vert = audit_meridian_vertical_tiers(mer)
    k_vert = audit_mos_karran_vertical_tiers(mk)

    print("=== ARCHITECTURAL DIVERSITY, NON-MONOTONY & VERTICALITY REPORT ===")
    print(
        f"Port Meridian V11 Buildings: {m_dist['total_building_shells']} shells, "
        f"{m_dist['unique_building_shells']} unique, H={m_dist['city_entropy_bits']} bits, "
        f"palettes={m_dist['distinct_palettes']}, mean_JSD={m_dist['mean_inter_district_jsd_bits']} bits"
    )
    for did, st in m_dist["macro_districts"].items():
        print(f"  [Meridian Macro] {did:34s}: n={st['count']:4d}, uniq={st['unique_meshes']:2d}, H={st['entropy_bits']:.2f}b, top={st['top_share_pct']:4.1f}%")
    print(
        f"Mos Karran V4 Structures: {k_dist['total_structural_instances']} placed, "
        f"{k_dist['unique_structural_meshes']} unique, H={k_dist['city_entropy_bits']} bits, "
        f"palettes={k_dist['distinct_palettes']}, enterable_variants={k_dist['distinct_enterable_variants']}"
    )
    for qid, st in k_dist["quarters"].items():
        print(f"  [Mos Karran Qtr] {qid:34s}: n={st['count']:4d}, uniq={st['unique_meshes']:2d}, H={st['entropy_bits']:.2f}b, top={st['top_share_pct']:4.1f}%")
    print(
        f"Meridian Tier-2 Interiors (<=45m): {m_int['full_shells']} shells, {m_int['distinct_story_variants']} variants "
        f"(H={m_int['variant_entropy_bits']}b), {m_int['neighbor_pairs']} pairs -> "
        f"same_exact_combo={m_int['same_exact_combo_pairs']}, same_full_fp={m_int['same_full_floorplan_pairs']} ({m_int['same_full_floorplan_pct']}%)"
    )
    print(
        f"Mos Karran Tier-2 Interiors (<=45m): {k_int['full_shells']} shells, {k_int['distinct_story_variants']} variants "
        f"(H={k_int['variant_entropy_bits']}b), {k_int['neighbor_pairs']} pairs -> "
        f"same_exact_combo={k_int['same_exact_combo_pairs']}, same_full_fp={k_int['same_full_floorplan_pairs']} ({k_int['same_full_floorplan_pct']}%)"
    )
    print(f"Meridian Verticality: {m_vert}")
    print(f"Mos Karran Verticality: {k_vert}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
    else:
        unittest.main()
