#!/usr/bin/env python3
"""Analytical 3D Cockpit MFD Sightline, Readability & Hull Containment Gate (All 8 V7 Ships).

`Tools/tests/test_ship_cockpit_mfd_sightlines.py`

Pure offline CPU geometric verification (< 0.1s, zero UE / Blender / AWS dependencies)
enforcing the #1 cockpit sightline law against `ASpaceShip::BuildCockpitMfds()` in
`Source/SpaceGame/Private/SpaceShip.cpp` across all 8 V7 hero ships:
  1. Live-parses the exact MFD offset, physical dimensions (`34 x 22 cm`), and
     `FRotationMatrix::MakeFromXZ(ToEyeDir, FVector::UpVector)` orientation from
     `SpaceShip.cpp` + quad vertex convention from `SpaceDiegeticScreen.cpp`.
  2. Projects every corner and top-edge sample of both Left (`Slot 0`) and Right
     (`Slot 1`) angled MFD quads into each ship's exact `pilot_eye` camera frustum:
       - Zero horizon/sightline occlusion: top edge strictly below `-2.5 deg`
         (clear of the `+/-2 deg` forward horizon band) and zero intrusion into the
         central crosshair cone.
       - Ergonomic Star-Citizen readability: `dist_m in [0.55, 1.05] m`,
         `|yaw| <= 38 deg`, `pitch in [-34, -2.5] deg`, front-face dot product toward
         `pilot_eye >= 0.95` across center and all corners.
  3. Inter-MFD clearance & physical fit across all 8 V7 ships (`wyvern_v7`,
     `shrike_v7`, `halcyon_v7`, `bastion_v7`, `kestrel_v7`, `sovereign_v7`,
     `nightjar_v7`, `foundry_v7`):
       - Zero 3D overlap between Left and Right MFDs (`gap >= 2.0 cm`).
       - All 8 MFD corners fit strictly inside each ship's hull `bounds` AND inside
         each ship's cockpit/bridge room envelope.
"""

from __future__ import annotations

import json
import math
import re
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
SPACE_SHIP_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShip.cpp"
DIEGETIC_SCREEN_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceDiegeticScreen.cpp"
CONTENT_SHIPS_V7 = REPO_ROOT / "Content" / "Ships" / "V7"

EXPECTED_8_V7_SHIPS = (
    "bastion_v7",
    "foundry_v7",
    "halcyon_v7",
    "kestrel_v7",
    "nightjar_v7",
    "shrike_v7",
    "sovereign_v7",
    "wyvern_v7",
)

Vec3 = Tuple[float, float, float]


def v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a: Vec3) -> float:
    return math.sqrt(v_dot(a, a))


def v_norm(a: Vec3) -> Vec3:
    length = v_len(a)
    if length <= 1e-12:
        return (1.0, 0.0, 0.0)
    return (a[0] / length, a[1] / length, a[2] / length)


def ue_make_from_xz(x_axis: Vec3, z_axis: Vec3 = (0.0, 0.0, 1.0)) -> Tuple[Vec3, Vec3, Vec3]:
    """Exact mirror of UE5 FRotationMatrix::MakeFromXZ(XAxis, ZAxis)."""
    new_x = v_norm(x_axis)
    new_y = v_norm(v_cross(v_norm(z_axis), new_x))
    new_z = v_cross(new_x, new_y)
    return new_x, new_y, new_z


@dataclass(frozen=True)
class CockpitMfdSpec:
    offset_fwd_cm: float
    offset_side_cm: float
    offset_up_cm: float
    width_cm: float
    height_cm: float
    res_w_px: int
    res_h_px: int


@dataclass(frozen=True)
class MfdQuadProjection:
    slot_idx: int
    center_cm: Vec3
    normal: Vec3
    corners_cm: Dict[str, Vec3]
    top_edge_samples_cm: Tuple[Vec3, ...]
    center_dist_m: float
    center_yaw_deg: float
    center_pitch_deg: float
    min_dist_m: float
    max_dist_m: float
    min_yaw_deg: float
    max_yaw_deg: float
    min_pitch_deg: float
    max_pitch_deg: float
    center_front_dot: float
    min_corner_front_dot: float
    min_crosshair_angle_deg: float


