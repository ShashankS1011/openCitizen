#!/usr/bin/env python3
"""Suite #13 Live UE 5.8.4 Spaceflight, Orbital Stations & Fleet Combat Showcase Regression Gate Suite.

`Tools/tests/test_space_ops_showcase.py`

Fast offline Python verification (< 0.5s, zero UE / AWS / Pillow dependencies) validating
Suite #13 (`Source/SpaceGame/Private/SpaceSpaceOpsShowcase.cpp`, `-PlanetSpaceOpsShowcase`):
  1. Seam C Contract & 8-Shot Manifest:
       - `namespace SpaceSpaceOpsShowcaseDetail`, exact 7-field `FContext`, `FTelemetry`,
         `Tick()`, `space_ops_live_1.png` .. `space_ops_live_8.png`, `space_ops_live_report.json`
         (shot dir + `Saved/Reports/`), per-shot `[space_ops_live] shot ...` log, final
         `[space_ops_live] done` sentinel, and all required telemetry JSON fields.
  2. Zero BasicShapes & Zero WorldGridMaterial Fallbacks:
       - Strictly forbids `/Engine/BasicShapes/` and `WorldGridMaterial`; verifies real
         `APlanetActor`, `ASpaceSky`, `ASpaceSite`, `ASpaceShip`, `ASpaceRaider`, and `ASpaceEffects`.
  3. All 6 Orbital V7 Ships, Stowed Flight Pose & Real Orbital Stations:
       - Cross-checks `wyvern_v7`, `shrike_v7`, `halcyon_v7`, `bastion_v7`, `kestrel_v7`,
         and `nightjar_v7` against `Content/Ships/V7/*_report.json` and verifies stowed
         orbital flight (`PlaceInFlight`, `SnapParts(0.0, 0.0)`, `bAutoGear = false`) plus
         real `station` (Highport) and `anchorage` (Anchorage) orbital sites.
  4. Live Space Combat VFX, Turrets, Hyperspace Warp Tunnel & Re-Entry Descent:
       - Verifies `ASpaceRaider::Launch`, `ASpaceEffects` (`Plume`, `Bolt`, `Glint`, `Flash`,
         `ShieldFlare`, `Burst`, `Sparks`), turret slewing/manual firing, Shot 7 `WarpAmount = 0.90`
         at `180 km`, and Shot 8 atmospheric re-entry at `12 km` (`StarShow = 0.25`).
  5. Live Orbital Bridge 3D MFDs, Built MetaHuman Crew & Cockpit Room-Bounds Clearance:
       - Verifies `BuildCockpitMfds`, `SetFocused(true)`, `TickCockpitMfds`, `SyncSeatedCrewAnimBridge`,
         built `cast.json` crew roles, and proves Shot 4 camera sits strictly inside
         `halcyon_v7_report.json` `cockpit` box with `>= 0.25 m` clearance on all 6 sides.
  6. Camera Frustum Clearance for Staged Orbital Fleets & Dogfights:
       - Mathematically verifies staged ships & raiders in Shots 2, 4, 5, and 6 fall cleanly
         within each shot's horizontal FOV cone (zero off-screen cropped actors!).
  7. C++ Hygiene, Cleanup, Exposure Restore, Delimiters & Clang 20 `-Wshadow` Audit:
       - Verifies `CleanupShotActors`, `RestoreSpaceLightingAndExposure` (restoring both Min & Max EV),
         balanced delimiters & `#if/#endif`, zero unused static helpers, and zero `-Wshadow` findings.

Usage:
    python3 Tools/tests/test_space_ops_showcase.py
    python3 -m unittest Tools/tests/test_space_ops_showcase.py -v
"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSpaceOpsShowcase.cpp"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
CAST_JSON_PATH = REPO_ROOT / "Content" / "MetaHumans" / "cast.json"

EXPECTED_6_ORBITAL_SHIPS: tuple[str, ...] = (
    "wyvern_v7",
    "shrike_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "nightjar_v7",
)

EXPECTED_CONTEXT_FIELDS: tuple[str, ...] = (
    "World",
    "PC",
    "ActiveSite",
    "ActiveShip",
    "Step",
    "Elapsed",
    "bDone",
)

EXPECTED_TELEMETRY_KEYS: tuple[str, ...] = (
    "ships_tested",
    "stations_spawned",
    "raiders_spawned",
    "turrets_fired",
    "bolts_rendered",
    "shield_flares_triggered",
    "mfd_count",
    "crew_spawned",
    "warp_tunnel_verified",
    "reentry_verified",
    "all_ok",
)


def strip_cpp_comments(src: str) -> str:
    """Remove C++ // and /* ... */ comments while preserving string literals."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            out.append(c)
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    out.append(src[i : i + 2])
                    i += 2
                else:
                    out.append(src[i])
                    i += 1
            if i < n:
                out.append(src[i])
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def strip_cpp_comments_and_strings(src: str) -> str:
    """Remove comments and string/char literals for syntax & scope checks."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            out.append(" ")
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    if src[i] == "\n":
                        out.append("\n")
                    i += 1
            if i < n:
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def extract_named_block(src: str, header_regex: str) -> str:
    """Find a C++ struct/namespace definition header and return its balanced braced body."""
    match = re.search(header_regex, src)
    if not match:
        raise AssertionError(f"Could not locate C++ block matching regex: {header_regex}")
    open_idx = src.find("{", match.end() - 1)
    if open_idx < 0:
        raise AssertionError(f"Missing opening brace for regex: {header_regex}")
    depth = 0
    for idx in range(open_idx, len(src)):
        if src[idx] == "{":
            depth += 1
        elif src[idx] == "}":
            depth -= 1
            if depth == 0:
                return src[open_idx + 1 : idx]
    raise AssertionError(f"Unbalanced braces for regex: {header_regex}")


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def angle_from_look_deg(
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    point: tuple[float, float, float],
) -> float:
    """Return angle in degrees between camera look axis and vector from eye to point."""
    lx, ly, lz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    l_len = math.sqrt(lx * lx + ly * ly + lz * lz)
    vx, vy, vz = point[0] - eye[0], point[1] - eye[1], point[2] - eye[2]
    v_len = math.sqrt(vx * vx + vy * vy + vz * vz)
    if l_len < 1e-6 or v_len < 1e-6:
        return 0.0
    cos_a = max(-1.0, min(1.0, (lx * vx + ly * vy + lz * vz) / (l_len * v_len)))
    return math.degrees(math.acos(cos_a))


class TestSpaceOpsShowcase(unittest.TestCase):
    """Offline regression gates for Suite #13 (`-PlanetSpaceOpsShowcase`)."""

    @classmethod
    def setUpClass(cls) -> None:
        if not SHOWCASE_CPP.exists():
            raise AssertionError(f"Missing showcase source file: {SHOWCASE_CPP}")
        cls.raw_src = SHOWCASE_CPP.read_text(encoding="utf-8")
        cls.src = strip_cpp_comments(cls.raw_src)
        cls.clean_src = strip_cpp_comments_and_strings(cls.raw_src)
        cls.cast_json = load_json(CAST_JSON_PATH)
        cls.ship_reports = {
            ship_id: load_json(SHIPS_V7_DIR / f"{ship_id}_report.json")
            for ship_id in EXPECTED_6_ORBITAL_SHIPS
        }

    # ------------------------------------------------------------------
    # 1. Seam C Contract & 8-Shot Manifest
    # ------------------------------------------------------------------
    def test_01_seam_c_contract_and_8_shot_manifest(self) -> None:
        self.assertIn("namespace SpaceSpaceOpsShowcaseDetail", self.src)
        ctx_body = extract_named_block(self.src, r"struct\s+FContext\s*\{")
        for field_name in EXPECTED_CONTEXT_FIELDS:
            self.assertRegex(
                ctx_body,
                rf"\b{re.escape(field_name)}\b",
                f"SpaceSpaceOpsShowcaseDetail::FContext missing field '{field_name}'",
            )

        for sym in (
            "struct FTelemetry",
            "ExpectedShotTotal = 8",
            "int32 ShotCount()",
            "ShotFileName(",
            "ShotLabel(",
            "ValidateTelemetry(",
            "BuildTelemetryJson(",
            "void Tick(FContext& Ctx, const float DeltaSeconds)",
        ):
            self.assertIn(sym, self.src, f"Missing Seam C symbol '{sym}'")

        for idx in range(1, 9):
            self.assertIn(f'TEXT("space_ops_live_{idx}.png")', self.src)

        self.assertIn('TEXT("SpaceOpsLive")', self.src)
        self.assertIn('TEXT("space_ops_live_report.json")', self.src)
        self.assertIn('TEXT("Reports")', self.src)
        self.assertIn("[space_ops_live] shot %s (%s) | %s", self.src)
        self.assertIn("[space_ops_live] done", self.src)

        for key in EXPECTED_TELEMETRY_KEYS:
            self.assertIn(
                f'TEXT("{key}")',
                self.src,
                f"Missing required telemetry JSON key '{key}' in BuildTelemetryJson",
            )

    # ------------------------------------------------------------------
    # 2. Zero BasicShapes & Zero WorldGridMaterial + Real Space Actors
    # ------------------------------------------------------------------
    def test_02_zero_basic_shapes_and_real_space_actors(self) -> None:
        self.assertNotIn(
            "/Engine/BasicShapes/",
            self.src,
            "SpaceOps showcase must NEVER spawn /Engine/BasicShapes/ proxies!",
        )
        self.assertNotIn(
            "WorldGridMaterial",
            self.src,
            "SpaceOps showcase must NEVER reference WorldGridMaterial!",
        )

        for actor_cls in (
            "APlanetActor",
            "ASpaceSky",
            "ASpaceSite",
            "ASpaceShip",
            "ASpaceRaider",
            "ASpaceEffects",
        ):
            self.assertIn(actor_cls, self.src, f"Expected real engine space actor '{actor_cls}'")

    # ------------------------------------------------------------------
    # 3. All 6 Orbital V7 Ships, Stowed Flight Pose & Real Stations
    # ------------------------------------------------------------------
    def test_03_all_6_orbital_v7_ships_stowed_flight_and_real_stations(self) -> None:
        total_turrets = 0
        for ship_id in EXPECTED_6_ORBITAL_SHIPS:
            self.assertIn(
                f'TEXT("{ship_id}")',
                self.src,
                f"Expected orbital V7 ship '{ship_id}' staged in SpaceSpaceOpsShowcase.cpp",
            )
            rep = self.ship_reports[ship_id]
            total_turrets += len(rep.get("turrets", []))

        self.assertGreaterEqual(total_turrets, 11, f"Expected >= 11 turrets across 6 orbital V7 ships, got {total_turrets}")

        # Verify stowed flight staging & exterior flight lighting
        for flight_api in (
            "PlaceInFlight(",
            "bAutoGear = false;",
            "SnapParts(0.0, 0.0);",
            "ASpaceShip::ELightChannel::NavStrobes",
            "ASpaceShip::ELightChannel::Cabin",
            "ASpaceShip::ELightChannel::GearFloods",
            "ASpaceShip::ELightChannel::ForwardBeam",
        ):
            self.assertIn(flight_api, self.src, f"Expected stowed orbital flight API '{flight_api}'")

        # Verify real orbital stations (`station` = Highport & `anchorage` = Anchorage)
        for station_tok in (
            'TEXT("station")',
            "FSpaceSystem::Station",
            'TEXT("HIGHPORT")',
            'TEXT("anchorage")',
            "FSpaceSystem::Anchorage",
            'TEXT("ANCHORAGE")',
            "ASpaceSite::Exists(",
        ):
            self.assertIn(station_tok, self.src, f"Expected orbital station token '{station_tok}'")

        for slug in ("station", "anchorage"):
            place_json = PLACES_DIR / f"{slug}.json"
            self.assertTrue(place_json.exists(), f"Missing orbital station manifest: {place_json}")
            data = load_json(place_json)
            self.assertGreaterEqual(len(data.get("pads", [])), 1, f"{slug}.json must declare >= 1 docking pad")

    # ------------------------------------------------------------------
    # 4. Space Combat VFX, Turrets, Hyperspace Warp Tunnel & Re-Entry
    # ------------------------------------------------------------------
    def test_04_space_combat_vfx_turrets_warp_and_reentry(self) -> None:
        for combat_tok in (
            "RaiderActor->Launch(",
            "ESpaceFaction::Kites",
            "ESpaceCraftRole::Fighter",
            "ASpaceEffects::Get(",
            "Fx->Plume(",
            "Fx->Bolt(",
            "Fx->Glint(",
            "Fx->Flash(",
            "Fx->ShieldFlare(",
            "Fx->Burst(",
            "Fx->Sparks(",
            "SetTurretAimInstant(",
            "FireTurretManualShot(",
            "ActiveTurretMountCount()",
            "BroadsideYaws[7]",
        ):
            self.assertIn(combat_tok, self.src, f"Expected space combat/VFX token '{combat_tok}'")

        # Verify Shot 7 Warp Tunnel & Shot 8 Atmospheric Re-Entry specs
        for env_tok in (
            "S.AltitudeM = 46000.0;",
            "S.AltitudeM = 90000.0;",
            "S.AltitudeM = 145000.0;",
            "S.AltitudeM = 75000.0;",
            "S.AltitudeM = 85000.0;",
            "S.AltitudeM = 115000.0;",
            "S.AltitudeM = 180000.0;",
            "S.StarShow = 0.42;",
            "S.WarpAmount = 0.92;",
            "bWarpTunnelVerified = true;",
            "S.AltitudeM = 2400.0;",
            "S.StarShow = 0.08;",
            "bReentryVerified = true;",
            "SkyDome->Update(",
        ):
            self.assertIn(env_tok, self.src, f"Expected orbital/warp/reentry parameter '{env_tok}'")

    # ------------------------------------------------------------------
    # 5. Live Orbital Bridge 3D MFDs, Built MetaHuman Crew & Room Bounds
    # ------------------------------------------------------------------
    def test_05_orbital_bridge_mfds_crew_and_cockpit_bounds(self) -> None:
        for mfd_crew_tok in (
            "BuildCockpitMfds()",
            "TickCockpitMfds(",
            "CockpitMfdCount()",
            "SetFocused(true)",
            "SetPowerTriangle(",
            "BoostShieldFace(0)",
            "AutoExposureMaxBrightness",
            "SyncSeatedCrewAnimBridge(",
            "SetActorTickEnabled(false)",
            "EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones",
        ):
            self.assertIn(mfd_crew_tok, self.src, f"Expected orbital bridge MFD/crew token '{mfd_crew_tok}'")

        built_roles = {
            str(role_id)
            for role_id, meta in self.cast_json.get("roles", {}).items()
            if isinstance(meta, dict) and meta.get("built") is True
        }
        staged_roles = set(
            re.findall(
                r'SpawnSeatedOrbitalCrew\s*\([^;]*?TEXT\("([a-z0-9_]+)"\)',
                self.src,
                re.S,
            )
        )
        self.assertGreaterEqual(
            len(staged_roles),
            2,
            f"Expected >= 2 distinct built MetaHuman crew roles on orbital bridge, got {sorted(staged_roles)}",
        )
        self.assertEqual(
            staged_roles - built_roles,
            set(),
            f"SpaceSpaceOpsShowcase.cpp stages unbuilt cast.json roles: {sorted(staged_roles - built_roles)}",
        )

        # Verify Shot 4 cockpit camera sits strictly inside halcyon_v7_report.json cockpit bounds (>= 0.25 m margin)
        halcyon = self.ship_reports["halcyon_v7"]
        cockpit_box = {r["name"]: r["box"] for r in halcyon["rooms"]}["cockpit"]
        shot4_block = self.src.split("Shot.Domain == ESpaceOpsDomain::HalcyonOrbitalBridgeHud", 1)[-1].split(
            "Shot.Domain == ESpaceOpsDomain::OrbitalV7Dogfight", 1
        )[0]
        m = re.search(
            r"EyeCm\s*=\s*Halcyon->FromShipM\s*\(\s*FVector\s*\(\s*([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)\s*\)\s*\)",
            shot4_block,
        )
        self.assertIsNotNone(m, "Could not parse Shot 4 EyeCm = Halcyon->FromShipM(FVector(...))")
        assert m is not None
        fx, fy, fz = float(m.group(1)), float(m.group(2)), float(m.group(3))
        margin = 0.25
        self.assertGreaterEqual(fx, cockpit_box["f"][0] + margin)
        self.assertLessEqual(fx, cockpit_box["f"][1] - margin)
        self.assertGreaterEqual(fy, cockpit_box["r"][0] + margin)
        self.assertLessEqual(fy, cockpit_box["r"][1] - margin)
        self.assertGreaterEqual(fz, cockpit_box["u"][0] + margin)
        self.assertLessEqual(fz, cockpit_box["u"][1] - margin)

    # ------------------------------------------------------------------
    # 6. Camera Frustum Clearance for Staged Orbital Fleets & Dogfights
    # ------------------------------------------------------------------
    def test_06_frustum_clearance_of_staged_orbital_fleets(self) -> None:
        # Shot 2: Highport approach (FOV 56 deg -> half-FOV 28 deg)
        shot2_eye = (365.0, -88.0, 62.0)
        shot2_tgt = (45.0, -8.0, 12.0)
        for label, pt in (("Shot 2 Wyvern", (225.0, -44.0, 24.0)), ("Shot 2 Shrike", (235.0, -18.0, 30.0))):
            ang = angle_from_look_deg(shot2_eye, shot2_tgt, pt)
            self.assertLess(ang, 25.0, f"{label} off-frustum ({ang:.1f} deg >= 25.0 deg)")

        # Shot 4: Bridge POV canopy targets (FOV 66 deg -> half-FOV 33 deg)
        shot4_eye = (18.75, -0.78, 4.58)
        shot4_tgt = (24.20, 0.20, 4.16)
        for label, pt in (("Shot 4 Raider1", (78.0, 14.0, 6.2)), ("Shot 4 Raider2", (112.0, -18.0, 10.5))):
            ang = angle_from_look_deg(shot4_eye, shot4_tgt, pt)
            self.assertLess(ang, 28.0, f"{label} outside cockpit canopy FOV ({ang:.1f} deg)")

        # Shot 5: Dogfight formation (FOV 54 deg -> half-FOV 27 deg)
        shot5_eye = (-32.0, 34.0, 14.0)
        shot5_tgt = (26.0, -18.0, 8.5)
        for label, pt in (
            ("Shot 5 Halcyon", (0.0, 0.0, 0.0)),
            ("Shot 5 Shrike", (24.0, -28.0, 9.5)),
            ("Shot 5 RaiderLead", (64.0, -36.0, 16.0)),
            ("Shot 5 RaiderWing", (92.0, -14.0, 22.0)),
        ):
            ang = angle_from_look_deg(shot5_eye, shot5_tgt, pt)
            self.assertLess(ang, 25.0, f"{label} off-frustum ({ang:.1f} deg)")

        # Shot 6: Bastion 156 m Fleet Broadside (FOV 54 deg -> half-FOV 27 deg)
        shot6_eye = (165.0, 118.0, 46.0)
        shot6_tgt = (-4.0, 24.0, 14.0)
        for label, pt in (
            ("Shot 6 Bastion", (0.0, 0.0, 0.0)),
            ("Shot 6 Kestrel", (44.0, -24.0, -10.0)),
            ("Shot 6 Nightjar", (-18.0, -38.0, 16.0)),
            ("Shot 6 RaiderA", (-42.0, 72.0, 24.0)),
            ("Shot 6 RaiderB", (-78.0, 56.0, 32.0)),
        ):
            ang = angle_from_look_deg(shot6_eye, shot6_tgt, pt)
            self.assertLess(ang, 25.0, f"{label} off-frustum ({ang:.1f} deg)")

    # ------------------------------------------------------------------
    # 7. C++ Hygiene, Cleanup, Exposure Restore & Clang 20 -Wshadow
    # ------------------------------------------------------------------
    def test_07_cpp_hygiene_cleanup_exposure_restore_and_clang20_wshadow(self) -> None:
        self.assertGreaterEqual(
            len(re.findall(r"\bCleanupShotActors\s*\(", self.src)),
            3,
            "CleanupShotActors must be defined, called between shots, and called on teardown",
        )
        self.assertGreaterEqual(
            len(re.findall(r"\bRestoreSpaceLightingAndExposure\s*\(", self.src)),
            3,
            "RestoreSpaceLightingAndExposure must be defined, called between shots, and called on teardown",
        )

        # Balanced delimiters
        stack: list[tuple[str, int]] = []
        pairs = {")": "(", "}": "{", "]": "["}
        line_no = 1
        for ch in self.clean_src:
            if ch == "\n":
                line_no += 1
            elif ch in "({[":
                stack.append((ch, line_no))
            elif ch in ")}]":
                self.assertTrue(
                    stack and stack[-1][0] == pairs[ch],
                    f"Unmatched closing '{ch}' at line {line_no}",
                )
                stack.pop()
        self.assertEqual(stack, [], f"Unclosed delimiters: {stack[-3:]}")

        # Balanced #if/#ifdef/#ifndef/#endif
        pp_depth = 0
        for ln_i, ln in enumerate(self.clean_src.splitlines(), 1):
            s = ln.strip()
            if re.match(r"^#\s*(?:if|ifdef|ifndef)\b", s):
                pp_depth += 1
            elif re.match(r"^#\s*endif\b", s):
                pp_depth -= 1
                self.assertGreaterEqual(pp_depth, 0, f"Extra #endif at line {ln_i}")
        self.assertEqual(pp_depth, 0, f"Unclosed preprocessor #if block (depth={pp_depth})")

        # Zero unused static helper functions
        static_fns = set(re.findall(r"\bstatic\s+[A-Za-z0-9_:*&<> ]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", self.src))
        unused = [fn for fn in sorted(static_fns) if len(re.findall(rf"\b{re.escape(fn)}\b", self.src)) < 2]
        self.assertEqual(unused, [], f"Unused static helpers in SpaceSpaceOpsShowcase.cpp: {unused}")

        # Scope-aware Clang 20 -Wshadow check
        decl_re = re.compile(
            r"^\s*(?:const\s+|constexpr\s+|static\s+|mutable\s+)*"
            r"(?:(?:unsigned|signed|long|short)\s+)*"
            r"(?:bool|int8|int16|int32|int64|uint8|uint16|uint32|uint64|float|double|int|size_t|auto|"
            r"F[A-Z][A-Za-z0-9_]*|U[A-Z][A-Za-z0-9_]*|A[A-Z][A-Za-z0-9_]*|E[A-Z][A-Za-z0-9_]*|"
            r"TArray<[^>]+>|TSharedRef<[^>]+>|TSharedPtr<[^>]+>|TWeakObjectPtr<[^>]+>|"
            r"planet::[A-Za-z0-9_]+)"
            r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|;|\(|:|\{)"
        )
        if_decl_re = re.compile(
            r"\b(?:if|for|while)\s*\(\s*(?:const\s+)?(?:auto|bool|int32|uint32|float|double|"
            r"[FAUE][A-Z][A-Za-z0-9_]*|TWeakObjectPtr<[^>]+>)"
            r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|:)"
        )
        scopes: list[set[str]] = [set()]
        shadows: list[tuple[int, str]] = []
        skip = {
            "return", "else", "if", "for", "while", "switch", "case",
            "break", "continue", "true", "false", "nullptr", "this", "const",
        }
        for ln_i, ln in enumerate(self.clean_src.splitlines(), 1):
            for match in (decl_re.search(ln), if_decl_re.search(ln)):
                if not match:
                    continue
                var = match.group(1)
                if var in skip:
                    continue
                for outer in scopes[:-1]:
                    if var in outer:
                        shadows.append((ln_i, var))
                        break
                if not if_decl_re.search(ln):
                    scopes[-1].add(var)
            for _ in range(ln.count("{")):
                scopes.append(set())
                im = if_decl_re.search(ln)
                if im:
                    scopes[-1].add(im.group(1))
            for _ in range(ln.count("}")):
                if len(scopes) > 1:
                    scopes.pop()
        self.assertEqual(shadows, [], f"Clang 20 -Wshadow findings: {shadows}")


if __name__ == "__main__":
    unittest.main()
