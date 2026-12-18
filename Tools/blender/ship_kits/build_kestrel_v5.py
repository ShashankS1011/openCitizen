#!/usr/bin/env python3
"""Kestrel V5 — Varda Aerospace (~34 m) Asymmetric Twin-Crew Long-Range Stealth Recon & Strike Gunship.

Ship #5 — Brand-New Signature Showcase for Company #2 (`Varda Aerospace` `va_*` 36-part kit):
  - Bold Asymmetric Twin-Boom & 2:1 Crescent Gull-Wing Silhouette (Star Wars B-Wing / Andor Fondor x
    Star Citizen Drake Corsair / Mercury Star Runner x Aegis Eclipse):
      * Port Predatory Tandem Twin-Seat Stealth Cockpit & Recon Nacelle (Y_bl = +3.80 m / r = -3.8 m Port)
        extending boldly forward to X = +17.8 m with stadium-stepped Pilot + WSO stations, glowing 2K
        Varda MFDs, emerald HUD combiner & flush smoked-gold stealth bubble canopy!
      * Starboard Heavy Asymmetric Weapons & Long-Range E-WAR Sensor Boom (Y_bl = -4.80 m / r = +4.8 m Stbd)
        cradling an oversized chin EO/IR optical turret (`va_ext_chin_eoir_sensor_pod`), paired cowled twin
        plasma cannons (`va_ext_recessed_plasma_cannon`), splayed ventral stealth missile bay
        (`va_ext_internal_weapon_bay` with 4 AIM-90 missiles), and a towering folding E-WAR radar blade fin!
      * Sculpted Curved Central Armored Spine connecting both booms with 2:1 Asymmetric Gull-Swept
        Crescent Wings (10.4 m long Starboard high-altitude recon wing + 6.0 m aggressive Port strike
        winglet), cantilevered S-duct intakes (`va_ext_s_duct_intake_cowl`), staggered twin 2D flat-chevron
        stealth vectoring nozzles (`va_ext_2d_vector_nozzle`) with YF-23 heat-blued blast trough, canted
        V-tail stabilizer (`va_ext_cantilever_v_tail_fin`), and 4 sturdy stealth landing struts
        (`va_ext_stealth_landing_gear`) planted 100% flush on concrete tarmac at Z = -1.650 m!
      * Walkable Twin-Crew Varda Stealth Ops Cabin built directly from `va_int_*` & `va_sys_*`:
        ventral airlock collar + retractable boarding ladder -> faceted carbon-ribbed corridor with
        smoked-glass floor conduit spine, jumpseat/helmet pod, 6 pull-out S1 physicalized stealth modules
        (Power Core, Shield Emitter, Cryo Cooler, Capacitor, Recon Avionics, Life Support), interactive
        relay fuse panel, chevron pressure bulkheads, and aft S2 Engine Manifold + Jump Spool!
  - Dead-Serious Photorealistic Weathered Matte-Satin Stealth Livery (ZERO glossy plastic, ZERO toy orange!):
      * Dead-matte Have-Glass-V carbon-graphite (`#2B3038`) + raw dull brushed titanium (`#7B838D`) +
        restrained muted steel-blue squadron bars (`#3E566B`) + faded weathered stencil `KESTREL // VA-11`.
  - Exports:
      * `SourceAssets/generated/ships_v5/kestrel_v5/kestrel_v5.glb`
      * `SourceAssets/generated/ships_v5/kestrel_v5/kestrel_v5_report.json` (`SpaceShipSystems.cpp` compatible)
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
)
from ship_kits.va_materials_lib import (  # noqa: E402
    VA_SLOTS,
    VardaKitBuilder,
    build_varda_aerospace_materials,
)
from ship_kits.varda_aerospace_kit import (  # noqa: E402
    build_part as build_va_part,
    inspect_glb_materials,
)

KESTREL_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "kestrel_v5")
KESTREL_GLB_PATH = os.path.join(KESTREL_OUT_DIR, "kestrel_v5.glb")
KESTREL_REPORT_PATH = os.path.join(KESTREL_OUT_DIR, "kestrel_v5_report.json")
KESTREL_DECAL_PATH = os.path.join(KESTREL_OUT_DIR, "kestrel_v5_registry_decal.png")

# Ground & Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -1.65
PORT_BOOM_Y = +3.80   # r = -3.80 m Port in Unreal ship-space
STBD_BOOM_Y = -4.80   # r = +4.80 m Starboard in Unreal ship-space

KESTREL_SLOTS: list[str] = list(VA_SLOTS) + ["va_kestrel_registry"]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


class KestrelBuilder(VardaKitBuilder):
    """VardaKitBuilder extended with Kestrel V5's weathered matte hull registry stencil slot."""

    def __init__(self, name: str):
        super().__init__(name)
        self.slots = list(KESTREL_SLOTS)
        self.slot_idx = {s: i for i, s in enumerate(self.slots)}

    def registry_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing: str = "+Z",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(
            center, width, height, "va_kestrel_registry",
            (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
        )


# ---------------------------------------------------------------------------
# Photorealistic Dead-Matte Have-Glass-V Kestrel Material Suite (ZERO Orange!)
# ---------------------------------------------------------------------------

def _enforce_zero_clearcoat_and_tune(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Clones Varda Aerospace materials into Kestrel-dedicated matte-satin stealth shaders:
      - Coat Weight = 0.0 strictly enforced on ALL painted/hull/composite/interior surfaces
      - Tuned matte Have-Glass-V carbon-graphite (#2B3038), dull raw titanium (#7B838D),
        and muted steel-blue squadron bars (#3E566B) with ZERO bright toy orange!
      - Adds custom dead-matte weathered hull registry decal `KESTREL // VA-11`.
    """
    os.makedirs(KESTREL_OUT_DIR, exist_ok=True)

    # 1. Generate faded low-vis matte weathered stencil plate: KESTREL // VA-11 (ZERO orange!)
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = (46, 51, 59)  # Matches Have-Glass-V matte charcoal-graphite
    _stroke_rect(arr, 10, 10, w - 10, h - 10, (96, 106, 118), t=5)
    # Muted tactical steel-blue squadron chevron bars (#3E566B)
    _fill_rect(arr, 22, 22, 74, h - 22, (62, 86, 107))
    _fill_rect(arr, 84, 22, 100, h - 22, (124, 132, 142))
    _draw_text(arr, "KESTREL // VA-11", 122, 50, scale=8, col=(188, 194, 200))
    _fill_rect(arr, 122, 134, w - 34, 140, (62, 86, 107))
    _draw_text(arr, "VARDA AEROSPACE // RECON STRIKE", 122, 166, scale=4, col=(138, 148, 158))
    # Subtle aerospace weathering noise so stencil looks authentically painted & sun-faded on matte RAM skin
    rng = np.random.default_rng(1105)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.5, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(KESTREL_DECAL_PATH, arr)

    # Subtle tuning overrides for Kestrel V5's signature Have-Glass-V + Titanium + Steel-Blue palette
    tint_overrides: dict[str, tuple[float, float, float]] = {
        "va_hull_stealth_carbon":  (0.135, 0.148, 0.172),  # Dead-matte Have-Glass-V graphite (#2B3038)
        "va_hull_obsidian_slate":  (0.220, 0.248, 0.292),  # Weathered dark stealth slate
        "va_hull_titanium_silver": (0.485, 0.520, 0.565),  # Raw dull brushed titanium (#7B838D)
        "va_accent_cobalt":        (0.195, 0.285, 0.375),  # Restrained muted steel-blue (#3E566B)
        "va_accent_gold":          (0.205, 0.292, 0.378),  # Remap exterior gold strips to steel-blue (ZERO orange/gold!)
        "va_hazard_gold":          (0.460, 0.410, 0.260),  # Faded dusty khaki-ochre only (never bright orange!)
        "va_pipe_power_gold":      (0.450, 0.370, 0.220),  # Muted dull brass-ochre power bus
    }

    out: dict[str, bpy.types.Material] = {}
    for slot, orig in mats.items():
        mname = f"KES5_{slot}"
        old = bpy.data.materials.get(mname)
        if old is not None:
            try:
                bpy.data.materials.remove(old)
            except Exception:
                pass
        m = orig.copy()
        m.name = mname
        if m.use_nodes and m.node_tree is not None:
            nt = m.node_tree
            is_glass = "glass" in slot or "canopy" in slot
            is_emi = slot.startswith("va_emi_") or slot == "va_ui_mfd"
            for n in nt.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    if n.inputs.get("Coat Weight") is not None:
                        n.inputs["Coat Weight"].default_value = 0.0
                    if not is_glass and not is_emi:
                        if n.inputs.get("Specular IOR Level") is not None:
                            cur_spec = float(n.inputs["Specular IOR Level"].default_value)
                            n.inputs["Specular IOR Level"].default_value = min(cur_spec, 0.36)
                    if slot == "va_decal_stencil":
                        n.inputs["Roughness"].default_value = 0.72
                        if n.inputs.get("Emission Strength") is not None:
                            n.inputs["Emission Strength"].default_value = 0.0
                # Low-glare anti-reflective stealth canopy coating so cockpit interior POV stays crystal clear!
                if slot == "va_canopy_gold_glass" and n.type == "LAYER_WEIGHT":
                    n.inputs["Blend"].default_value = 0.065
                # Apply Kestrel palette tint overrides cleanly on the MULTIPLY tint node
                if slot in tint_overrides and n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MULTIPLY":
                    if not n.inputs[7].is_linked:
                        n.inputs[7].default_value = (*tint_overrides[slot], 1.0)
        out[slot] = m

    reg_mat = _make_atlas_material(
        "KES5_va_kestrel_registry",
        KESTREL_DECAL_PATH,
        emission_strength=0.0,
        roughness=0.72,
        base_mult=0.92,
    )
    if reg_mat.use_nodes:
        for n in reg_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if n.inputs.get("Coat Weight") is not None:
                    n.inputs["Coat Weight"].default_value = 0.0
                if n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.24
    out["va_kestrel_registry"] = reg_mat
    return out


# ---------------------------------------------------------------------------
# Sculptural Exterior Airframe Builder (Zero Intrusion into Cabin/Cockpit!)
# ---------------------------------------------------------------------------

def _build_central_armored_spine(b: KestrelBuilder) -> None:
    """Sculpts Kestrel's curved central fuselage bridge connecting Port Cockpit Boom & Starboard Weapons Boom.

    Strictly hollow around the walkable Varda Stealth Ops Cabin cavity:
      X in [-6.85, +5.25], Y in [-1.82, +2.05], Z in [-0.26, +2.74]
    """
    # 1. HOLLOW SCULPTED CENTRAL HULL SHELL (X = -7.6 .. +6.4) wrapping OUTSIDE cabin cavity!
    # Cross-section stations: (x, y_port_out, y_stbd_out, z_belly, z_chine, z_crown, y_in_p, y_in_s, z_in_bot, z_in_top)
    cabin_stations = [
        (-7.60, +3.65, -3.95, -0.46, +0.62, +3.04, +1.86, -1.86, -0.28, +2.76),
        (-5.20, +3.85, -4.15, -0.52, +0.58, +3.24, +1.86, -1.86, -0.28, +2.76),
        (-1.80, +3.95, -4.25, -0.54, +0.56, +3.32, +2.06, -1.86, -0.28, +2.76),
        (+1.80, +3.90, -4.10, -0.52, +0.56, +3.26, +2.06, -1.86, -0.28, +2.76),
        (+4.80, +3.75, -3.75, -0.48, +0.54, +3.06, +1.86, -1.86, -0.28, +2.76),
        (+6.20, +3.45, -3.15, -0.38, +0.52, +2.72, +1.65, -1.55, -0.24, +2.65),
    ]

    def _hollow_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        x, yp, ys, zb, zc, zt, yip, yis, zib, zit = st
        # Outer 12-point faceted compound-curved stealth carapace
        outer = [
            (x, ys * 0.48, zb),
            (x, ys * 0.88, zb + 0.24),
            (x, ys,        zc),
            (x, ys * 0.86, zc + 1.15),
            (x, ys * 0.46, zt - 0.18),
            (x, 0.0,       zt + 0.08),
            (x, yp * 0.46, zt - 0.14),
            (x, yp * 0.86, zc + 1.12),
            (x, yp,        zc),
            (x, yp * 0.88, zb + 0.24),
            (x, yp * 0.48, zb),
        ]
        # Inner shell (strictly outside walkable cabin bounds!)
        inner = [
            (x, yip,       zib),
            (x, yip,       zit),
            (x, 0.0,       zit + 0.04),
            (x, yis,       zit),
            (x, yis,       zib),
        ]
        return outer + inner

    b.loft_sections(
        [_hollow_ring(st) for st in cabin_stations],
        mat="va_hull_stealth_carbon",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )

    # 2. SCULPTED SOLID FORWARD CENTRAL PROW FAIRING (X = +5.95 .. +10.65) — seamlessly bridged to cabin nose!
    # Sweeps gracefully down into a beveled Have-Glass-V armored brow between Port Cockpit & Stbd Weapons Boom!
    fwd_center_secs = [
        [
            (+5.95, -3.05, -0.38), (+5.95, -3.35, +0.52), (+5.95, -2.55, +1.96),
            (+5.95,  0.00, +2.86), (+5.95, +2.75, +2.02), (+5.95, +3.55, +0.52), (+5.95, +3.05, -0.38),
        ],
        [
            (+7.80, -2.40, -0.26), (+7.80, -2.75, +0.44), (+7.80, -1.90, +1.46),
            (+7.80,  0.20, +2.10), (+7.80, +2.65, +1.50), (+7.80, +3.18, +0.44), (+7.80, +2.68, -0.26),
        ],
        [
            (+9.45, -1.62, -0.14), (+9.45, -1.98, +0.34), (+9.45, -1.28, +0.94),
            (+9.45,  0.40, +1.28), (+9.45, +2.45, +1.02), (+9.45, +2.90, +0.36), (+9.45, +2.28, -0.14),
        ],
        [
            (+10.65, -0.85, +0.04), (+10.65, -1.15, +0.26), (+10.65, -0.55, +0.50),
            (+10.65, +0.55, +0.62), (+10.65, +1.85, +0.52), (+10.65, +2.15, +0.26), (+10.65, +1.55, +0.04),
        ],
    ]
    b.loft_sections(fwd_center_secs, mat="va_hull_obsidian_slate", bucket="heavy", cap_start=True, cap_end=True)

    # Razor brushed-titanium leading edge brow & flush stealth radome plate on central prow (ZERO chunky slab!)
    b.beam((+10.65, -1.12, +0.26), (+10.65, +2.12, +0.26), 0.14, 0.18, "va_hull_titanium_silver", bucket="heavy")
    b.chamfer_box((+8.35, +0.25, +1.68), (2.25, 2.35, 0.10), cut=0.22, mat="va_hull_stealth_carbon", bucket="plate", rot=(0.0, 0.30, 0.0))
    b.box((+8.75, +0.25, +1.60), (1.35, 2.15, 0.03), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.30, 0.0))

    # 3. AFT ENGINE TRANSITION TAIL & STAGGERED YF-23 BLAST TROUGH (X = -14.0 .. -7.4)
    # Port half extends further aft to X = -12.6 (feeding Port 2D nozzle at X = -13.6);
    # Starboard half tapers to X = -10.8 (feeding staggered Stbd 2D nozzle at X = -11.8 + open heat-blued blast deck!)
    aft_center_secs = [
        [
            (-7.50, -3.90, -0.44), (-7.50, -4.10, +0.62), (-7.50, -3.10, +2.05),
            (-7.50,  0.00, +3.02), (-7.50, +3.00, +2.05), (-7.50, +3.70, +0.62), (-7.50, +3.50, -0.44),
        ],
        [
            (-9.60, -3.95, -0.24), (-9.60, -4.25, +0.68), (-9.60, -3.35, +1.85),
            (-9.60,  0.00, +2.68), (-9.60, +3.25, +1.88), (-9.60, +3.85, +0.66), (-9.60, +3.55, -0.26),
        ],
        [
            (-11.40, -3.75, +0.02), (-11.40, -4.15, +0.76), (-11.40, -3.20, +1.62),
            (-11.40,  0.20, +2.12), (-11.40, +3.30, +1.70), (-11.40, +3.85, +0.64), (-11.40, +3.45, -0.06),
        ],
        [
            (-12.90, -1.45, +0.28), (-12.90, -2.05, +0.72), (-12.90, -1.25, +1.34),
            (-12.90, +1.10, +1.68), (-12.90, +3.20, +1.48), (-12.90, +3.65, +0.62), (-12.90, +3.25, +0.08),
        ],
    ]
    b.loft_sections(aft_center_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # YF-23 Black Widow-style scorched heat-blued blast trough deck behind staggered Starboard 2D nozzle!
    b.chamfer_box((-13.45, -3.45, +0.44), (2.40, 1.85, 0.22), cut=0.12, mat="va_titanium_heatblued", bucket="heavy")
    for sy_rib in (-4.28, -2.62):
        b.chamfer_box((-13.40, sy_rib, +0.66), (2.30, 0.20, 0.36), cut=0.05, mat="va_armor_ram_dark", bucket="mech")

    # 4. FLUSH AERODYNAMIC DORSAL CARAPACE STEALTH ARMOR PLATES, SQUADRON BARS & STENCILS
    # Low-profile compound-beveled stealth spine plates sitting sleekly flush against the curved dorsal roof!
    for dx, dlen, dw, dz in ((-3.4, 3.2, 3.2, +3.27), (+0.6, 3.8, 3.5, +3.32), (+3.7, 2.0, 2.8, +3.18)):
        b.chamfer_box((dx, +0.05, dz), (dlen, dw, 0.10), cut=0.32, mat="va_hull_obsidian_slate", bucket="plate")
        b.sawtooth_edge((dx, +dw * 0.48, dz + 0.04), dlen * 0.78, tooth_w=0.28, tooth_d=0.12, thick=0.024,
                        mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0))
        b.sawtooth_edge((dx, -dw * 0.48, dz + 0.04), dlen * 0.78, tooth_w=0.28, tooth_d=0.12, thick=0.024,
                        mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi))
    # Restrained muted steel-blue squadron bars across dorsal carapace
    b.box((+0.6, -1.05, +3.38), (3.30, 0.36, 0.020), "va_accent_cobalt", bucket="fine")
    b.box((+0.6, +1.05, +3.38), (3.30, 0.22, 0.020), "va_hull_titanium_silver", bucket="fine")
    # Crisp weathered matte registry stencil on dorsal central hull (`KESTREL // VA-11`)!
    b.registry_quad((+0.6, +0.12, +3.385), 3.10, 0.78, facing="+Z", yaw_z=0.0)
    # Recessed low-profile dorsal stealth SATCOM/IFF blister & swept blade antennas
    b.chamfer_box((+3.65, -0.45, +3.30), (0.95, 0.48, 0.14), cut=0.10, mat="va_armor_ram_dark", bucket="mech")
    for ax in (+3.15, +4.05):
        b.extrude_poly([(-0.18, 0.0), (+0.18, 0.0), (+0.02, 0.36), (-0.14, 0.36)],
                       0.028, axis="Y", center=(ax, +0.68, +3.24), mat="va_hull_titanium_silver", bucket="fine")

    # 5. VENTRAL BELLY KEEL ARMOR & AIRLOCK COLLAR WELL (flush below cabin floor Z = -0.26)
    b.chamfer_box((-0.6, 0.0, -0.54), (11.6, 3.50, 0.24), cut=0.24, mat="va_armor_ram_dark", bucket="heavy")
    # Forward-port crew boarding hatch framing + step coaming around ventral collar
    b.chamfer_box((+4.20, +0.20, -0.56), (2.40, 2.40, 0.20), cut=0.32, mat="va_hull_obsidian_slate", bucket="mech")


def _build_port_tandem_cockpit_boom(b: KestrelBuilder) -> None:
    """Sculpts Kestrel's signature PORT Predatory Tandem Twin-Seat Cockpit & Recon Nacelle (Y_bl = +3.80 m).

    Extends dramatically forward to X = +17.8 m — 4.2 m ahead of the Starboard Weapons Boom and
    7.2 m ahead of the Central Core — creating an unforgettable B-Wing / Corsair / Fondor predator prow!
    """
    yc = PORT_BOOM_Y  # +3.80 m

    # 1. RAZOR-TAPERED COMPOUND-CURVED STEALTH NOSE CONE (X = +12.35 .. +17.80 m!)
    nose_secs = [
        [
            (+12.35, yc - 0.88, -0.18), (+12.35, yc - 1.18, +0.44), (+12.35, yc - 0.86, +1.08),
            (+12.35, yc,        +1.16), (+12.35, yc + 0.86, +1.08), (+12.35, yc + 1.18, +0.44),
            (+12.35, yc + 0.88, -0.18),
        ],
        [
            (+14.40, yc - 0.62, -0.06), (+14.40, yc - 0.96, +0.42), (+14.40, yc - 0.60, +0.88),
            (+14.40, yc,        +0.96), (+14.40, yc + 0.60, +0.88), (+14.40, yc + 0.96, +0.42),
            (+14.40, yc + 0.62, -0.06),
        ],
        [
            (+16.35, yc - 0.30, +0.12), (+16.35, yc - 0.56, +0.42), (+16.35, yc - 0.30, +0.66),
            (+16.35, yc,        +0.72), (+16.35, yc + 0.30, +0.66), (+16.35, yc + 0.56, +0.42),
            (+16.35, yc + 0.30, +0.12),
        ],
        [
            (+17.80, yc - 0.04, +0.34), (+17.80, yc - 0.14, +0.44), (+17.80, yc - 0.05, +0.52),
            (+17.80, yc,        +0.54), (+17.80, yc + 0.05, +0.52), (+17.80, yc + 0.14, +0.44),
            (+17.80, yc + 0.04, +0.34),
        ],
    ]
    b.loft_sections(nose_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # Brushed dull titanium knife-edge nose chines + pitot probe + muted steel-blue recon nose band!
    for sy in (-1.0, 1.0):
        b.beam((+12.40, yc + sy * 1.18, +0.44), (+16.35, yc + sy * 0.56, +0.42), 0.11, 0.12,
               "va_hull_titanium_silver", bucket="heavy")
        b.beam((+16.35, yc + sy * 0.56, +0.42), (+17.80, yc + sy * 0.14, +0.44), 0.075, 0.085,
               "va_hull_titanium_silver", bucket="mech")
    # Forward air-data pitot / laser probe needle
    b.cylinder((+18.22, yc, +0.44), 0.026, 0.88, "va_titanium_bare", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Muted steel-blue squadron nose stripe + matte stencil plate on outboard port nose flank!
    b.chamfer_box((+14.15, yc, +0.94), (1.35, 0.88, 0.08), cut=0.04, mat="va_accent_cobalt", bucket="plate", rot=(0.0, 0.11, 0.0))
    b.registry_quad((+13.95, yc + 0.82, +0.74), 1.85, 0.44, facing="+Y", tilt_x=-0.42, yaw_z=-0.16)

    # 2. HOLLOW U-SHAPED TANDEM COCKPIT TUB (X = +5.10 .. +12.40 m, OPEN TOP ABOVE Z = 1.06!)
    # Strictly open inside Y in [yc - 0.78, yc + 0.78], Z >= 0.20 so Pilot & WSO seats sit 100% unclipped!
    tub_stations = [
        # (x,   y_out, z_bel, z_ch,  z_sill, y_in, z_fl)
        (+5.10, 1.48, -0.34, +0.52, +1.42,  0.80, +0.40),
        (+7.20, 1.44, -0.32, +0.52, +1.34,  0.80, +0.42),
        (+9.20, 1.36, -0.28, +0.48, +1.18,  0.78, +0.20),
        (+11.20, 1.26, -0.22, +0.46, +1.10, 0.76, +0.20),
        (+12.40, 1.18, -0.18, +0.44, +1.08, 0.72, +0.20),
    ]

    def _tub_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        x, yo, zb, zc, zs, yi, zf = st
        return [
            (x, yc - yi,      zs),
            (x, yc - yo * 0.78, zs + 0.04),
            (x, yc - yo,      zc),
            (x, yc - yo * 0.78, zb + 0.12),
            (x, yc,           zb),
            (x, yc + yo * 0.78, zb + 0.12),
            (x, yc + yo,      zc),
            (x, yc + yo * 0.78, zs + 0.04),
            (x, yc + yi,      zs),
            (x, yc + yi,      zf),
            (x, yc - yi,      zf),
        ]

    b.loft_sections([_tub_ring(st) for st in tub_stations], mat="va_hull_stealth_carbon", bucket="heavy",
                    cap_start=True, cap_end=True)

    # Smooth titanium cockpit coaming sills & outboard stealth chine fairings along tandem tub
    for sy in (-1.0, 1.0):
        b.beam((+5.20, yc + sy * 1.44, +0.52), (+12.40, yc + sy * 1.18, +0.44), 0.12, 0.14,
               "va_hull_titanium_silver", bucket="heavy")
        b.beam((+5.60, yc + sy * 0.90, +1.36), (+12.20, yc + sy * 0.80, +1.10), 0.09, 0.11,
               "va_hull_obsidian_slate", bucket="mech")

    # 3. SCULPTED REAR WSO BUBBLE CANOPY (X = +6.50 .. +9.58) seamlessly meeting `va_cockpit_flush_canopy_arch` (+9.55 .. +12.02)!
    # Uses clean single-surface faceted dichroic glass (ZERO double-wall black TIR occlusion from inside cockpit!)
    can_stations = [
        # (x,     y_sill, z_sill, y_ch,  z_ch,  y_top, z_top)
        (+5.55,  0.90,   1.38,   0.74,  1.92,  0.34,  2.32),  # Aft turtledeck fairing
        (+6.45,  0.89,   1.35,   0.74,  1.98,  0.34,  2.44),  # WSO headrest arch (generous headroom!)
        (+7.95,  0.86,   1.26,   0.71,  1.94,  0.32,  2.38),  # WSO crown
        (+9.56,  0.84,   1.10,   0.68,  1.66,  0.32,  2.04),  # Inter-seat tandem divider arch -> flush w/ Pilot canopy arch!
    ]
    # Clean single-surface faceted gold-tinted dichroic glass skin over rear WSO station (outward normals -> ZERO dark mirror!)
    glass_secs = [
        [
            (x, yc + ys, zs), (x, yc + ych, zch), (x, yc + yt, zt),
            (x, yc - yt, zt), (x, yc - ych, zch), (x, yc - ys, zs),
        ]
        for (x, ys, zs, ych, zch, yt, zt) in can_stations[1:]
    ]
    b.loft_sections(
        glass_secs,
        mat="va_canopy_gold_glass",
        bucket="raw",
        cap_start=False,
        cap_end=False,
        closed_ring=False,
    )

    # Solid opaque aft turtledeck spine fairing smoothly from WSO headrest (+6.50) back into the Port Boom dorsal spine!
    turtle_secs = [
        [
            (+3.20, yc - 1.24, +1.36), (+3.20, yc - 1.05, +2.05), (+3.20, yc - 0.52, +2.64),
            (+3.20, yc + 0.52, +2.64), (+3.20, yc + 1.05, +2.05), (+3.20, yc + 1.24, +1.36),
        ],
        [
            (+5.55, yc - 0.94, +1.36), (+5.55, yc - 0.78, +1.90), (+5.55, yc - 0.36, +2.30),
            (+5.55, yc + 0.36, +2.30), (+5.55, yc + 0.78, +1.90), (+5.55, yc + 0.94, +1.36),
        ],
        [
            (+6.45, yc - 0.91, +1.34), (+6.45, yc - 0.76, +2.00), (+6.45, yc - 0.36, +2.46),
            (+6.45, yc + 0.36, +2.46), (+6.45, yc + 0.76, +2.00), (+6.45, yc + 0.91, +1.34),
        ],
    ]
    b.loft_sections(turtle_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # Crisp armored stealth canopy bow arches (aft + mid tandem divider + subtle side rails — ZERO center nose bar blocking view!)
    for idx in (1, 3):  # WSO rear arch & mid tandem divider arch
        x, ys, zs, ych, zch, yt, zt = can_stations[idx]
        arch_pts = [
            (x, yc - ys - 0.02, zs), (x, yc - ych - 0.02, zch + 0.02), (x, yc - yt, zt + 0.03),
            (x, yc + yt, zt + 0.03), (x, yc + ych + 0.02, zch + 0.02), (x, yc + ys + 0.02, zs),
        ]
        for k in range(len(arch_pts) - 1):
            b.beam(arch_pts[k], arch_pts[k + 1], 0.075, 0.085, "va_hull_obsidian_slate", bucket="mech")

    # 4. PORT BOOM AFT BODY & ENGINE DUCT NACELLE (X = -12.60 .. +5.40 m, Y_bl = +3.80 m)
    port_aft_secs = [
        [
            (-12.60, yc - 1.15, +0.02), (-12.60, yc - 1.45, +0.62), (-12.60, yc - 1.15, +1.48),
            (-12.60, yc,        +1.66), (-12.60, yc + 1.08, +1.44), (-12.60, yc + 1.38, +0.62),
            (-12.60, yc + 1.05, +0.02),
        ],
        [
            (-7.80, yc - 1.45, -0.34), (-7.80, yc - 1.75, +0.62), (-7.80, yc - 1.38, +1.96),
            (-7.80, yc,        +2.36), (-7.80, yc + 1.24, +1.92), (-7.80, yc + 1.62, +0.62),
            (-7.80, yc + 1.26, -0.34),
        ],
        [
            (-1.50, yc - 1.55, -0.44), (-1.50, yc - 1.85, +0.58), (-1.50, yc - 1.42, +2.22),
            (-1.50, yc,        +2.68), (-1.50, yc + 1.28, +2.10), (-1.50, yc + 1.66, +0.58),
            (-1.50, yc + 1.32, -0.44),
        ],
        [
            (+5.30, yc - 1.32, -0.34), (+5.30, yc - 1.54, +0.54), (+5.30, yc - 1.16, +1.86),
            (+5.30, yc,        +2.24), (+5.30, yc + 1.16, +1.82), (+5.30, yc + 1.48, +0.54),
            (+5.30, yc + 1.18, -0.34),
        ],
    ]
    b.loft_sections(port_aft_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # Port Boom armored flank panel + brushed titanium dorsal strake + recessed heat vents
    b.chamfer_box((-3.8, yc + 1.58, +0.92), (8.4, 0.24, 0.96), cut=0.08, mat="va_hull_obsidian_slate", bucket="plate")
    b.box((-3.8, yc + 1.70, +1.18), (6.2, 0.04, 0.22), "va_accent_cobalt", bucket="fine")
    b.beam((-11.8, yc + 1.42, +0.62), (+4.8, yc + 1.50, +0.54), 0.14, 0.16, "va_hull_titanium_silver", bucket="heavy")


def _build_starboard_weapons_sensor_boom(b: KestrelBuilder) -> None:
    """Sculpts Kestrel's heavy STARBOARD Asymmetric Weapons & Long-Range E-WAR Sensor Boom (Y_bl = -4.80 m).

    Features:
      - Heavily faceted angular gunship prow staggered at X = +13.6 m (4.2 m behind Port Cockpit!)
      - Deep armored saddle cradling Chin EO/IR Optical Turret, paired Twin Plasma Cannons &
        splayed Ventral Stealth Missile Bay (4x AIM-90)!
      - Towering Sculpted Folding High-Gain E-WAR Radar Blade Fin rising dramatically to Z = +5.55 m!
    """
    yc = STBD_BOOM_Y  # -4.80 m

    # 1. HEAVY ANGULAR FACETED STARBOARD WEAPONS & SENSOR BOOM BODY (X = -11.4 .. +13.6 m)
    stbd_secs = [
        [
            (-11.40, yc - 1.22, +0.16), (-11.40, yc - 1.56, +0.74), (-11.40, yc - 1.18, +1.64),
            (-11.40, yc,        +1.84), (-11.40, yc + 1.32, +1.68), (-11.40, yc + 1.78, +0.74),
            (-11.40, yc + 1.38, +0.12),
        ],
        [
            (-5.80, yc - 1.48, -0.34), (-5.80, yc - 1.92, +0.66), (-5.80, yc - 1.42, +2.06),
            (-5.80, yc,        +2.38), (-5.80, yc + 1.58, +2.10), (-5.80, yc + 2.02, +0.66),
            (-5.80, yc + 1.58, -0.36),
        ],
        [
            (+1.80, yc - 1.54, -0.36), (+1.80, yc - 2.02, +0.64), (+1.80, yc - 1.46, +2.14),
            (+1.80, yc,        +2.44), (+1.80, yc + 1.62, +2.16), (+1.80, yc + 2.06, +0.64),
            (+1.80, yc + 1.60, -0.36),
        ],
        [
            (+8.40, yc - 1.32, -0.24), (+8.40, yc - 1.72, +0.58), (+8.40, yc - 1.24, +1.76),
            (+8.40, yc,        +1.98), (+8.40, yc + 1.32, +1.74), (+8.40, yc + 1.64, +0.58),
            (+8.40, yc + 1.28, -0.24),
        ],
        [
            (+11.80, yc - 0.88, -0.06), (+11.80, yc - 1.24, +0.52), (+11.80, yc - 0.86, +1.28),
            (+11.80, yc,        +1.42), (+11.80, yc + 0.86, +1.28), (+11.80, yc + 1.20, +0.52),
            (+11.80, yc + 0.88, -0.06),
        ],
        [
            (+13.60, yc - 0.42, +0.18), (+13.60, yc - 0.68, +0.50), (+13.60, yc - 0.44, +0.86),
            (+13.60, yc,        +0.96), (+13.60, yc + 0.44, +0.86), (+13.60, yc + 0.68, +0.50),
            (+13.60, yc + 0.42, +0.18),
        ],
    ]
    b.loft_sections(stbd_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # Armored beveled sensor/gun prow face + heavy twin long-range recessed rail/autocannon barrels!
    b.chamfer_box((+13.55, yc, +0.54), (0.36, 1.12, 0.64), cut=0.10, mat="va_armor_ram_dark", bucket="heavy")
    for dy_b in (-0.28, +0.28):
        b.cylinder((+14.55, yc + dy_b, +0.56), 0.072, 1.95, "va_hull_obsidian_slate", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+15.65, yc + dy_b, +0.56), 0.048, 0.65, "va_titanium_heatblued", segs=16, bucket="fine",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((+15.92, yc + dy_b, +0.56), 0.068, 0.044, 0.14, "va_titanium_bare", segs=16, bucket="fine",
               rot=(0.0, math.pi * 0.5, 0.0))

    # Heavy brushed-titanium outer chine armor & compound-tapered aerodynamic E-WAR radome hump on Starboard Boom!
    b.beam((-10.8, yc - 1.58, +0.72), (+11.8, yc - 1.24, +0.52), 0.15, 0.18, "va_hull_titanium_silver", bucket="heavy")
    radome_secs = [
        [(+3.4, yc - 0.92, +2.10), (+3.4, yc + 0.92, +2.10), (+3.4, yc + 0.54, +2.50), (+3.4, yc - 0.54, +2.50)],
        [(+6.6, yc - 0.88, +1.96), (+6.6, yc + 0.88, +1.96), (+6.6, yc + 0.50, +2.38), (+6.6, yc - 0.50, +2.38)],
        [(+9.2, yc - 0.66, +1.68), (+9.2, yc + 0.66, +1.68), (+9.2, yc + 0.34, +1.96), (+9.2, yc - 0.34, +1.96)],
        [(+10.8, yc - 0.32, +1.36), (+10.8, yc + 0.32, +1.36), (+10.8, yc + 0.16, +1.48), (+10.8, yc - 0.16, +1.48)],
    ]
    b.loft_sections(radome_secs, mat="va_hull_obsidian_slate", bucket="plate", cap_start=True, cap_end=True)
    b.box((+6.4, yc, +2.42), (3.80, 0.36, 0.03), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.08, 0.0))
    b.registry_quad((+6.2, yc - 1.66, +1.36), 2.30, 0.54, facing="-Y", tilt_x=0.38)
    # Recessed AESA side-looking airborne radar (SLAR) array panels along outer starboard boom flank!
    for rx in (-2.6, +1.2, +5.0):
        b.chamfer_box((rx, yc - 1.76, +1.26), (2.40, 0.14, 0.58), cut=0.06, mat="va_armor_ram_dark", bucket="mech")
        b.louver_slats((rx, yc - 1.84, +1.26), 2.05, 0.42, 0.04, count=10, angle_deg=32.0,
                       mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0))

    # 2. TOWERING FOLDING HIGH-GAIN E-WAR RADAR BLADE FIN (B-Wing / Corsair Iconic Asymmetric Fin!)
    # Sweeps dramatically up & slightly canted outboard (-10 deg) from Starboard Boom spine to Z = +5.55 m!
    fin_hinge_y = yc - 0.68
    # Heavy articulated hydraulic folding hinge knuckle housing at fin base (X = -3.8 .. +2.6, Z = 2.0 .. 2.55)
    b.chamfer_box((-0.6, fin_hinge_y, +2.32), (6.40, 0.72, 0.52), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
    for hx in (-2.8, -0.6, +1.6):
        b.cylinder((hx, fin_hinge_y, +2.48), 0.16, 0.84, "va_titanium_bare", segs=20, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((hx + 0.38, fin_hinge_y, +2.48), 0.19, 0.14, 0.08, "va_armor_ram_dark", segs=18, bucket="fine",
               rot=(0.0, math.pi * 0.5, 0.0))

    # Multi-station compound-swept aerodynamic stealth blade airfoil climbing from Z = +2.45 -> +5.55 m!
    fin_secs = [
        # (z,     x_le,  x_mid, x_te,   y_off, half_t)
        (+2.45, +2.55, -0.35, -3.90,  0.00,  0.24),
        (+3.45, +1.35, -1.05, -4.45, -0.18,  0.19),
        (+4.55, -0.15, -1.90, -4.95, -0.38,  0.14),
        (+5.55, -1.75, -2.85, -5.25, -0.56,  0.08),
    ]
    blade_rings = []
    for z, xle, xm, xte, yoff, ht in fin_secs:
        yy = fin_hinge_y + yoff
        blade_rings.append([
            (xle, yy,      z),
            (xm,  yy - ht, z),
            (xte, yy,      z),
            (xm,  yy + ht, z),
        ])
    b.loft_sections(blade_rings, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=True, cap_end=True)

    # Brushed dull titanium razor leading edge + muted steel-blue tactical fin flash + top ECM sensor pod!
    b.beam((+2.55, fin_hinge_y, +2.45), (-1.75, fin_hinge_y - 0.56, +5.55), 0.13, 0.15,
           "va_hull_titanium_silver", bucket="heavy")
    # Embedded phased-array E-WAR slat strip & low-vis steel-blue band on both faces of blade fin
    b.chamfer_box((-1.55, fin_hinge_y - 0.31, +4.05), (3.10, 0.36, 0.42), cut=0.04, mat="va_accent_cobalt", bucket="plate",
                  rot=(0.17, 0.0, 0.0))
    # Sleek ECM pod capping the top of the folding radar blade (Z = +5.58 m)
    b.chamfer_box((-3.35, fin_hinge_y - 0.56, +5.60), (3.55, 0.24, 0.22), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")
    b.box((-1.58, fin_hinge_y - 0.56, +5.60), (0.14, 0.16, 0.12), "va_emi_ice_cyan", bucket="raw")


def _build_asymmetric_crescent_gull_wings(b: KestrelBuilder) -> None:
    """Sculpts Kestrel's bold 2:1 Asymmetric Swept Crescent Gull Wings:
      - Starboard Long High-Altitude Recon Crescent Wing: Y = -6.0 -> -15.9 m (9.9 m outboard span!)
        sweeps UP +6 deg to an armored gull knuckle at Y = -9.8 m, then cranks DOWN -9 deg & sweeps
        gracefully aft into a downturned stealth ECM wingtip talon!
      - Port Short Aggressive Strike Winglet: Y = +4.8 -> +11.2 m (6.4 m outboard span!)
        muscular swept predator strike winglet with twin underwing missile pylon & swept RCS wingtip!
    """
    # ------------------------------------------------------------------
    # 1. STARBOARD LONG HIGH-ALTITUDE RECON CRESCENT WING (Y = -5.6 -> -18.2 m — Dramatic 2.2:1 Asymmetry!)
    # ------------------------------------------------------------------
    # (y, x_le, x_crest, x_te, z_le, z_top, z_bot, z_te)
    stbd_wing_stations = [
        (-5.60, +5.40, +0.40, -6.20, +0.58, +1.56, +0.06, +0.52),  # Thick blended boom root
        (-7.60, +3.60, -0.60, -6.60, +0.84, +1.46, +0.44, +0.78),  # Inner gull climb (+6 deg)
        (-9.80, +1.40, -1.95, -7.20, +1.12, +1.56, +0.78, +1.04),  # Armored gull-knuckle pylon station!
        (-13.40, -2.20, -4.55, -8.50, +0.62, +0.94, +0.40, +0.58), # Long outer recon scythe anhedral (-9 deg)
        (-17.20, -6.10, -7.65, -9.85, +0.10, +0.30, +0.00, +0.08), # Extended razor high-altitude recon tip!
        (-18.15, -7.50, -8.55, -10.25, -0.46, -0.30, -0.50, -0.44), # Aggressive downturned stealth wingtip talon!
    ]

    def _wing_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        y, xle, xc, xte, zle, zt, zb, zte = st
        return [
            (xle, y, zle),
            (xc,  y, zt),
            (xte, y, zte),
            (xc,  y, zb),
        ]

    b.loft_sections([_wing_ring(st) for st in stbd_wing_stations], mat="va_hull_stealth_carbon", bucket="heavy",
                    cap_start=True, cap_end=True)

    # Brushed dull titanium razor leading edges along entire Starboard Crescent Wing!
    for i in range(len(stbd_wing_stations) - 1):
        a, c = stbd_wing_stations[i], stbd_wing_stations[i + 1]
        b.beam((a[1], a[0], a[4]), (c[1], c[0], c[4]), 0.14 if i < 3 else 0.09, 0.15 if i < 3 else 0.10,
               "va_hull_titanium_silver", bucket="heavy")

    # Armored gull-knuckle pod fairing at Y = -9.80 m (anchors underwing recon drop-pod cleanly!)
    b.chamfer_box((-2.25, -9.80, +1.02), (6.40, 0.96, 0.68), cut=0.14, mat="va_hull_obsidian_slate", bucket="heavy")
    b.box((-1.60, -9.80, +1.37), (4.60, 0.42, 0.03), "va_accent_cobalt", bucket="fine")
    # Recessed weathered titanium wing-panel inlays + trailing flap actuator fairings
    b.chamfer_box((-3.85, -11.40, +0.86), (3.40, 2.20, 0.14), cut=0.10, mat="va_hull_obsidian_slate", bucket="plate",
                  rot=(0.15, 0.0, 0.42))
    b.box((-3.45, -13.10, +0.62), (2.40, 0.48, 0.04), "va_accent_cobalt", bucket="fine", rot=(0.16, 0.0, 0.44))
    for fy, fx, fz in ((-7.8, -6.55, +0.58), (-11.3, -7.75, +0.62), (-14.0, -8.85, +0.26)):
        b.chamfer_box((fx, fy, fz), (1.35, 0.22, 0.24), cut=0.05, mat="va_armor_ram_dark", bucket="mech")
    # Starboard wingtip emerald navigation beacon
    b.box((-8.15, -18.18, -0.40), (0.62, 0.06, 0.08), "va_emi_hud_green", bucket="raw")

    # ------------------------------------------------------------------
    # 2. PORT SHORT AGGRESSIVE STRIKE WINGLET (Y = +4.6 -> +10.9 m)
    # ------------------------------------------------------------------
    port_wing_stations = [
        (+4.60, +3.80, -0.60, -6.80, +0.54, +1.48, +0.06, +0.50),  # Blended Port Boom root
        (+6.80, +1.60, -1.90, -7.20, +0.76, +1.32, +0.42, +0.72),  # Aggressive upward gull knee
        (+9.20, -1.20, -3.70, -7.90, +0.48, +0.84, +0.28, +0.46),  # Outer strike blade cranked down
        (+10.75, -3.35, -5.00, -8.35, +0.24, +0.46, +0.14, +0.22), # Meets va_ext_swept_wingtip_rcs!
    ]
    # Reverse vertex winding on +Y side so outward normals remain strictly positive!
    b.loft_sections(
        [list(reversed(_wing_ring(st))) for st in port_wing_stations],
        mat="va_hull_stealth_carbon",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )
    for i in range(len(port_wing_stations) - 1):
        a, c = port_wing_stations[i], port_wing_stations[i + 1]
        b.beam((a[1], a[0], a[4]), (c[1], c[0], c[4]), 0.13, 0.14, "va_hull_titanium_silver", bucket="heavy")

    # Port gull-knee hardpoint fairing + muted steel-blue strike flash + twin slung stealth missiles!
    b.chamfer_box((-2.20, +6.95, +0.76), (5.20, 0.78, 0.56), cut=0.12, mat="va_hull_obsidian_slate", bucket="heavy")
    b.box((-2.10, +6.95, +1.06), (3.80, 0.34, 0.03), "va_accent_cobalt", bucket="fine")
    # Underwing strike pylon + twin AIM-90 stealth missiles under Port gull knee!
    b.chamfer_box((-2.10, +7.00, +0.16), (2.40, 0.18, 0.58), cut=0.04, mat="va_armor_ram_dark", bucket="mech")
    b.chamfer_box((-2.10, +7.00, -0.14), (2.10, 0.62, 0.12), cut=0.03, mat="va_hull_obsidian_slate", bucket="mech")
    for dy_m in (-0.22, +0.22):
        b.stealth_missile((-2.00, +7.00 + dy_m, -0.28), length=2.45, radius=0.085)

    # ------------------------------------------------------------------
    # 3. STRUCTURAL LANDING GEAR WHEEL-WELL SPONSONS (Connecting Gear Cleanly into Belly!)
    # ------------------------------------------------------------------
    for gx, gy, gw in (
        (+10.20, PORT_BOOM_Y, 0.92),  # Fore Port nose gear well under Cockpit Boom
        (-4.60,  PORT_BOOM_Y, 1.04),  # Aft Port main gear well
        (-3.80,  STBD_BOOM_Y, 1.04),  # Aft Stbd main gear well
        (+5.80,  STBD_BOOM_Y, 0.92),  # Fore Stbd outrigger gear well
    ):
        b.chamfer_box((gx, gy, -0.22), (1.75, gw, 0.44), cut=0.12, mat="va_armor_ram_dark", bucket="heavy")
        b.ring((gx, gy, -0.44), 0.36, 0.22, 0.10, "va_titanium_bare", segs=18, bucket="mech")

    # ------------------------------------------------------------------
    # 4. CABIN INTERIOR ENCLOSURE BULKHEADS (Aft Firewall & Starboard S1 Rack Backing!)
    # ------------------------------------------------------------------
    # Clean matte stealth carbon alcove shelves & surround framing the 6 S1 pull-out modules (Y = -1.42)
    b.chamfer_box((0.0, -1.44, +0.96), (3.16, 0.64, 0.06), cut=0.015, mat="va_int_frame_carbon", bucket="plate")
    b.chamfer_box((0.0, -1.80, +1.30), (3.44, 0.12, 2.66), cut=0.02, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((0.0, -1.48, +2.24), (3.24, 0.66, 0.62), cut=0.03, mat="va_int_wall_slate", bucket="plate")
    for sx_end in (-1.68, +1.68):
        b.chamfer_box((sx_end, -1.46, +1.30), (0.24, 0.66, 2.62), cut=0.03, mat="va_int_frame_carbon", bucket="heavy")
    # Sealed aft engineering firewall behind S2 engine manifold (X = -7.15) & forward cockpit passage wall (X = +5.25)
    b.chamfer_box((-7.15, 0.0, +1.32), (0.24, 3.60, 2.86), cut=0.04, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((+5.25, -0.55, +1.32), (0.22, 2.50, 2.84), cut=0.04, mat="va_int_wall_slate", bucket="heavy")
    # Angled interior port-forward companionway alcove leading cleanly toward the Port Tandem Cockpit!
    b.chamfer_box((+5.10, +1.42, +0.16), (1.40, 1.15, 0.32), cut=0.04, mat="va_floor_titanium_deck", bucket="plate")


# ---------------------------------------------------------------------------
# Varda Aerospace Modular Kit Mesh Cache & Spawner
# ---------------------------------------------------------------------------

def _get_va_mesh(
    part_id: str,
    va_mats: dict[str, bpy.types.Material],
    cache: dict[str, bpy.types.Mesh],
) -> bpy.types.Mesh:
    key = f"kes5_va__{part_id}"
    m = cache.get(key)
    if m is not None:
        return m
    obj, _sockets = build_va_part(part_id, mats=va_mats, livery="stealth")
    mesh = obj.data
    mesh.name = key
    mesh.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)
    cache[key] = mesh
    return mesh


def _spawn(
    scene: bpy.types.Scene,
    mesh: bpy.types.Mesh,
    name: str,
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else tuple(float(s) for s in scale)
    return obj


def _ground_object_z(obj: bpy.types.Object, target_z: float) -> None:
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(v.z for v in corners)
    obj.location.z += target_z - min_z


# ---------------------------------------------------------------------------
# Master Assembly: Kestrel V5 GLB + `SpaceShipSystems.cpp` Compatible Report
# ---------------------------------------------------------------------------

def build_kestrel_v5_scene(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material] | None = None,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
    out_dir: str = KESTREL_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Kestrel V5 (`Varda Aerospace` ~34 m Asymmetric Twin-Crew Stealth Recon & Strike Gunship)."""
    os.makedirs(out_dir, exist_ok=True)
    base_mats = build_varda_aerospace_materials(livery="stealth", wear=0.16) if mats is None else mats
    va_mats = _enforce_zero_clearcoat_and_tune(base_mats)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []
    used_parts: set[str] = set()

    # 1. Sculpted Asymmetric Twin-Boom Airframe + 2:1 Crescent Gull Wings + Folding Radar Blade Fin
    b = KestrelBuilder("kestrel_v5_airframe")
    _build_central_armored_spine(b)
    _build_port_tandem_cockpit_boom(b)
    _build_starboard_weapons_sensor_boom(b)
    _build_asymmetric_crescent_gull_wings(b)
    airframe_obj = b.finish(va_mats)
    objs.append(airframe_obj)

    def place_va(
        pid: str,
        name: str,
        pos: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
    ) -> bpy.types.Object:
        used_parts.add(pid)
        mesh = _get_va_mesh(pid, va_mats, kit_cache)
        ob = _spawn(scene, mesh, f"kes_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    # ==================================================================
    # 2. VARDA AEROSPACE EXTERIOR STEALTH HARDWARE (`va_ext_*`)
    # ==================================================================
    # Staggered Twin 2D Flat-Chevron Stealth Vectoring Nozzles (Port aft, Stbd staggered 1.8 m forward!)
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_port", (-13.45, +2.85, +0.26), (0, 0, 0), 1.48)
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_stbd", (-11.65, -3.45, +0.36), (0, 0, 0), 1.48)

    # Cantilevered Gull-Curved Supersonic S-Duct Intakes tucked along inner boom cheeks
    place_va("va_ext_s_duct_intake_cowl", "sduct_port", (+3.35, +2.55, +0.58), (0, 0, -4), 1.24)
    place_va("va_ext_s_duct_intake_cowl", "sduct_stbd", (+1.55, -3.20, +0.62), (0, 0, +4), 1.24)

    # Oversized Chin EO/IR Optical Recon Turret nestled under Starboard Boom prow!
    place_va("va_ext_chin_eoir_sensor_pod", "chin_eoir_stbd", (+11.45, STBD_BOOM_Y, -0.60), (0, 0, 0), 1.65)

    # Heavy Cowled Twin Plasma Cannons faired cleanly into Starboard Weapons Boom cheeks!
    place_va("va_ext_recessed_plasma_cannon", "plasma_cannon_outer", (+9.95, STBD_BOOM_Y - 1.38, +0.34), (0, 0, 0), 1.38)
    place_va("va_ext_recessed_plasma_cannon", "plasma_cannon_inner", (+9.10, STBD_BOOM_Y + 1.32, +0.20), (0, 0, 0), 1.32)

    # Recessed Ventral Stealth Missile Bay (splayed downward revealing 4x AIM-90 missiles under Starboard Boom!)
    place_va("va_ext_internal_weapon_bay", "ventral_missile_bay", (+2.15, STBD_BOOM_Y, -0.20), (180, 0, 0), 1.24)

    # Asymmetric Canted Dorsal V-Tail Fin balancing the towering Starboard Radar Blade!
    place_va("va_ext_cantilever_v_tail_fin", "vtail_port_aft", (-9.85, +2.75, +1.82), (0, 0, 0), 1.68)

    # Swept Stealth Wingtip RCS on Port Strike Winglet + Recon Drop Pod under Starboard Gull Knuckle!
    place_va("va_ext_swept_wingtip_rcs", "wingtip_rcs_port", (-5.45, +11.10, +0.16), (0, 0, 0), 1.32)
    place_va("va_ext_external_service_pod", "recon_pod_stbd_wing", (-2.25, -9.80, -0.08), (0, 0, 0), 1.22)
    # Knife-edge LERX strake fairing blending Starboard Wing root into Starboard Boom!
    place_va("va_ext_lerx_chine_strake", "lerx_stbd_root", (+5.35, -6.30, +0.36), (0, 0, 0), 1.48)

    # Flush Recessed Serrated Dorsal Thermal Louver Banks + Stealth Armor Chevron Panels along Spine
    place_va("va_ext_serrated_radiator_louver", "dorsal_rad_aft", (-8.10, +0.10, +2.86), (0, 0, 0), 1.18)
    place_va("va_ext_serrated_radiator_louver", "dorsal_rad_mid", (-5.40, +0.10, +3.24), (0, 0, 0), 1.08)
    place_va("va_ext_stealth_armor_chevron", "dorsal_armor_port", (-1.40, +3.80, +2.64), (0, 0, 0), 1.05)
    place_va("va_ext_stealth_armor_chevron", "dorsal_armor_stbd", (-1.40, -4.80, +2.38), (0, 0, 0), 1.05)

    # Sturdy Stealth Quad-Point Landing Gear Struts (`va_ext_stealth_landing_gear`) seated 100% FLUSH on Tarmac!
    for g_name, gx, gy, gscale in (
        ("gear_nose_port", +10.20, PORT_BOOM_Y, 1.06),
        ("gear_main_port",  -4.60, PORT_BOOM_Y, 1.10),
        ("gear_main_stbd",  -3.80, STBD_BOOM_Y, 1.10),
        ("gear_fore_stbd",  +5.80, STBD_BOOM_Y, 1.06),
    ):
        g_ob = place_va("va_ext_stealth_landing_gear", g_name, (gx, gy, GROUND_Z), (0, 0, 90), gscale)
        _ground_object_z(g_ob, GROUND_Z)

    # ==================================================================
    # 3. TANDEM TWIN-SEAT STEALTH COCKPIT (`va_cockpit_*` on Port Boom!)
    # ==================================================================
    # Front Pilot Station (X = +10.25, Y = +3.80, Z_floor = +0.22) + Flush Varda Pilot Canopy Arch (+9.55 .. +12.10)!
    place_va("va_cockpit_ejection_seat",     "pilot_seat",      (+10.18, PORT_BOOM_Y, +0.22), (0, +6, -90), 0.88)
    place_va("va_cockpit_sidestick_hotas",   "pilot_hotas",     (+10.46, PORT_BOOM_Y, +0.22), (0, 0, -90),  0.86)
    place_va("va_cockpit_holo_hud_dash",     "pilot_hud_dash",  (+11.12, PORT_BOOM_Y, +0.22), (0, 0, -90),  0.82)
    place_va("va_cockpit_flush_canopy_arch", "pilot_canopy_arch", (+10.80, PORT_BOOM_Y, +1.08), (0, 0, -90), (0.98, 1.20, 1.06))

    # Stadium-Stepped Rear WSO / Recon Officer Station (X = +7.35, Y = +3.80, Z_floor = +0.44!)
    place_va("va_cockpit_ejection_seat",     "wso_seat",        (+7.28, PORT_BOOM_Y, +0.44), (0, +6, -90),  0.88)
    place_va("va_cockpit_wso_rear_station",  "wso_console",     (+8.32, PORT_BOOM_Y, +0.44), (0, 0, -90),   0.92)
    place_va("va_cockpit_avionics_firewall", "cockpit_firewall", (+6.15, PORT_BOOM_Y, +0.42), (0, 0, -90),  0.96)

    # ==================================================================
    # 4. WALKABLE TWIN-CREW VARDA STEALTH OPS CABIN (`va_int_*` + `va_sys_*`)
    #    100% open walkable interior at Z = 0.00 m inside Central Armored Spine!
    # ==================================================================
    # Continuous 12 m stealth floor grate conduit spine & inverted-V overhead light spine (X = -6 .. +4)
    for cx in (-6.0, -4.0, -2.0, 0.0, +2.0, +4.0):
        place_va("va_int_floor_grate_spine_2m",    f"cabin_floor_{cx:+.0f}", (cx, 0.0, 0.0))
        place_va("va_int_ceiling_stealth_spine_2m", f"cabin_ceil_{cx:+.0f}", (cx, 0.0, 0.0))

    # Port Cabin Wall (Y = +1.20 facing -Y): faceted stealth walls, folding crew jumpseat pod, conduit & fuse box
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_aft1", (-6.0, +1.20, 0.0))
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_aft2", (-4.0, +1.20, 0.0))
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_mid",  (-2.0, +1.20, 0.0))
    place_va("va_int_crew_jumpseat_pod_2m",    "crew_jumpseat",  (0.0,  +1.56, 0.0))
    place_va("va_int_corridor_stealth_rib_2m", "wall_port_fwd",  (+2.0, +1.20, 0.0))
    place_va("va_sys_conduit_flush_run_2m",    "conduit_port",   (+2.0, +1.18, +0.62))
    place_va("va_sys_relay_fuse_panel",        "fuse_panel_port", (+1.56, +1.16, +0.96))

    # Starboard Cabin Wall (Y = -1.20 facing +Y): stealth ribs + 2-tier 6-module physicalized S1 rack!
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_aft1", (-6.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_aft2", (-4.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_mid",  (-2.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_sys_conduit_flush_run_2m",    "conduit_stbd_lo", (-2.0, -1.18, +0.62), (0, 0, 180))
    place_va("va_int_corridor_stealth_rib_2m", "wall_stbd_fwd",  (+4.0, -1.20, 0.0), (0, 0, 180))
    place_va("va_sys_conduit_flush_run_2m",    "conduit_stbd_hi", (0.0,  -1.20, +2.04), (0, 0, 180))

    # 6 Physicalized Pull-Out S1 Stealth Components on Lower (Z=0.06) & Upper (Z=1.00) Shelves!
    rack_xs = (-1.00, 0.00, +1.00)
    lo_mods = ("va_sys_power_core_s1", "va_sys_shield_emitter_s1", "va_sys_cryo_cooler_s1")
    hi_mods = ("va_sys_capacitor_cell_s1", "va_sys_recon_avionics_pack", "va_sys_life_support_compact")
    for rx, lo_id, hi_id in zip(rack_xs, lo_mods, hi_mods):
        place_va(lo_id, f"bay_{lo_id}", (rx, -1.42, +0.06), (0, 0, 180))
        place_va(hi_id, f"bay_{hi_id}", (rx, -1.42, +1.00), (0, 0, 180))

    # Fore & Aft Hexagonal Chevron Pressure Bulkhead Doors
    place_va("va_int_bulkhead_chevron_door_2m", "bulkhead_aft_eng", (-3.25, 0.0, 0.0))
    place_va("va_int_bulkhead_chevron_door_2m", "bulkhead_fwd_air", (+3.05, 0.0, 0.0))

    # Aft Engineering Chamber (behind aft chevron bulkhead: S2 Engine Manifold + S1 Jump Spool!)
    place_va("va_sys_engine_manifold_s2", "engine_manifold_s2", (-6.15, 0.0, 0.0), (0, 0, +90))
    place_va("va_sys_jump_spool_s1",      "jump_spool_s1",      (-4.65, -0.78, 0.0), (0, 0, +135))

    # Ventral Entry Airlock Collar + Retractable Boarding Ladder deployed cleanly to Tarmac Z = -1.65 m!
    place_va("va_int_airlock_ventral_collar", "ventral_airlock", (+4.15, +0.05, -0.52), (0, 0, 0), 1.0)
    lad_ob = place_va("va_int_boarding_ladder_retractable", "boarding_ladder", (+4.15, +1.85, GROUND_Z), (0, 0, 180), 0.92)
    _ground_object_z(lad_ob, GROUND_Z)

    # ==================================================================
    # 5. COMPUTE BOUNDS, EXPORT MULTI-MATERIAL GLB & GAMEPLAY REPORT JSON
    # ==================================================================
    bpy.context.view_layer.update()
    total_tris = 0
    all_mat_names: set[str] = set()
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    for ob in objs:
        if ob.type == "MESH" and ob.data is not None:
            ob.data.calc_loop_triangles()
            total_tris += len(ob.data.loop_triangles)
            for m in ob.data.materials:
                if m is not None:
                    all_mat_names.add(m.name)
            for c in ob.bound_box:
                wc = ob.matrix_world @ Vector(c)
                for i in range(3):
                    bmin[i] = min(bmin[i], float(wc[i]))
                    bmax[i] = max(bmax[i], float(wc[i]))

    length = round(bmax[0] - bmin[0], 2)
    width = round(bmax[1] - bmin[1], 2)
    height = round(bmax[2] - bmin[2], 2)

    def pt_s(x: float, y_bl: float, z: float) -> list[float]:
        """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
        return [round(x, 3), round(-y_bl, 3), round(z, 3)]

    glb_path = os.path.join(out_dir, "kestrel_v5.glb")
    glb_info: dict[str, Any] = {}
    if export_glb:
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)

    report: dict[str, Any] = {
        "name": "kestrel_v5",
        "display_name": "Kestrel V5",
        "version": "v5_varda_asymmetric_stealth_gunship",
        "manufacturer": "Varda Aerospace",
        "hull_registry": "KESTREL // VA-11",
        "class": "gunship",
        "role": "Asymmetric Twin-Crew Long-Range Stealth Recon & Strike Gunship",
        "seats": 2,
        "triangles": total_tris,
        "object_count": len(objs),
        "kit_parts_used": sorted(used_parts),
        "kit_part_type_count": len(used_parts),
        "materials": sorted(all_mat_names),
        "glb": os.path.basename(glb_path),
        "glb_verification": glb_info,
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Cabin floor u=0, ground u=-gear_m.",
        "gear_m": round(abs(GROUND_Z), 3),
        "belly_m": 0.56,
        "length": length,
        "width": width,
        "height": height,
        "bounds": {
            "f": [round(bmin[0], 3), round(bmax[0], 3)],
            "r": [round(-bmax[1], 3), round(-bmin[1], 3)],
            "u": [round(bmin[2], 3), round(bmax[2], 3)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 3), round(-(bmin[1] + bmax[1]) * 0.5, 3), round((bmin[2] + bmax[2]) * 0.5, 3)],
            "half": [round(length * 0.5, 3), round(width * 0.5, 3), round(height * 0.5, 3)],
        },
        "seat": {"f": 10.18, "r": -PORT_BOOM_Y, "u": 0.22},
        "pilot_eye": {"f": 10.10, "r": -PORT_BOOM_Y, "u": 1.38},
        "stand_by_seat": {"f": 4.20, "r": -0.60, "u": 0.0},
        "boarding_point": {"f": 4.15, "r": -2.40, "u": GROUND_Z},
        "boarding_faces": [0.0, 1.0, 0.0],
        "rooms": [
            {"name": "stealth_ops_cabin", "label": "STEALTH OPS CABIN", "box": {"f": [-3.2, 3.0], "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "aft_engineering",   "label": "AFT DRIVE BAY",     "box": {"f": [-6.8, -3.3], "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "airlock_vestibule", "label": "VENTRAL AIRLOCK",   "box": {"f": [3.1, 5.1], "r": [-1.2, 1.2], "u": [0.0, 2.6]}},
            {"name": "tandem_cockpit",    "label": "TANDEM RECON COCKPIT", "box": {"f": [6.1, 12.2], "r": [-4.6, -3.0], "u": [0.2, 2.3]}},
        ],
        "stations": [
            {"name": "pilot", "role": "pilot", "seat": {"f": 10.18, "r": -PORT_BOOM_Y, "u": 0.22}, "stand": {"f": 4.2, "r": -0.6, "u": 0.0}, "faces": [1.0, 0.0, 0.0]},
            {"name": "wso_recon", "role": "gunner", "seat": {"f": 7.28, "r": -PORT_BOOM_Y, "u": 0.44}, "stand": {"f": 4.2, "r": -0.6, "u": 0.0}, "faces": [1.0, 0.0, 0.0]},
            {"name": "jumpseat", "role": "crew", "seat": {"f": 0.0, "r": -1.35, "u": 0.0}, "stand": {"f": 0.0, "r": -0.45, "u": 0.0}, "faces": [0.0, 1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-1.00, -1.42, 0.48), "stand": pt_s(-1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s( 0.00, -1.42, 0.48), "stand": pt_s( 0.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(+1.00, -1.42, 0.48), "stand": pt_s(+1.00, -0.45, 0.0), "size": [0.96, 0.66, 0.84]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-1.00, -1.42, 1.42), "stand": pt_s(-1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.84]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s( 0.00, -1.42, 1.44), "stand": pt_s( 0.00, -0.45, 0.0), "size": [0.96, 0.67, 0.88]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(+1.00, -1.42, 1.44), "stand": pt_s(+1.00, -0.45, 0.0), "size": [0.96, 0.65, 0.88]},
            {"name": "engine_manifold",   "kind": "engine",            "point": pt_s(-6.15,  0.00, 1.15), "stand": pt_s(-4.85,  0.00, 0.0), "size": [1.46, 2.40, 2.27]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-4.65, -0.78, 0.50), "stand": pt_s(-4.20,  0.10, 0.0), "size": [0.94, 0.68, 0.98]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-2.25, -9.80, 0.26), "stand": pt_s(-2.25, -9.80, GROUND_Z), "size": [3.14, 0.90, 0.82]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_manifold",   "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "shield_generator",  "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "cooler",      "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
            {"from": "power_plant", "to": "avionics",          "kind": "power",   "junction": {"point": pt_s(+1.56, +1.16, 1.28), "stand": pt_s(+1.56, +0.45, 0.0)}},
        ],
        "guns": [
            {"name": "stbd_boom_rail_outer", "point": pt_s(+15.95, STBD_BOOM_Y - 0.28, +0.56), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_boom_rail_inner", "point": pt_s(+15.95, STBD_BOOM_Y + 0.28, +0.56), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_plasma_outer",    "point": pt_s(+11.72, STBD_BOOM_Y - 1.38, +0.62), "direction": [1.0, 0.0, 0.0]},
            {"name": "stbd_plasma_inner",    "point": pt_s(+10.80, STBD_BOOM_Y + 1.32, +0.48), "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": [
            {"name": "nozzle_port_2d", "point": pt_s(-15.25, +2.85, +0.88), "direction": [-1.0, 0.0, 0.0], "radius": 0.62},
            {"name": "nozzle_stbd_2d", "point": pt_s(-13.45, -3.45, +0.98), "direction": [-1.0, 0.0, 0.0], "radius": 0.62},
        ],
        "lights": [
            {"kind": "cockpit", "point": pt_s(+10.30, PORT_BOOM_Y, +1.65)},
            {"kind": "cabin",   "point": pt_s( 0.00,  0.00,        +2.35)},
            {"kind": "landing", "point": pt_s(+10.20, PORT_BOOM_Y, -0.60)},
            {"kind": "landing", "point": pt_s(+5.80,  STBD_BOOM_Y, -0.60)},
        ],
    }

    if export_glb:
        rep_path = os.path.join(out_dir, "kestrel_v5_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_kestrel_v5] COMPLETE: {length}m L x {width}m W x {height}m H | "
            f"{total_tris:,d} tris | {len(used_parts)} va_* kit types | "
            f"{glb_info.get('material_count', 0)} mats | {glb_info.get('file_bytes', 0) // 1024:,d} KB -> {glb_path}",
            flush=True,
        )

    return objs, report


def main() -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_kestrel_v5_scene(bpy.context.scene, export_glb=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