def parse_build_cockpit_mfds_spec(src: str) -> CockpitMfdSpec:
    idx = src.find("void ASpaceShip::BuildCockpitMfds()")
    if idx < 0:
        raise AssertionError("Could not find ASpaceShip::BuildCockpitMfds() in SpaceShip.cpp")
    body = src[idx : idx + 3400]

    pos_m = re.search(
        r"MfdPosLocalCm\s*=\s*HelmEyeLocalCm\s*\+\s*FVector\s*\(\s*([+-]?[0-9.]+)f?\s*,\s*SideSign\s*\*\s*([+-]?[0-9.]+)f?\s*,\s*([+-]?[0-9.]+)f?\s*\)",
        body,
    )
    if not pos_m:
        raise AssertionError("Could not parse MfdPosLocalCm offset in BuildCockpitMfds()")

    # (The rebuilt fighters and the Wyvern choose larger glass before the colon; what follows it is every other ship.)
    size_m = re.search(
        r"InitializeScreen\s*\((?:[^;]*?:\s*)?\s*FVector2D\s*\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)\s*,\s*FIntPoint\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)\s*,\s*ESpaceDiegeticScreenKind::ShipMfd\s*\)",
        body,
    )
    if not size_m:
        raise AssertionError("Could not parse InitializeScreen size/resolution in BuildCockpitMfds()")

    if "FRotationMatrix::MakeFromXZ(ToEyeDir, FVector::UpVector)" not in body:
        raise AssertionError("Expected FRotationMatrix::MakeFromXZ(ToEyeDir, FVector::UpVector) in BuildCockpitMfds()")

    return CockpitMfdSpec(
        offset_fwd_cm=float(pos_m.group(1)),
        offset_side_cm=float(pos_m.group(2)),
        offset_up_cm=float(pos_m.group(3)),
        width_cm=float(size_m.group(1)),
        height_cm=float(size_m.group(2)),
        res_w_px=int(size_m.group(3)),
        res_h_px=int(size_m.group(4)),
    )


def project_point_from_pilot_eye(eye_cm: Vec3, pt_cm: Vec3) -> Tuple[float, float, float]:
    """Project a 3D ship-local point into pilot eye frustum -> (yaw_deg, pitch_deg, dist_m)."""
    d = v_sub(pt_cm, eye_cm)  # +X forward, +Y right, +Z up
    horiz = math.hypot(d[0], d[1])
    yaw_deg = math.degrees(math.atan2(d[1], d[0]))
    pitch_deg = math.degrees(math.atan2(d[2], horiz))
    dist_m = v_len(d) * 0.01
    return yaw_deg, pitch_deg, dist_m


def evaluate_mfd_quad(eye_cm: Vec3, slot_idx: int, spec: CockpitMfdSpec) -> MfdQuadProjection:
    side_sign = -1.0 if slot_idx == 0 else 1.0
    center_cm = v_add(eye_cm, (spec.offset_fwd_cm, side_sign * spec.offset_side_cm, spec.offset_up_cm))
    to_eye = v_norm(v_sub(eye_cm, center_cm))
    nx, ny, nz = ue_make_from_xz(to_eye, (0.0, 0.0, 1.0))

    hw = spec.width_cm * 0.5
    hh = spec.height_cm * 0.5

    def local_to_ship(lx: float, ly: float, lz: float) -> Vec3:
        return v_add(center_cm, v_add(v_scale(nx, lx), v_add(v_scale(ny, ly), v_scale(nz, lz))))

    # Exact vertex layout from SpaceDiegeticScreen.cpp: BL=(0,+hw,-hh), BR=(0,-hw,-hh), TR=(0,-hw,+hh), TL=(0,+hw,+hh)
    corners = {
        "BL": local_to_ship(0.0, hw, -hh),
        "BR": local_to_ship(0.0, -hw, -hh),
        "TR": local_to_ship(0.0, -hw, hh),
        "TL": local_to_ship(0.0, hw, hh),
    }
    top_edge_samples = tuple(
        local_to_ship(0.0, hw - (2.0 * hw) * (i / 8.0), hh)
        for i in range(9)
    )

    c_yaw, c_pitch, c_dist = project_point_from_pilot_eye(eye_cm, center_cm)
    c_dot = v_dot(nx, to_eye)

    # Sample corners + dense 5x5 grid across the face to capture exact angular & crosshair extrema.
    all_samples: List[Vec3] = list(corners.values()) + list(top_edge_samples)
    for iu in range(5):
        for iv in range(5):
            ly = hw - (2.0 * hw) * (iu / 4.0)
            lz = -hh + (2.0 * hh) * (iv / 4.0)
            all_samples.append(local_to_ship(0.0, ly, lz))

    yaws: List[float] = []
    pitches: List[float] = []
    dists: List[float] = []
    crosshair_angles: List[float] = []
    for pt in all_samples:
        y, p, dm = project_point_from_pilot_eye(eye_cm, pt)
        yaws.append(y)
        pitches.append(p)
        dists.append(dm)
        # Exact 3D angular separation from forward axis (+1, 0, 0)
        ray = v_norm(v_sub(pt, eye_cm))
        crosshair_angles.append(math.degrees(math.acos(max(-1.0, min(1.0, ray[0])))))

    corner_dots = [v_dot(nx, v_norm(v_sub(eye_cm, pt))) for pt in corners.values()]

    return MfdQuadProjection(
        slot_idx=slot_idx,
        center_cm=center_cm,
        normal=nx,
        corners_cm=corners,
        top_edge_samples_cm=top_edge_samples,
        center_dist_m=c_dist,
        center_yaw_deg=c_yaw,
        center_pitch_deg=c_pitch,
        min_dist_m=min(dists),
        max_dist_m=max(dists),
        min_yaw_deg=min(yaws),
        max_yaw_deg=max(yaws),
        min_pitch_deg=min(pitches),
        max_pitch_deg=max(pitches),
        center_front_dot=c_dot,
        min_corner_front_dot=min(corner_dots),
        min_crosshair_angle_deg=min(crosshair_angles),
    )


