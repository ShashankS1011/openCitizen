#!/usr/bin/env python3
"""Offline verification gate for NPC Held Props & Weapon Socket Calibration.

Validates:
1. Every HeldPropId referenced in prop_interaction_registry.json, SpaceNpcSchedule.cpp,
   SpaceNpcLivingShowcase.cpp, SpaceCombatShowcase.cpp, SpaceNpcMind.cpp, and SpaceCharacter.cpp
   (plus weapon_rifle, weapon_pistol, prop_wrench, prop_scanner, prop_clipboard) has an explicit
   calibrated FSpaceHeldPropMountSpec entry in SpaceMetaHuman::HeldPropMountCatalog().
2. Every referenced /Game/... UStaticMesh path exists as a real .uasset on disk under Content/.
3. Every entry has positive scale and realistic physical max dimension (0.08..1.05 m), verified
   against both its declared PhysicalMaxDimM and actual binary .glb bounds in SourceAssets/.
4. Every weapon and two-handed entry defines a valid non-zero LeftHandForegripLocalCm offset,
   and canonical HandGrip_R -> hand_r bridge math places weapon grips inside the palm hollow
   (-7.012, +2.049, 0.0) cm with barrels pointing distally along hand_r -X (never sideways or
   through the wrist) and cargo crate handles spanning realistically to the left palm.
5. Public C++ API contract on SpaceMetaHuman and ASpaceNpc (SyncHeldPropVisual,
   GetHeldPropMeshComponent, GetHeldPropLeftHandTargetWorld) and live wiring in SpaceNpcMind.cpp.
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
SOURCE_ASSETS_DIR = REPO_ROOT / "SourceAssets"
PROP_REGISTRY_JSON = CONTENT_DIR / "Animation" / "SmartObjects" / "prop_interaction_registry.json"

METAHUMAN_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceMetaHuman.h"
METAHUMAN_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceMetaHuman.cpp"
SITE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSite.h"
NPC_MIND_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcMind.cpp"
NPC_SCHEDULE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcSchedule.cpp"
LIVING_SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcLivingShowcase.cpp"
COMBAT_SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCombatShowcase.cpp"
CHARACTER_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCharacter.cpp"

REQUIRED_CANONICAL_IDS = {
    "weapon_rifle",
    "weapon_pistol",
    "prop_tea_cup",
    "prop_coffee_cup",
    "prop_spice_tea_cup",
    "prop_tin_mug",
    "prop_cocktail_glass",
    "prop_noodle_bowl",
    "prop_cargo_crate",
    "prop_cargo_crate_small",
    "prop_datapad",
    "prop_wrench_tool",
    "prop_wrench",
    "prop_scanner",
    "prop_clipboard",
    "prop_serving_cloth",
}

IGNORED_NON_HELD_PROP_TOKENS = {
    "prop_definitions_loaded",
    "prop_interaction_registry",
    "prop_smart_objects",
}

_VEC_RE = r"(?:FVector\(([^)]+)\)|FVector::ZeroVector|FVector::OneVector)"
_ROT_RE = r"(?:FRotator\(([^)]+)\)|FRotator::ZeroRotator)"
_ADD_ENTRY_RE = re.compile(
    r'Add\(\s*TEXT\("([^"]+)"\)\s*,'
    r'\s*TEXT\("([^"]+)"\)\s*,'
    r'\s*' + _VEC_RE + r'\s*,'
    r'\s*' + _ROT_RE + r'\s*,'
    r'\s*' + _VEC_RE + r'\s*,'
    r'\s*' + _VEC_RE + r'\s*,'
    r'\s*' + _ROT_RE + r'\s*,'
    r'\s*' + _VEC_RE + r'\s*,'
    r'\s*(true|false)\s*,'
    r'\s*TEXT\("([^"]+)"\)\s*,'
    r'\s*([0-9.]+)f?\s*\)',
    re.MULTILINE,
)


def _parse_vec(raw: str | None, fallback_zero: bool = True) -> tuple[float, float, float]:
    if raw is None:
        return (0.0, 0.0, 0.0) if fallback_zero else (1.0, 1.0, 1.0)
    parts = [float(p.strip().rstrip("f")) for p in raw.split(",")]
    if len(parts) == 1:
        return (parts[0], parts[0], parts[0])
    assert len(parts) == 3, f"Expected 3 vector components, got: {raw}"
    return (parts[0], parts[1], parts[2])


def _parse_rot(raw: str | None) -> tuple[float, float, float]:
    if raw is None:
        return (0.0, 0.0, 0.0)
    parts = [float(p.strip().rstrip("f")) for p in raw.split(",")]
    assert len(parts) == 3, f"Expected 3 rotator components, got: {raw}"
    return (parts[0], parts[1], parts[2])


def parse_cpp_mount_catalog() -> list[dict]:
    src = METAHUMAN_CPP.read_text(encoding="utf-8")
    start = src.find("SpaceMetaHuman::HeldPropMountCatalog()")
    assert start != -1, "HeldPropMountCatalog() missing from SpaceMetaHuman.cpp"
    end = src.find("bool SpaceMetaHuman::FindHeldPropMountSpec", start)
    assert end != -1, "FindHeldPropMountSpec() missing after HeldPropMountCatalog()"
    block = src[start:end]

    entries: list[dict] = []
    for m in _ADD_ENTRY_RE.finditer(block):
        prop_id = m.group(1)
        mesh_path = m.group(2)
        rel_loc = _parse_vec(m.group(3), fallback_zero=True)
        rel_rot = _parse_rot(m.group(4))
        rel_scale = _parse_vec(m.group(5), fallback_zero=False)
        left_fg = _parse_vec(m.group(6), fallback_zero=True)
        left_fg_rot = _parse_rot(m.group(7))
        muzzle = _parse_vec(m.group(8), fallback_zero=True)
        two_handed = m.group(9) == "true"
        socket = m.group(10)
        phys_dim = float(m.group(11))
        entries.append(
            {
                "prop_id": prop_id,
                "mesh_path": mesh_path,
                "rel_loc_cm": rel_loc,
                "rel_rot_deg": rel_rot,
                "rel_scale": rel_scale,
                "left_foregrip_cm": left_fg,
                "left_foregrip_rot_deg": left_fg_rot,
                "muzzle_cm": muzzle,
                "two_handed": two_handed,
                "socket": socket,
                "physical_max_dim_m": phys_dim,
            }
        )
    return entries


def game_mesh_path_to_uasset(mesh_path: str) -> Path:
    assert mesh_path.startswith("/Game/"), f"Mesh path must start with /Game/: {mesh_path}"
    pkg = mesh_path.split(".", 1)[0]
    rel = pkg[len("/Game/"):]
    return CONTENT_DIR / (rel + ".uasset")


def read_glb_ue_size_m(glb_path: Path) -> tuple[float, float, float] | None:
    data = glb_path.read_bytes()
    if data[:4] != b"glTF":
        return None
    length = struct.unpack_from("<I", data, 8)[0]
    off = 12
    jchunk = None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        off += 8
        if ctype == 0x4E4F534A:
            jchunk = json.loads(data[off : off + clen].decode("utf-8"))
            break
        off += clen
    if not jchunk:
        return None
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    acc = jchunk.get("accessors", [])
    for m in jchunk.get("meshes", []):
        for prim in m.get("primitives", []):
            pi = prim.get("attributes", {}).get("POSITION")
            if pi is not None and "min" in acc[pi]:
                for i in range(3):
                    mins[i] = min(mins[i], acc[pi]["min"][i])
                    maxs[i] = max(maxs[i], acc[pi]["max"][i])
    if mins[0] > 1e8:
        return None
    # glTF (+X, +Y up, +Z) -> UE (+X, +Y = glTF +Z, +Z up = glTF +Y)
    return (maxs[0] - mins[0], maxs[2] - mins[2], maxs[1] - mins[1])


def index_source_glbs() -> dict[str, Path]:
    out: dict[str, Path] = {}
    for g in SOURCE_ASSETS_DIR.rglob("*.glb"):
        if not g.name.endswith("_c.glb"):
            out[g.stem.lower()] = g
    return out


def rot_yaw_ue(yaw_deg: float, v: tuple[float, float, float]) -> tuple[float, float, float]:
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


def apply_yaw_tf(
    loc: tuple[float, float, float],
    yaw_deg: float,
    scale: tuple[float, float, float],
    p: tuple[float, float, float],
) -> tuple[float, float, float]:
    ps = (p[0] * scale[0], p[1] * scale[1], p[2] * scale[2])
    pr = rot_yaw_ue(yaw_deg, ps)
    return (pr[0] + loc[0], pr[1] + loc[1], pr[2] + loc[2])


class TestNpcHeldPropMapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = parse_cpp_mount_catalog()
        cls.by_id = {e["prop_id"]: e for e in cls.catalog}
        cls.glbs = index_source_glbs()

    def test_catalog_non_empty_and_unique_ids(self) -> None:
        self.assertGreaterEqual(len(self.catalog), len(REQUIRED_CANONICAL_IDS))
        ids = [e["prop_id"] for e in self.catalog]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate PropId entries in HeldPropMountCatalog()")

    def test_all_registry_and_cpp_held_prop_ids_are_mapped(self) -> None:
        reg = json.loads(PROP_REGISTRY_JSON.read_text(encoding="utf-8"))
        registry_ids: set[str] = set()
        for prop in reg.get("props", []):
            for slot in prop.get("slots", []):
                for pid in slot.get("held_prop_pool", []):
                    registry_ids.add(pid)
        self.assertTrue(registry_ids, "prop_interaction_registry.json held_prop_pool should not be empty")

        cpp_ids: set[str] = set()
        for src_path in (
            NPC_SCHEDULE_CPP,
            LIVING_SHOWCASE_CPP,
            COMBAT_SHOWCASE_CPP,
            NPC_MIND_CPP,
            CHARACTER_CPP,
        ):
            txt = src_path.read_text(encoding="utf-8")
            for tok in re.findall(r'"((?:prop|weapon)_[a-z0-9_]+)"', txt):
                if tok not in IGNORED_NON_HELD_PROP_TOKENS:
                    cpp_ids.add(tok)

        all_required = registry_ids | cpp_ids | REQUIRED_CANONICAL_IDS
        missing = sorted(all_required - set(self.by_id.keys()))
        self.assertEqual(
            missing,
            [],
            f"HeldPropIds missing from SpaceMetaHuman::HeldPropMountCatalog(): {missing}",
        )

    def test_all_referenced_mesh_uassets_exist_on_disk(self) -> None:
        for entry in self.catalog:
            uasset = game_mesh_path_to_uasset(entry["mesh_path"])
            self.assertTrue(
                uasset.is_file(),
                f"{entry['prop_id']} references missing uasset {uasset} (from {entry['mesh_path']})",
            )

    def test_realistic_physical_scales_and_glb_bounds_match(self) -> None:
        for entry in self.catalog:
            pid = entry["prop_id"]
            sx, sy, sz = entry["rel_scale"]
            self.assertGreater(sx, 0.0, f"{pid} scale X must be > 0")
            self.assertGreater(sy, 0.0, f"{pid} scale Y must be > 0")
            self.assertGreater(sz, 0.0, f"{pid} scale Z must be > 0")
            self.assertGreaterEqual(entry["physical_max_dim_m"], 0.08, f"{pid} physical dim < 0.08 m")
            self.assertLessEqual(entry["physical_max_dim_m"], 1.05, f"{pid} physical dim > 1.05 m")

            # Cross-check against real binary .glb bounds in SourceAssets/
            asset_name = entry["mesh_path"].split("/")[-1].split(".")[0]
            stem = asset_name[3:].lower() if asset_name.startswith("SM_") else asset_name.lower()
            glb = self.glbs.get(stem)
            self.assertIsNotNone(glb, f"Expected source GLB for {asset_name} ({pid}) to verify real-world bounds")
            raw_size = read_glb_ue_size_m(glb)
            self.assertIsNotNone(raw_size, f"Failed to parse GLB bounds for {glb}")
            scaled_dims = (raw_size[0] * sx, raw_size[1] * sy, raw_size[2] * sz)
            actual_max_m = max(scaled_dims)
            self.assertGreaterEqual(
                actual_max_m,
                0.08,
                f"{pid} actual scaled GLB max dim {actual_max_m:.3f} m < 0.08 m",
            )
            self.assertLessEqual(
                actual_max_m,
                1.05,
                f"{pid} actual scaled GLB max dim {actual_max_m:.3f} m > 1.05 m",
            )
            self.assertAlmostEqual(
                actual_max_m,
                entry["physical_max_dim_m"],
                delta=0.025,
                msg=f"{pid} PhysicalMaxDimM={entry['physical_max_dim_m']} disagrees with scaled GLB max={actual_max_m:.3f} m",
            )

    def test_two_handed_and_weapon_foregrip_calibration(self) -> None:
        # Canonical SK_Mannequin HandGrip_R in hand_r frame
        grip_loc = (-7.012, 2.049, 0.0)
        grip_yaw = 90.0

        for pid in ("weapon_rifle", "weapon_pistol", "prop_cargo_crate_small", "prop_cargo_crate"):
            e = self.by_id[pid]
            self.assertTrue(e["two_handed"], f"{pid} must have bTwoHanded = true")
            fg = e["left_foregrip_cm"]
            fg_len = math.sqrt(fg[0] ** 2 + fg[1] ** 2 + fg[2] ** 2)
            self.assertGreater(fg_len, 1.0, f"{pid} must define a valid non-zero LeftHandForegripLocalCm")

        # Verify weapon_rifle grip lands inside palm hollow (not wrist!), barrel points distally (-X in hand_r),
        # left-hand foregrip palm sits strictly ahead of the magazine (X >= 24.0 cm) onto the rubber handguard ribs,
        # and LeftHandForegripLocalRotDeg carries Lyra's non-zero palm-up handguard cradle rotation.
        rifle = self.by_id["weapon_rifle"]
        rifle_grip_handr = apply_yaw_tf(
            grip_loc, grip_yaw, (1, 1, 1),
            apply_yaw_tf(rifle["rel_loc_cm"], rifle["rel_rot_deg"][1], rifle["rel_scale"], (0, 0, 0)),
        )
        rifle_muzzle_handr = apply_yaw_tf(
            grip_loc, grip_yaw, (1, 1, 1),
            apply_yaw_tf(rifle["rel_loc_cm"], rifle["rel_rot_deg"][1], rifle["rel_scale"], rifle["muzzle_cm"]),
        )
        rifle_fg_handr = apply_yaw_tf(
            grip_loc, grip_yaw, (1, 1, 1),
            apply_yaw_tf(rifle["rel_loc_cm"], rifle["rel_rot_deg"][1], rifle["rel_scale"], rifle["left_foregrip_cm"]),
        )
        # Grip inside palm (-7 cm from wrist, +2 cm into palm)
        self.assertAlmostEqual(rifle_grip_handr[0], -7.012, delta=0.5)
        self.assertAlmostEqual(rifle_grip_handr[1], 2.049, delta=0.5)
        # Barrel points distally along hand_r -X (allowing small Lyra wrist-rake compensation)
        self.assertLess(rifle_muzzle_handr[0], -50.0)
        self.assertAlmostEqual(rifle_muzzle_handr[1], 2.049, delta=3.0)
        self.assertGreater(rifle_muzzle_handr[2], 5.0)
        # Foregrip palm sits >= 24 cm forward of right palm (strictly ahead of magazine X=8.4..17.2 cm!)
        self.assertGreaterEqual(rifle["left_foregrip_cm"][0], 24.0)
        self.assertAlmostEqual(rifle_grip_handr[0] - rifle_fg_handr[0], 25.5, delta=1.5)
        self.assertGreater(
            sum(abs(a) for a in rifle["left_foregrip_rot_deg"]),
            40.0,
            "weapon_rifle must define Lyra palm-up foregrip rotation (not ZeroRotator!)",
        )

        # Verify weapon_pistol grip, muzzle & non-zero Lyra Weaver support rotation
        pistol = self.by_id["weapon_pistol"]
        pistol_muzzle_handr = apply_yaw_tf(
            grip_loc, grip_yaw, (1, 1, 1),
            apply_yaw_tf(pistol["rel_loc_cm"], pistol["rel_rot_deg"][1], pistol["rel_scale"], pistol["muzzle_cm"]),
        )
        self.assertLess(pistol_muzzle_handr[0], -20.0)
        self.assertAlmostEqual(pistol_muzzle_handr[1], 2.049, delta=2.5)
        self.assertGreater(pistol_muzzle_handr[2], 4.0)
        self.assertGreater(
            sum(abs(a) for a in pistol["left_foregrip_rot_deg"]),
            40.0,
            "weapon_pistol must define Lyra Weaver support hand rotation (not ZeroRotator!)",
        )

        # Verify cargo crates span shoulder-width (38..52 cm) cleanly from right palm into left palm (+X in HandGrip_R)
        for crate_id in ("prop_cargo_crate_small", "prop_cargo_crate"):
            crate = self.by_id[crate_id]
            left_in_grip = apply_yaw_tf(
                crate["rel_loc_cm"], crate["rel_rot_deg"][1], crate["rel_scale"], crate["left_foregrip_cm"]
            )
            self.assertGreaterEqual(left_in_grip[0], 38.0, f"{crate_id} left handle span too narrow: {left_in_grip}")
            self.assertLessEqual(left_in_grip[0], 52.0, f"{crate_id} left handle span too wide: {left_in_grip}")
            self.assertAlmostEqual(left_in_grip[2], 0.0, delta=2.0, msg=f"{crate_id} left handle height misaligned")

    def test_cpp_public_api_and_runtime_wiring(self) -> None:
        mh_h = METAHUMAN_H.read_text(encoding="utf-8")
        mh_cpp = METAHUMAN_CPP.read_text(encoding="utf-8")
        site_h = SITE_H.read_text(encoding="utf-8")
        mind_cpp = NPC_MIND_CPP.read_text(encoding="utf-8")

        for tok in (
            "struct SPACEGAME_API FSpaceHeldPropMountSpec",
            "CanonicalHandGripInHandR()",
            "HeldPropMountCatalog()",
            "FindHeldPropMountSpec(",
            "ResolveHeldPropAttachment(",
        ):
            self.assertIn(tok, mh_h, f"Missing '{tok}' in SpaceMetaHuman.h")

        self.assertIn("FVector(-7.012, 2.049, 0.0)", mh_cpp, "Missing verified SK_Mannequin HandGrip_R palm offset")
        self.assertIn("BodyMesh->DoesSocketExist(SocketGripR)", mh_cpp, "Must check HandGrip_R existence before hand_r fallback")

        for tok in (
            "void SyncHeldPropVisual(FName InHeldPropId);",
            "UStaticMeshComponent* GetHeldPropMeshComponent() const",
            "bool GetHeldPropLeftHandTargetWorld(FVector& OutWorldCm, FRotator& OutWorldRot) const;",
            "TObjectPtr<UStaticMeshComponent> HeldPropMeshComp;",
        ):
            self.assertIn(tok, site_h, f"Missing '{tok}' on ASpaceNpc in SpaceSite.h")

        for tok in (
            "void ASpaceNpc::SyncHeldPropVisual(",
            "bool ASpaceNpc::GetHeldPropLeftHandTargetWorld(",
            "SpaceMetaHuman::ResolveHeldPropAttachment(",
            "SyncHeldPropVisual(OutBridge.HeldPropId);",
            "SyncHeldPropVisual(bUsePistol ? WeaponPistol : WeaponRifle);",
        ):
            self.assertIn(tok, mind_cpp, f"Missing '{tok}' in SpaceNpcMind.cpp")


if __name__ == "__main__":
    unittest.main(verbosity=2)
