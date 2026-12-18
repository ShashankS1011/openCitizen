#!/usr/bin/env python3
"""Generate a Phase A & Phase B Markdown visual-QA gallery scorecard for live UE 5.8 & Blender proof sheets.

Automatically indexes:
  1. All 11 live UE 5.8 Vulkan SM6 showcase suites in --shots-dir:
       - city_int        (Live UE 5.8 City Interiors)
       - meridian        (Port Meridian V11 Live UE 5.8)
       - mos_karran      (Mos Karran V4 Live UE 5.8)
       - arden           (Arden Outpost Archetypes Live UE 5.8)
       - kharis_outposts (Kharis Flagship Outposts Live UE 5.8)
       - fleet           (V7 Star-Citizen Fleet Lineup Live UE 5.8)
       - ship_int        (V7 Ship Cockpits & Interiors Live UE 5.8)
       - diegetic_ui     (Star-Citizen Diegetic Screens & 8 MFDs Live UE 5.8)
       - lighting        (Track L1 Day + Dusk/Night Lighting Audit Live UE 5.8)
       - npc_living      (Phase B Living MetaHuman NPCs & Smart Objects Live UE 5.8)
       - world_life      (World-Wide MetaHumans, Interiors & AI Ship Traffic Live UE 5.8)
       - combat          (Phase B VS2 Combat, Tactical Cover & CQC Live UE 5.8)
     plus optional --json-dir telemetry JSONs from compose_live_ue_sheets.py.
  2. Locked Blender Cycles proof contact sheets:
       - SourceAssets/generated/city_interiors_v2/kharis_int_v2_variants_4up.jpg
       - SourceAssets/generated/cities/arden_meridian/mer_v11_sheet_catwalks_4up.jpg
       - SourceAssets/generated/cities/kharis_mos_karran/mk_v4_sheet_alleys_4up.jpg
     plus the full archive of mer_v11_sheet_*.jpg, mk_v4_sheet_*.jpg, and city_interiors_v2 sheets.

Outputs a GitHub-flavored Markdown visual QA scorecard (stdout and/or --out <path>) with:
  - Per-suite visual QA scorecard table (mean luma, contrast std, dynamic range p05-p95,
    pass/flag status, clickable file:// links to latest contact sheet(s)).
  - Per-suite detailed breakdown linking latest contact sheet(s) & every individual 1280x720 JPEG.
  - Locked Blender proof contact sheets & archive scorecard.
  - Consolidated Flagged QA Items checklist.

Usage:
    /opt/homebrew/bin/python3 Tools/unreal/generate_showcase_gallery_md.py
    /opt/homebrew/bin/python3 Tools/unreal/generate_showcase_gallery_md.py --out /tmp/gallery.md
    /opt/homebrew/bin/python3 Tools/unreal/generate_showcase_gallery_md.py \
        --shots-dir /tmp/test_sheets_check --pass-filter p3 --out /tmp/gallery.md
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover
    sys.stderr.write(
        "ERROR: Pillow (PIL) is required. Run with /opt/homebrew/bin/python3 "
        f"(import failed: {exc}).\n"
    )
    sys.exit(2)


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SHOTS_DIR = REPO_ROOT / "Saved" / "Review" / "shots"

DEFAULT_MAX_KB = 480.0
LUMA_DARK_THRESH = 18.0
LUMA_BLOWN_THRESH = 235.0
LUMA_FLAT_STD_THRESH = 14.0
EXPECTED_INDIV_DIMS = (1280, 720)


@dataclass(frozen=True)
class SuiteSpec:
    key: str
    title: str
    shot_prefixes: Tuple[str, ...]
    sheet_prefixes: Tuple[str, ...]


# Canonical order of Live UE 5.8 Phase A & Phase B showcase suites (synced with compose_live_ue_sheets.py).
LIVE_SUITES: Tuple[SuiteSpec, ...] = (
    SuiteSpec(
        key="city_int",
        title="Live UE 5.8 City Interiors",
        shot_prefixes=("city_int_live_", "ue_city_int_", "city_int_"),
        sheet_prefixes=("city_int_sheet", "city_int_live_sheet", "ue_city_int_"),
    ),
    SuiteSpec(
        key="meridian",
        title="Port Meridian V11 Live UE 5.8",
        shot_prefixes=("meridian_live_", "ue_meridian_live_", "meridian_"),
        sheet_prefixes=("meridian_sheet", "meridian_live_sheet", "ue_meridian_live_"),
    ),
    SuiteSpec(
        key="mos_karran",
        title="Mos Karran V4 Live UE 5.8",
        shot_prefixes=("mos_karran_live_", "ue_mos_karran_live_", "mos_karran_"),
        sheet_prefixes=("mos_karran_sheet", "mos_karran_live_sheet", "ue_mos_karran_live_"),
    ),
    SuiteSpec(
        key="arden",
        title="Arden Outpost Archetypes Live UE 5.8",
        shot_prefixes=("arden_live_", "ue_arden_live_", "aws_arden_sm6_", "arden_"),
        sheet_prefixes=("arden_sheet", "arden_live_sheet", "ue_arden_live_", "arden_outpost_sheet"),
    ),
    SuiteSpec(
        key="kharis_outposts",
        title="Kharis Flagship Outposts Live UE 5.8",
        shot_prefixes=("kharis_outpost_live_", "ue_kharis_outpost_live_", "kharis_outposts_", "kharis_outpost_"),
        sheet_prefixes=(
            "kharis_outposts_sheet",
            "kharis_outpost_sheet",
            "kharis_outpost_live_sheet",
            "ue_kharis_outpost_",
        ),
    ),
    SuiteSpec(
        key="fleet",
        title="V7 Star-Citizen Fleet Lineup Live UE 5.8",
        shot_prefixes=("v6_fleet_", "v7_fleet_", "ue_v7_fleet_", "fleet_"),
        sheet_prefixes=("fleet_sheet", "v6_fleet_sheet", "v7_fleet_sheet", "ue_v7_fleet_"),
    ),
    SuiteSpec(
        key="ship_int",
        title="V7 Ship Cockpits & Interiors Live UE 5.8",
        shot_prefixes=("ship_int_live_", "ue_ship_int_live_", "ue_v7_ship_int_", "ship_int_"),
        sheet_prefixes=("ship_int_sheet", "ship_int_live_sheet", "v7_ship_int_sheet", "ue_ship_int_"),
    ),
    SuiteSpec(
        key="diegetic_ui",
        title="Star-Citizen Diegetic Screens & 8 MFDs Live UE 5.8",
        shot_prefixes=("diegetic_ui_live_", "ue_diegetic_ui_live_", "diegetic_ui_"),
        sheet_prefixes=("diegetic_ui_sheet", "diegetic_ui_live_sheet", "ue_diegetic_ui_"),
    ),
    SuiteSpec(
        key="lighting",
        title="Track L1 Day + Dusk/Night Lighting Audit Live UE 5.8",
        shot_prefixes=("lighting_live_", "ue_lighting_live_", "lighting_"),
        sheet_prefixes=("lighting_sheet", "lighting_live_sheet", "ue_lighting_"),
    ),
    SuiteSpec(
        key="npc_living",
        title="Phase B Living MetaHuman NPCs & Smart Objects Live UE 5.8",
        shot_prefixes=("npc_living_live_", "ue_npc_living_live_", "npc_living_"),
        sheet_prefixes=("npc_living_sheet", "npc_living_live_sheet", "ue_npc_living_"),
    ),
    SuiteSpec(
        key="world_life",
        title="World-Wide MetaHumans, Interiors & AI Ship Traffic Live UE 5.8",
        shot_prefixes=("world_life_live_", "ue_world_life_live_", "world_life_"),
        sheet_prefixes=("world_life_sheet", "world_life_live_sheet", "ue_world_life_"),
    ),
    SuiteSpec(
        key="combat",
        title="Phase B VS2 Combat, Tactical Cover & CQC Live UE 5.8",
        shot_prefixes=("combat_live_", "ue_combat_live_", "combat_"),
        sheet_prefixes=("combat_sheet", "combat_live_sheet", "ue_combat_"),
    ),
    SuiteSpec(
        key="ship_systems",
        title="Track S-FULL Articulated V7 Ship Systems & Crew Live UE 5.8",
        shot_prefixes=("ship_sys_live_", "ue_ship_sys_live_", "ship_sys_"),
        sheet_prefixes=("ship_systems_sheet", "ship_sys_sheet", "ship_sys_live_sheet", "ue_ship_sys_"),
    ),
    SuiteSpec(
        key="space_ops",
        title="Spaceflight, Orbital Stations & V7 Fleet Combat Live UE 5.8",
        shot_prefixes=("space_ops_live_", "ue_space_ops_live_", "space_ops_"),
        sheet_prefixes=("space_ops_sheet", "space_ops_live_sheet", "ue_space_ops_"),
    ),
)

SUITE_BY_KEY: Dict[str, SuiteSpec] = {s.key: s for s in LIVE_SUITES}

# Human-readable captions synced with Tools/unreal/compose_live_ue_sheets.py.
KNOWN_CAPTIONS: Dict[str, str] = {
    # City interior showcase
    "city_int_live_1": "1. Luxury Tower 1F Lobby",
    "city_int_live_2": "2. Luxury Tower 2F Glass Conference",
    "city_int_live_3": "3. Underworld Tenement 1F Backroom",
    "city_int_live_4": "4. Underworld 2F Sleeper Unit",
    # Port Meridian live showcase
    "meridian_live_1": "1. Grand Boulevard Plaza (+2m)",
    "meridian_live_2": "2. Industrial Alley Catwalks",
    "meridian_live_3": "3. Streamed Tier-2 Lobby Interior",
    "meridian_live_4": "4. Elevated 3/4 City Overview",
    # Mos Karran live showcase
    "mos_karran_live_1": "1. Shaded Souk Lane (+1.7m)",
    "mos_karran_live_2": "2. Rooftop Adobe Terrace Trail",
    "mos_karran_live_3": "3. Streamed Domed Cantina Interior",
    "mos_karran_live_4": "4. Elevated 3/4 Medina & Dunes",
    # Kharis outposts showcase
    "kharis_outpost_live_1": "1. Citadel Red-Bastion Aerial 3/4",
    "kharis_outpost_live_2": "2. Red-Bastion Hangar & War-Room",
    "kharis_outpost_live_3": "3. Red-Slag 864m2 Smelter Hall",
    "kharis_outpost_live_4": "4. Sirocco Arch Adobe Courtyard",
    # V7 ship interior & cockpit showcase
    "ship_int_live_1": "1. Wyvern V7 Pilot Cockpit POV",
    "ship_int_live_2": "2. Sovereign V7 Bridge Pilot POV",
    "ship_int_live_3": "3. Halcyon V7 Quarters & Engine",
    "ship_int_live_4": "4. Bastion V7 Deck B Mess & Lobby",
    "ship_int_live_5": "5. Foundry V7 Ore Engineering Hall",
    "ship_int_live_6": "6. Sovereign V7 Mess & Naval Spine",
    # Diegetic screen UI & 8 interactive cockpit MFDs showcase
    "diegetic_ui_live_1": "1. Cockpit MFDs: Power Triangle & Shields",
    "diegetic_ui_live_2": "2. Cockpit MFDs: Weapons & Cryo-Heat",
    "diegetic_ui_live_3": "3. Cockpit MFDs: Self-Status & Nav Jump",
    "diegetic_ui_live_4": "4. World Panels: 8F Elevator & Airlock B2",
    "diegetic_ui_live_5": "5. World Panels: Pad Alpha & Engineering",
    "diegetic_ui_live_6": "6. Trade Kiosk Menu & Unpowered Blackout",
    # Track L1 Day + Dusk/Night lighting showcase
    "lighting_live_1": "1. Meridian Plaza (Day +28 deg)",
    "lighting_live_2": "2. Meridian Catwalk Alley (Dusk -3.5 deg)",
    "lighting_live_3": "3. Meridian Luxury Interior (EV 8.8)",
    "lighting_live_4": "4. Meridian Underworld Interior (EV 8.8)",
    "lighting_live_5": "5. Mos Karran Souk Lanterns (Dusk -4 deg)",
    "lighting_live_6": "6. Mos Karran Adobe Interior (EV 8.8)",
    "lighting_live_7": "7. Arden Deep Outpost / Mine (Dusk -6 deg)",
    "lighting_live_8": "8. V7 Ship Night Nav & 180m Searchlight",
    # Phase B Vertical Slice 1 living MetaHuman NPC & Smart-Object showcase
    "npc_living_live_1": "1. Meridian Plaza: Motion-Match & Cheerful/Neutral",
    "npc_living_live_2": "2. Meridian Catwalk: Planet-Up FBIK Foot-Lock",
    "npc_living_live_3": "3. Meridian Diner: Booth & Bar Stool Hand IK",
    "npc_living_live_4": "4. Meridian Intercom: Wall Button Right-Hand IK",
    "npc_living_live_5": "5. Meridian Docks: Two-Hand Crate Carry Gait",
    "npc_living_live_6": "6. Mos Karran Cantina: Cushions Defensive/Angry",
    "npc_living_live_7": "7. Arden Outpost: Workbench Repair (Zero Crouch)",
    "npc_living_live_8": "8. Wyvern V7: Pilot & Eng Crew (0% MFD Occl)",
    "world_life_1": "1. Meridian Civic Plaza & Naval Officer",
    "world_life_2": "2. Meridian Underworld & Smuggler Crew",
    "world_life_3": "3. Meridian Enterable Diner Interior",
    "world_life_4": "4. Mos Karran Desert Bazaar Crowd",
    "world_life_5": "5. Mos Karran Cantina Interior",
    "world_life_6": "6. Arden Outpost Guards & Mechanic",
    "world_life_7": "7. V7 Wyvern Live Cockpit & Crew",
    "world_life_8": "8. Live Moving AI Ship Traffic (Meridian)",
    # Phase B Vertical Slice 2 combat, tactical cover, crate-carry & CQC showcase
    "combat_live_1": "1. Rifle Low-Ready Patrol (Meridian)",
    "combat_live_2": "2. Rifle ADS 8-Way Strafe & Recoil",
    "combat_live_3": "3. Pistol Ready & Weaver ADS (Kharis)",
    "combat_live_4": "4. Two-Handed Cargo Crate Carry",
    "combat_live_5": "5. Low Tactical Cover Pop-Up Fire",
    "combat_live_6": "6. High Cover Corner Shoulder Peek",
    "combat_live_7": "7. Hand-to-Hand CQC Cantina Brawl",
    "combat_live_8": "8. V7 Ship Bulkhead & Turret Combat",
    # Track S-FULL Articulated V7 ship systems, ramps, turrets, SharedDoors & crew showcase
    "ship_sys_live_1": "1. Wyvern V7 Ramp Deployed & Crew Boarding",
    "ship_sys_live_2": "2. Shrike V7 Open Canopy, Ladder & S1 Bay",
    "ship_sys_live_3": "3. Halcyon V7 Slewed Turrets & Stern Ramp",
    "ship_sys_live_4": "4. Bastion V7 Open Hangar & 6 Barbettes",
    "ship_sys_live_5": "5. Foundry V7 Articulated Ramp & CIWS",
    "ship_sys_live_6": "6. V7 Sliding SharedDoors & Glass Viewports",
    "ship_sys_live_7": "7. Night Ops Floods, Beams & Nav Strobes",
    "ship_sys_live_8": "8. Live Crew at Cockpit MFDs & Stations",
    # Spaceflight, Orbital Planet Vistas, Stations, Warp & V7 Fleet Space Combat showcase
    "space_ops_live_1": "1. Low Orbit Arden: Wyvern V7 Cruise",
    "space_ops_live_2": "2. Highport Orbital Station Approach",
    "space_ops_live_3": "3. Anchorage Deep-Space Refinery & Halcyon",
    "space_ops_live_4": "4. Orbital Cockpit Combat HUD & Live MFDs",
    "space_ops_live_5": "5. V7 Dogfight: Halcyon & Shrike vs Raiders",
    "space_ops_live_6": "6. Bastion 156m Carrier Orbital Broadside",
    "space_ops_live_7": "7. Hyperspace Jump Warp Star-Streak Tunnel",
    "space_ops_live_8": "8. Atmospheric Re-Entry Descent Over Arden",
}

# Locked Phase A hero Blender Cycles proof contact sheets (always indexed first in Section 3).
LOCKED_BLENDER_PROOFS: Tuple[Tuple[str, Path], ...] = (
    (
        "Kharis Interiors V2 Variants (Locked Proof)",
        REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v2" / "kharis_int_v2_variants_4up.jpg",
    ),
    (
        "Port Meridian V11 Catwalks (Locked Proof)",
        REPO_ROOT / "SourceAssets" / "generated" / "cities" / "arden_meridian" / "mer_v11_sheet_catwalks_4up.jpg",
    ),
    (
        "Mos Karran V4 Alleys & Souks (Locked Proof)",
        REPO_ROOT / "SourceAssets" / "generated" / "cities" / "kharis_mos_karran" / "mk_v4_sheet_alleys_4up.jpg",
    ),
)

BLENDER_PROOF_GLOBS: Tuple[Tuple[str, Path, Tuple[str, ...]], ...] = (
    (
        "Port Meridian V11",
        REPO_ROOT / "SourceAssets" / "generated" / "cities" / "arden_meridian",
        ("mer_v11_sheet_*.jpg",),
    ),
    (
        "Mos Karran V4",
        REPO_ROOT / "SourceAssets" / "generated" / "cities" / "kharis_mos_karran",
        ("mk_v4_sheet_*.jpg",),
    ),
    (
        "City & Outpost Interiors V2",
        REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v2",
        ("*_4up*.jpg", "*_sheet.jpg"),
    ),
)

SHEET_NAME_RE = re.compile(r"(?:^|_)(?:sheet|\d+up)(?:_|\.|$)", re.IGNORECASE)
PAGE_SUFFIX_RE = re.compile(r"_(?P<page>\d+)of(?P<total>\d+)$", re.IGNORECASE)
PASS_TOKEN_RE = re.compile(r"(?:^|_)(?P<tag>p\d+[a-z0-9]*|drytest|pass\d+)(?=_|$)", re.IGNORECASE)
PASS_NUM_RE = re.compile(r"^(?:p|pass)(\d+)", re.IGNORECASE)
LEADING_INDEX_RE = re.compile(r"^(\d+[a-z]?)[_\s]+(.+)$", re.IGNORECASE)


@dataclass
class ImageAudit:
    suite_key: str
    category: str
    caption: str
    path: Path
    is_sheet: bool
    pass_tag: str
    slot_key: str
    mtime: float
    width: int
    height: int
    size_kb: float
    mean_luma: float
    luma_std: float
    p05: int
    p50: int
    p95: int
    flags: List[str]
    telemetry_source: str  # "json" or "pillow"

    @property
    def dynamic_range(self) -> int:
        return max(0, self.p95 - self.p05)


def natural_sort_key(path: Path) -> List[object]:
    parts = re.split(r"(\d+)", path.name.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def extract_pass_and_clean_stem(stem: str) -> Tuple[str, str]:
    """Extract pass tag (trailing `_p3` or infix `_p2_`) and return (pass_tag, cleaned_stem)."""
    no_page = PAGE_SUFFIX_RE.sub("", stem)
    matches = list(PASS_TOKEN_RE.finditer(no_page))
    if not matches:
        return "", no_page
    # Prefer the rightmost pass token (handles both `ue_v7_fleet_p2_1_lineup` and `city_int_live_1_p3`).
    m = matches[-1]
    tag = m.group("tag").lower()
    before = no_page[: m.start()]
    after = no_page[m.end() :]
    if before and after and not after.startswith("_"):
        cleaned = f"{before}_{after}"
    else:
        cleaned = f"{before}{after}"
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return tag, cleaned


def pass_rank(pass_tag: str) -> Tuple[int, str]:
    """Numeric sort key for pass tags (e.g., p4 > p3 > p2 > p1 > untagged)."""
    if not pass_tag:
        return (0, "")
    m = PASS_NUM_RE.match(pass_tag)
    if m:
        return (int(m.group(1)), pass_tag.lower())
    return (1, pass_tag.lower())


def classify_live_suite(
    path: Path,
    is_sheet: bool,
    telemetry_rec: Optional[dict],
) -> str:
    """Resolve one of the 11 canonical live UE 5.8 suite keys, or 'other'."""
    if telemetry_rec is not None:
        suite_val = telemetry_rec.get("suite")
        if isinstance(suite_val, str) and suite_val in SUITE_BY_KEY:
            return suite_val

    lower = path.stem.lower()
    best_key = "other"
    best_len = -1

    for spec in LIVE_SUITES:
        prefixes = spec.sheet_prefixes if is_sheet else spec.shot_prefixes
        for pref in prefixes:
            if lower.startswith(pref) and len(pref) > best_len:
                best_key = spec.key
                best_len = len(pref)

    if best_key == "other":
        for spec in LIVE_SUITES:
            for pref in (*spec.sheet_prefixes, *spec.shot_prefixes):
                if lower.startswith(pref) and len(pref) > best_len:
                    best_key = spec.key
                    best_len = len(pref)

    return best_key


def compute_slot_key(clean_stem: str, suite_key: str) -> str:
    """Normalize shot stem within a suite so e.g. `ue_city_int_1` and `city_int_live_1` map to `1`."""
    low = clean_stem.lower()
    spec = SUITE_BY_KEY.get(suite_key)
    if spec is not None:
        for pref in sorted((*spec.shot_prefixes, *spec.sheet_prefixes), key=len, reverse=True):
            if low.startswith(pref):
                rem = low[len(pref) :].strip("_")
                return rem if rem else low
    return low


def friendly_caption(clean_stem: str, slot_key: str, suite_key: str, telemetry_rec: Optional[dict]) -> str:
    if telemetry_rec is not None:
        cap = telemetry_rec.get("caption")
        if isinstance(cap, str) and cap.strip():
            return cap.strip()

    if clean_stem in KNOWN_CAPTIONS:
        return KNOWN_CAPTIONS[clean_stem]

    # Map normalized slot_key back to canonical KNOWN_CAPTIONS (e.g. `ue_city_int_p2_1` -> `city_int_live_1`).
    canonical_live_key = f"{suite_key}_live_{slot_key}"
    if canonical_live_key in KNOWN_CAPTIONS:
        return KNOWN_CAPTIONS[canonical_live_key]
    if suite_key == "kharis_outposts":
        kh_key = f"kharis_outpost_live_{slot_key}"
        if kh_key in KNOWN_CAPTIONS:
            return KNOWN_CAPTIONS[kh_key]

    m = LEADING_INDEX_RE.match(slot_key)
    if m:
        idx_tok = m.group(1)
        desc = m.group(2).replace("_", " ").strip().title()
        return f"{idx_tok}. {desc}"
    return slot_key.replace("_", " ").strip().title() or clean_stem


def compute_luma_stats(img_rgb: Image.Image) -> Tuple[float, float, int, int, int, List[str]]:
    gray = img_rgb.convert("L")
    hist = gray.histogram()
    total = sum(hist)
    if total <= 0:
        return 0.0, 0.0, 0, 0, 0, ["TOO_DARK", "FLAT_WALL_OR_BLANK_SUSPECT"]

    mean = sum(i * c for i, c in enumerate(hist)) / total
    var = sum(((i - mean) ** 2) * c for i, c in enumerate(hist)) / total
    std = math.sqrt(max(var, 0.0))

    def pct(frac: float) -> int:
        target = frac * total
        acc = 0
        for level, count in enumerate(hist):
            acc += count
            if acc >= target:
                return level
        return 255

    p05, p50, p95 = pct(0.05), pct(0.50), pct(0.95)
    flags: List[str] = []
    if mean < LUMA_DARK_THRESH:
        flags.append("TOO_DARK")
    if mean > LUMA_BLOWN_THRESH:
        flags.append("BLOWN_OUT")
    if std < LUMA_FLAT_STD_THRESH:
        flags.append("FLAT_WALL_OR_BLANK_SUSPECT")
    return mean, std, p05, p50, p95, flags


def load_telemetry_index(json_dirs: Sequence[Path]) -> Tuple[Dict[str, dict], int]:
    """Load optional compose_live_ue_sheets.py --json-out files keyed by filename & resolved path."""
    index: Dict[str, dict] = {}
    seen_files: set[Path] = set()
    record_count = 0
    for jdir in json_dirs:
        try:
            jdir.stat()
            if not jdir.is_dir():
                continue
            json_files = sorted(jdir.glob("*.json"))
        except OSError:
            continue

        for jf in json_files:
            rjf = jf.resolve()
            if rjf in seen_files:
                continue
            seen_files.add(rjf)
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            shots = data.get("shots") if isinstance(data, dict) else None
            if not isinstance(shots, list):
                continue
            for rec in shots:
                if not isinstance(rec, dict) or "mean_luma" not in rec:
                    continue
                record_count += 1
                out_jpg = rec.get("out_jpeg")
                if isinstance(out_jpg, str) and out_jpg:
                    p = Path(out_jpg)
                    index[str(p)] = rec
                    index[p.name] = rec
                src_name = rec.get("source_name")
                if isinstance(src_name, str) and src_name:
                    index[src_name] = rec
    return index, record_count


def audit_image(
    path: Path,
    category: str,
    max_kb: float,
    telemetry_index: Dict[str, dict],
    is_sheet: bool,
    suite_key: Optional[str] = None,
) -> ImageAudit:
    stat = path.stat()
    size_kb = stat.st_size / 1024.0
    mtime = stat.st_mtime
    pass_tag, clean_stem = extract_pass_and_clean_stem(path.stem)

    rec = telemetry_index.get(str(path)) or telemetry_index.get(path.name)
    resolved_suite = suite_key if suite_key is not None else classify_live_suite(path, is_sheet, rec)
    slot_key = compute_slot_key(clean_stem, resolved_suite)

    with Image.open(path) as raw:
        w, h = raw.size
        if rec is not None and all(k in rec for k in ("mean_luma", "luma_std", "p05", "p50", "p95")):
            mean = float(rec["mean_luma"])
            std = float(rec["luma_std"])
            p05 = int(rec["p05"])
            p50 = int(rec["p50"])
            p95 = int(rec["p95"])
            flags = [str(f) for f in (rec.get("flags") or [])]
            src = "json"
        else:
            mean, std, p05, p50, p95, flags = compute_luma_stats(raw.convert("RGB"))
            src = "pillow"

    if size_kb >= max_kb:
        flags = [*flags, f"OVER_{int(max_kb)}KB"]

    caption = friendly_caption(clean_stem, slot_key, resolved_suite, rec)
    return ImageAudit(
        suite_key=resolved_suite,
        category=category,
        caption=caption,
        path=path.resolve(),
        is_sheet=is_sheet,
        pass_tag=pass_tag,
        slot_key=slot_key,
        mtime=mtime,
        width=w,
        height=h,
        size_kb=size_kb,
        mean_luma=mean,
        luma_std=std,
        p05=p05,
        p50=p50,
        p95=p95,
        flags=flags,
        telemetry_source=src,
    )


def select_latest_sheets(sheets: Sequence[ImageAudit]) -> List[ImageAudit]:
    """Return all page(s) belonging to the latest pass for a suite's contact sheets."""
    if not sheets:
        return []
    groups: Dict[Tuple[str, str], List[ImageAudit]] = {}
    for s in sheets:
        no_page = PAGE_SUFFIX_RE.sub("", s.path.stem)
        groups.setdefault((s.pass_tag, no_page), []).append(s)

    def group_score(item: Tuple[Tuple[str, str], List[ImageAudit]]) -> Tuple[Tuple[int, str], float]:
        (tag, _stem), members = item
        return (pass_rank(tag), max(m.mtime for m in members))

    _, latest_members = max(groups.items(), key=group_score)
    return sorted(latest_members, key=lambda a: natural_sort_key(a.path))


