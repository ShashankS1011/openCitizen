#!/usr/bin/env python3
"""Automated Ergonomic Standards Regression & Fleet/Prop Audit Suite.

`Tools/tests/test_ergonomic_standards.py`

Validates SpaceGame's canonical ergonomic specification
(`Content/Animation/SmartObjects/ergonomic_standards.json`) against:
  1. Internal mathematical self-consistency and source-contract existence.
  2. Live C++ weapon mounts (`Source/SpaceGame/Private/SpaceMetaHuman.cpp`) and
     Blender weapon geometry (`Tools/blender/make_weapons.py`).
  3. Live C++ ship pilot/turret/engineering HOTAS & seat IK bridge
     (`Source/SpaceGame/Private/SpaceShip.cpp`).
  4. All 8 V7 hero ship reports (`Content/Ships/V7/*_v7_report.json`) AND their
     V7 Blender cockpit/bridge builders (`Tools/blender/ships_v7/build_*_v7.py`).
  5. All 49 Smart-Object props in
     `Content/Animation/SmartObjects/prop_interaction_registry.json`, audited in
     BOTH raw registry local space AND post-`SpaceSite.cpp`
     `GetHumanScalePropCalibration` effective space.
  6. Cross-JSON consistency against `combat_cover_and_weapon_stances.json`.

Usage:
    python3 -m unittest Tools/tests/test_ergonomic_standards.py -v
    python3 Tools/tests/test_ergonomic_standards.py --report
    python3 Tools/tests/test_ergonomic_standards.py --strict
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unittest
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
STANDARDS_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
PROP_REGISTRY_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
COMBAT_STANCES_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
SHIPS_V7_BUILDERS_DIR = REPO_ROOT / "Tools" / "blender" / "ships_v7"
SPACE_SHIP_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShip.cpp"
SPACE_METAHUMAN_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceMetaHuman.cpp"
SPACE_SITE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"
MAKE_WEAPONS_PY = REPO_ROOT / "Tools" / "blender" / "make_weapons.py"

EXPECTED_V7_SHIPS = (
    "bastion_v7",
    "foundry_v7",
    "halcyon_v7",
    "kestrel_v7",
    "nightjar_v7",
    "shrike_v7",
    "sovereign_v7",
    "wyvern_v7",
)

EXPECTED_ARCHETYPES = (
    "ship_pilot_hotas",
    "seated_dining_office_booth",
    "seated_bar_stool",
    "seated_floor_cushion",
    "bed_and_crew_bunk",
    "standing_console_intercom_workbench",
    "weapons_rifle_and_pistol",
)

# Inherent backrest rake angles in the Blender cockpit seat kit builders.
KIT_BASE_BACKREST_RAKE_DEG = {
    "ty_cockpit_pilot_seat": 16.0,
    "va_cockpit_ejection_seat": 30.0,
}

# Floating-point boundary epsilon so exact edge values (e.g. 0.78 vs 0.76 +/- 0.02) do not false-positive.
FLOAT_EPS = 1e-6

# Slot kinds with an actual tabletop/desktop/booth surface at hand_ik_target.z
TABLE_SURFACE_FAMILIES = {
    "dining_table",
    "conference_table",
    "workstation_desk",
    "diner_booth",
}


@dataclass(frozen=True)
class VarianceRecord:
    domain: str           # "ship_v7", "prop_raw", "prop_calibrated", "cross_json"
    archetype: str
    asset_id: str
    metric: str
    actual: Any
    canonical: Any
    tolerance: Any
    delta: float | None
    units: str
    severity: str         # "HIGH", "MEDIUM", "LOW"
    detail: str


def _vec_re_parse(raw: str | None, fallback_zero: bool = True) -> tuple[float, float, float]:
    if raw is None:
        return (0.0, 0.0, 0.0) if fallback_zero else (1.0, 1.0, 1.0)
    parts = [float(p.strip().rstrip("f")) for p in raw.split(",")]
    if len(parts) == 1:
        return (parts[0], parts[0], parts[0])
    return (parts[0], parts[1], parts[2])


def _rot_re_parse(raw: str | None) -> tuple[float, float, float]:
    if raw is None:
        return (0.0, 0.0, 0.0)
    parts = [float(p.strip().rstrip("f")) for p in raw.split(",")]
    return (parts[0], parts[1], parts[2])


def parse_cpp_weapon_mounts() -> dict[str, dict[str, Any]]:
    src = SPACE_METAHUMAN_CPP.read_text(encoding="utf-8")
    start = src.find("SpaceMetaHuman::HeldPropMountCatalog()")
    end = src.find("bool SpaceMetaHuman::FindHeldPropMountSpec", start)
    if start == -1 or end == -1:
        raise AssertionError("HeldPropMountCatalog() not found in SpaceMetaHuman.cpp")
    block = src[start:end]

    vec_re = r"(?:FVector\(([^)]+)\)|FVector::ZeroVector|FVector::OneVector)"
    rot_re = r"(?:FRotator\(([^)]+)\)|FRotator::ZeroRotator)"
    pat = re.compile(
        r'Add\(\s*TEXT\("([^"]+)"\)\s*,'
        r'\s*TEXT\("([^"]+)"\)\s*,'
        r'\s*' + vec_re + r'\s*,'
        r'\s*' + rot_re + r'\s*,'
        r'\s*' + vec_re + r'\s*,'
        r'\s*' + vec_re + r'\s*,'
        r'\s*' + rot_re + r'\s*,'
        r'\s*' + vec_re + r'\s*,'
        r'\s*(true|false)\s*,'
        r'\s*TEXT\("([^"]+)"\)\s*,'
        r'\s*([0-9.]+)f?\s*\)',
        re.MULTILINE,
    )
    out: dict[str, dict[str, Any]] = {}
    for m in pat.finditer(block):
        out[m.group(1)] = {
            "prop_id": m.group(1),
            "mesh_path": m.group(2),
            "rel_loc_cm": list(_vec_re_parse(m.group(3), True)),
            "rel_rot_deg": list(_rot_re_parse(m.group(4))),
            "rel_scale": list(_vec_re_parse(m.group(5), False)),
            "left_foregrip_cm": list(_vec_re_parse(m.group(6), True)),
            "left_foregrip_rot_deg": list(_rot_re_parse(m.group(7))),
            "muzzle_cm": list(_vec_re_parse(m.group(8), True)),
            "two_handed": m.group(9) == "true",
            "socket": m.group(10),
            "physical_max_dim_m": float(m.group(11)),
        }
    return out


def parse_cpp_hand_grip_transforms() -> dict[str, dict[str, list[float]]]:
    src = SPACE_METAHUMAN_CPP.read_text(encoding="utf-8")
    out: dict[str, dict[str, list[float]]] = {}
    for fn_name, key in (
        ("CanonicalHandGripInHandR", "HandGrip_R"),
        ("CanonicalHandGripInHandL", "HandGrip_L"),
    ):
        m = re.search(
            rf"FTransform\s+SpaceMetaHuman::{fn_name}\s*\(\s*\)\s*\{{(.*?)\n\}}",
            src,
            re.DOTALL,
        )
        if not m:
            raise AssertionError(f"{fn_name} missing in SpaceMetaHuman.cpp")
        fm = re.search(
            r"FTransform\(\s*FRotator\(([^)]+)\)\s*,\s*FVector\(([^)]+)\)",
            m.group(1),
        )
        if not fm:
            raise AssertionError(f"Could not parse FTransform in {fn_name}")
        out[key] = {
            "rot_deg": [float(v.strip().rstrip("f")) for v in fm.group(1).split(",")],
            "loc_cm": [float(v.strip().rstrip("f")) for v in fm.group(2).split(",")],
        }
    return out


def parse_make_weapons_specs() -> dict[str, Any]:
    txt = MAKE_WEAPONS_PY.read_text(encoding="utf-8")
    m_rifle = re.search(r"def build_rifle\(\):(.*?)(?=\ndef build_pistol)", txt, re.DOTALL)
    m_pistol = re.search(r"def build_pistol\(\):(.*?)(?=\ndef |\Z)", txt, re.DOTALL)
    if not m_rifle or not m_pistol:
        raise AssertionError("build_rifle / build_pistol not found in make_weapons.py")

    r_body = m_rifle.group(1)
    p_body = m_pistol.group(1)

    pad_m = re.search(r"pad\s*=\s*slab\(\[(.*?)\]", r_body)
    if not pad_m:
        raise AssertionError("Rifle buttpad slab not found in make_weapons.py")
    pad_xs = [float(x) for x, _z in re.findall(r"\(\s*(-?[0-9.]+)\s*,\s*(-?[0-9.]+)\s*\)", pad_m.group(1))]
    pad_min_x_mm = min(pad_xs)

    r_shift_m = re.search(r'info\["origin_shift_mm"\]\s*=\s*\[([^\]]+)\]', r_body)
    r_shift_mm = [float(v.strip()) for v in r_shift_m.group(1).split(",")] if r_shift_m else [0.0, 0.0, 0.0]

    r_lh_m = re.search(r'info\["left_hand"\]\s*=\s*\{\s*"point":\s*\[([^\]]+)\]', r_body)
    r_lh_m_vals = [float(v.strip()) for v in r_lh_m.group(1).split(",")] if r_lh_m else None

    p_lh_m = re.search(r'info\["left_hand"\]\s*=\s*\{\s*"point":\s*\[([^\]]+)\]', p_body)
    p_lh_m_vals = [float(v.strip()) for v in p_lh_m.group(1).split(",")] if p_lh_m else None

    buttpad_post_shift_cm = round((pad_min_x_mm + r_shift_mm[0]) * 0.1, 3)
    return {
        "rifle_buttpad_pre_shift_mm": pad_min_x_mm,
        "rifle_origin_shift_mm": r_shift_mm,
        "rifle_buttpad_x_cm": buttpad_post_shift_cm,
        "rifle_left_hand_cm": [round(v * 100.0, 3) for v in r_lh_m_vals] if r_lh_m_vals else None,
        "pistol_left_hand_cm": [round(v * 100.0, 3) for v in p_lh_m_vals] if p_lh_m_vals else None,
    }


def parse_cpp_ship_ergonomics() -> dict[str, Any]:
    src = SPACE_SHIP_CPP.read_text(encoding="utf-8")

    seat_fn_m = re.search(r"void ASpaceShip::SeatPilot\((.*?)\n\}", src, re.DOTALL)
    sync_fn_m = re.search(r"void ASpaceShip::SyncSeatedCrewAnimBridge\((.*?)\n\}", src, re.DOTALL)
    if not seat_fn_m or not sync_fn_m:
        raise AssertionError("SeatPilot or SyncSeatedCrewAnimBridge missing in SpaceShip.cpp")

    seat_body = seat_fn_m.group(1)
    sync_body = sync_fn_m.group(1)

    # The Wyvern refit has its own moulded chair, and so have the rebuilt fighters. Every other ship keeps the common offset.
    cap_fwd_m = re.search(r"HipForwardM\s*=\s*bWyvernRefit\s*\?\s*wyvern::chair::SeatedForward\s*:"
                          r"\s*fighter::seat::Fits\(ActiveHullMeshPath\)\s*\?\s*fighter::seat::BodyForward\s*:\s*([0-9.]+)", seat_body)
    if not re.search(r"Class\(\)\.SeatM\s*\+\s*FVector\(\s*HipForwardM\s*,\s*0\.0\s*,\s*HalfHeightM\)", seat_body):
        cap_fwd_m = None
    pelvis_z_m = re.search(r"SeatPelvisOffsetZ\s*=\s*([0-9.]+)f?", seat_body)
    hip_z_m = re.search(r"SeatHipLocalM\s*=\s*StationSeatM\s*\+\s*UpLocal\s*\*\s*([0-9.]+)", sync_body)

    def _parse_hand_expr(block: str, var_name: str) -> list[float]:
        pat = re.search(
            rf"{var_name}\s*=\s*StationSeatM\s*\+\s*FwdLocal\s*\*\s*([0-9.]+)\s*([+-])\s*RightLocal\s*\*\s*([0-9.]+)\s*\+\s*UpLocal\s*\*\s*([0-9.]+)",
            block,
        )
        if not pat:
            raise AssertionError(f"Could not parse {var_name} in SyncSeatedCrewAnimBridge")
        fwd = float(pat.group(1))
        right_sign = 1.0 if pat.group(2) == "+" else -1.0
        right = right_sign * float(pat.group(3))
        up = float(pat.group(4))
        return [fwd, right, up]

    turret_block = re.search(r"if\s*\(bTurretGunner\)\s*\{([^}]*LeftHandLocalM[^}]*)\}", sync_body, re.DOTALL)
    pilot_block = re.search(r"else if\s*\(bPilotHelm\)\s*\{([^}]*LeftHandLocalM[^}]*)\}", sync_body, re.DOTALL)
    eng_block = re.search(
        r"else if\s*\(bPilotHelm\)\s*\{[^}]*LeftHandLocalM[^}]*\}\s*else\s*\{([^}]*LeftHandLocalM[^}]*)\}",
        sync_body,
        re.DOTALL,
    )
    if not (turret_block and pilot_block and eng_block):
        raise AssertionError("Could not parse station branches in SyncSeatedCrewAnimBridge")

    return {
        "pilot_capsule_forward_offset_m": float(cap_fwd_m.group(1)) if cap_fwd_m else None,
        "seat_pelvis_offset_z_cm": float(pelvis_z_m.group(1)) if pelvis_z_m else None,
        "seat_pan_z_m": float(hip_z_m.group(1)) if hip_z_m else None,
        "pilot_left_throttle_m": _parse_hand_expr(pilot_block.group(1), "LeftHandLocalM"),
        "pilot_right_stick_m": _parse_hand_expr(pilot_block.group(1), "RightHandLocalM"),
        "turret_left_grip_m": _parse_hand_expr(turret_block.group(1), "LeftHandLocalM"),
        "turret_right_grip_m": _parse_hand_expr(turret_block.group(1), "RightHandLocalM"),
        "eng_left_hand_m": _parse_hand_expr(eng_block.group(1), "LeftHandLocalM"),
        "eng_right_hand_m": _parse_hand_expr(eng_block.group(1), "RightHandLocalM"),
    }


def parse_space_site_calibrations() -> dict[str, tuple[float, float, float]]:
    txt = SPACE_SITE_CPP.read_text(encoding="utf-8")
    fn_m = re.search(
        r"FVector\s+ASpaceSite::GetHumanScalePropCalibration\s*\([^)]*\)\s*\{(?P<body>.*?)\n\}",
        txt,
        re.DOTALL,
    )
    if not fn_m:
        raise AssertionError("GetHumanScalePropCalibration missing in SpaceSite.cpp")
    out: dict[str, tuple[float, float, float]] = {}
    for m in re.finditer(
        r'\{\s*TEXT\(\s*"([^"]+)"\s*\)\s*,\s*FVector\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)\s*\}',
        fn_m.group("body"),
    ):
        out[m.group(1)] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
    return out


def _resolve_scalar_const(txt: str, token: str) -> float | None:
    token = token.strip()
    try:
        return float(token)
    except ValueError:
        pass
    m = re.search(rf"^\s*{re.escape(token)}\s*=\s*([+-]?[0-9.]+)", txt, re.MULTILINE)
    if m:
        return float(m.group(1))
    return None


def _parse_tuple_3(txt: str, expr: str) -> tuple[float, float, float] | None:
    expr = expr.strip()
    if expr.startswith("(") and expr.endswith(")"):
        parts = [p.strip() for p in expr[1:-1].split(",")]
        if len(parts) == 3:
            vals: list[float] = []
            for p in parts:
                v = _resolve_scalar_const(txt, p)
                if v is None:
                    return None
                vals.append(v)
            return (vals[0], vals[1], vals[2])
    # Named constant like PILOT_SEAT_POS or BRIDGE_SEAT_POS
    m = re.search(rf"^\s*{re.escape(expr)}\s*=\s*\(([^)]+)\)", txt, re.MULTILINE)
    if m:
        return _parse_tuple_3(txt, f"({m.group(1)})")
    return None


def parse_v7_ship_builder_cockpit(ship_name: str) -> dict[str, Any]:
    """Extract pilot seat & HOTAS kit placements directly from Tools/blender/ships_v7/build_<ship>.py."""
    builder_path = SHIPS_V7_BUILDERS_DIR / f"build_{ship_name}.py"
    txt = builder_path.read_text(encoding="utf-8")

    result: dict[str, Any] = {
        "builder_path": str(builder_path.relative_to(REPO_ROOT)),
        "seat_kit": None,
        "seat_pos_m": None,
        "seat_pitch_extra_deg": 0.0,
        "seat_scale": None,
        "backrest_rake_deg": None,
        "hotas_kit": None,
        "hotas_pos_m": None,
        "hotas_scale": None,
        "has_helm_wrap_no_seat": False,
    }

    # Match place_ty / place_va / place_aw calls for pilot seat or helm wrap
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("#") or not s.startswith("place_"):
            continue
        # Pilot seat line (ignore copilot / wso / atc / weap / captain / cic / ewar / tac)
        if any(k in s for k in ('"ty_cockpit_pilot_seat"', '"va_cockpit_ejection_seat"')):
            is_pilot = (
                "PILOT_SEAT_POS" in s
                or "BRIDGE_SEAT_POS" in s
                or '"pilot_seat' in s
                or '"bst7_helm_seat"' in s
            )
            if is_pilot and result["seat_kit"] is None:
                kit_m = re.search(r'"((?:ty|va)_cockpit_(?:pilot|ejection)_seat)"', s)
                result["seat_kit"] = kit_m.group(1) if kit_m else None
                # Position: either PILOT_SEAT_POS / BRIDGE_SEAT_POS or a 3-tuple
                if "PILOT_SEAT_POS" in s:
                    result["seat_pos_m"] = _parse_tuple_3(txt, "PILOT_SEAT_POS")
                elif "BRIDGE_SEAT_POS" in s:
                    result["seat_pos_m"] = _parse_tuple_3(txt, "BRIDGE_SEAT_POS")
                # Rotation tuple (rx, ry, rz)
                rot_m = re.search(r"\(\s*([+-]?[0-9.]+)\s*,\s*([+-]?[0-9.]+)\s*,\s*([+-]?[0-9.]+)\s*\)", s)
                if rot_m:
                    result["seat_pitch_extra_deg"] = float(rot_m.group(2))
                # Scale (either `scale=1.06` or trailing positional float after rot tuple)
                sc_kw = re.search(r"scale\s*=\s*([0-9.]+)", s)
                if sc_kw:
                    result["seat_scale"] = float(sc_kw.group(1))
                elif rot_m:
                    tail = s[rot_m.end():]
                    sc_pos = re.search(r",\s*([0-9.]+)", tail)
                    result["seat_scale"] = float(sc_pos.group(1)) if sc_pos else 1.0
                else:
                    result["seat_scale"] = 1.0
                base_rake = KIT_BASE_BACKREST_RAKE_DEG.get(result["seat_kit"] or "", 16.0)
                result["backrest_rake_deg"] = round(base_rake + result["seat_pitch_extra_deg"], 2)

        # Pilot HOTAS line
        if any(k in s for k in ('"ty_cockpit_hotas_and_throttle"', '"va_cockpit_sidestick_hotas"')):
            is_pilot_hotas = (
                '"pilot_hotas"' in s
                or '"bst7_helm_hotas"' in s
                or (ship_name == "halcyon_v7" and "20.38" in s)
            )
            if is_pilot_hotas and result["hotas_kit"] is None:
                kit_m = re.search(r'"((?:ty|va)_cockpit_(?:hotas_and_throttle|sidestick_hotas))"', s)
                result["hotas_kit"] = kit_m.group(1) if kit_m else None
                tuples = re.findall(r"\([^()]+\)", s)
                if len(tuples) >= 2:
                    result["hotas_pos_m"] = _parse_tuple_3(txt, tuples[0])
                sc_kw = re.search(r"scale\s*=\s*([0-9.]+)", s)
                if sc_kw:
                    result["hotas_scale"] = float(sc_kw.group(1))
                elif len(tuples) >= 2:
                    idx = s.find(tuples[1]) + len(tuples[1])
                    sc_pos = re.search(r",\s*([0-9.]+)", s[idx:])
                    result["hotas_scale"] = float(sc_pos.group(1)) if sc_pos else 1.0
                else:
                    result["hotas_scale"] = 1.0

        if '"aw_bridge_helm_station_wrap"' in s and result["seat_kit"] is None:
            result["has_helm_wrap_no_seat"] = True
            result["hotas_kit"] = "aw_bridge_helm_station_wrap"
            tuples = re.findall(r"\([^()]+\)", s)
            if len(tuples) >= 2:
                result["hotas_pos_m"] = _parse_tuple_3(txt, tuples[0])
                idx = s.find(tuples[1]) + len(tuples[1])
                sc_pos = re.search(r",\s*([0-9.]+)", s[idx:])
                result["hotas_scale"] = float(sc_pos.group(1)) if sc_pos else 1.0

    return result


def _extract_point_fru(pt: Any) -> tuple[float, float, float] | None:
    if isinstance(pt, dict) and {"f", "r", "u"}.issubset(pt.keys()):
        return (float(pt["f"]), float(pt["r"]), float(pt["u"]))
    if isinstance(pt, (list, tuple)) and len(pt) == 3:
        return (float(pt[0]), float(pt[1]), float(pt[2]))
    return None


def audit_v7_ships(standards: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[VarianceRecord]]:
    spec = standards["archetypes"]["ship_pilot_hotas"]
    m = spec["canonical_metrics"]
    tol = spec["tolerances"]
    bunk_spec = standards["archetypes"]["bed_and_crew_bunk"]
    bunk_z = bunk_spec["canonical_metrics"]["mattress_surface_z_m"]
    bunk_tol = bunk_spec["tolerances"]["mattress_surface_z_m"]

    ship_summaries: dict[str, dict[str, Any]] = {}
    variances: list[VarianceRecord] = []

    for ship_name in EXPECTED_V7_SHIPS:
        report_path = SHIPS_V7_DIR / f"{ship_name}_report.json"
        data = json.loads(report_path.read_text(encoding="utf-8"))
        builder = parse_v7_ship_builder_cockpit(ship_name)

        seat = _extract_point_fru(data.get("seat"))
        eye = _extract_point_fru(data.get("pilot_eye"))
        if not seat or not eye:
            raise AssertionError(f"{ship_name} missing seat or pilot_eye in report JSON")

        # Determine deck elevation directly under seat
        decks = data.get("decks")
        deck_z = 0.0
        if isinstance(decks, dict) and decks:
            below = [float(v) for v in decks.values() if float(v) <= seat[2] + 0.05]
            deck_z = max(below) if below else 0.0

        eye_df = round(eye[0] - seat[0], 3)
        eye_du = round(eye[2] - seat[2], 3)
        seat_above_deck = round(seat[2] - deck_z, 3)

        # Check pilot station record in stations[]
        stations = data.get("stations") or []
        pilot_stations = [st for st in stations if st.get("role") == "pilot"]
        station_seat_delta: float | None = None
        if not pilot_stations:
            variances.append(
                VarianceRecord(
                    domain="ship_v7",
                    archetype="ship_pilot_hotas",
                    asset_id=ship_name,
                    metric="pilot_station_binding",
                    actual=0,
                    canonical=1,
                    tolerance=0,
                    delta=-1.0,
                    units="stations",
                    severity="HIGH",
                    detail="stations[] has 0 pilot entries (SmartObject station bindings missing!)",
                )
            )
        else:
            st_seat = _extract_point_fru(pilot_stations[0].get("seat"))
            if st_seat:
                station_seat_delta = round(
                    math.sqrt(sum((st_seat[i] - seat[i]) ** 2 for i in range(3))), 3
                )
                if station_seat_delta > tol["seat_vs_station_sync_m"] + FLOAT_EPS:
                    variances.append(
                        VarianceRecord(
                            domain="ship_v7",
                            archetype="ship_pilot_hotas",
                            asset_id=ship_name,
                            metric="report_seat_vs_station_seat_m",
                            actual=list(st_seat),
                            canonical=list(seat),
                            tolerance=tol["seat_vs_station_sync_m"],
                            delta=station_seat_delta,
                            units="m",
                            severity="HIGH",
                            detail=f"stations[pilot].seat deviates {station_seat_delta:.3f} m from top-level seat",
                        )
                    )

        # Check eye Z above seat
        canon_eye_u = m["pilot_eye_from_deck_m"][2]
        if abs(eye_du - canon_eye_u) > tol["pilot_eye_z_m"] + FLOAT_EPS:
            delta = round(eye_du - canon_eye_u, 3)
            variances.append(
                VarianceRecord(
                    domain="ship_v7",
                    archetype="ship_pilot_hotas",
                    asset_id=ship_name,
                    metric="pilot_eye_above_seat_z_m",
                    actual=eye_du,
                    canonical=canon_eye_u,
                    tolerance=tol["pilot_eye_z_m"],
                    delta=delta,
                    units="m",
                    severity="HIGH" if abs(delta) >= 0.12 else "MEDIUM",
                    detail=f"pilot_eye.u - seat.u = {eye_du:.2f} m (target {canon_eye_u:.2f} +/- {tol['pilot_eye_z_m']:.2f} m)",
                )
            )

        # Check eye forward offset from seat
        canon_eye_f = m["pilot_eye_from_deck_m"][0]
        if abs(eye_df - canon_eye_f) > tol["pilot_eye_forward_m"] + FLOAT_EPS:
            delta = round(eye_df - canon_eye_f, 3)
            variances.append(
                VarianceRecord(
                    domain="ship_v7",
                    archetype="ship_pilot_hotas",
                    asset_id=ship_name,
                    metric="pilot_eye_forward_from_seat_m",
                    actual=eye_df,
                    canonical=canon_eye_f,
                    tolerance=tol["pilot_eye_forward_m"],
                    delta=delta,
                    units="m",
                    severity="MEDIUM",
                    detail=f"pilot_eye.f - seat.f = {eye_df:+.2f} m (target {canon_eye_f:+.2f} +/- {tol['pilot_eye_forward_m']:.2f} m)",
                )
            )

        # Check seat deck clearance
        if abs(seat_above_deck) > tol["seat_deck_clearance_z_m"] + FLOAT_EPS:
            variances.append(
                VarianceRecord(
                    domain="ship_v7",
                    archetype="ship_pilot_hotas",
                    asset_id=ship_name,
                    metric="seat_above_deck_z_m",
                    actual=seat_above_deck,
                    canonical=0.0,
                    tolerance=tol["seat_deck_clearance_z_m"],
                    delta=seat_above_deck,
                    units="m",
                    severity="MEDIUM",
                    detail=f"seat.u sits {seat_above_deck:+.2f} m off nearest deck Z={deck_z:.2f} m",
                )
            )

        # Builder-level checks: seat presence, seat scale, HOTAS scale, backrest rake, HOTAS forward offset
        hotas_fwd_offset: float | None = None
        if builder["has_helm_wrap_no_seat"]:
            variances.append(
                VarianceRecord(
                    domain="ship_v7",
                    archetype="ship_pilot_hotas",
                    asset_id=ship_name,
                    metric="pilot_seat_kit_missing",
                    actual="aw_bridge_helm_station_wrap (no pilot seat)",
                    canonical="standardized pilot seat + HOTAS at scale 1.00",
                    tolerance=0,
                    delta=None,
                    units="kit",
                    severity="HIGH",
                    detail="Bridge helm uses aw_bridge_helm_station_wrap without a seated pilot chair / HOTAS pedestal",
                )
            )
        else:
            sc_seat = builder["seat_scale"]
            if sc_seat is not None and abs(sc_seat - m["kit_uniform_scale"]) > tol["kit_uniform_scale"] + FLOAT_EPS:
                delta = round(sc_seat - m["kit_uniform_scale"], 3)
                variances.append(
                    VarianceRecord(
                        domain="ship_v7",
                        archetype="ship_pilot_hotas",
                        asset_id=ship_name,
                        metric="pilot_seat_kit_scale",
                        actual=sc_seat,
                        canonical=m["kit_uniform_scale"],
                        tolerance=tol["kit_uniform_scale"],
                        delta=delta,
                        units="scale",
                        severity="HIGH" if abs(delta) >= 0.08 else "MEDIUM",
                        detail=f"{builder['seat_kit']} placed at non-unit scale={sc_seat:.2f} (distorts seat pan Z to ~{0.48 * sc_seat:.2f} m)",
                    )
                )

            rake = builder["backrest_rake_deg"]
            if rake is not None and abs(rake - m["backrest_rake_deg"]) > tol["backrest_rake_deg"] + FLOAT_EPS:
                delta = round(rake - m["backrest_rake_deg"], 2)
                variances.append(
                    VarianceRecord(
                        domain="ship_v7",
                        archetype="ship_pilot_hotas",
                        asset_id=ship_name,
                        metric="backrest_rake_deg",
                        actual=rake,
                        canonical=m["backrest_rake_deg"],
                        tolerance=tol["backrest_rake_deg"],
                        delta=delta,
                        units="deg",
                        severity="HIGH",
                        detail=f"{builder['seat_kit']} effective backrest rake={rake:.1f} deg (base + {builder['seat_pitch_extra_deg']:+.1f} deg pitch vs canonical {m['backrest_rake_deg']:.1f} deg)",
                    )
                )

            if builder["seat_pos_m"] and builder["hotas_pos_m"]:
                hotas_fwd_offset = round(builder["hotas_pos_m"][0] - builder["seat_pos_m"][0], 3)
                if abs(hotas_fwd_offset - m["hotas_pedestal_forward_offset_m"]) > tol["hotas_pedestal_forward_offset_m"] + FLOAT_EPS:
                    delta = round(hotas_fwd_offset - m["hotas_pedestal_forward_offset_m"], 3)
                    variances.append(
                        VarianceRecord(
                            domain="ship_v7",
                            archetype="ship_pilot_hotas",
                            asset_id=ship_name,
                            metric="hotas_pedestal_forward_offset_m",
                            actual=hotas_fwd_offset,
                            canonical=m["hotas_pedestal_forward_offset_m"],
                            tolerance=tol["hotas_pedestal_forward_offset_m"],
                            delta=delta,
                            units="m",
                            severity="HIGH" if abs(delta) >= 0.06 else "MEDIUM",
                            detail=f"HOTAS pedestal placed {hotas_fwd_offset:+.2f} m forward of seat (target {m['hotas_pedestal_forward_offset_m']:+.2f} +/- {tol['hotas_pedestal_forward_offset_m']:.2f} m)",
                        )
                    )

        sc_hotas = builder["hotas_scale"]
        if sc_hotas is not None and abs(sc_hotas - m["kit_uniform_scale"]) > tol["kit_uniform_scale"] + FLOAT_EPS:
            delta = round(sc_hotas - m["kit_uniform_scale"], 3)
            variances.append(
                VarianceRecord(
                    domain="ship_v7",
                    archetype="ship_pilot_hotas",
                    asset_id=ship_name,
                    metric="hotas_kit_scale",
                    actual=sc_hotas,
                    canonical=m["kit_uniform_scale"],
                    tolerance=tol["kit_uniform_scale"],
                    delta=delta,
                    units="scale",
                    severity="HIGH" if abs(delta) >= 0.08 else "MEDIUM",
                    detail=f"{builder['hotas_kit']} placed at non-unit scale={sc_hotas:.2f} (shifts throttle & stick grip XYZ!)",
                )
            )

        # Audit ship bunks if present
        bunks = data.get("bunks") or []
        bunk_zs: list[float] = []
        for idx, bk in enumerate(bunks):
            bed = bk.get("bed")
            pt = bk.get("point")
            if bed and len(bed) == 3:
                floor_z = float(pt[2]) if (pt and len(pt) == 3) else 0.0
                rel_z = round(float(bed[2]) - floor_z, 3)
                bunk_zs.append(rel_z)
        if bunk_zs:
            unique_zs = sorted(set(bunk_zs))
            for bz in unique_zs:
                if abs(bz - bunk_z) > bunk_tol + FLOAT_EPS:
                    delta = round(bz - bunk_z, 3)
                    variances.append(
                        VarianceRecord(
                            domain="ship_v7",
                            archetype="bed_and_crew_bunk",
                            asset_id=ship_name,
                            metric="ship_bunk_mattress_z_m",
                            actual=bz,
                            canonical=bunk_z,
                            tolerance=bunk_tol,
                            delta=delta,
                            units="m",
                            severity="HIGH" if abs(delta) >= 0.08 else "MEDIUM",
                            detail=f"{len(bunk_zs)} ship bunk(s) at mattress Z={bz:.2f} m (canonical {bunk_z:.2f} +/- {bunk_tol:.2f} m)",
                        )
                    )

        ship_summaries[ship_name] = {
            "class": data.get("class"),
            "seat_m": list(seat),
            "pilot_eye_m": list(eye),
            "eye_above_seat_z_m": eye_du,
            "eye_forward_from_seat_m": eye_df,
            "seat_above_deck_z_m": seat_above_deck,
            "station_seat_delta_m": station_seat_delta,
            "seat_kit": builder["seat_kit"] or ("aw_bridge_helm_station_wrap" if builder["has_helm_wrap_no_seat"] else None),
            "seat_scale": builder["seat_scale"],
            "backrest_rake_deg": builder["backrest_rake_deg"],
            "hotas_kit": builder["hotas_kit"],
            "hotas_scale": builder["hotas_scale"],
            "hotas_fwd_offset_m": hotas_fwd_offset,
            "bunk_count": len(bunks),
            "bunk_zs_m": sorted(set(bunk_zs)),
        }

    return ship_summaries, variances


def _classify_prop_slot(part_id: str, family: str, slot_kind: str) -> str:
    if slot_kind in ("sit_office_chair", "sit_diner_booth", "sit_plaza_bench", "sit_transit_bench", "sit_lounge_low"):
        return "seated_dining_office_booth"
    if slot_kind == "sit_bar_stool_high":
        return "seated_bar_stool"
    if slot_kind == "sit_floor_cushion":
        return "seated_floor_cushion"
    if slot_kind == "lie_bunk_sleep":
        return "bed_and_crew_bunk"
    if slot_kind in (
        "stand_button_press",
        "stand_console_operate",
        "stand_workbench_repair",
        "stand_vendor_counter",
        "stand_kiosk_browse",
    ):
        return "standing_console_intercom_workbench"
    if slot_kind in ("stand_crate_pickup_drop", "stand_elevator_ride"):
        return "non_ergonomic_exempt"
    raise AssertionError(f"Unclassified Smart-Object slot_kind '{slot_kind}' on {part_id} ({family})")


def audit_smart_object_props(
    standards: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], list[VarianceRecord]]:
    reg = json.loads(PROP_REGISTRY_JSON.read_text(encoding="utf-8"))
    calibrations = parse_space_site_calibrations()
    arch = standards["archetypes"]

    prop_summaries: dict[str, dict[str, Any]] = {}
    variances: list[VarianceRecord] = []

    for pe in reg["props"]:
        pid = pe["part_id"]
        fam = pe["family"]
        bmin = pe["mesh_bounds_local_m"]["min"]
        bmax = pe["mesh_bounds_local_m"]["max"]
        cal_xyz = calibrations.get(pid, (1.0, 1.0, 1.0))
        cal_z = cal_xyz[2]

        checked_signatures: set[tuple[Any, ...]] = set()
        archetypes_touched: set[str] = set()

        for sl in pe.get("slots", []):
            kind = sl["slot_kind"]
            archetype = _classify_prop_slot(pid, fam, kind)
            archetypes_touched.add(archetype)
            if archetype == "non_ergonomic_exempt":
                continue

            hip = sl.get("seat_hip_local_m")
            hand = sl.get("hand_ik_target_local_m")
            entry = sl.get("entry_stand_local_m")
            floor_z = float(entry[2]) if entry else 0.0

            hip_z = round(float(hip[2]) - floor_z, 3) if hip else None
            hand_z = round(float(hand[2]) - floor_z, 3) if hand else None
            sig = (kind, hip_z, hand_z)
            if sig in checked_signatures:
                continue
            checked_signatures.add(sig)

            def _check_z(
                metric_name: str,
                raw_val: float | None,
                target: float,
                tol_val: float,
                context: str,
            ) -> None:
                if raw_val is None:
                    return
                if abs(raw_val - target) > tol_val + FLOAT_EPS:
                    delta = round(raw_val - target, 3)
                    variances.append(
                        VarianceRecord(
                            domain="prop_raw",
                            archetype=archetype,
                            asset_id=pid,
                            metric=metric_name,
                            actual=raw_val,
                            canonical=target,
                            tolerance=tol_val,
                            delta=delta,
                            units="m",
                            severity="HIGH" if abs(delta) >= 0.06 else "MEDIUM",
                            detail=f"[{fam}/{kind}] raw {context} Z={raw_val:.3f} m vs canonical {target:.3f} +/- {tol_val:.3f} m",
                        )
                    )
                if abs(cal_z - 1.0) > 1e-4:
                    eff_val = round(raw_val * cal_z, 3)
                    if abs(eff_val - target) > tol_val + FLOAT_EPS:
                        delta = round(eff_val - target, 3)
                        variances.append(
                            VarianceRecord(
                                domain="prop_calibrated",
                                archetype=archetype,
                                asset_id=pid,
                                metric=f"{metric_name}_post_spacesite_cal",
                                actual=eff_val,
                                canonical=target,
                                tolerance=tol_val,
                                delta=delta,
                                units="m",
                                severity="HIGH" if abs(delta) >= 0.08 else "MEDIUM",
                                detail=f"[{fam}/{kind}] SpaceSite calZ={cal_z:.3f} shifts {context} Z from {raw_val:.3f} -> {eff_val:.3f} m (canonical {target:.3f} +/- {tol_val:.3f} m)",
                            )
                        )

            if archetype == "seated_dining_office_booth":
                cm = arch[archetype]["canonical_metrics"]
                tl = arch[archetype]["tolerances"]
                _check_z("seat_pan_z_m", hip_z, cm["seat_pan_z_m"], tl["seat_pan_z_m"], "seat hip")
                if fam in TABLE_SURFACE_FAMILIES:
                    _check_z(
                        "table_or_desk_top_z_m",
                        hand_z,
                        cm["table_or_desk_top_z_m"],
                        tl["table_or_desk_top_z_m"],
                        "table/desk top",
                    )
                    if hip_z is not None and hand_z is not None:
                        vclear = round(hand_z - hip_z, 3)
                        if abs(vclear - cm["hip_to_table_vertical_clearance_m"]) > tl["hip_to_table_vertical_clearance_m"] + FLOAT_EPS:
                            delta = round(vclear - cm["hip_to_table_vertical_clearance_m"], 3)
                            variances.append(
                                VarianceRecord(
                                    domain="prop_raw",
                                    archetype=archetype,
                                    asset_id=pid,
                                    metric="hip_to_table_vertical_clearance_m",
                                    actual=vclear,
                                    canonical=cm["hip_to_table_vertical_clearance_m"],
                                    tolerance=tl["hip_to_table_vertical_clearance_m"],
                                    delta=delta,
                                    units="m",
                                    severity="MEDIUM",
                                    detail=f"[{fam}/{kind}] hip-to-table clearance={vclear:.3f} m vs canonical {cm['hip_to_table_vertical_clearance_m']:.3f} m",
                                )
                            )
                else:
                    _check_z(
                        "bench_arm_rest_hand_z_m",
                        hand_z,
                        cm["bench_arm_rest_hand_z_m"],
                        tl["bench_arm_rest_hand_z_m"],
                        "seated hand rest",
                    )

            elif archetype == "seated_bar_stool":
                cm = arch[archetype]["canonical_metrics"]
                tl = arch[archetype]["tolerances"]
                _check_z("seat_pan_z_m", hip_z, cm["seat_pan_z_m"], tl["seat_pan_z_m"], "bar stool hip")
                _check_z(
                    "bar_counter_top_z_m",
                    hand_z,
                    cm["bar_counter_top_z_m"],
                    tl["bar_counter_top_z_m"],
                    "bar counter top",
                )

            elif archetype == "seated_floor_cushion":
                cm = arch[archetype]["canonical_metrics"]
                tl = arch[archetype]["tolerances"]
                _check_z("seat_hip_z_m", hip_z, cm["seat_hip_z_m"], tl["seat_hip_z_m"], "floor cushion hip")
                _check_z(
                    "low_table_top_z_m",
                    hand_z,
                    cm["low_table_top_z_m"],
                    tl["low_table_top_z_m"],
                    "low table top",
                )

            elif archetype == "bed_and_crew_bunk":
                cm = arch[archetype]["canonical_metrics"]
                tl = arch[archetype]["tolerances"]
                _check_z(
                    "mattress_surface_z_m",
                    hip_z,
                    cm["mattress_surface_z_m"],
                    tl["mattress_surface_z_m"],
                    "mattress surface",
                )
                if entry:
                    dx = max(bmin[0] - entry[0], 0.0, entry[0] - bmax[0])
                    dy = max(bmin[1] - entry[1], 0.0, entry[1] - bmax[1])
                    side_clear = round(math.hypot(dx, dy), 3)
                    if side_clear < tl["entry_clearance_side_m_min"]:
                        delta = round(side_clear - cm["entry_clearance_side_m"], 3)
                        variances.append(
                            VarianceRecord(
                                domain="prop_raw",
                                archetype=archetype,
                                asset_id=pid,
                                metric="entry_clearance_side_m",
                                actual=side_clear,
                                canonical=cm["entry_clearance_side_m"],
                                tolerance=tl["entry_clearance_side_m_min"],
                                delta=delta,
                                units="m",
                                severity="LOW",
                                detail=f"[{fam}/{kind}] entry side clearance={side_clear:.3f} m < min {tl['entry_clearance_side_m_min']:.2f} m (target {cm['entry_clearance_side_m']:.2f} m)",
                            )
                        )

            elif archetype == "standing_console_intercom_workbench":
                cm = arch[archetype]["canonical_metrics"]
                tl = arch[archetype]["tolerances"]
                if kind == "stand_button_press":
                    _check_z(
                        "keypad_button_intercom_z_m",
                        hand_z,
                        cm["keypad_button_intercom_z_m"],
                        tl["keypad_button_intercom_z_m"],
                        "intercom/button",
                    )
                elif kind == "stand_workbench_repair" or (kind == "stand_console_operate" and fam == "kitchen_counter"):
                    _check_z(
                        "standing_workbench_top_z_m",
                        hand_z,
                        cm["standing_workbench_top_z_m"],
                        tl["standing_workbench_top_z_m"],
                        "workbench/prep top",
                    )
                elif kind == "stand_console_operate":
                    _check_z(
                        "standing_console_control_deck_z_m",
                        hand_z,
                        cm["standing_console_control_deck_z_m"],
                        tl["standing_console_control_deck_z_m"],
                        "console control deck",
                    )
                elif kind == "stand_vendor_counter":
                    if fam == "bar_counter":
                        bar_cm = arch["seated_bar_stool"]["canonical_metrics"]
                        bar_tl = arch["seated_bar_stool"]["tolerances"]
                        _check_z(
                            "bar_counter_top_z_m",
                            hand_z,
                            bar_cm["bar_counter_top_z_m"],
                            bar_tl["bar_counter_top_z_m"],
                            "bar tender counter",
                        )
                    else:
                        _check_z(
                            "standing_counter_transaction_z_m",
                            hand_z,
                            cm["standing_counter_transaction_z_m"],
                            tl["standing_counter_transaction_z_m"],
                            "vendor counter",
                        )
                elif kind == "stand_kiosk_browse":
                    if fam == "market_stall":
                        _check_z(
                            "standing_counter_transaction_z_m",
                            hand_z,
                            cm["standing_counter_transaction_z_m"],
                            tl["standing_counter_transaction_z_m"],
                            "market counter",
                        )
                    else:
                        _check_z(
                            "standing_holo_kiosk_screen_z_m",
                            hand_z,
                            cm["standing_holo_kiosk_screen_z_m"],
                            tl["standing_holo_kiosk_screen_z_m"],
                            "kiosk/terminal screen",
                        )

        prop_summaries[pid] = {
            "family": fam,
            "cal_scale_z": cal_z,
            "archetypes": sorted(archetypes_touched),
            "slot_count": len(pe.get("slots", [])),
        }

    return prop_summaries, variances


def audit_cross_json_contracts(standards: dict[str, Any]) -> list[VarianceRecord]:
    """Audit combat_cover_and_weapon_stances.json and make_weapons.py metadata against canonical standards."""
    variances: list[VarianceRecord] = []
    combat = json.loads(COMBAT_STANCES_JSON.read_text(encoding="utf-8"))

    # 1. Check ship_seated_combat_controls.sit_pilot_helm HOTAS offsets vs canonical SpaceShip.cpp
    pilot_canon = standards["archetypes"]["ship_pilot_hotas"]["canonical_metrics"]
    pilot_tol = standards["archetypes"]["ship_pilot_hotas"]["tolerances"]["grip_offset_axis_m"]
    helm_recipe = combat["ship_seated_combat_controls"]["sit_pilot_helm"]["dual_hand_ik_recipe"]
    for json_key, canon_key, label in (
        ("left_hand_offset_local_m", "left_throttle_grip_from_deck_m", "HOTAS left throttle"),
        ("right_hand_offset_local_m", "right_flight_stick_grip_from_deck_m", "HOTAS right stick"),
    ):
        actual = helm_recipe[json_key]
        expected = pilot_canon[canon_key]
        diffs = [round(actual[i] - expected[i], 3) for i in range(3)]
        max_err = max(abs(d) for d in diffs)
        if max_err > pilot_tol:
            variances.append(
                VarianceRecord(
                    domain="cross_json",
                    archetype="ship_pilot_hotas",
                    asset_id="combat_cover_and_weapon_stances.json",
                    metric=f"sit_pilot_helm.{json_key}",
                    actual=actual,
                    canonical=expected,
                    tolerance=pilot_tol,
                    delta=round(max_err, 3),
                    units="m",
                    severity="MEDIUM",
                    detail=f"{label} in combat JSON {actual} drifts {diffs} m from live SpaceShip.cpp {expected}",
                )
            )

    # 2. Check ArmedPatrolRifleLow / ArmedAimRifle foregrip offsets vs canonical SpaceMetaHuman.cpp
    rifle_fg_m = [round(v * 0.01, 4) for v in standards["archetypes"]["weapons_rifle_and_pistol"]["rifle"]["angled_foregrip_center_local_cm"]]
    fg_tol_m = standards["archetypes"]["weapons_rifle_and_pistol"]["tolerances"]["foregrip_axis_cm"] * 0.01
    for stance_id in ("ArmedPatrolRifleLow", "ArmedAimRifle"):
        actual = combat["armed_and_prop_stances"][stance_id]["hand_ik_targets"]["foregrip_offset_local_m"]
        diffs = [round(actual[i] - rifle_fg_m[i], 4) for i in range(3)]
        max_err = max(abs(d) for d in diffs)
        if max_err > fg_tol_m:
            variances.append(
                VarianceRecord(
                    domain="cross_json",
                    archetype="weapons_rifle_and_pistol",
                    asset_id="combat_cover_and_weapon_stances.json",
                    metric=f"{stance_id}.foregrip_offset_local_m",
                    actual=actual,
                    canonical=rifle_fg_m,
                    tolerance=fg_tol_m,
                    delta=round(max_err, 4),
                    units="m",
                    severity="HIGH",
                    detail=f"{stance_id} foregrip {actual} m drifts {diffs} m from live SpaceMetaHuman.cpp {rifle_fg_m} m",
                )
            )

    # 3. Check make_weapons.py info["left_hand"] metadata vs SpaceMetaHuman.cpp
    mw = parse_make_weapons_specs()
    canon_fg_cm = standards["archetypes"]["weapons_rifle_and_pistol"]["rifle"]["angled_foregrip_center_local_cm"]
    tol_cm = standards["archetypes"]["weapons_rifle_and_pistol"]["tolerances"]["foregrip_axis_cm"]
    if mw["rifle_left_hand_cm"]:
        diffs = [round(mw["rifle_left_hand_cm"][i] - canon_fg_cm[i], 3) for i in range(3)]
        max_err = max(abs(d) for d in diffs)
        if max_err > tol_cm:
            variances.append(
                VarianceRecord(
                    domain="cross_json",
                    archetype="weapons_rifle_and_pistol",
                    asset_id="Tools/blender/make_weapons.py",
                    metric="rifle.info.left_hand_cm",
                    actual=mw["rifle_left_hand_cm"],
                    canonical=canon_fg_cm,
                    tolerance=tol_cm,
                    delta=round(max_err, 3),
                    units="cm",
                    severity="LOW",
                    detail=f"make_weapons.py info['left_hand'] {mw['rifle_left_hand_cm']} cm differs {diffs} cm from SpaceMetaHuman.cpp {canon_fg_cm} cm",
                )
            )

    return variances


def build_ergonomic_audit_report() -> dict[str, Any]:
    standards = json.loads(STANDARDS_JSON.read_text(encoding="utf-8"))
    ships, ship_variances = audit_v7_ships(standards)
    props, prop_variances = audit_smart_object_props(standards)
    cross_variances = audit_cross_json_contracts(standards)
    all_variances = ship_variances + prop_variances + cross_variances

    return {
        "schema": standards["schema"],
        "ships_audited": len(ships),
        "props_audited": len(props),
        "ship_summaries": ships,
        "prop_summaries": props,
        "variance_counts": {
            "total": len(all_variances),
            "ship_v7": len(ship_variances),
            "prop_raw": sum(1 for v in prop_variances if v.domain == "prop_raw"),
            "prop_calibrated": sum(1 for v in prop_variances if v.domain == "prop_calibrated"),
            "cross_json": len(cross_variances),
            "high": sum(1 for v in all_variances if v.severity == "HIGH"),
            "medium": sum(1 for v in all_variances if v.severity == "MEDIUM"),
            "low": sum(1 for v in all_variances if v.severity == "LOW"),
        },
        "variances": [asdict(v) for v in all_variances],
    }


def format_markdown_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    vc = report["variance_counts"]
    lines.append("# SpaceGame Ergonomic Standards Audit Report")
    lines.append(
        f"- **Ships audited**: {report['ships_audited']}/8 V7 hulls | "
        f"**Props audited**: {report['props_audited']}/49 Smart-Object props"
    )
    lines.append(
        f"- **Total variances flagged**: {vc['total']} "
        f"(V7 Ships: {vc['ship_v7']}, Props Raw: {vc['prop_raw']}, "
        f"Props Post-SpaceSite Cal: {vc['prop_calibrated']}, Cross-JSON: {vc['cross_json']}; "
        f"HIGH={vc['high']}, MEDIUM={vc['medium']}, LOW={vc['low']})"
    )
    lines.append("")
    lines.append("## 1. V7 Fleet Pilot Seat, HOTAS & Bunk Comparison")
    lines.append("| Ship | Seat Kit | Seat Scale | Rake | HOTAS Scale | HOTAS Fwd | Eye-Seat Z | Eye-Seat Fwd | Bunks Z |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---|")
    for sname, s in report["ship_summaries"].items():
        bunks_str = ", ".join(f"{z:.2f}m" for z in s["bunk_zs_m"]) if s["bunk_zs_m"] else "—"
        sc_s = f"{s['seat_scale']:.2f}" if s["seat_scale"] is not None else "NONE"
        rk_s = f"{s['backrest_rake_deg']:.0f}°" if s["backrest_rake_deg"] is not None else "—"
        sc_h = f"{s['hotas_scale']:.2f}" if s["hotas_scale"] is not None else "—"
        hf_s = f"{s['hotas_fwd_offset_m']:+.2f}m" if s["hotas_fwd_offset_m"] is not None else "—"
        lines.append(
            f"| `{sname}` | `{s['seat_kit']}` | {sc_s} | {rk_s} | {sc_h} | {hf_s} | "
            f"{s['eye_above_seat_z_m']:.2f}m | {s['eye_forward_from_seat_m']:+.2f}m | {bunks_str} |"
        )
    lines.append("")
    lines.append("## 2. Flagged Variances Beyond Canonical Tolerance")
    lines.append("| Domain | Severity | Archetype | Asset | Metric | Actual | Canonical | Detail |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for v in report["variances"]:
        lines.append(
            f"| `{v['domain']}` | **{v['severity']}** | `{v['archetype']}` | `{v['asset_id']}` | "
            f"`{v['metric']}` | `{v['actual']}` | `{v['canonical']}` | {v['detail']} |"
        )
    return "\n".join(lines)


class TestErgonomicStandards(unittest.TestCase):
    standards: dict[str, Any]
    report: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.standards = json.loads(STANDARDS_JSON.read_text(encoding="utf-8"))
        cls.report = build_ergonomic_audit_report()

    def test_01_canonical_schema_and_internal_consistency(self) -> None:
        s = self.standards
        self.assertEqual(s.get("schema"), "spacegame_ergonomic_standards_v1")
        self.assertEqual(s.get("target_engine"), "5.8.4")
        self.assertIn("architectural_law", s)
        self.assertIn("coordinate_conventions", s)

        # Every declared source contract path must exist on disk
        for key, rel in s.get("source_contracts", {}).items():
            self.assertTrue((REPO_ROOT / rel).exists(), f"Missing source_contract '{key}': {rel}")

        # All 6 archetype groups (7 explicit keys) must exist with positive tolerances
        archetypes = s.get("archetypes", {})
        for name in EXPECTED_ARCHETYPES:
            self.assertIn(name, archetypes, f"Missing canonical archetype: {name}")
            tols = archetypes[name].get("tolerances", {})
            self.assertGreater(len(tols), 0, f"Archetype '{name}' has no tolerances")
            for tk, tv in tols.items():
                self.assertGreater(tv, 0.0, f"Tolerance {name}.{tk} must be > 0")

        # Internal mathematical invariants
        pilot = archetypes["ship_pilot_hotas"]["canonical_metrics"]
        pan_z = pilot["seat_pan_z_m"]
        self.assertAlmostEqual(pilot["seat_hip_origin_local_m"][2], pan_z, places=4)
        self.assertAlmostEqual(
            pilot["left_throttle_grip_from_hip_m"][2],
            pilot["left_throttle_grip_from_deck_m"][2] - pan_z,
            places=4,
        )
        self.assertAlmostEqual(
            pilot["right_flight_stick_grip_from_hip_m"][2],
            pilot["right_flight_stick_grip_from_deck_m"][2] - pan_z,
            places=4,
        )
        self.assertAlmostEqual(
            pilot["pilot_eye_from_hip_m"][2],
            pilot["pilot_eye_from_deck_m"][2] - pan_z,
            places=4,
        )

        dining = archetypes["seated_dining_office_booth"]["canonical_metrics"]
        self.assertAlmostEqual(
            dining["hip_to_table_vertical_clearance_m"],
            dining["table_or_desk_top_z_m"] - dining["seat_pan_z_m"],
            places=4,
        )

        bar = archetypes["seated_bar_stool"]["canonical_metrics"]
        self.assertAlmostEqual(
            bar["hip_to_counter_vertical_clearance_m"],
            bar["bar_counter_top_z_m"] - bar["seat_pan_z_m"],
            places=4,
        )

        floor = archetypes["seated_floor_cushion"]["canonical_metrics"]
        self.assertAlmostEqual(
            floor["hip_to_table_vertical_clearance_m"],
            floor["low_table_top_z_m"] - floor["seat_hip_z_m"],
            places=4,
        )

        # Canonical weapon constants match user specification verbatim
        weap = archetypes["weapons_rifle_and_pistol"]
        self.assertEqual(weap["canonical_frame"]["origin_local_cm"], [0.0, 0.0, 0.0])
        self.assertAlmostEqual(weap["rifle"]["buttpad_x_cm"], -19.6, places=3)
        self.assertEqual(weap["rifle"]["angled_foregrip_center_local_cm"], [25.8, 0.0, 6.2])
        self.assertEqual(weap["pistol"]["two_hand_support_grip_local_cm"], [-0.4, 0.6, -0.8])

    def test_02_live_cpp_weapon_mounts_and_make_weapons_parity(self) -> None:
        weap_std = self.standards["archetypes"]["weapons_rifle_and_pistol"]
        tol = weap_std["tolerances"]

        # 1. Verify HandGrip_R / HandGrip_L palm socket transforms in SpaceMetaHuman.cpp
        ref_char = self.standards["architectural_law"]["reference_character"]
        grips = parse_cpp_hand_grip_transforms()
        for i in range(3):
            self.assertAlmostEqual(grips["HandGrip_R"]["loc_cm"][i], ref_char["hand_grip_r_in_hand_r_cm"][i], delta=0.05)
            self.assertAlmostEqual(grips["HandGrip_R"]["rot_deg"][i], ref_char["hand_grip_r_in_hand_r_rot_deg"][i], delta=0.05)
            self.assertAlmostEqual(grips["HandGrip_L"]["loc_cm"][i], ref_char["hand_grip_l_in_hand_l_cm"][i], delta=0.05)
            self.assertAlmostEqual(grips["HandGrip_L"]["rot_deg"][i], ref_char["hand_grip_l_in_hand_l_rot_deg"][i], delta=0.05)

        # 2. Verify live SpaceMetaHuman.cpp weapon_rifle & weapon_pistol mounts
        mounts = parse_cpp_weapon_mounts()
        self.assertIn("weapon_rifle", mounts)
        self.assertIn("weapon_pistol", mounts)

        rifle_cpp = mounts["weapon_rifle"]
        rifle_std = weap_std["rifle"]
        self.assertEqual(rifle_cpp["socket"], "HandGrip_R")
        self.assertTrue(rifle_cpp["two_handed"])
        for i in range(3):
            self.assertAlmostEqual(rifle_cpp["rel_loc_cm"][i], rifle_std["origin_local_cm"][i], delta=tol["origin_cm"])
            self.assertAlmostEqual(rifle_cpp["rel_rot_deg"][i], rifle_std["relative_rotation_deg"][i], delta=tol["rotation_deg"])
            self.assertAlmostEqual(rifle_cpp["rel_scale"][i], rifle_std["relative_scale"][i], delta=tol["scale"])
            self.assertAlmostEqual(
                rifle_cpp["left_foregrip_cm"][i],
                rifle_std["angled_foregrip_center_local_cm"][i],
                delta=tol["foregrip_axis_cm"],
            )
            self.assertAlmostEqual(
                rifle_cpp["left_foregrip_rot_deg"][i],
                rifle_std["angled_foregrip_rot_deg"][i],
                delta=tol["rotation_deg"],
            )
            self.assertAlmostEqual(rifle_cpp["muzzle_cm"][i], rifle_std["muzzle_local_cm"][i], delta=0.2)

        pistol_cpp = mounts["weapon_pistol"]
        pistol_std = weap_std["pistol"]
        self.assertEqual(pistol_cpp["socket"], "HandGrip_R")
        self.assertTrue(pistol_cpp["two_handed"])
        for i in range(3):
            self.assertAlmostEqual(pistol_cpp["rel_loc_cm"][i], pistol_std["origin_local_cm"][i], delta=tol["origin_cm"])
            self.assertAlmostEqual(pistol_cpp["rel_rot_deg"][i], pistol_std["relative_rotation_deg"][i], delta=tol["rotation_deg"])
            self.assertAlmostEqual(pistol_cpp["rel_scale"][i], pistol_std["relative_scale"][i], delta=tol["scale"])
            self.assertAlmostEqual(
                pistol_cpp["left_foregrip_cm"][i],
                pistol_std["two_hand_support_grip_local_cm"][i],
                delta=tol["support_grip_axis_cm"],
            )
            self.assertAlmostEqual(
                pistol_cpp["left_foregrip_rot_deg"][i],
                pistol_std["two_hand_support_grip_rot_deg"][i],
                delta=tol["rotation_deg"],
            )
            self.assertAlmostEqual(pistol_cpp["muzzle_cm"][i], pistol_std["muzzle_local_cm"][i], delta=0.2)

        # 3. Verify make_weapons.py post-shift rifle buttpad X == -19.6 cm
        mw = parse_make_weapons_specs()
        self.assertAlmostEqual(mw["rifle_buttpad_x_cm"], rifle_std["buttpad_x_cm"], delta=tol["buttpad_x_cm"])

    def test_03_live_cpp_ship_hotas_and_seat_bridge_parity(self) -> None:
        pilot_std = self.standards["archetypes"]["ship_pilot_hotas"]
        cm = pilot_std["canonical_metrics"]
        sec = pilot_std["secondary_ship_stations"]
        cpp = parse_cpp_ship_ergonomics()

        self.assertAlmostEqual(cpp["seat_pan_z_m"], cm["seat_pan_z_m"], places=3)
        self.assertAlmostEqual(cpp["pilot_capsule_forward_offset_m"], cm["pilot_capsule_forward_offset_m"], places=3)
        self.assertAlmostEqual(cpp["seat_pelvis_offset_z_cm"], cm["seat_pelvis_offset_z_cm"], places=2)

        for i in range(3):
            self.assertAlmostEqual(cpp["pilot_left_throttle_m"][i], cm["left_throttle_grip_from_deck_m"][i], places=3)
            self.assertAlmostEqual(cpp["pilot_right_stick_m"][i], cm["right_flight_stick_grip_from_deck_m"][i], places=3)
            self.assertAlmostEqual(cpp["turret_left_grip_m"][i], sec["turret_gunner"]["left_grip_from_deck_m"][i], places=3)
            self.assertAlmostEqual(cpp["turret_right_grip_m"][i], sec["turret_gunner"]["right_grip_from_deck_m"][i], places=3)
            self.assertAlmostEqual(cpp["eng_left_hand_m"][i], sec["engineering_console"]["left_hand_from_deck_m"][i], places=3)
            self.assertAlmostEqual(cpp["eng_right_hand_m"][i], sec["engineering_console"]["right_hand_from_deck_m"][i], places=3)

    def test_04_audit_all_8_v7_ships_pilot_seat_hotas_and_bunks(self) -> None:
        ships = self.report["ship_summaries"]
        self.assertEqual(set(ships.keys()), set(EXPECTED_V7_SHIPS))
        self.assertEqual(len(ships), 8)

        # Every V7 ship must have finite seat/eye coordinates and valid physical seated eye height band
        for name, info in ships.items():
            self.assertTrue(all(math.isfinite(v) for v in info["seat_m"]), f"{name} non-finite seat")
            self.assertTrue(all(math.isfinite(v) for v in info["pilot_eye_m"]), f"{name} non-finite pilot_eye")
            self.assertGreater(info["eye_above_seat_z_m"], 0.90, f"{name} eye_above_seat too low")
            self.assertLess(info["eye_above_seat_z_m"], 1.80, f"{name} eye_above_seat too high")

        # Ratchet check: all 8 V7 ships unified to canonical ergonomic standards (ceiling 0)
        ship_var_count = self.report["variance_counts"]["ship_v7"]
        self.assertLessEqual(
            ship_var_count,
            0,
            f"New V7 ship ergonomic regressions detected ({ship_var_count} > unified ceiling 0)!",
        )

    def test_05_audit_all_49_smart_object_props_raw_and_calibrated(self) -> None:
        props = self.report["prop_summaries"]
        self.assertEqual(len(props), 49, f"Expected all 49 Smart-Object props audited, got {len(props)}")

        # Every prop must have >= 1 classified archetype and positive SpaceSite calibration scale
        for pid, info in props.items():
            self.assertGreater(len(info["archetypes"]), 0, f"{pid} has no classified archetype")
            self.assertGreater(info["slot_count"], 0, f"{pid} has zero slots")
            self.assertGreater(info["cal_scale_z"], 0.5, f"{pid} extreme calibration squash")

        # Ratchet check: prop variance counts cannot silently grow beyond audited baseline (27 raw / 26 calibrated)
        prop_raw = self.report["variance_counts"]["prop_raw"]
        prop_cal = self.report["variance_counts"]["prop_calibrated"]
        cross = self.report["variance_counts"]["cross_json"]
        self.assertLessEqual(prop_raw, 27, f"New raw prop ergonomic regressions detected ({prop_raw} > 27)!")
        self.assertLessEqual(prop_cal, 26, f"New calibrated prop ergonomic regressions detected ({prop_cal} > 26)!")
        self.assertLessEqual(cross, 5, f"New cross-JSON ergonomic regressions detected ({cross} > 5)!")

    def test_06_audit_report_formatting_and_completeness(self) -> None:
        md = format_markdown_report(self.report)
        self.assertIn("# SpaceGame Ergonomic Standards Audit Report", md)
        for ship in EXPECTED_V7_SHIPS:
            self.assertIn(f"`{ship}`", md)
        self.assertGreater(len(self.report["variances"]), 0)
        self.assertIn("Flagged Variances Beyond Canonical Tolerance", md)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit SpaceGame assets against canonical ergonomic standards.")
    parser.add_argument("--report", action="store_true", help="Print full Markdown variance audit table.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON audit report.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if ANY V7 ship, Smart-Object prop, or cross-JSON variance exceeds canonical tolerance.",
    )
    args = parser.parse_args()

    report = build_ergonomic_audit_report()
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.report or args.strict:
        print(format_markdown_report(report))

    if args.strict and report["variance_counts"]["total"] > 0:
        print(
            f"\nSTRICT MODE FAILED: {report['variance_counts']['total']} ergonomic variance(s) remain.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    if any(flag in sys.argv[1:] for flag in ("--report", "--json", "--strict")):
        raise SystemExit(main())
    unittest.main()