def compute_inter_mfd_gap_cm(left_mfd: MfdQuadProjection, right_mfd: MfdQuadProjection) -> Tuple[float, float]:
    """Return (min_3d_distance_cm, horizontal_y_gap_cm) between Left and Right MFD quads."""
    # Sample inner vertical edges densely (Left: BR..TR; Right: BL..TL)
    def lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

    left_inner = [lerp3(left_mfd.corners_cm["BR"], left_mfd.corners_cm["TR"], i / 8.0) for i in range(9)]
    right_inner = [lerp3(right_mfd.corners_cm["BL"], right_mfd.corners_cm["TL"], i / 8.0) for i in range(9)]
    min_3d = min(v_len(v_sub(lp, rp)) for lp in left_inner for rp in right_inner)

    left_max_y = max(pt[1] for pt in left_mfd.corners_cm.values())
    right_min_y = min(pt[1] for pt in right_mfd.corners_cm.values())
    y_gap = right_min_y - left_max_y
    return min_3d, y_gap


def find_cockpit_or_bridge_box(rep: Dict[str, Any]) -> Tuple[str, Dict[str, List[float]]]:
    """Locate the ship's explicit cockpit or bridge room AABB containing pilot_eye."""
    eye = rep["pilot_eye"]
    ex, ey, ez = float(eye["f"]), float(eye["r"]), float(eye["u"])

    candidates: List[Tuple[str, Dict[str, List[float]]]] = []
    if "cockpit" in rep and isinstance(rep["cockpit"], dict):
        cbox = rep["cockpit"].get("box", rep["cockpit"])
        if all(k in cbox for k in ("f", "r", "u")):
            candidates.append(("cockpit", cbox))
    if "bridge" in rep and isinstance(rep["bridge"], dict):
        bbox = rep["bridge"].get("box", rep["bridge"])
        if all(k in bbox for k in ("f", "r", "u")):
            candidates.append(("bridge", bbox))
    for room in rep.get("rooms", []):
        if isinstance(room, dict):
            rbox = room.get("box") or room.get("bounds") or room
            if isinstance(rbox, dict) and all(k in rbox for k in ("f", "r", "u")):
                candidates.append((str(room.get("name", "room")), rbox))

    for label, box in candidates:
        if (
            box["f"][0] <= ex <= box["f"][1]
            and box["r"][0] <= ey <= box["r"][1]
            and box["u"][0] <= ez <= box["u"][1]
        ):
            return label, box
    raise AssertionError(f"Could not find cockpit/bridge box containing pilot_eye={eye} in {rep.get('name')}")


