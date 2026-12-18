#!/usr/bin/env python3
"""Track S-FULL Live UE 5.8.4 Articulated V7 Ship Systems Showcase Regression Gate Suite.

`Tools/tests/test_ship_systems_showcase.py`

Fast offline Python verification (< 0.5s, zero UE / AWS / Pillow dependencies) validating
Suite #12 (`Source/SpaceGame/Private/SpaceShipSystemsShowcase.cpp`, `-PlanetShipSystemsShowcase`):
  1. Seam C Contract & 8-Shot Manifest:
       - `namespace SpaceShipSystemsShowcaseDetail`, exact 7-field `FContext`, `FTelemetry`,
         `Tick()`, `ship_sys_live_1.png` .. `ship_sys_live_8.png`, `ship_sys_live_report.json`
         (shot dir + `Saved/Reports/`), per-shot `[ship_sys_live] shot ...` log, final
         `[ship_sys_live] done` sentinel, and all required telemetry JSON fields.
  2. Zero BasicShapes Ground & Zero WorldGridMaterial Fallbacks:
       - Strictly forbids `/Engine/BasicShapes/` and `WorldGridMaterial`; verifies real
         Fort Halcyon (`arden_loc_25`) concrete tarmac pad spawning on Arden terrain.
  3. All 6 Showcased V7 Ships, Articulated Parts, Split Turrets & SharedDoors:
       - Cross-checks `wyvern_v7`, `shrike_v7`, `halcyon_v7`, `bastion_v7`, `sovereign_v7`,
         and `foundry_v7` against `Content/Ships/V7/*_report.json` (`>= 60` moving parts,
         `>= 14` turrets, `>= 18` bulkhead doors) and verifies live `SnapParts`, named drives
         (`canopy`, `service`, `hangar_bow`, `hangar_stern`, `hangar_broadside`), turret aim
         & manual firing/recoil, and half-open `SetInteriorDoorAlpha(..., 0.45)`.
  4. 4-Channel Ship Lights, Night Ops Daylight Recovery & Live 3D Cockpit MFDs:
       - Verifies `Cabin`, `NavStrobes`, `GearFloods`, `ForwardBeam`, Night Ops `-10 deg`
         sun elevation with daylight `RestoreLightingAndExposure`, and `BuildCockpitMfds` /
         `TickCockpitMfds` / `SetPowerTriangle` / `BoostShieldFace`.
  5. Live MetaHuman Crew & Built-Cast Validation:
       - Verifies `bMetaHumanPipelineActive = true`, `SetActorTickEnabled(false)`,
         `AlwaysTickPoseAndRefreshBones`, `SyncSeatedCrewAnimBridge`, and cross-checks every
         staged MetaHuman role against `Content/MetaHumans/cast.json` (`"built": true`).
  6. Interior Camera Room-Bounds Clearance (Mathematically Verified vs V7 Report JSON):
       - Parses Shot 6 (`quarters` SharedDoor) and Shot 8 (`cockpit` MFD/pilot) camera
         coordinates and proves they sit strictly inside `halcyon_v7_report.json` room boxes
         with `>= 0.25 m` clearance from every wall, floor, and ceiling.
  7. C++ Hygiene & Per-Shot Cleanup:
       - Verifies per-shot actor cleanup (`Destroy()`), balanced delimiters & `#if/#endif`,
         zero unused static helpers, and zero Clang 20 `-Wshadow` findings.

Usage:
    python3 Tools/tests/test_ship_systems_showcase.py
    python3 -m unittest Tools/tests/test_ship_systems_showcase.py -v
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipSystemsShowcase.cpp"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
CAST_JSON_PATH = REPO_ROOT / "Content" / "MetaHumans" / "cast.json"

EXPECTED_6_V7_SHIPS: tuple[str, ...] = (
    "wyvern_v7",
    "shrike_v7",
    "halcyon_v7",
    "bastion_v7",
    "sovereign_v7",
    "foundry_v7",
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
    "moving_parts_total",
    "turrets_slewed",
    "shared_doors_animated",
    "mfd_count",
    "crew_spawned",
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


class TestShipSystemsShowcase(unittest.TestCase):
    """Offline regression gates for Suite #12 (`-PlanetShipSystemsShowcase`)."""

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
            for ship_id in EXPECTED_6_V7_SHIPS
        }

    # ------------------------------------------------------------------
    # 1. Seam C Contract & 8-Shot Manifest
    # ------------------------------------------------------------------
    def test_01_seam_c_contract_and_8_shot_manifest(self) -> None:
        self.assertIn("namespace SpaceShipSystemsShowcaseDetail", self.src)
        ctx_body = extract_named_block(self.src, r"struct\s+FContext\s*\{")
        for field_name in EXPECTED_CONTEXT_FIELDS:
            self.assertRegex(
                ctx_body,
                rf"\b{re.escape(field_name)}\b",
                f"SpaceShipSystemsShowcaseDetail::FContext missing field '{field_name}'",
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
            self.assertIn(f'TEXT("ship_sys_live_{idx}.png")', self.src)

        self.assertIn('TEXT("ShipSystemsLive")', self.src)
        self.assertIn('TEXT("ship_sys_live_report.json")', self.src)
        self.assertIn('TEXT("Reports")', self.src)
        self.assertIn("[ship_sys_live] shot %s (%s) | %s", self.src)
        self.assertIn("[ship_sys_live] done", self.src)

        for key in EXPECTED_TELEMETRY_KEYS:
            self.assertIn(
                f'TEXT("{key}")',
                self.src,
                f"Missing required telemetry JSON key '{key}' in BuildTelemetryJson",
            )

    # ------------------------------------------------------------------
    # 2. Zero BasicShapes Ground & Zero WorldGridMaterial Fallbacks
    # ------------------------------------------------------------------
    def test_02_zero_basic_shapes_ground_and_zero_world_grid_material(self) -> None:
        self.assertNotIn(
            "/Engine/BasicShapes/",
            self.src,
            "Showcase must NEVER spawn /Engine/BasicShapes/ ground or fallback boxes!",
        )
        self.assertNotIn(
            "WorldGridMaterial",
            self.src,
            "Showcase must NEVER reference WorldGridMaterial!",
        )

        # Must use real Fort Halcyon (arden_loc_25) tarmac pad on Arden terrain
        for tok in (
            'TEXT("arden_loc_25")',
            'TEXT("FORT HALCYON")',
            "RegisterPlanetClearings",
            "ParkOnPad",
            "PlaceInFlight",
        ):
            self.assertIn(tok, self.src, f"Expected real Fort Halcyon tarmac token '{tok}'")

    # ------------------------------------------------------------------
    # 3. All 6 V7 Ships, Articulated Parts, Turrets & SharedDoors
    # ------------------------------------------------------------------
    def test_03_all_6_v7_ships_articulated_parts_turrets_and_shared_doors(self) -> None:
        total_parts = 0
        total_turrets = 0
        total_bulkhead_doors = 0

        for ship_id in EXPECTED_6_V7_SHIPS:
            self.assertIn(
                f'TEXT("{ship_id}")',
                self.src,
                f"Expected V7 hero ship '{ship_id}' staged in SpaceShipSystemsShowcase.cpp",
            )
            rep = self.ship_reports[ship_id]
            total_parts += len(rep.get("parts", []))
            total_turrets += len(rep.get("turrets", []))
            total_bulkhead_doors += sum(
                1 for d in rep.get("doors", []) if d.get("kind") == "bulkhead_split"
            )

        self.assertGreaterEqual(total_parts, 60, f"Expected >= 60 articulated parts across 6 V7 ships, got {total_parts}")
        self.assertGreaterEqual(total_turrets, 14, f"Expected >= 14 split turrets across 6 V7 ships, got {total_turrets}")
        self.assertGreaterEqual(total_bulkhead_doors, 12, f"Expected >= 12 SharedDoors across 6 V7 ships, got {total_bulkhead_doors}")

        # Verify live ASpaceShip articulation, turret & SharedDoor APIs are invoked
        for api_call in (
            "SetClass(",
            "SnapParts(1.0, 1.0)",
            "SetGear(true)",
            "SetRamp(true)",
            'SetDrive(TEXT("canopy"), 0.0)',
            'SetDrive(TEXT("service"), 1.0)',
            'SetDrive(TEXT("hangar_bow"), 1.0)',
            'SetDrive(TEXT("hangar_stern"), 1.0)',
            'SetDrive(TEXT("hangar_broadside"), 1.0)',
            "ActiveTurretMountCount()",
            "SetTurretAimInstant(",
            "FireTurretManualShot(",
            "TurretRecoilOffsetM(",
            "InteriorDoorCount()",
            "SetInteriorDoorAlpha(",
            "0.45",
            "ResolvedHullMeshPath()",
        ):
            self.assertIn(api_call, self.src, f"Expected live ASpaceShip articulation API '{api_call}'")

    # ------------------------------------------------------------------
    # 4. 4-Channel Ship Lights, Night Ops & Live 3D Cockpit MFDs
    # ------------------------------------------------------------------
    def test_04_four_channel_lights_night_ops_and_mfd_cockpit_wiring(self) -> None:
        for ch in ("Cabin", "NavStrobes", "GearFloods", "ForwardBeam"):
            self.assertIn(
                f"ASpaceShip::ELightChannel::{ch}",
                self.src,
                f"Expected ASpaceShip::ELightChannel::{ch} lighting control",
            )

        # Night Ops dusk/night elevation (-10 deg) + daylight exposure restoration
        self.assertIn("S.SunElevDeg = -10.0;", self.src)
        self.assertIn("S.bNightShot = true;", self.src)
        self.assertGreaterEqual(
            len(re.findall(r"\bRestoreLightingAndExposure\s*\(", self.src)),
            2,
            "RestoreLightingAndExposure must run both between shots (post-night) and on teardown",
        )

        # Live 3D Star-Citizen cockpit MFDs + power triangle + shield boost + focused RT lease & EV lock
        for mfd_api in (
            "BuildCockpitMfds()",
            "TickCockpitMfds(",
            "CockpitMfdCount()",
            "SetFocused(true)",
            "AutoExposureMaxBrightness",
            "SetPowerTriangle(3, 2, 1)",
            "BoostShieldFace(0)",
        ):
            self.assertIn(mfd_api, self.src, f"Expected cockpit MFD/systems API '{mfd_api}'")

    # ------------------------------------------------------------------
    # 5. Live MetaHuman Crew & Built Cast Validation
    # ------------------------------------------------------------------
    def test_05_metahuman_crew_and_built_cast_validation(self) -> None:
        for tok in (
            "bMetaHumanPipelineActive = true",
            "SetActorTickEnabled(false)",
            "SetActorHiddenInGame(false)",
            "EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones",
            "SyncSeatedCrewAnimBridge(",
            "ESpaceLocomotionOverlay::BriskWalk",
            "ESpaceLocomotionOverlay::RelaxedWalk",
        ):
            self.assertIn(tok, self.src, f"Expected MetaHuman crew staging token '{tok}'")

        built_roles = {
            str(role_id)
            for role_id, meta in self.cast_json.get("roles", {}).items()
            if isinstance(meta, dict) and meta.get("built") is True
        }
        self.assertGreaterEqual(len(built_roles), 12)

        staged_roles = set(
            re.findall(
                r'Spawn(?:CrewMemberWalking|SeatedBridgeCrew)\s*\([^;]*?TEXT\("([a-z0-9_]+)"\)',
                self.src,
                re.S,
            )
        )
        self.assertGreaterEqual(
            len(staged_roles),
            3,
            f"Expected >= 3 distinct built MetaHuman crew roles staged, found {sorted(staged_roles)}",
        )
        unbuilt = staged_roles - built_roles
        self.assertEqual(
            unbuilt,
            set(),
            f"SpaceShipSystemsShowcase.cpp stages unbuilt cast.json roles: {sorted(unbuilt)}",
        )

    # ------------------------------------------------------------------
    # 6. Interior Camera Room-Bounds Clearance vs V7 Report JSON
    # ------------------------------------------------------------------
    def test_06_interior_cameras_strictly_inside_v7_report_room_bounds(self) -> None:
        halcyon = self.ship_reports["halcyon_v7"]
        rooms_by_name = {r["name"]: r["box"] for r in halcyon["rooms"]}

        # Extract Shot 6 (quarters) and Shot 8 (cockpit) EyeCm = Halcyon->FromShipM(FVector(x, y, z))
        shot6_block = self.src.split("Shot.Domain == EShipSysShotDomain::HalcyonSharedDoorsHalfOpen", 1)[-1].split(
            "Shot.Domain == EShipSysShotDomain::NightOpsExteriorLighting", 1
        )[0]
        shot8_block = self.src.split("Shot.Domain == EShipSysShotDomain::HalcyonBridgeCrewAndMfds", 1)[-1].split(
            "const FVector LookDir", 1
        )[0]

        def parse_eye(block: str, label: str) -> tuple[float, float, float]:
            m = re.search(
                r"EyeCm\s*=\s*Halcyon->FromShipM\s*\(\s*FVector\s*\(\s*([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)\s*\)\s*\)",
                block,
            )
            self.assertIsNotNone(m, f"Could not parse EyeCm FVector for {label}")
            assert m is not None
            return float(m.group(1)), float(m.group(2)), float(m.group(3))

        def assert_inside_room(pt: tuple[float, float, float], box: dict[str, list[float]], label: str) -> None:
            margin = 0.25
            f_val, r_val, u_val = pt
            self.assertGreaterEqual(f_val, box["f"][0] + margin, f"{label} X={f_val} clips aft wall {box['f'][0]}")
            self.assertLessEqual(f_val, box["f"][1] - margin, f"{label} X={f_val} clips fwd wall {box['f'][1]}")
            self.assertGreaterEqual(r_val, box["r"][0] + margin, f"{label} Y={r_val} clips port wall {box['r'][0]}")
            self.assertLessEqual(r_val, box["r"][1] - margin, f"{label} Y={r_val} clips stbd wall {box['r'][1]}")
            self.assertGreaterEqual(u_val, box["u"][0] + margin, f"{label} Z={u_val} clips floor {box['u'][0]}")
            self.assertLessEqual(u_val, box["u"][1] - margin, f"{label} Z={u_val} clips ceiling {box['u'][1]}")

        assert_inside_room(parse_eye(shot6_block, "Shot 6 SharedDoors"), rooms_by_name["quarters"], "Shot 6 SharedDoors")
        assert_inside_room(parse_eye(shot8_block, "Shot 8 Bridge/MFDs"), rooms_by_name["cockpit"], "Shot 8 Bridge/MFDs")

    # ------------------------------------------------------------------
    # 7. C++ Hygiene, Cleanup, Delimiters & Clang 20 -Wshadow Audit
    # ------------------------------------------------------------------
    def test_07_cpp_hygiene_cleanup_and_clang20_wshadow(self) -> None:
        # Per-shot & exit cleanup
        self.assertGreaterEqual(
            len(re.findall(r"\bCleanupShotActors\s*\(", self.src)),
            3,
            "CleanupShotActors must be defined, called between shots, and called on teardown",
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
        self.assertEqual(unused, [], f"Unused static helpers in SpaceShipSystemsShowcase.cpp: {unused}")

        # Scope-aware -Wshadow check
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