def select_latest_indivs(indivs: Sequence[ImageAudit]) -> List[ImageAudit]:
    """Keep the newest pass for each unique shot slot inside a suite."""
    best_by_slot: Dict[str, ImageAudit] = {}
    for shot in indivs:
        prev = best_by_slot.get(shot.slot_key)
        if prev is None:
            best_by_slot[shot.slot_key] = shot
            continue
        cur_key = (pass_rank(shot.pass_tag), shot.mtime)
        prev_key = (pass_rank(prev.pass_tag), prev.mtime)
        if cur_key > prev_key:
            best_by_slot[shot.slot_key] = shot
    return sorted(best_by_slot.values(), key=lambda a: natural_sort_key(a.path))


def collect_live_shots(
    shots_dir: Path,
    pass_filter: str,
) -> Tuple[List[Path], List[Path], Optional[str]]:
    try:
        shots_dir.stat()
        if not shots_dir.is_dir():
            return [], [], f"Path is not a directory: `{shots_dir}`"
        candidates = sorted(
            (p for p in shots_dir.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")),
            key=natural_sort_key,
        )
    except FileNotFoundError:
        return [], [], f"Directory does not exist: `{shots_dir}`"
    except PermissionError:
        return [], [], f"Directory not readable in current sandbox: `{shots_dir}`"
    except OSError as exc:
        return [], [], f"Could not scan `{shots_dir}`: {exc}"

    if pass_filter:
        tok = pass_filter.lower()
        candidates = [p for p in candidates if tok in p.name.lower()]

    sheets: List[Path] = []
    indivs: List[Path] = []
    for p in candidates:
        if SHEET_NAME_RE.search(p.name):
            sheets.append(p)
        else:
            indivs.append(p)
    return sheets, indivs, None


def collect_blender_proofs() -> Tuple[List[Tuple[str, Path, bool]], List[Tuple[str, Path]]]:
    """Return (locked_entries_with_exists_flag, additional_archive_entries)."""
    locked_results: List[Tuple[str, Path, bool]] = []
    seen: set[Path] = set()

    for label, path in LOCKED_BLENDER_PROOFS:
        exists = path.is_file()
        rp = path.resolve()
        seen.add(rp)
        locked_results.append((label, path, exists))

    archive: List[Tuple[str, Path]] = []
    for label, directory, patterns in BLENDER_PROOF_GLOBS:
        if not directory.is_dir():
            continue
        matched: List[Path] = []
        for pat in patterns:
            matched.extend(directory.glob(pat))
        for p in sorted(set(matched), key=natural_sort_key):
            rp = p.resolve()
            if rp not in seen and p.is_file():
                seen.add(rp)
                archive.append((label, p))

    return locked_results, archive


def file_link(path: Path) -> str:
    return f"[{path.name}](file://{path.as_posix()})"


def format_status(flags: Sequence[str]) -> str:
    return "`PASS`" if not flags else " ".join(f"`{f}`" for f in flags)


def format_dynamic_range(p05: int, p95: int) -> str:
    return f"`{p05}-{p95}` (Δ{max(0, p95 - p05)})"


def render_image_table(
    rows: Sequence[ImageAudit],
    include_category: bool = False,
    include_caption: bool = False,
) -> List[str]:
    if not rows:
        return ["_No images matched._"]

    lines: List[str] = []
    cols: List[str] = []
    align: List[str] = []
    if include_category:
        cols.append("Suite / Group")
        align.append("---")
    cols.append("File")
    align.append("---")
    if include_caption:
        cols.append("Shot")
        align.append("---")
    cols.extend(["Dims", "Size", "Mean Luma", "Contrast Std", "Dyn Range (p05-p95)", "p50", "Status"])
    align.extend(["---:", "---:", "---:", "---:", "---:", "---:", "---"])

    lines.append("| " + " | ".join(cols) + " |")
    lines.append("|" + "|".join(align) + "|")

    for r in rows:
        cells: List[str] = []
        if include_category:
            cells.append(r.category)
        cells.append(file_link(r.path))
        if include_caption:
            cells.append(r.caption)
        cells.extend(
            [
                f"`{r.width}x{r.height}`",
                f"{r.size_kb:.1f} KB",
                f"{r.mean_luma:.1f}",
                f"{r.luma_std:.1f}",
                format_dynamic_range(r.p05, r.p95),
                f"{r.p50}",
                format_status(r.flags),
            ]
        )
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def generate_markdown(
    shots_dir: Path,
    json_dir: Optional[Path],
    max_kb: float,
    pass_filter: str,
    all_passes: bool = False,
    include_other: bool = False,
) -> str:
    json_dirs: List[Path] = []
    if json_dir is not None:
        json_dirs.append(json_dir)
    json_dirs.append(shots_dir)
    telemetry_index, telemetry_records = load_telemetry_index(json_dirs)

    live_sheet_paths, live_indiv_paths, live_note = collect_live_shots(shots_dir, pass_filter)
    locked_blender_entries, archive_blender_entries = collect_blender_proofs()

    # Pre-classify before opening Pillow on hundreds of legacy non-Phase-A files unless --include-other.
    sheets_by_suite: Dict[str, List[ImageAudit]] = {s.key: [] for s in LIVE_SUITES}
    indivs_by_suite: Dict[str, List[ImageAudit]] = {s.key: [] for s in LIVE_SUITES}
    other_sheets: List[ImageAudit] = []
    other_indivs: List[ImageAudit] = []
    skipped_other_count = 0

    for p in live_sheet_paths:
        rec = telemetry_index.get(str(p)) or telemetry_index.get(p.name)
        skey = classify_live_suite(p, is_sheet=True, telemetry_rec=rec)
        if skey in sheets_by_suite:
            sheets_by_suite[skey].append(
                audit_image(p, "Live UE 5.8 Sheet", max_kb, telemetry_index, is_sheet=True, suite_key=skey)
            )
        elif include_other:
            other_sheets.append(
                audit_image(p, "Other Live Sheet", max_kb, telemetry_index, is_sheet=True, suite_key="other")
            )
        else:
            skipped_other_count += 1

    for p in live_indiv_paths:
        rec = telemetry_index.get(str(p)) or telemetry_index.get(p.name)
        skey = classify_live_suite(p, is_sheet=False, telemetry_rec=rec)
        if skey in indivs_by_suite:
            indivs_by_suite[skey].append(
                audit_image(p, "Live UE 5.8 Shot", max_kb, telemetry_index, is_sheet=False, suite_key=skey)
            )
        elif include_other:
            other_indivs.append(
                audit_image(p, "Other Live Shot", max_kb, telemetry_index, is_sheet=False, suite_key="other")
            )
        else:
            skipped_other_count += 1

    locked_blender_audits: List[ImageAudit] = []
    missing_locked_blender: List[Tuple[str, Path]] = []
    for label, path, exists in locked_blender_entries:
        if exists:
            locked_blender_audits.append(
                audit_image(
                    path,
                    label,
                    max_kb,
                    telemetry_index,
                    is_sheet=True,
                    suite_key="blender_locked",
                )
            )
        else:
            missing_locked_blender.append((label, path))

    archive_blender_audits: List[ImageAudit] = [
        audit_image(
            path,
            label,
            max_kb,
            telemetry_index,
            is_sheet=True,
            suite_key="blender_archive",
        )
        for label, path in archive_blender_entries
    ]
    all_blender_audits = [*locked_blender_audits, *archive_blender_audits]

    # Build per-suite summaries across all 10 canonical suites.
    suites_captured = 0
    suites_passing = 0
    suite_scorecard_rows: List[str] = [
        "| Suite | Title | 1280x720 Shots | Mean Luma | Contrast Std | Dyn Range (p05-p95) | Status | Latest Contact Sheet |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]

    active_live_sheets: List[ImageAudit] = []
    active_live_indivs: List[ImageAudit] = []
    for spec in LIVE_SUITES:
        s_sheets = sheets_by_suite[spec.key]
        s_indivs = indivs_by_suite[spec.key]
        latest_sheets = select_latest_sheets(s_sheets)
        latest_indivs = select_latest_indivs(s_indivs) if not all_passes else s_indivs

        metric_pool = latest_indivs if latest_indivs else latest_sheets
        active_live_sheets.extend(latest_sheets)
        active_live_indivs.extend(latest_indivs)

        if not latest_sheets and not latest_indivs:
            suite_scorecard_rows.append(
                f"| `{spec.key}` | {spec.title} | `0` | — | — | — | `PENDING_LIVE_CAPTURE` | _not yet captured_ |"
            )
            continue

        suites_captured += 1
        mean_luma = sum(r.mean_luma for r in metric_pool) / len(metric_pool)
        mean_std = sum(r.luma_std for r in metric_pool) / len(metric_pool)
        avg_p05 = int(round(sum(r.p05 for r in metric_pool) / len(metric_pool)))
        avg_p95 = int(round(sum(r.p95 for r in metric_pool) / len(metric_pool)))

        suite_flagged = [r for r in (*latest_sheets, *latest_indivs) if r.flags]
        if not suite_flagged:
            suites_passing += 1
            status_cell = "`PASS`"
        else:
            unique_flags: List[str] = []
            for rf in suite_flagged:
                for fl in rf.flags:
                    if fl not in unique_flags:
                        unique_flags.append(fl)
            flag_tags = ", ".join(f"`{f}`" for f in unique_flags)
            status_cell = f"`FLAG` ({len(suite_flagged)}/{len(latest_sheets) + len(latest_indivs)}: {flag_tags})"

        hd_count = sum(1 for r in latest_indivs if (r.width, r.height) == EXPECTED_INDIV_DIMS)
        shot_cell = f"`{len(latest_indivs)}`" if hd_count == len(latest_indivs) else f"`{hd_count}/{len(latest_indivs)}`"
        sheet_cell = ", ".join(file_link(s.path) for s in latest_sheets) if latest_sheets else "_none_"

        suite_scorecard_rows.append(
            f"| `{spec.key}` | {spec.title} | {shot_cell} | {mean_luma:.1f} | {mean_std:.1f} | "
            f"{format_dynamic_range(avg_p05, avg_p95)} | {status_cell} | {sheet_cell} |"
        )

    audited_active = [*active_live_sheets, *active_live_indivs, *other_sheets, *other_indivs, *all_blender_audits]
    size_ok = sum(1 for r in audited_active if r.size_kb < max_kb)
    luma_ok = sum(
        1
        for r in audited_active
        if not any(f in ("TOO_DARK", "BLOWN_OUT", "FLAT_WALL_OR_BLANK_SUSPECT") for f in r.flags)
    )
    flagged_active = [r for r in audited_active if r.flags]

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out: List[str] = [
        "# SpaceGame Phase A & Phase B Visual QA Showcase Scorecard",
        "",
        f"- **Generated:** {now_utc}",
        f"- **Live Shots Dir:** `{shots_dir}`" + (f" (filter: `{pass_filter}`)" if pass_filter else ""),
        f"- **Telemetry JSONs Loaded:** {telemetry_records} indexed shot records",
        f"- **Live UE 5.8 Suites Indexed:** `{suites_captured}/{len(LIVE_SUITES)}` captured (`{suites_passing}/{suites_captured}` PASS)",
        f"- **Locked Blender Proofs Indexed:** `{len(locked_blender_audits)}/{len(LOCKED_BLENDER_PROOFS)}` locked hero sheets "
        f"(+ `{len(archive_blender_audits)}` archived Blender proof sheets)",
        f"- **Active Scorecard Totals:** `{len(audited_active)}` images (`{len(active_live_sheets)}` latest live contact sheets, "
        f"`{len(active_live_indivs)}` latest live 1280x720 shots, `{len(all_blender_audits)}` Blender proof sheets"
        + (f", `{len(other_sheets) + len(other_indivs)}` other files" if include_other else "")
        + ")",
        f"- **Size Gate (`< {int(max_kb)} KB`):** `{size_ok}/{len(audited_active)}` PASS",
        f"- **Luminance Gate (`mean 18..235`, `std >= 14`):** `{luma_ok}/{len(audited_active)}` PASS "
        f"(`{len(flagged_active)}` flagged)",
    ]
    if skipped_other_count > 0:
        out.append(
            f"- **Legacy / Non-Suite Files Skipped:** `{skipped_other_count}` files outside the {len(LIVE_SUITES)} canonical suites "
            "(pass `--include-other` to include)"
        )
    out.append("")

    if live_note:
        out.extend([f"> **Note:** {live_note}", ""])

    # Section 1: Master 10-Suite Phase A & Phase B Visual QA Scorecard
    out.extend([f"## 1. Live UE 5.8 Per-Suite Visual QA Scorecard ({len(LIVE_SUITES)} Suites)", ""])
    out.extend(suite_scorecard_rows)
    out.append("")

    # Section 2: Per-Suite Latest Contact Sheets & Every Individual 1280x720 JPEG
    out.extend(["## 2. Live UE 5.8 Per-Suite Contact Sheets & Individual 1280x720 Shots", ""])
    any_live_suite_rendered = False
    for spec in LIVE_SUITES:
        s_sheets = sheets_by_suite[spec.key]
        s_indivs = indivs_by_suite[spec.key]
        if not s_sheets and not s_indivs:
            continue
        any_live_suite_rendered = True
        latest_sheets = select_latest_sheets(s_sheets)
        latest_indivs = select_latest_indivs(s_indivs) if not all_passes else s_indivs
        older_shot_count = max(0, len(s_indivs) - len(latest_indivs))
        older_sheet_count = max(0, len(s_sheets) - len(latest_sheets))

        out.append(f"### `{spec.key}` — {spec.title}")
        out.append("")
        if latest_sheets:
            links = " | ".join(
                f"{file_link(sh.path)} (`{sh.width}x{sh.height}`, {sh.size_kb:.1f} KB, "
                f"mean={sh.mean_luma:.1f}, std={sh.luma_std:.1f}, p05-p95={sh.p05}-{sh.p95}, {format_status(sh.flags)})"
                for sh in latest_sheets
            )
            out.append(f"- **Latest Contact Sheet:** {links}")
        else:
            out.append("- **Latest Contact Sheet:** _none_")

        if older_shot_count > 0 or older_sheet_count > 0:
            out.append(
                f"- **History:** showing latest pass (`{len(latest_indivs)}` shots, `{len(latest_sheets)}` sheet(s)); "
                f"`+{older_shot_count}` earlier-pass shots & `+{older_sheet_count}` earlier-pass sheets hidden "
                "(pass `--all-passes` to show all)"
            )
        out.append("")

        if latest_indivs:
            out.extend(render_image_table(latest_indivs, include_category=False, include_caption=True))
            out.append("")
        elif s_sheets:
            out.extend(render_image_table(s_sheets, include_category=False, include_caption=False))
            out.append("")

    if include_other and (other_sheets or other_indivs):
        any_live_suite_rendered = True
        out.extend(["### `other` — Additional / Legacy Captures", ""])
        out.extend(render_image_table([*other_sheets, *other_indivs], include_category=False, include_caption=True))
        out.append("")

    if not any_live_suite_rendered:
        out.extend(["_No live UE 5.8 sheets or shots matched in the selected directory._", ""])

    # Section 3: Locked Blender Proof Contact Sheets + Archive
    out.extend(["## 3. Locked Blender Cycles Proof Contact Sheets", ""])
    if locked_blender_audits:
        out.extend(render_image_table(locked_blender_audits, include_category=True, include_caption=False))
    else:
        out.append("_None of the 3 locked Blender proof sheets were found on disk._")
    for missing_label, missing_path in missing_locked_blender:
        out.append(f"- **MISSING:** `{missing_label}` (`{missing_path}`)")
    out.append("")

    if archive_blender_audits:
        out.extend(["### Additional Blender Cycles Proof Archive", ""])
        out.extend(render_image_table(archive_blender_audits, include_category=True, include_caption=False))
        out.append("")

    # Section 4: Flagged QA Items
    out.extend(["## 4. Flagged QA Items", ""])
    if not flagged_active:
        out.append("- None — all audited active live shots, contact sheets, and Blender proof sheets passed size and luminance checks.")
    else:
        for r in flagged_active:
            flag_str = ", ".join(f"`{f}`" for f in r.flags)
            group_label = f"`{r.suite_key}`" if r.suite_key in SUITE_BY_KEY else r.category
            out.append(
                f"- {file_link(r.path)} ({group_label}): {flag_str} — "
                f"`{r.width}x{r.height}`, `{r.size_kb:.1f} KB`, "
                f"`mean={r.mean_luma:.1f}`, `std={r.luma_std:.1f}`, "
                f"`p05-p95={r.p05}-{r.p95}` (Δ{r.dynamic_range}, p50={r.p50})"
            )
    out.append("")
    return "\n".join(out)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a Phase A & Phase B Markdown visual-QA scorecard for live UE 5.8 & Blender showcase sheets."
    )
    parser.add_argument(
        "--shots-dir",
        type=Path,
        default=DEFAULT_SHOTS_DIR,
        help=f"Directory of live UE 5.8 JPEGs/sheets (default: {DEFAULT_SHOTS_DIR}).",
    )
    parser.add_argument(
        "--json-dir",
        type=Path,
        default=None,
        help="Optional directory containing telemetry JSONs from compose_live_ue_sheets.py.",
    )
    parser.add_argument(
        "--max-kb",
        type=float,
        default=DEFAULT_MAX_KB,
        help=f"Maximum allowed image size in KB before flagging (default: {DEFAULT_MAX_KB:.0f}).",
    )
    parser.add_argument(
        "--pass-filter",
        default="",
        help="Optional case-insensitive filename substring filter for live shots (e.g. p3, p4).",
    )
    parser.add_argument(
        "--all-passes",
        action="store_true",
        help="Include all historical pass versions per shot instead of deduplicating to the latest pass.",
    )
    parser.add_argument(
        "--include-other",
        action="store_true",
        help="Also include legacy / unclassified JPEGs outside the 11 canonical Phase A & Phase B suites.",
    )
    parser.add_argument(
        "--out",
        "--out-md",
        dest="out_path",
        type=Path,
        default=None,
        help="Optional path to write the generated Markdown scorecard.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress printing full Markdown to stdout (useful with --out).",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    md = generate_markdown(
        shots_dir=args.shots_dir,
        json_dir=args.json_dir,
        max_kb=args.max_kb,
        pass_filter=args.pass_filter,
        all_passes=args.all_passes,
        include_other=args.include_other,
    )
    if args.out_path is not None:
        args.out_path.parent.mkdir(parents=True, exist_ok=True)
        args.out_path.write_text(md, encoding="utf-8")
    if not args.quiet:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