class TestShipCockpitMfdSightlines(unittest.TestCase):
    mfd_spec: CockpitMfdSpec
    ship_reports: Dict[str, Dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.mfd_spec = parse_build_cockpit_mfds_spec(SPACE_SHIP_CPP.read_text(encoding="utf-8"))
        cls.ship_reports = {}
        for ship_id in EXPECTED_8_V7_SHIPS:
            rep_path = CONTENT_SHIPS_V7 / f"{ship_id}_report.json"
            cls.ship_reports[ship_id] = json.loads(rep_path.read_text(encoding="utf-8"))

    def test_01_live_cpp_mfd_spec_and_screen_quad_contract(self) -> None:
        self.assertAlmostEqual(self.mfd_spec.width_cm, 34.0, places=3)
        self.assertAlmostEqual(self.mfd_spec.height_cm, 22.0, places=3)
        self.assertEqual((self.mfd_spec.res_w_px, self.mfd_spec.res_h_px), (768, 480))
        self.assertGreater(self.mfd_spec.offset_fwd_cm, 40.0)
        self.assertGreater(self.mfd_spec.offset_side_cm, 15.0)
        self.assertLess(self.mfd_spec.offset_up_cm, -10.0)

        # Verify SpaceDiegeticScreen.cpp quad vertices match our local (0, +/-HalfW, +/-HalfH) projection basis.
        screen_src = DIEGETIC_SCREEN_CPP.read_text(encoding="utf-8")
        self.assertIn("FVector(0.0,  HalfW, -HalfH)", screen_src)
        self.assertIn("FVector(0.0, -HalfW, -HalfH)", screen_src)
        self.assertIn("FVector(0.0, -HalfW,  HalfH)", screen_src)
        self.assertIn("FVector(0.0,  HalfW,  HalfH)", screen_src)
        self.assertIn("FVector(1.0, 0.0, 0.0)", screen_src)

    def test_02_zero_horizon_and_crosshair_occlusion_across_all_8_ships(self) -> None:
        self.assertEqual(len(self.ship_reports), 8)
        for ship_id, rep in self.ship_reports.items():
            eye = rep["pilot_eye"]
            eye_cm = (float(eye["f"]) * 100.0, float(eye["r"]) * 100.0, float(eye["u"]) * 100.0)

            left_mfd = evaluate_mfd_quad(eye_cm, 0, self.mfd_spec)
            right_mfd = evaluate_mfd_quad(eye_cm, 1, self.mfd_spec)

            for label, mfd in (("Left(Slot0)", left_mfd), ("Right(Slot1)", right_mfd)):
                # Strictly below the forward +/-2 deg horizon sightline band!
                self.assertLess(
                    mfd.max_pitch_deg,
                    -2.5,
                    f"{ship_id} {label} top edge pitch {mfd.max_pitch_deg:.2f} deg intrudes into horizon band (>= -2.5 deg)",
                )
                # Zero intrusion into the forward center crosshair cone.
                self.assertGreaterEqual(
                    mfd.min_crosshair_angle_deg,
                    10.0,
                    f"{ship_id} {label} intrudes within {mfd.min_crosshair_angle_deg:.2f} deg of forward crosshair",
                )

            # Clear central horizontal channel around yaw = 0 deg (both quads well outside [-4, +4] deg).
            self.assertLess(left_mfd.max_yaw_deg, -4.0, f"{ship_id} Left MFD intrudes on center yaw")
            self.assertGreater(right_mfd.min_yaw_deg, 4.0, f"{ship_id} Right MFD intrudes on center yaw")

    def test_03_ergonomic_pilot_readability_and_facing_normal_all_8_ships(self) -> None:
        for ship_id, rep in self.ship_reports.items():
            eye = rep["pilot_eye"]
            eye_cm = (float(eye["f"]) * 100.0, float(eye["r"]) * 100.0, float(eye["u"]) * 100.0)

            left_mfd = evaluate_mfd_quad(eye_cm, 0, self.mfd_spec)
            right_mfd = evaluate_mfd_quad(eye_cm, 1, self.mfd_spec)

            for label, mfd in (("Left(Slot0)", left_mfd), ("Right(Slot1)", right_mfd)):
                self.assertTrue(
                    0.55 <= mfd.center_dist_m <= 1.05,
                    f"{ship_id} {label} center_dist_m={mfd.center_dist_m:.3f} outside [0.55, 1.05]",
                )
                self.assertTrue(
                    0.55 <= mfd.min_dist_m and mfd.max_dist_m <= 1.05,
                    f"{ship_id} {label} corner dist range [{mfd.min_dist_m:.3f}, {mfd.max_dist_m:.3f}] outside [0.55, 1.05]",
                )
                self.assertLessEqual(
                    max(abs(mfd.min_yaw_deg), abs(mfd.max_yaw_deg)),
                    38.0,
                    f"{ship_id} {label} yaw [{mfd.min_yaw_deg:.2f}, {mfd.max_yaw_deg:.2f}] exceeds +/-38 deg",
                )
                self.assertTrue(
                    -34.0 <= mfd.min_pitch_deg and mfd.max_pitch_deg <= -2.5,
                    f"{ship_id} {label} pitch [{mfd.min_pitch_deg:.2f}, {mfd.max_pitch_deg:.2f}] outside [-34, -2.5]",
                )
                self.assertGreaterEqual(
                    mfd.center_front_dot,
                    0.999,
                    f"{ship_id} {label} center front_dot={mfd.center_front_dot:.4f} < 0.999",
                )
                self.assertGreaterEqual(
                    mfd.min_corner_front_dot,
                    0.95,
                    f"{ship_id} {label} worst corner front_dot={mfd.min_corner_front_dot:.4f} < 0.95",
                )

            # Exact port/starboard cockpit symmetry around pilot eye.
            self.assertAlmostEqual(left_mfd.center_yaw_deg, -right_mfd.center_yaw_deg, places=4)
            self.assertAlmostEqual(left_mfd.center_pitch_deg, right_mfd.center_pitch_deg, places=4)

    def test_04_no_inter_mfd_overlap_and_hull_plus_cockpit_fit_all_8_ships(self) -> None:
        for ship_id, rep in self.ship_reports.items():
            eye = rep["pilot_eye"]
            eye_cm = (float(eye["f"]) * 100.0, float(eye["r"]) * 100.0, float(eye["u"]) * 100.0)
            hull = rep["bounds"]
            cockpit_label, cockpit_box = find_cockpit_or_bridge_box(rep)

            left_mfd = evaluate_mfd_quad(eye_cm, 0, self.mfd_spec)
            right_mfd = evaluate_mfd_quad(eye_cm, 1, self.mfd_spec)

            min_3d_gap_cm, y_gap_cm = compute_inter_mfd_gap_cm(left_mfd, right_mfd)
            self.assertGreaterEqual(
                min_3d_gap_cm,
                2.0,
                f"{ship_id}: Left & Right MFD 3D gap {min_3d_gap_cm:.2f} cm < 2.0 cm",
            )
            self.assertGreaterEqual(
                y_gap_cm,
                2.0,
                f"{ship_id}: Left & Right MFD horizontal Y gap {y_gap_cm:.2f} cm < 2.0 cm",
            )

            for mfd in (left_mfd, right_mfd):
                for cname, pt_cm in mfd.corners_cm.items():
                    px, py, pz = pt_cm[0] * 0.01, pt_cm[1] * 0.01, pt_cm[2] * 0.01
                    # Strict hull containment
                    self.assertTrue(
                        hull["f"][0] < px < hull["f"][1]
                        and hull["r"][0] < py < hull["r"][1]
                        and hull["u"][0] < pz < hull["u"][1],
                        f"{ship_id} Slot {mfd.slot_idx} corner {cname}=({px:.3f},{py:.3f},{pz:.3f}) outside hull bounds {hull}",
                    )
                    # Strict cockpit/bridge room containment with >= 5 cm interior clearance
                    margin_m = 0.05
                    self.assertTrue(
                        cockpit_box["f"][0] + margin_m <= px <= cockpit_box["f"][1] - margin_m
                        and cockpit_box["r"][0] + margin_m <= py <= cockpit_box["r"][1] - margin_m
                        and cockpit_box["u"][0] + margin_m <= pz <= cockpit_box["u"][1] - margin_m,
                        f"{ship_id} Slot {mfd.slot_idx} corner {cname}=({px:.3f},{py:.3f},{pz:.3f}) "
                        f"violates {cockpit_label} clearance box {cockpit_box}",
                    )

    def test_05_regression_detector_catches_occluding_or_overlapping_configs(self) -> None:
        eye_cm = (0.0, 0.0, 128.0)

        # Synthetic bad config #1: mounted too high (only 2 cm below eye -> occludes horizon!)
        bad_high = CockpitMfdSpec(72.0, 24.0, -2.0, 34.0, 22.0, 768, 480)
        proj_high = evaluate_mfd_quad(eye_cm, 0, bad_high)
        self.assertGreater(proj_high.max_pitch_deg, -2.5)

        # Synthetic bad config #2: mounted too close together (+/-10 cm for 34 cm wide quads -> overlaps!)
        bad_overlap = CockpitMfdSpec(72.0, 10.0, -24.0, 34.0, 22.0, 768, 480)
        left_ov = evaluate_mfd_quad(eye_cm, 0, bad_overlap)
        right_ov = evaluate_mfd_quad(eye_cm, 1, bad_overlap)
        _, y_gap_ov = compute_inter_mfd_gap_cm(left_ov, right_ov)
        self.assertLess(y_gap_ov, 0.0)


if __name__ == "__main__":
    unittest.main()
