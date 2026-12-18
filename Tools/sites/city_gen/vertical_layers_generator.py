#!/usr/bin/env python3
"""Universal Multi-Level 3D Vertical City Layers Generator (`Tools/sites/city_gen/vertical_layers_generator.py`).

Planet-agnostic, config/theme-driven 3D urban verticality engine for ANY SpaceGame city!
Implements 5 reusable multi-level urban exploration & navigation systems with ZERO hardcoded city coordinates:

  1. **Elevated Pedestrian Skybridges & Upper-Level Mezzanine Walkways (`Z = +7.5 m` & `Z = +13.5 m`):**
     - Spans enclosed glass-and-titanium skybridges (`urb_pedestrian_skywalk_24m`,
       `cdi3_skybridge_arcade_galleria_28m`, `cdi_interior_transit_skybridge_hall_24m`) and
       open-air cantilevered mezzanine deckways (`gw_plaza_courtyard_tile_16m` / `gw_industrial_deckway_16m`
       rimmed with `mkhs_curved_brass_glass_balustrade_4m` & `mkst_` streetlamps/sconces) directly
       between opposing buildings across avenues, back-alleys, and plazas — with real vertical access!
  2. **Multi-Level Terraced Staircase Streets & Escalator Cascades:**
     - Procedurally stitches sloped hillsides, sunken plazas, and elevated transit/mezzanine decks
       using `gw_concrete_grand_stairs_8m` (`+4.0 m` rise along `+X`), `mkst_hillside_stair_railing_flight_4m`
       (`+1.6 m` rise along `+Y`, `+2.0 m` at `1.25×`), `mktr_station_escalator_bank_8m` (`+3.96 m` rise
       along `+X`), and `mktr_panoramic_turbolift_car_4m` — building true multi-tier vertical loops
       (`Z = -6 m` underground metro ↔ `Z = 0` street ↔ `Z = +7.5 m` mezzanine/skybridge ↔ `Z = +12..24 m` hillside)!
  3. **Sunken Courtyard Plazas, Overpass Underpasses & Covered Multi-Level District Alley Cascades:**
     - Carves 3-tier stacked sunken urban plazas (ground court → mezzanine gallery → stacked overhead
       skybridges), sunlit pedestrian underpass & café plazas tucked directly beneath elevated Maglev
       viaducts, and rich multi-theme district back-alleys (`midtown_commercial`, `embassy_travertine`,
       `cove_maritime`, `valley_market`, `refinery_pipe_gantry`, `underworld_neon`) dressed heavily with
       `mkst_*`, `mku_*`, `mkhs_*`, `mktr_*`, and `mkf_*` Tier-1 micro-kits (ZERO road cars!).
  4. **Walkable Rooftop Terraces & Sky-Gardens:**
     - Dresses mid-rise, galleria, and vista-street roofs with accessible rooftop sky-gardens featuring
       courtyard pavers, perimeter `mkhs_curved_brass_glass_balustrade_4m`, `mkst_solar_shade_pergola_6m`,
       `mkst_cafe_bistro_patio_set_3m`, `mkst_tree_grate_planter_bed_4m`, `mkst_terraced_flowerbed_divider_6m`,
       `mkst_rooftop_solar_fin_array_6m`, `mkst_rooftop_hvac_air_handler_4m`, and `mkst_rooftop_access_bulkhead_4m`.
  5. **Full 3D Multi-Level Walk-Graph Connectivity:**
     - Records every skybridge, escalator cascade, hillside stair-street, underpass plaza, rooftop sky-garden,
       transfer hub vertical shaft, and underground metro descent into 3D `walk_paths` + `vertical_links`
       for BFS validation across ALL horizontal and vertical exploration tiers!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable


def _l2w(lx: float, ly: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    return (origin[0] + lx * c - ly * s, origin[1] + lx * s + ly * c)


def _pt3(lx: float, ly: float, z: float, origin: tuple[float, float], yaw_deg: float) -> list[float]:
    wx, wy = _l2w(lx, ly, origin, yaw_deg)
    return [round(wx, 2), round(wy, 2), round(z, 2)]


@dataclass(frozen=True)
class SkybridgeSpanSpec:
    span_id: str
    cx: float
    cy: float
    base_z: float
    yaw_deg: float
    district: str
    deck_offset_z: float = 7.5
    upper_deck_offset_z: float | None = None  # Optional stacked 2nd skybridge (e.g. +13.5 m!)
    scale: float = 1.0
    palette: str = "arden_civic_slate_tower"
    ring: int = 2
    add_open_balcony: bool = False
    add_support_pylons: bool = True


@dataclass(frozen=True)
class RooftopGardenSpec:
    garden_id: str
    cx: float
    cy: float
    roof_z: float
    yaw_deg: float
    district: str
    palette: str = "arden_civic_limestone"
    plinth_palette: str = "arden_urban_street"
    ring: int = 1
    span_x: float = 20.0
    span_y: float = 18.0
    include_pergola: bool = True
    include_solar_hvac: bool = True
    building_base_z: float | None = None  # If provided, builds a grounded terraced podium beneath the roof!


@dataclass
class VerticalLayerStats:
    elevated_skybridges: int = 0
    upper_mezzanine_walkways: int = 0
    stair_and_escalator_cascades: int = 0
    escalator_banks_placed: int = 0
    panoramic_turbolifts_placed: int = 0
    hillside_stair_streets: int = 0
    sunken_plazas: int = 0
    viaduct_underpass_plazas: int = 0
    rooftop_sky_gardens: int = 0
    rooftop_utility_decks: int = 0
    themed_district_alleys: int = 0
    maintenance_catwalk_routes: int = 0
    mkst_props_placed: int = 0
    total_vertical_props_placed: int = 0
    skybridges_by_district: dict[str, int] = field(default_factory=dict)
    cascades_by_district: dict[str, int] = field(default_factory=dict)
    vertical_links_by_kind: dict[str, int] = field(default_factory=dict)


class VerticalLayersGenerator:
    """Planet-agnostic multi-level 3D urban verticality, skybridge, stair-street, underpass & rooftop generator."""

    def __init__(self, seed: int = 202608) -> None:
        self.rng = random.Random(seed)
        self.stats = VerticalLayerStats()
        self.vertical_links: list[dict[str, Any]] = []
        self.walk_paths_3d: list[dict[str, Any]] = []
        self.anchors: dict[str, dict[str, Any]] = {}

    def _track_prop(self, pid: str) -> None:
        self.stats.total_vertical_props_placed += 1
        if pid.startswith("mkst_"):
            self.stats.mkst_props_placed += 1

    def record_vertical_link(
        self,
        *,
        kind: str,
        name: str,
        district: str,
        from_pt: list[float],
        to_pt: list[float],
        mode: str = "walk",
        extra_waypoints: list[list[float]] | None = None,
    ) -> None:
        """Records a true 3D multi-elevation link (`delta_z`, mode, district) & emits a connected 3D walk path."""
        dz = round(float(to_pt[2]) - float(from_pt[2]), 2)
        self.vertical_links.append({
            "kind": kind,
            "name": name,
            "district": district,
            "mode": mode,
            "from": [round(float(v), 2) for v in from_pt],
            "to": [round(float(v), 2) for v in to_pt],
            "delta_z_m": dz,
        })
        self.stats.vertical_links_by_kind[kind] = self.stats.vertical_links_by_kind.get(kind, 0) + 1
        raw_pts = [from_pt] + (extra_waypoints or []) + [to_pt]
        pts: list[list[float]] = []
        for a, b in zip(raw_pts[:-1], raw_pts[1:]):
            seg_dz = abs(float(b[2]) - float(a[2]))
            seg_xy = math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
            sub = max(1, int(math.ceil(max(seg_dz / 4.2, seg_xy / 24.0))))
            for s in range(sub):
                u = s / sub
                pts.append([
                    round(float(a[0]) + u * (float(b[0]) - float(a[0])), 2),
                    round(float(a[1]) + u * (float(b[1]) - float(a[1])), 2),
                    round(float(a[2]) + u * (float(b[2]) - float(a[2])), 2),
                ])
        pts.append([round(float(raw_pts[-1][0]), 2), round(float(raw_pts[-1][1]), 2), round(float(raw_pts[-1][2]), 2)])
        self.walk_paths_3d.append({
            "name": name,
            "closed": False,
            "vertical_kind": kind,
            "district": district,
            "points": pts,
        })

    # =======================================================================
    # SYSTEM 1: Elevated Pedestrian Skybridges & Upper-Level Mezzanine Walkways
    # =======================================================================
    def build_elevated_skybridge(
        self,
        arch: Any,
        spec: SkybridgeSpanSpec,
    ) -> dict[str, Any]:
        """Places a single or twin-stacked (`+7.5 m` & optional `+13.5 m`) enclosed glass pedestrian skybridge
        (`urb_pedestrian_skywalk_24m`), optional open-air mezzanine observation deck with brass-glass balustrades,
        structural end-pylons, and 3D walk-graph links!"""
        deck_z = spec.base_z + spec.deck_offset_z
        arch.place(
            "urb_pedestrian_skywalk_24m",
            spec.cx, spec.cy, deck_z,
            yaw=spec.yaw_deg, scale=spec.scale,
            palette=spec.palette, ring=spec.ring, district=spec.district,
            is_building=False,
        )
        self.stats.elevated_skybridges += 1
        self.stats.skybridges_by_district[spec.district] = self.stats.skybridges_by_district.get(spec.district, 0) + 1

        half_span = 12.0 * spec.scale
        if spec.add_support_pylons:
            for sgn in (-1.0, 1.0):
                px, py = _l2w(sgn * (half_span - 0.8), 0.0, (spec.cx, spec.cy), spec.yaw_deg)
                arch.place(
                    "mktr_magrail_power_collector_pylon_6m",
                    px, py, spec.base_z,
                    yaw=(spec.yaw_deg + (0.0 if sgn > 0 else 180.0)) % 360.0,
                    scale=max(0.95, (spec.deck_offset_z - 0.6) / 6.0),
                    palette=spec.palette, ring=spec.ring, district=spec.district,
                )
                self._track_prop("mktr_magrail_power_collector_pylon_6m")

        balcony_info: dict[str, Any] = {}
        if spec.add_open_balcony:
            # Cantilevered open-air panoramic glass-balustrade mezzanine deck flush alongside the skybridge (+Y flank)!
            # Gives players an unobstructed open-air overlook looking straight down onto the bustling avenue/tram below!
            bx, by = _l2w(0.0, +6.0, (spec.cx, spec.cy), spec.yaw_deg)
            arch.place(
                "gw_plaza_courtyard_tile_16m",
                bx, by, deck_z + 0.04,
                yaw=spec.yaw_deg, scale=0.68,
                palette=spec.palette, ring=spec.ring, district=spec.district,
            )
            # Perimeter brass-and-glass safety balustrades around all 3 open edges of the overlook deck!
            for lx_b in (-3.2, +0.8, +3.2):
                px, py = _l2w(lx_b, +10.8, (spec.cx, spec.cy), spec.yaw_deg)
                arch.place("mkhs_curved_brass_glass_balustrade_4m", px, py, deck_z + 0.06, yaw=spec.yaw_deg, scale=0.95, palette=spec.palette, ring=spec.ring, district=spec.district)
                self._track_prop("mkhs_curved_brass_glass_balustrade_4m")
            for sx_b, ry_b in ((-5.1, +90.0), (+5.1, -90.0)):
                for ly_b in (+4.6, +8.4):
                    px, py = _l2w(sx_b, ly_b, (spec.cx, spec.cy), spec.yaw_deg)
                    arch.place("mkhs_curved_brass_glass_balustrade_4m", px, py, deck_z + 0.06, yaw=(spec.yaw_deg + ry_b) % 360.0, scale=0.95, palette=spec.palette, ring=spec.ring, district=spec.district)
                    self._track_prop("mkhs_curved_brass_glass_balustrade_4m")
            # Warm rooftop/mezzanine amenities on the overlook balcony
            for pid_b, lx_b, ly_b, ry_b, sc_b in (
                ("mkhs_sculpted_olive_tree_planter_3m", -3.6, +8.6,  20.0, 0.78),
                ("mkhs_sculpted_olive_tree_planter_3m", +3.6, +8.6, -25.0, 0.78),
                ("mkst_cafe_bistro_patio_set_3m",       -2.6, +5.8,  15.0, 0.86),
                ("mkst_neighborhood_holo_map_kiosk_3m", +3.4, +5.6, -90.0, 0.86),
                ("mkst_low_path_bollard_cluster_4m",     0.0, +10.1,  0.0, 0.88),
            ):
                px, py = _l2w(lx_b, ly_b, (spec.cx, spec.cy), spec.yaw_deg)
                arch.place(pid_b, px, py, deck_z + 0.06, yaw=(spec.yaw_deg + ry_b) % 360.0, scale=sc_b, palette=spec.palette, ring=spec.ring, district=spec.district)
                self._track_prop(pid_b)
            self.stats.upper_mezzanine_walkways += 1
            balcony_info = {"balcony_center": [round(bx, 2), round(by, 2), round(deck_z + 0.06, 2)]}

        # Optional 2nd Stacked Upper Skybridge (+13.5 m or custom height)
        if spec.upper_deck_offset_z is not None:
            up_z = spec.base_z + spec.upper_deck_offset_z
            arch.place(
                "urb_pedestrian_skywalk_24m",
                spec.cx, spec.cy, up_z,
                yaw=spec.yaw_deg, scale=spec.scale,
                palette=spec.palette, ring=spec.ring, district=spec.district,
                is_building=False,
            )
            self.stats.elevated_skybridges += 1
            self.stats.skybridges_by_district[spec.district] = self.stats.skybridges_by_district.get(spec.district, 0) + 1
            self.record_vertical_link(
                kind="elevated_skybridge_upper",
                name=f"skybridge_{spec.span_id}_upper",
                district=spec.district,
                from_pt=_pt3(-half_span, 0.0, up_z + 0.1, (spec.cx, spec.cy), spec.yaw_deg),
                to_pt=_pt3(+half_span, 0.0, up_z + 0.1, (spec.cx, spec.cy), spec.yaw_deg),
                mode="skybridge",
            )

        p_a = _pt3(-half_span, 0.0, deck_z + 0.1, (spec.cx, spec.cy), spec.yaw_deg)
        p_b = _pt3(+half_span, 0.0, deck_z + 0.1, (spec.cx, spec.cy), spec.yaw_deg)
        self.record_vertical_link(
            kind="elevated_skybridge",
            name=f"skybridge_{spec.span_id}",
            district=spec.district,
            from_pt=p_a,
            to_pt=p_b,
            mode="skybridge",
        )
        return {"span_id": spec.span_id, "center": [spec.cx, spec.cy, deck_z], "yaw_deg": spec.yaw_deg, **balcony_info}

    def auto_span_district_skybridges(
        self,
        arch: Any,
        lot_map: dict[tuple[int, int], tuple[float, float, float]],
        *,
        district: str,
        palette: str = "arden_civic_slate_tower",
        ring: int = 2,
        max_bridges: int = 10,
        dual_stack_ratio: float = 0.30,
        exclude_fn: Callable[[float, float], bool] | None = None,
    ) -> int:
        """Procedurally scans a district's urban lot grid `(gx, gy) -> (wx, wy, wz)` and spans elevated
        pedestrian skybridges (`Z = +7.5 m` & twin-stacked `+13.5 m`) directly between neighboring
        building blocks across avenues and back-alleys!"""
        placed = 0
        seen: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        coords = sorted(lot_map.items())
        for idx, ((gx, gy), (wx, wy, wz)) in enumerate(coords):
            if placed >= max_bridges:
                break
            # Deterministic stride so bridges spread organically across the entire district!
            if (gx * 7 + gy * 13) % 5 != 0:
                continue
            for dx, dy in ((1, 0), (0, 1)):
                nb = (gx + dx, gy + dy)
                if nb not in lot_map or ((gx, gy), nb) in seen:
                    continue
                seen.add(((gx, gy), nb))
                nwx, nwy, nwz = lot_map[nb]
                dist_xy = math.hypot(nwx - wx, nwy - wy)
                # Adjacent 48 m lot centers sit ~48 m apart (walls ~18–26 m apart -> 24 m skywalk spans cleanly!)
                if not (34.0 <= dist_xy <= 58.0):
                    continue
                if abs(nwz - wz) > 4.5:
                    continue
                mx, my = 0.5 * (wx + nwx), 0.5 * (wy + nwy)
                if exclude_fn is not None and exclude_fn(mx, my):
                    continue
                ang = math.degrees(math.atan2(nwy - wy, nwx - wx))
                base_z = max(wz, nwz)
                upper_off = 13.5 if self.rng.random() < dual_stack_ratio else None
                self.build_elevated_skybridge(
                    arch,
                    SkybridgeSpanSpec(
                        span_id=f"{district}_{gx}_{gy}_{dx}{dy}",
                        cx=mx, cy=my, base_z=base_z, yaw_deg=ang,
                        district=district,
                        deck_offset_z=7.5,
                        upper_deck_offset_z=upper_off,
                        scale=max(0.95, min(1.22, dist_xy / 44.0)),
                        palette=palette, ring=ring,
                        add_support_pylons=False,  # Anchored directly into flanking building facades!
                    ),
                )
                placed += 1
                break
        return placed

    # =======================================================================
    # SYSTEM 2: Multi-Level Terraced Staircase Streets & Escalator Cascades
    # =======================================================================
    def build_escalator_and_turbolift_cascade(
        self,
        arch: Any,
        origin: tuple[float, float],
        base_z: float,
        yaw_deg: float,
        *,
        district: str,
        palette: str = "arden_civic_limestone",
        plinth_palette: str = "arden_urban_street",
        ring: int = 2,
        total_rise_m: float = 8.0,
        include_turbolift: bool = True,
        cascade_id: str = "cascade",
    ) -> dict[str, Any]:
        """Builds a solid, zero-floating multi-tier escalator + panoramic turbolift vertical transfer cascade
        climbing `base_z -> base_z + 4.0 m -> base_z + 8.0 m` (or `4.0 m` single flight) along local `+X`!"""
        flights = 2 if total_rise_m >= 6.5 else 1
        top_z = base_z + (7.92 if flights == 2 else 3.96)

        # Flight 1: Lower escalator bank climbing +3.96 m along local +X (X in [-4.15..+4.15])
        f1x, f1y = _l2w(0.0, 0.0, origin, yaw_deg)
        arch.place("mktr_station_escalator_bank_8m", f1x, f1y, base_z, yaw=yaw_deg, scale=1.0, palette=palette, ring=ring, district=district)
        self._track_prop("mktr_station_escalator_bank_8m")
        self.stats.escalator_banks_placed += 1

        # Solid mid-landing terrace pad supporting the upper comb deck & optional 2nd flight!
        # `gw_concrete_terrace_pad_12m` top is at z + 0.92 -> place at `base_z + 3.04` so top sits flush at `base_z + 3.96`!
        m_x, m_y = _l2w(+8.6, 0.0, origin, yaw_deg)
        arch.place("gw_concrete_terrace_pad_12m", m_x, m_y, base_z + 3.04, yaw=yaw_deg, scale=0.82, palette=plinth_palette, ring=ring, district=district)
        for by_s in (-4.4, +4.4):
            bx, by = _l2w(+8.6, by_s, origin, yaw_deg)
            arch.place("mkhs_curved_brass_glass_balustrade_4m", bx, by, base_z + 3.96, yaw=yaw_deg, scale=1.0, palette=palette, ring=ring, district=district)
            self._track_prop("mkhs_curved_brass_glass_balustrade_4m")

        end_lx = +10.0
        if flights == 2:
            # Flight 2: Upper escalator bank climbing `base_z + 3.96 -> base_z + 7.92 m` cleanly from mid-landing!
            f2x, f2y = _l2w(+15.6, 0.0, origin, yaw_deg)
            arch.place("mktr_station_escalator_bank_8m", f2x, f2y, base_z + 3.96, yaw=yaw_deg, scale=1.0, palette=palette, ring=ring, district=district)
            self._track_prop("mktr_station_escalator_bank_8m")
            self.stats.escalator_banks_placed += 1
            # Upper landing terrace pad (`top = base_z + 7.92 m`)
            u_x, u_y = _l2w(+23.6, 0.0, origin, yaw_deg)
            arch.place("gw_concrete_terrace_pad_12m", u_x, u_y, base_z + 7.00, yaw=yaw_deg, scale=0.82, palette=plinth_palette, ring=ring, district=district)
            end_lx = +24.0

        if include_turbolift:
            # Panoramic Glass Turbolift cabin poised cleanly on the side shaft alongside the escalators!
            tx, ty = _l2w(+8.6, +5.8, origin, yaw_deg)
            arch.place("mktr_panoramic_turbolift_car_4m", tx, ty, base_z + 1.8, yaw=(yaw_deg + 180.0) % 360.0, scale=0.96, palette=palette, ring=ring, district=district)
            self._track_prop("mktr_panoramic_turbolift_car_4m")
            self.stats.panoramic_turbolifts_placed += 1

        self.stats.stair_and_escalator_cascades += 1
        self.stats.cascades_by_district[district] = self.stats.cascades_by_district.get(district, 0) + 1
        self.record_vertical_link(
            kind="escalator_cascade",
            name=f"escalator_{cascade_id}",
            district=district,
            from_pt=_pt3(-4.0, 0.0, base_z + 0.1, origin, yaw_deg),
            to_pt=_pt3(end_lx, 0.0, top_z + 0.1, origin, yaw_deg),
            mode="escalator",
            extra_waypoints=[_pt3(+8.6, 0.0, base_z + 4.0, origin, yaw_deg)] if flights == 2 else None,
        )
        return {"cascade_id": cascade_id, "origin": origin, "base_z": base_z, "top_z": top_z, "flights": flights}

    def build_hillside_stair_street(
        self,
        arch: Any,
        enterable_placer: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        base_z: float,
        *,
        district: str,
        theme: str = "midtown_civic",
        palette: str = "arden_civic_limestone",
        plinth_palette: str = "arden_urban_street",
        ring: int = 2,
        n_tiers: int = 4,
        step_rise_m: float = 4.0,
        tier_run_m: float = 28.0,
        street_id: str = "hillside_stair_street",
        natural_terrain_z_fn: Callable[[float, float], float] | None = None,
    ) -> dict[str, Any]:
        """Constructs a dramatic cascading multi-tier hillside staircase street climbing `n_tiers` elevation
        steps (`step_rise_m = 4.0 m` each, climbing along local **`+Y`**!) complete with:
          - Grounded `urb_city_block_plinth_48m` stepped foundation terraces (deep `-14 m` skirts sealing bedrock!)
          - Seamless `gw_plaza_courtyard_tile_16m` landing plazas on EVERY tier
          - Central `gw_concrete_grand_stairs_8m` + flanking illuminated `mkst_hillside_stair_railing_flight_4m`
            stairways (grounded on solid `gw_concrete_terrace_pad_12m` mid-landings -> ZERO floating steps!)
          - Flanking enterable interiors (Corner Cafes, Walk-In Apartments, Tech Shops, Clinics) &
            `cdi3_hillside_terrace_townhomes_24m` stepping majestically uphill on BOTH sides!
          - Full `mkst_*` civic streetscape dressing (7 m streetlamps, solar pergolas, bistro patios,
            olive planters, amphitheater benches, holo map kiosks, flush trench drains & balustrades)!"""
        waypoints: list[list[float]] = []
        tier_centers: list[dict[str, Any]] = []
        ent_pool = [
            "cdi3_interior_corner_cafe_bakery_16m",
            "cdi3_interior_walkin_apartment_block_18m",
            "cdi_interior_tech_market_shop_16m",
            "cdi_interior_medbay_clinic_16m",
            "cdi_interior_city_cantina_bar_16m",
        ]

        for ti in range(n_tiers):
            ly = ti * tier_run_m
            tz = base_z + ti * step_rise_m
            surf_z = tz + 0.28
            cx, cy = _l2w(0.0, ly, origin, yaw_deg)

            # Solid stepped concrete terrace pads spanning X in [-26..+26] and Y in [ly-8.2..ly+8.2]
            # (`gw_concrete_terrace_pad_24m` @ scale=0.58 has half-extent 8.25m & top at z+0.53 -> leaves the
            # entire central stair slot between tiers 100% OPEN so ZERO retaining walls bury the stairs!)
            for plx in (-16.0, 0.0, +16.0):
                px, py = _l2w(plx, ly, origin, yaw_deg)
                arch.place("gw_concrete_terrace_pad_24m", px, py, tz - 0.52, yaw=yaw_deg, scale=0.58, palette=plinth_palette, ring=ring, district=district)
                # Deep stacked foundation skirt sealing steep natural hillside slope cleanly to bedrock
                arch.place("gw_concrete_terrace_pad_24m", px, py, tz - 4.80, yaw=yaw_deg, scale=0.58, palette=plinth_palette, ring=ring, district=district)
                if natural_terrain_z_fn is not None:
                    nz = natural_terrain_z_fn(px, py)
                    if tz - nz > 9.0:
                        arch.place("gw_concrete_terrace_pad_24m", px, py, tz - 9.00, yaw=yaw_deg, scale=0.58, palette=plinth_palette, ring=ring, district=district)
                if hasattr(arch, "occ"):
                    arch.occ.add(px, py, 20.0)

            # Clean stone-paved central terrace landing (`X in [-16..+16]`, `Y in [ly-7.7..ly+7.7]`)
            for p_lx in (-14.0, 0.0, +14.0):
                px, py = _l2w(p_lx, ly, origin, yaw_deg)
                arch.place("gw_plaza_courtyard_tile_16m", px, py, surf_z, yaw=yaw_deg, scale=0.84, palette=plinth_palette, ring=ring, district=district)

            # Flanking stepped buildings on BOTH sides of the stair street (leaving `X in [-10.5..+10.5]` wide open!)
            # West flank (`lx = -21.0`, yaw + 90 -> -Y portal opens EAST onto the stair landing!)
            # East flank (`lx = +21.0`, yaw - 90 -> -Y portal opens WEST onto the stair landing!)
            if ti % 2 == 0:
                wx_e, wy_e = _l2w(-20.0, ly, origin, yaw_deg)
                enterable_placer.place_variant(
                    arch, wx_e, wy_e, surf_z, (yaw_deg + 90.0) % 360.0,
                    district=district, theme=theme,
                    archetype_ids=[ent_pool[ti % len(ent_pool)]],
                    ring=ring, band="band1_core",
                    add_portal_npc=(ti == 0), add_interior_light=True,
                    reserve_occ_radius=14.0,
                )
                ex_h, ey_h = _l2w(+22.0, ly, origin, yaw_deg)
                arch.place(
                    "cdi3_hillside_terrace_townhomes_24m",
                    ex_h, ey_h, surf_z, yaw=(yaw_deg - 90.0) % 360.0,
                    scale=0.96, palette=palette, ring=ring, district=district,
                    is_building=True, building_weight=3, band="band1_core",
                )
            else:
                ex_e, ey_e = _l2w(+20.0, ly, origin, yaw_deg)
                enterable_placer.place_variant(
                    arch, ex_e, ey_e, surf_z, (yaw_deg - 90.0) % 360.0,
                    district=district, theme=theme,
                    archetype_ids=[ent_pool[(ti + 1) % len(ent_pool)]],
                    ring=ring, band="band1_core",
                    add_portal_npc=False, add_interior_light=True,
                    reserve_occ_radius=14.0,
                )
                wx_h, wy_h = _l2w(-22.0, ly, origin, yaw_deg)
                arch.place(
                    "cdi3_hillside_terrace_townhomes_24m",
                    wx_h, wy_h, surf_z, yaw=(yaw_deg + 90.0) % 360.0,
                    scale=0.96, palette=palette, ring=ring, district=district,
                    is_building=True, building_weight=3, band="band1_core",
                )

            # Rich `mkst_*` hillside stair-street landing dressing (streetlamps, planters, benches, pergola, drains!)
            tier_props = [
                ("mkst_tall_civic_streetlamp_7m",      -8.8, ly - 3.5,  90.0, 0.98),
                ("mkst_tall_civic_streetlamp_7m",      +8.8, ly - 3.5, -90.0, 0.98),
                ("mkst_tree_grate_planter_bed_4m",     -8.4, ly + 3.2,  25.0, 0.92),
                ("mkst_tree_grate_planter_bed_4m",     +8.4, ly + 3.2, -25.0, 0.92),
                ("mkst_recessed_trench_drain_grate_4m", 0.0, ly - 1.5,  90.0, 1.00),
            ]
            if ti == 0:
                tier_props.extend([
                    ("mkst_pedestrian_overhead_wayfinding_arch_8m", 0.0, ly - 8.5, 0.0, 1.00),
                    ("mkst_neighborhood_holo_map_kiosk_3m",        -7.2, ly - 7.0, 60.0, 0.96),
                    ("mkst_cafe_bistro_patio_set_3m",              -9.2, ly + 0.2, 90.0, 0.92),
                    ("mkst_street_food_synth_cart_3m",             +9.0, ly - 0.5, -90.0, 0.94),
                ])
            elif ti == 1:
                tier_props.extend([
                    ("mkst_solar_shade_pergola_6m",                +9.4, ly - 1.2, -90.0, 0.94),
                    ("mkst_cafe_bistro_patio_set_3m",              +8.2, ly - 1.2, -90.0, 0.92),
                    ("mkst_terraced_amphitheater_bench_6m",        -9.2, ly - 1.0,  90.0, 0.92),
                ])
            elif ti == 2:
                tier_props.extend([
                    ("mkst_solar_shade_pergola_6m",                -9.4, ly - 1.2,  90.0, 0.94),
                    ("mkst_public_comm_booth_pod_3m",              +9.2, ly - 1.5, -90.0, 0.94),
                    ("mkst_civic_water_fountain_dispenser_2m",     +7.8, ly + 4.2, -90.0, 0.96),
                ])
            else:
                tier_props.extend([
                    ("mkhs_gilded_astrolabe_sculpture_4m",          0.0, ly + 4.5,   0.0, 0.95),
                    ("mkst_terraced_amphitheater_bench_6m",        -8.8, ly + 1.5,  90.0, 0.94),
                    ("mkst_terraced_amphitheater_bench_6m",        +8.8, ly + 1.5, -90.0, 0.94),
                ])
            for pid_p, lx_p, ly_p, ry_p, sc_p in tier_props:
                dz_p = -0.19 if pid_p == "mkst_recessed_trench_drain_grate_4m" else 0.0
                px, py = _l2w(lx_p, ly_p, origin, yaw_deg)
                arch.place(pid_p, px, py, surf_z + dz_p, yaw=(yaw_deg + ry_p) % 360.0, scale=sc_p, palette=palette, ring=ring, district=district)
                self._track_prop(pid_p)

            arch.add_light(f"{street_id}_lamp_{ti}", cx, cy, surf_z + 5.2, [1.0, 0.86, 0.62], 20000, 22.0)
            waypoints.append([round(cx, 2), round(cy, 2), round(surf_z, 2)])
            tier_centers.append({"tier": ti, "center": [round(cx, 2), round(cy, 2), round(surf_z, 2)]})

            # Connect Tier `ti` -> Tier `ti + 1` with Monumental Central Grand Stairs + Twin Illuminated `mkst_` Stair Flights!
            if ti < n_tiers - 1:
                mid_ly = ly + tier_run_m * 0.5
                # 1. Central Grand Stair (`gw_concrete_grand_stairs_8m` climbs +4.0 m along +X -> yaw = yaw_deg + 90° climbs +Y!)
                gx_s, gy_s = _l2w(0.0, mid_ly, origin, yaw_deg)
                arch.place("gw_concrete_grand_stairs_8m", gx_s, gy_s, surf_z - 0.04, yaw=(yaw_deg + 90.0) % 360.0, scale=1.0, palette=plinth_palette, ring=ring, district=district)
                # 2. Twin flanking `mkst_hillside_stair_railing_flight_4m` (climbs +2.0 m at scale=1.25 along +Y -> yaw = yaw_deg!)
                #    Backed by solid `gw_concrete_terrace_pad_12m` mid-landing so ZERO stairs float!
                for sgn in (-1.0, +1.0):
                    mlx, mly = _l2w(sgn * 11.4, mid_ly, origin, yaw_deg)
                    arch.place("gw_concrete_terrace_pad_12m", mlx, mly, surf_z + 1.15, yaw=yaw_deg, scale=0.82, palette=plinth_palette, ring=ring, district=district)
                    s1x, s1y = _l2w(sgn * 7.8, mid_ly - 4.4, origin, yaw_deg)
                    arch.place("mkst_hillside_stair_railing_flight_4m", s1x, s1y, surf_z, yaw=yaw_deg, scale=1.25, palette=palette, ring=ring, district=district)
                    self._track_prop("mkst_hillside_stair_railing_flight_4m")
                    s2x, s2y = _l2w(sgn * 7.8, mid_ly + 1.6, origin, yaw_deg)
                    arch.place("mkst_hillside_stair_railing_flight_4m", s2x, s2y, surf_z + 2.00, yaw=yaw_deg, scale=1.25, palette=palette, ring=ring, district=district)
                    self._track_prop("mkst_hillside_stair_railing_flight_4m")
                # 3. Sleek overhead pedestrian skybridge crowning Tier 1 -> 2 seam so verticality reads dramatically!
                if ti == 1:
                    skx, sky = _l2w(0.0, mid_ly + 4.0, origin, yaw_deg)
                    self.build_elevated_skybridge(
                        arch,
                        SkybridgeSpanSpec(
                            span_id=f"{street_id}_overbridge",
                            cx=skx, cy=sky, base_z=surf_z + step_rise_m,
                            yaw_deg=yaw_deg, district=district,
                            deck_offset_z=7.8, scale=1.28,
                            palette="arden_civic_slate_tower", ring=ring,
                            add_support_pylons=False,
                        ),
                    )
                self.stats.stair_and_escalator_cascades += 1
                self.stats.cascades_by_district[district] = self.stats.cascades_by_district.get(district, 0) + 1

        self.stats.hillside_stair_streets += 1
        self.record_vertical_link(
            kind="hillside_stair_street",
            name=street_id,
            district=district,
            from_pt=waypoints[0],
            to_pt=waypoints[-1],
            mode="stair_street",
            extra_waypoints=waypoints[1:-1],
        )
        info = {
            "street_id": street_id,
            "origin": list(origin),
            "yaw_deg": yaw_deg,
            "base_z": base_z,
            "top_z": base_z + (n_tiers - 1) * step_rise_m + 0.28,
            "n_tiers": n_tiers,
            "tier_run_m": tier_run_m,
            "step_rise_m": step_rise_m,
            "tiers": tier_centers,
            "waypoints": waypoints,
        }
        self.anchors[street_id] = info
        return info

    def auto_stitch_slope_cascades(
        self,
        arch: Any,
        lot_map: dict[tuple[int, int], tuple[float, float, float]],
        *,
        district: str,
        palette: str = "arden_civic_limestone",
        plinth_palette: str = "arden_urban_street",
        ring: int = 2,
        max_cascades: int = 6,
    ) -> int:
        """Procedurally detects `4.0–8.5 m` vertical terrace steps inside sloped districts and stitches them
        with paired `mktr_station_escalator_bank_8m` or `mkst_hillside_stair_railing_flight_4m` cascades!"""
        placed = 0
        seen: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        for (gx, gy), (wx, wy, wz) in sorted(lot_map.items()):
            if placed >= max_cascades:
                break
            for dx, dy in ((1, 0), (0, 1)):
                nb = (gx + dx, gy + dy)
                if nb not in lot_map or ((gx, gy), nb) in seen:
                    continue
                seen.add(((gx, gy), nb))
                nwx, nwy, nwz = lot_map[nb]
                dz = nwz - wz
                if not (3.5 <= abs(dz) <= 8.5):
                    continue
                lo_x, lo_y, lo_z, hi_x, hi_y = (wx, wy, wz, nwx, nwy) if dz > 0 else (nwx, nwy, nwz, wx, wy)
                ang = math.degrees(math.atan2(hi_y - lo_y, hi_x - lo_x))
                dxy = max(1.0, math.hypot(hi_x - lo_x, hi_y - lo_y))
                ux, uy = (hi_x - lo_x) / dxy, (hi_y - lo_y) / dxy
                cx_c, cy_c = lo_x + ux * (0.36 * dxy), lo_y + uy * (0.36 * dxy)
                self.build_escalator_and_turbolift_cascade(
                    arch, (cx_c, cy_c), lo_z + 0.22, ang,
                    district=district, palette=palette, plinth_palette=plinth_palette,
                    ring=ring, total_rise_m=abs(dz),
                    include_turbolift=(placed % 2 == 0),
                    cascade_id=f"{district}_slope_{gx}_{gy}",
                )
                placed += 1
                break
        return placed

    # =======================================================================
    # SYSTEM 3: Sunken 3-Tier Courtyard Plazas, Viaduct Underpasses & District Alleys
    # =======================================================================
    def build_sunken_multi_tier_plaza(
        self,
        arch: Any,
        enterable_placer: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        base_z: float,
        *,
        district: str,
        theme: str = "concord_pristine",
        palette: str = "arden_civic_limestone",
        plinth_palette: str = "arden_urban_street",
        ring: int = 1,
        plaza_id: str = "sunken_3tier_plaza",
        tower_silhouettes: list[str] | None = None,
    ) -> dict[str, Any]:
        """Builds a dramatic **3-tier stacked walkable vertical urban plaza**:
          - **Level 0 (`base_z`)**: Sunlit sunken stone courtyard with tiered marble fountain / kinetic sculpture,
            solar shade pergolas, bistro patios, amphitheater benches, olive planters, street-food cart & drains!
          - **Level 1 (`base_z + 4.4 m`)**: Wrapping cantilevered mezzanine terrace walkway & `cdi3_skybridge_arcade_galleria_28m`
            connected down to the sunken court by twin escalators (`mktr_station_escalator_bank_8m`),
            `gw_concrete_grand_stairs_8m` & panoramic glass turbolift!
          - **Level 2 (`base_z + 8.5 m` & `base_z + 14.8 m`)**: Twin stacked enclosed glass pedestrian skybridges
            (`urb_pedestrian_skywalk_24m`) spanning straight overhead between flanking towers so looking UP from
            the sunken courtyard reveals 3 unmistakable walkable pedestrian layers + towering skyline!"""
        surf_z = base_z + 0.22

        # 1. Foundation plinths sealing the 64×64 m vertical superblock cleanly
        for px_l in (-16.0, +16.0):
            for py_l in (-16.0, +16.0):
                wx, wy = _l2w(px_l, py_l, origin, yaw_deg)
                arch.place("urb_city_block_plinth_48m", wx, wy, base_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
                if hasattr(arch, "occ"):
                    arch.occ.add(wx, wy, 24.0)

        # 2. Level 0 Sunken Courtyard Paving (`X in [-20..+20], Y in [-20..+20]`)
        for gx in (-16.0, 0.0, +16.0):
            for gy in (-16.0, 0.0, +16.0):
                wx, wy = _l2w(gx, gy, origin, yaw_deg)
                arch.place("gw_plaza_courtyard_tile_16m", wx, wy, surf_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)

        # 3. North Rim Hero Multi-Level Galleria (`cdi3_skybridge_arcade_galleria_28m` at `ly = +22.0`, opening SOUTH onto sunken plaza!)
        g_x, g_y = _l2w(0.0, +24.0, origin, yaw_deg)
        arch.place(
            "cdi3_skybridge_arcade_galleria_28m",
            g_x, g_y, surf_z, yaw=yaw_deg, scale=1.0,
            palette=palette, ring=ring, district=district,
            is_building=True, building_weight=3, band="band1_core",
        )

        # 4. West & East Flanking Multi-Level Vertical Terrace Decks (`Z = surf_z + 4.0 m`, `lx = ±24.0 m`)!
        #    Grounded on solid `gw_concrete_terrace_pad_24m` stepped plinths (`top = z + 0.92` -> `z = surf_z + 3.08`!)
        mezz_z = surf_z + 4.00
        for sgn, ent_arch in ((-1.0, "cdi3_interior_corner_cafe_bakery_16m"), (+1.0, "cdi_interior_tech_market_shop_16m")):
            mx, my = _l2w(sgn * 25.0, -2.0, origin, yaw_deg)
            arch.place("gw_concrete_terrace_pad_24m", mx, my, surf_z + 3.08, yaw=yaw_deg, scale=1.0, palette=plinth_palette, ring=ring, district=district)
            # Balcony brass-and-glass guardrails facing inward over the sunken plaza (`lx = sgn * 14.5`)!
            for by_l in (-10.0, -5.0, +5.0, +10.0):
                bx, by = _l2w(sgn * 14.6, by_l, origin, yaw_deg)
                arch.place("mkhs_curved_brass_glass_balustrade_4m", bx, by, mezz_z, yaw=(yaw_deg + (90.0 if sgn < 0 else -90.0)) % 360.0, scale=1.0, palette=palette, ring=ring, district=district)
                self._track_prop("mkhs_curved_brass_glass_balustrade_4m")
            # Elevated Mezzanine Café & Planters visible from down inside the sunken plaza!
            for pid_m, dlx, dly, dry, dsc in (
                ("mkst_solar_shade_pergola_6m",        sgn * 17.5, -6.0, 90.0 if sgn < 0 else -90.0, 0.94),
                ("mkst_cafe_bistro_patio_set_3m",      sgn * 16.5, -6.0, 90.0 if sgn < 0 else -90.0, 0.92),
                ("mkhs_sculpted_olive_tree_planter_3m", sgn * 16.5, +6.5, 20.0, 0.88),
                ("mkst_tall_civic_streetlamp_7m",      sgn * 16.0, +1.5, 0.0, 0.94),
            ):
                px, py = _l2w(dlx, dly, origin, yaw_deg)
                arch.place(pid_m, px, py, mezz_z, yaw=(yaw_deg + dry) % 360.0, scale=dsc, palette=palette, ring=ring, district=district)
                self._track_prop(pid_m)
            # Enterable Upper-Mezzanine Storefront opening straight out onto the Level-1 mezzanine deck (`lx = sgn * 28.0`)!
            ex, ey = _l2w(sgn * 28.0, -2.0, origin, yaw_deg)
            enterable_placer.place_variant(
                arch, ex, ey, mezz_z, (yaw_deg + (90.0 if sgn < 0 else -90.0)) % 360.0,
                district=district, theme=theme,
                archetype_ids=[ent_arch], ring=ring, band="band1_core",
                add_portal_npc=False, add_interior_light=True,
                reserve_occ_radius=14.0,
            )
            # Illuminated Escalator Bank connecting sunken plaza (Z=surf_z) cleanly UP onto each side mezzanine (`Z=mezz_z`)!
            # Escalator climbs along +X: West side climbs toward -X (yaw+180), East side climbs toward +X (yaw)!
            esc_x, esc_y = _l2w(sgn * 10.6, -2.0, origin, yaw_deg)
            arch.place(
                "mktr_station_escalator_bank_8m",
                esc_x, esc_y, surf_z,
                yaw=(yaw_deg + (180.0 if sgn < 0 else 0.0)) % 360.0,
                scale=1.0, palette=palette, ring=ring, district=district,
            )
            self._track_prop("mktr_station_escalator_bank_8m")
            self.stats.escalator_banks_placed += 1

        # Panoramic Glass Turbolift on the NE terrace pier + Grand Stair climbing out south-west!
        tl_x, tl_y = _l2w(+16.2, +11.5, origin, yaw_deg)
        arch.place("mktr_panoramic_turbolift_car_4m", tl_x, tl_y, surf_z + 2.2, yaw=(yaw_deg - 90.0) % 360.0, scale=0.98, palette=palette, ring=ring, district=district)
        self._track_prop("mktr_panoramic_turbolift_car_4m")
        self.stats.panoramic_turbolifts_placed += 1

        # 5. LEVEL 2 & LEVEL 3 STACKED OVERHEAD PEDESTRIAN SKYBRIDGES SPANNING STRAIGHT ACROSS THE SUNKEN COURT!
        #    - Lower Skybridge at `surf_z + 8.6 m` (X-spanning at `ly = +4.0 m`, linking West & East upper terraces!)
        #    - Upper Skybridge at `surf_z + 14.8 m` (diagonal/offset X-spanning at `ly = -5.5 m` for dramatic layered depth!)
        sk1_x, sk1_y = _l2w(0.0, +4.0, origin, yaw_deg)
        self.build_elevated_skybridge(
            arch,
            SkybridgeSpanSpec(
                span_id=f"{plaza_id}_sky_lvl2",
                cx=sk1_x, cy=sk1_y, base_z=surf_z, yaw_deg=yaw_deg,
                district=district, deck_offset_z=8.6, upper_deck_offset_z=15.0,
                scale=1.28, palette="arden_civic_slate_tower", ring=ring,
                add_support_pylons=True,
            ),
        )
        sk2_x, sk2_y = _l2w(0.0, -7.0, origin, yaw_deg)
        self.build_elevated_skybridge(
            arch,
            SkybridgeSpanSpec(
                span_id=f"{plaza_id}_sky_lvl3",
                cx=sk2_x, cy=sk2_y, base_z=surf_z, yaw_deg=(yaw_deg + 14.0) % 360.0,
                district=district, deck_offset_z=12.4, scale=1.32,
                palette="arden_civic_limestone", ring=ring,
                add_support_pylons=True,
            ),
        )

        # 6. Towering Skyline Anchors framing the North-West & North-East corners behind the Galleria!
        towers = tower_silhouettes or ["mc6_cornice_pilaster_tower_175m", "mc6_hooded_slate_slab_155m"]
        for t_i, (tlx, tly, tsc, tpal) in enumerate((
            (-36.0, +34.0, 0.78, "arden_civic_limestone"),
            (+36.0, +34.0, 0.82, "arden_civic_slate_tower"),
            (-38.0, -24.0, 0.65, "arden_civic_slate_tower"),
            (+38.0, -24.0, 0.68, "arden_civic_limestone"),
        )):
            twx, twy = _l2w(tlx, tly, origin, yaw_deg)
            if not (hasattr(arch, "occ") and arch.occ.overlaps(twx, twy, 16.0)):
                arch.place("urb_city_block_plinth_48m", twx, twy, base_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
                arch.place(towers[t_i % len(towers)], twx, twy, base_z, yaw=yaw_deg, scale=tsc, palette=tpal, ring=ring, district=district, is_building=True, building_weight=2, band="band1_core")
                if hasattr(arch, "occ"):
                    arch.occ.add(twx, twy, 22.0)

        # 7. Lush Sunken Plaza Ground Dressing (`mkst_*` + `mkhs_*`)
        sunken_props = [
            ("mkhs_tiered_marble_fountain_6m",        0.0,  -2.0,  0.0, 0.0, 0.96),
            ("mkst_solar_shade_pergola_6m",          -6.2, -10.0,  0.0, 20.0, 0.94),
            ("mkst_cafe_bistro_patio_set_3m",        -6.0,  -8.2,  0.0, 20.0, 0.94),
            ("mkst_terraced_amphitheater_bench_6m",  +6.5,  -9.8,  0.0, -25.0, 0.96),
            ("mkst_street_food_synth_cart_3m",       +7.5,  +7.5,  0.0, -135.0, 0.96),
            ("mkst_neighborhood_holo_map_kiosk_3m",  -7.5,  +7.8,  0.0, +135.0, 0.96),
            ("mkst_tree_grate_planter_bed_4m",       -8.2,  +3.2,  0.0,  30.0, 0.92),
            ("mkst_tree_grate_planter_bed_4m",       +8.2,  +3.2,  0.0, -30.0, 0.92),
            ("mkst_tall_civic_streetlamp_7m",        -9.5, -13.5,  0.0,   0.0, 0.98),
            ("mkst_tall_civic_streetlamp_7m",        +9.5, -13.5,  0.0,   0.0, 0.98),
            ("mkst_recessed_trench_drain_grate_4m",   0.0, -11.5, -0.19,  0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m",   0.0,  +8.5, -0.19,  0.0, 1.00),
            ("mkst_public_comm_booth_pod_3m",        -9.8,  -5.8,  0.0,  90.0, 0.94),
            ("mkst_civic_water_fountain_dispenser_2m", +9.6, -5.8, 0.0, -90.0, 0.96),
        ]
        for pid_s, lx_s, ly_s, dz_s, ry_s, sc_s in sunken_props:
            px, py = _l2w(lx_s, ly_s, origin, yaw_deg)
            arch.place(pid_s, px, py, surf_z + dz_s, yaw=(yaw_deg + ry_s) % 360.0, scale=sc_s, palette=palette, ring=ring, district=district)
            self._track_prop(pid_s)

        # Warm practical lights illuminating all 3 stacked levels!
        for l_lx, l_ly, l_z, l_col, l_ene in (
            (0.0, -2.0, surf_z + 5.0, [1.0, 0.88, 0.68], 26000),
            (0.0, +16.0, surf_z + 6.2, [0.85, 0.95, 1.0], 24000),
            (0.0, +4.0, surf_z + 11.5, [1.0, 0.84, 0.56], 22000),
        ):
            lx_w, ly_w = _l2w(l_lx, l_ly, origin, yaw_deg)
            arch.add_light(f"{plaza_id}_lgt", lx_w, ly_w, l_z, l_col, l_ene, 24.0)

        self.stats.sunken_plazas += 1
        self.stats.upper_mezzanine_walkways += 2
        self.stats.stair_and_escalator_cascades += 2
        self.record_vertical_link(
            kind="sunken_3tier_plaza",
            name=f"{plaza_id}_vertical_loop",
            district=district,
            from_pt=_pt3(0.0, -12.0, surf_z, origin, yaw_deg),
            to_pt=_pt3(0.0, +4.0, surf_z + 8.7, origin, yaw_deg),
            mode="multi_tier_plaza",
            extra_waypoints=[
                _pt3(0.0, -2.0, surf_z, origin, yaw_deg),
                _pt3(+16.0, -2.0, mezz_z, origin, yaw_deg),
                _pt3(0.0, +20.0, surf_z + 4.4, origin, yaw_deg),
            ],
        )
        info = {"plaza_id": plaza_id, "origin": list(origin), "yaw_deg": yaw_deg, "surf_z": surf_z, "mezz_z": mezz_z}
        self.anchors[plaza_id] = info
        return info

    def build_viaduct_underpass_plaza(
        self,
        arch: Any,
        enterable_placer: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        base_z: float,
        *,
        district: str,
        theme: str = "midtown_civic",
        palette: str = "arden_civic_limestone",
        plinth_palette: str = "arden_urban_street",
        ring: int = 2,
        underpass_id: str = "viaduct_underpass_plaza",
        spawn_overhead_viaduct: bool = False,
        spawn_overhead_maglev: bool = False,
    ) -> dict[str, Any]:
        """Dresses a sunlit cathedral-like pedestrian underpass & café plaza directly beneath an elevated
        Maglev viaduct (`urb_highway_viaduct_48m`, deck overhead at `+14.0 m`, clear 24 m central span between
        pier pairs at `X = ±15 m, Y = ±4.6 m`!) with `mkst_` pergolas, bistro patios, synth food cart,
        rain shelter canopy, overhead wayfinding arches, flush trench drains, flanking open storefronts &
        an escalator climb linking toward the station!"""
        surf_z = base_z + 0.22
        for px_l in (-16.0, +16.0):
            wx, wy = _l2w(px_l, 0.0, origin, yaw_deg)
            arch.place("urb_city_block_plinth_48m", wx, wy, base_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
            if hasattr(arch, "occ"):
                arch.occ.add(wx, wy, 20.0)
        for gx in (-16.0, 0.0, +16.0):
            for gy in (-12.0, 0.0, +12.0):
                wx, wy = _l2w(gx, gy, origin, yaw_deg)
                arch.place("gw_plaza_courtyard_tile_16m", wx, wy, surf_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)

        if spawn_overhead_viaduct:
            arch.place("urb_highway_viaduct_48m", origin[0], origin[1], base_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
        if spawn_overhead_maglev:
            # Gleaming 3-car bullet-nose Maglev train poised overhead on the viaduct rail bed (`Z = base_z + 14.16 m`)!
            for pid_t, lx_t, ry_t in (
                ("mktr_maglev_lead_cab_car_14m", +14.3, 0.0),
                ("mktr_maglev_passenger_coach_14m", 0.0, 0.0),
                ("mktr_maglev_lead_cab_car_14m", -14.3, 180.0),
            ):
                tx, ty = _l2w(lx_t, -4.2, origin, yaw_deg)
                arch.place(pid_t, tx, ty, base_z + 14.16, yaw=(yaw_deg + ry_t) % 360.0, scale=1.0, palette="arden_civic_slate_tower", ring=ring, district=district)

        # Open Enterable Corner Cafe & Tech Shop nestled cleanly on the sunny North & South fringes of the underpass!
        # Keep Y in [-18..+18] 100% open & clear of viaduct piers (`X=±15, Y=±4.6`) & south/north entry plazas!
        c1x, c1y = _l2w(0.0, +24.5, origin, yaw_deg)
        enterable_placer.place_variant(
            arch, c1x, c1y, surf_z, yaw_deg,
            district=district, theme=theme,
            archetype_ids=["cdi3_interior_corner_cafe_bakery_16m"],
            ring=ring, band="band1_core",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=12.0,
        )
        c2x, c2y = _l2w(+2.0, -28.0, origin, yaw_deg)
        enterable_placer.place_variant(
            arch, c2x, c2y, surf_z, (yaw_deg + 180.0) % 360.0,
            district=district, theme=theme,
            archetype_ids=["cdi_interior_city_cantina_bar_16m"],
            ring=ring, band="band1_core",
            add_portal_npc=False, add_interior_light=True,
            reserve_occ_radius=12.0,
        )

        # Rich `mkst_*` Underpass Café Plaza Dressing tucked cleanly inside the open central 24 m span between viaduct piers!
        # Note: viaduct piers are at `(±15.0, ±4.6)` — keep EVERY prop clear of pier footprint (`|lx| < 11.5` or `|ly| > 8.2`)!
        under_props = [
            ("mkst_pedestrian_overhead_wayfinding_arch_8m", 0.0, -11.5,  0.0,   0.0, 1.00),
            ("mkst_pedestrian_overhead_wayfinding_arch_8m", 0.0, +11.5,  0.0, 180.0, 1.00),
            ("mkst_solar_shade_pergola_6m",                -7.2,  +7.8,  0.0,   0.0, 0.96),
            ("mkst_cafe_bistro_patio_set_3m",              -7.2,  +5.2,  0.0,  15.0, 0.96),
            ("mkst_cafe_bistro_patio_set_3m",              -3.2,  +6.4,  0.0, -15.0, 0.94),
            ("mkst_rain_shelter_walkway_canopy_8m",        +7.0,  +7.8,  0.0,   0.0, 0.94),
            ("mkst_street_food_synth_cart_3m",             +7.5,  -6.8,  0.0, 180.0, 0.98),
            ("mkst_terraced_amphitheater_bench_6m",        -7.2,  -7.8,  0.0, 180.0, 0.96),
            ("mkst_parcel_drop_locker_bank_4m",           -10.2,  +1.5,  0.0,  90.0, 0.94),
            ("mkst_public_comm_booth_pod_3m",             +10.2,  +1.8,  0.0, -90.0, 0.94),
            ("mkst_neighborhood_holo_map_kiosk_3m",        +9.8,  -3.0,  0.0, -90.0, 0.96),
            ("mkst_tree_grate_planter_bed_4m",             -8.5, +12.5,  0.0,  20.0, 0.94),
            ("mkst_tree_grate_planter_bed_4m",             +8.5, +12.5,  0.0, -20.0, 0.94),
            ("mkst_terraced_flowerbed_divider_6m",          0.0,  +0.0,  0.0,  90.0, 0.92),
            ("mkst_low_path_bollard_cluster_4m",           -5.2, -11.2,  0.0,   0.0, 0.96),
            ("mkst_low_path_bollard_cluster_4m",           +5.2, -11.2,  0.0,   0.0, 0.96),
            ("mkst_tall_civic_streetlamp_7m",             -11.0, -12.0,  0.0,   0.0, 0.98),
            ("mkst_tall_civic_streetlamp_7m",             +11.0, -12.0,  0.0,   0.0, 0.98),
            ("mkst_civic_water_fountain_dispenser_2m",     -4.0,  -9.0,  0.0, 180.0, 0.96),
            ("mkst_smart_recycling_compactor_2m",          +4.2,  -9.2,  0.0, 180.0, 0.94),
            ("mkst_recessed_trench_drain_grate_4m",        -4.2,   0.0, -0.19,  0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m",        +4.2,   0.0, -0.19,  0.0, 1.00),
        ]
        for pid_u, lx_u, ly_u, dz_u, ry_u, sc_u in under_props:
            px, py = _l2w(lx_u, ly_u, origin, yaw_deg)
            arch.place(pid_u, px, py, surf_z + dz_u, yaw=(yaw_deg + ry_u) % 360.0, scale=sc_u, palette=palette, ring=ring, district=district)
            self._track_prop(pid_u)

        # Warm glowing soffit & café patio lights beneath the viaduct arch!
        for l_lx, l_ly in ((-6.0, 0.0), (+6.0, 0.0), (0.0, +9.0), (0.0, -9.0)):
            lx_w, ly_w = _l2w(l_lx, l_ly, origin, yaw_deg)
            arch.add_light(f"{underpass_id}_lamp", lx_w, ly_w, surf_z + 5.8, [1.0, 0.86, 0.62], 22000, 20.0)

        self.stats.viaduct_underpass_plazas += 1
        self.record_vertical_link(
            kind="viaduct_underpass",
            name=underpass_id,
            district=district,
            from_pt=_pt3(0.0, -20.0, surf_z, origin, yaw_deg),
            to_pt=_pt3(0.0, +20.0, surf_z, origin, yaw_deg),
            mode="underpass",
            extra_waypoints=[_pt3(0.0, 0.0, surf_z, origin, yaw_deg)],
        )
        info = {"underpass_id": underpass_id, "origin": list(origin), "yaw_deg": yaw_deg, "surf_z": surf_z}
        self.anchors[underpass_id] = info
        return info

    def build_themed_district_alley(
        self,
        arch: Any,
        enterable_placer: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        base_z: float,
        *,
        alley_id: str,
        alley_style: str,
        district: str,
        palette: str,
        plinth_palette: str,
        ring: int = 2,
        include_overhead_skybridge: bool = True,
    ) -> dict[str, Any]:
        """Constructs a complete ~64 m walkable themed district back-alley corridor (ZERO hardcoded coords!)
        tailored to ANY district personality:
          - `midtown_commercial`: dense commercial cut-through w/ Tech Shop, Cafe, stepped awnings, sconces, lockers, skybridge
          - `embassy_travertine`: upscale travertine courtyard passage w/ Embassy Pavilion, arches, olive planters, warm wayfinding
          - `cove_maritime`: weathered timber/steel wharf lane w/ Ship-Parts Garage, Cantina, crates, festoon lights & harbor cranes
          - `valley_market`: sunny river-valley market lane w/ open Covered Market Bazaar (`GRAND BAZAAR`), food cart, pergolas & patios
          - `refinery_pipe_gantry`: industrial pipe-gantry service alley w/ tangled pipes, fire-escapes, open Ship-Parts Garage & Diner!"""
        surf_z = base_z + 0.22
        for plx in (-20.0, +20.0):
            px, py = _l2w(plx, 0.0, origin, yaw_deg)
            arch.place("urb_city_block_plinth_48m", px, py, base_z - 0.14, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
            if hasattr(arch, "occ"):
                arch.occ.add(px, py, 24.0)

        # Seamless paved alley floor (timber boardwalk for cove_maritime; stone/concrete courtyard elsewhere!)
        if alley_style == "cove_maritime":
            for bx in (-30.0, -18.0, -6.0, +6.0, +18.0, +30.0):
                wx, wy = _l2w(bx, 0.0, origin, yaw_deg)
                arch.place("gw_frontier_boardwalk_12m", wx, wy, surf_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)
        else:
            for ax in (-24.0, -8.0, +8.0, +24.0):
                wx, wy = _l2w(ax, 0.0, origin, yaw_deg)
                arch.place("gw_plaza_courtyard_tile_16m", wx, wy, surf_z, yaw=yaw_deg, palette=plinth_palette, ring=ring, district=district)

        style_cfg: dict[str, dict[str, Any]] = {
            "midtown_commercial": {
                "theme": "midtown_civic",
                "north": [("cdi_interior_tech_market_shop_16m", -11.5, +11.6), ("cdi3_interior_corner_cafe_bakery_16m", +11.5, +11.6)],
                "south": [("cdi3_interior_walkin_apartment_block_18m", -11.0, -12.0), ("cdi_interior_city_cantina_bar_16m", +11.5, -11.6)],
                "terminus": "cdi3_skybridge_arcade_galleria_28m",
                "props": [
                    ("mkst_pedestrian_overhead_wayfinding_arch_8m", -20.0, 0.0, 0.0, 90.0, 0.86),
                    ("mkst_pedestrian_overhead_wayfinding_arch_8m",  +4.0, 0.0, 0.0, 90.0, 0.86),
                    ("mku_corrugated_alley_awning_4m",  -16.0, +3.2, 0.45,   0.0, 0.94),
                    ("mkf_awning_membrane_civic_4m",     +3.0, +3.2, 0.30,   0.0, 0.94),
                    ("mkf_awning_membrane_civic_4m",     -3.0, -3.2, 0.30, 180.0, 0.94),
                    ("mkst_parcel_drop_locker_bank_4m",  -2.2, +3.3, 0.0,    0.0, 0.92),
                    ("mkst_public_comm_booth_pod_3m",    +2.8, -3.3, 0.0,  180.0, 0.92),
                    ("mkst_neighborhood_holo_map_kiosk_3m", -18.5, -3.1, 0.0, 140.0, 0.94),
                    ("mkst_street_food_synth_cart_3m",   -18.0, +3.0, 0.0,  0.0, 0.92),
                    ("mkst_cafe_bistro_patio_set_3m",    +19.5, +2.8, 0.0,  0.0, 0.88),
                    ("mkst_smart_recycling_compactor_2m", +19.5, -3.1, 0.0, 180.0, 0.92),
                    ("mkst_wall_alley_sconce_pair_2m",   -16.5, +3.55, 2.55,   0.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",    -2.5, -3.55, 2.55, 180.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",    +4.5, +3.55, 2.55,   0.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",   +18.0, -3.55, 2.55, 180.0, 1.0),
                    ("mkst_exterior_conduit_cable_tray_6m", -2.5, +3.58, 0.85,   0.0, 0.94),
                    ("mkst_exterior_conduit_cable_tray_6m", +18.0, -3.58, 0.85, 180.0, 0.94),
                    ("mku_vertical_neon_blade_sign_3m",  -16.0, -3.45, 3.20,  90.0, 0.96),
                    ("mku_vertical_neon_blade_sign_3m",   +3.5, +3.45, 3.30, -90.0, 0.96),
                    ("mkst_recessed_trench_drain_grate_4m", -16.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m",  -1.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m", +14.0, 0.0, -0.19, 0.0, 1.0),
                ],
                "light_col": [1.0, 0.84, 0.62],
            },
            "embassy_travertine": {
                "theme": "concord_pristine",
                "north": [("cdi2_interior_luxury_hotel_lobby_20m", -11.0, +13.2), ("cdi3_interior_civic_data_archive_library_22m", +12.5, +13.6)],
                "south": [("cdi3_interior_corner_cafe_bakery_16m", -12.0, -11.6), ("cdi3_interior_concord_security_precinct_20m", +11.5, -13.0)],
                "terminus": "cdi3_high_society_embassy_pavilion_32m",
                "props": [
                    ("mkhs_illuminated_arch_portal_4m", -19.5, 0.0, 0.0, 90.0, 1.28),
                    ("mkhs_illuminated_arch_portal_4m",  -3.5, 0.0, 0.0, 90.0, 1.28),
                    ("mkhs_illuminated_arch_portal_4m", +12.5, 0.0, 0.0, 90.0, 1.28),
                    ("mkhs_sculpted_olive_tree_planter_3m", -16.5, +3.1, 0.0,  20.0, 0.92),
                    ("mkhs_sculpted_olive_tree_planter_3m", -16.5, -3.1, 0.0, -20.0, 0.92),
                    ("mkhs_sculpted_olive_tree_planter_3m",  +0.5, +3.1, 0.0,  45.0, 0.92),
                    ("mkhs_sculpted_olive_tree_planter_3m",  +0.5, -3.1, 0.0, -45.0, 0.92),
                    ("mkhs_sculpted_olive_tree_planter_3m", +16.5, +3.1, 0.0,  15.0, 0.92),
                    ("mkhs_brass_wayfinding_monolith_3m",   -13.5, -3.1, 0.0, 130.0, 0.96),
                    ("mkhs_brass_wayfinding_monolith_3m",    +4.5, +3.1, 0.0, -45.0, 0.96),
                    ("mkst_cafe_bistro_patio_set_3m",        -7.2, -2.9, 0.0, 180.0, 0.90),
                    ("mkst_terraced_flowerbed_divider_6m",   +1.0, +3.3, 0.0,   0.0, 0.90),
                    ("mkst_wall_alley_sconce_pair_2m",      -17.0, +3.55, 2.55,   0.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",       -2.0, -3.55, 2.55, 180.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",      +14.0, +3.55, 2.55,   0.0, 1.0),
                    ("mkst_low_path_bollard_cluster_4m",    -22.5, +2.8, 0.0,   0.0, 0.92),
                    ("mkst_low_path_bollard_cluster_4m",    -22.5, -2.8, 0.0, 180.0, 0.92),
                    ("mkst_recessed_trench_drain_grate_4m", -14.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m",  +2.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m", +16.0, 0.0, -0.19, 0.0, 1.0),
                ],
                "light_col": [1.0, 0.88, 0.66],
            },
            "cove_maritime": {
                "theme": "harbor_maritime",
                "north": [("cdi2_interior_ship_parts_garage_20m", -11.5, +12.2), ("cdi_interior_city_cantina_bar_16m", +12.0, +11.4)],
                "south": [("cdi3_interior_corner_cafe_bakery_16m", -11.5, -11.4), ("cdi_interior_industrial_dive_diner_16m", +11.5, -11.2)],
                "terminus": "cdi3_harbor_maritime_guildhouse_28m",
                "props": [
                    ("mku_overhead_cable_festoon_6m",  -18.0, 0.0, 2.45, 90.0, 1.12),
                    ("mku_overhead_cable_festoon_6m",   -3.5, 0.0, 2.60, 90.0, 1.12),
                    ("mku_overhead_cable_festoon_6m",  +11.0, 0.0, 2.50, 90.0, 1.12),
                    ("mku_hanging_cage_floodlight_2m", -10.5, 0.0, 4.25,  0.0, 1.05),
                    ("mku_hanging_cage_floodlight_2m",  +4.5, 0.0, 4.30,  0.0, 1.05),
                    ("mkf_strapped_cargo_cluster",     -19.5, +3.0, 0.0,  22.0, 0.94),
                    ("mkf_cable_reel_and_hoses",       -19.2, -3.0, 0.0, -30.0, 0.96),
                    ("mkst_street_food_synth_cart_3m",  -1.8, -3.0, 0.0, 180.0, 0.94),
                    ("mkf_street_kiosk_counter_4m",     +1.2, +3.0, 0.0,   0.0, 0.90),
                    ("mku_metal_milk_crate_stack_1m",  -16.5, -3.1, 0.0,  15.0, 1.00),
                    ("mku_oil_drum_spill_cluster_2m",  +18.5, +3.0, 0.0, -20.0, 0.94),
                    ("mkst_fire_suppression_hydrant_pylon_2m", +18.2, -3.1, 0.0, 180.0, 0.96),
                    ("mkst_wall_alley_sconce_pair_2m", -17.5, +3.5, 2.50,   0.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",  -1.0, -3.5, 2.50, 180.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m", +16.5, +3.5, 2.50,   0.0, 1.0),
                    ("mkst_exterior_conduit_cable_tray_6m", +1.5, +3.55, 0.80, 0.0, 0.92),
                    ("mkst_recessed_trench_drain_grate_4m", -14.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m",  +3.0, 0.0, -0.19, 0.0, 1.0),
                ],
                "light_col": [1.0, 0.78, 0.46],
            },
            "valley_market": {
                "theme": "neighborhood_cozy",
                "north": [("cdi2_interior_covered_market_bazaar_24m", -8.0, +14.2), ("cdi3_interior_corner_cafe_bakery_16m", +15.0, +11.6)],
                "south": [("cdi3_interior_walkin_apartment_block_18m", -11.5, -12.0), ("cdi_interior_medbay_clinic_16m", +11.5, -11.6)],
                "terminus": "cdi3_hillside_terrace_townhomes_24m",
                "props": [
                    ("mkst_pedestrian_overhead_wayfinding_arch_8m", -21.0, 0.0, 0.0, 90.0, 0.92),
                    ("mkhs_illuminated_arch_portal_4m",              +4.5, 0.0, 0.0, 90.0, 1.24),
                    ("mkst_street_food_synth_cart_3m",  -19.0, +2.8, 0.0,   0.0, 0.96),
                    ("mkst_solar_shade_pergola_6m",      +2.5, -3.1, 0.0, 180.0, 0.88),
                    ("mkst_cafe_bistro_patio_set_3m",    +2.5, -2.5, 0.0, 180.0, 0.88),
                    ("mkst_cafe_bistro_patio_set_3m",   -16.5, -2.9, 0.0, 180.0, 0.90),
                    ("mkst_tree_grate_planter_bed_4m",  -22.5, -3.2, 0.0,  20.0, 0.88),
                    ("mkst_tree_grate_planter_bed_4m",  +17.5, -3.2, 0.0, -25.0, 0.88),
                    ("mkst_neighborhood_holo_map_kiosk_3m", -21.5, +3.2, 0.0, 45.0, 0.94),
                    ("mkst_parcel_drop_locker_bank_4m",  +4.8, +3.3, 0.0,   0.0, 0.92),
                    ("mkst_civic_water_fountain_dispenser_2m", +16.5, +3.1, 0.0, 0.0, 0.96),
                    ("mkst_wall_alley_sconce_pair_2m",  -17.5, +3.55, 2.55,   0.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",   -1.5, -3.55, 2.55, 180.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",  +14.5, +3.55, 2.55,   0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m", -14.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m",  +2.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m", +16.0, 0.0, -0.19, 0.0, 1.0),
                ],
                "light_col": [1.0, 0.86, 0.60],
            },
            "refinery_pipe_gantry": {
                "theme": "foundry_industrial",
                "north": [("cdi2_interior_ship_parts_garage_20m", -11.0, +12.2), ("cdi_interior_industrial_dive_diner_16m", +12.0, +11.0)],
                "south": [("cdi3_interior_blackmarket_smuggler_den_18m", -11.5, -11.8), ("cdi2_interior_bounty_armory_guild_16m", +11.5, -11.8)],
                "terminus": "cdi2_weathered_foundry_brewery_32m",
                "props": [
                    ("mku_overhead_cable_festoon_6m",   -19.0, 0.0, 2.45, 90.0, 1.15),
                    ("mku_overhead_cable_festoon_6m",    -4.0, 0.0, 2.60, 90.0, 1.15),
                    ("mku_overhead_cable_festoon_6m",   +11.0, 0.0, 2.55, 90.0, 1.15),
                    ("mku_hanging_cage_floodlight_2m",  -12.0, 0.0, 4.30,  0.0, 1.06),
                    ("mku_hanging_cage_floodlight_2m",   +4.0, 0.0, 4.35,  0.0, 1.06),
                    ("mku_tangled_pipe_manifold_4m",    -19.2, +3.4, 0.0,   0.0, 1.02),
                    ("mku_tangled_pipe_manifold_4m",     +1.0, +3.4, 0.0,   0.0, 1.02),
                    ("mku_tangled_pipe_manifold_4m",     -2.5, -3.4, 0.0, 180.0, 1.02),
                    ("mku_tangled_pipe_manifold_4m",    +18.5, -3.4, 0.0, 180.0, 1.02),
                    ("mku_rusted_fire_escape_landing_4m", -18.5, +3.55, 4.25,   0.0, 1.02),
                    ("mku_rusted_fire_escape_landing_4m",  +1.5, -3.55, 4.35, 180.0, 1.02),
                    ("mku_rusted_fire_escape_landing_4m", +18.0, +3.55, 4.30,   0.0, 1.02),
                    ("mkst_exterior_conduit_cable_tray_6m", -18.0, -3.55, 0.70, 180.0, 0.98),
                    ("mkst_exterior_conduit_cable_tray_6m", +18.0, +3.55, 0.70,   0.0, 0.98),
                    ("mku_salvaged_generator_skid_3m",  -18.8, -2.9, 0.0, 180.0, 0.94),
                    ("mku_oil_drum_spill_cluster_2m",    +2.8, -3.0, 0.0,  25.0, 0.96),
                    ("mku_alley_dumpster_compactor_3m",  -2.2, +3.0, 0.0,   0.0, 0.90),
                    ("mkst_fire_suppression_hydrant_pylon_2m", -16.5, +3.1, 0.0, 0.0, 0.98),
                    ("mku_vertical_neon_blade_sign_3m", -16.5, -3.45, 3.15,  90.0, 1.00),
                    ("mku_vertical_neon_blade_sign_3m",  +3.5, +3.45, 3.25, -90.0, 1.00),
                    ("mkst_wall_alley_sconce_pair_2m",  -17.5, +3.55, 2.50,   0.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",   -1.0, -3.55, 2.50, 180.0, 1.0),
                    ("mkst_wall_alley_sconce_pair_2m",  +17.0, -3.55, 2.50, 180.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m", -16.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m",  -1.0, 0.0, -0.19, 0.0, 1.0),
                    ("mkst_recessed_trench_drain_grate_4m", +14.0, 0.0, -0.19, 0.0, 1.0),
                ],
                "light_col": [1.0, 0.56, 0.22],
            },
        }
        cfg = style_cfg.get(alley_style, style_cfg["midtown_commercial"])
        ent_records: list[dict[str, Any]] = []
        # North flank enterables (yaw = yaw_deg -> -Y portal opens SOUTH straight into the alley!)
        for aid, lx_n, ly_n in cfg["north"]:
            ex, ey = _l2w(lx_n, ly_n, origin, yaw_deg)
            rec = enterable_placer.place_variant(
                arch, ex, ey, surf_z, yaw_deg,
                district=district, theme=cfg["theme"],
                archetype_ids=[aid], ring=ring, band="band1_core",
                add_portal_npc=True, add_interior_light=True,
                reserve_occ_radius=12.0,
            )
            ent_records.append(rec)
        # South flank enterables (yaw = yaw_deg + 180 -> -Y portal opens NORTH straight into the alley!)
        for aid, lx_s, ly_s in cfg["south"]:
            ex, ey = _l2w(lx_s, ly_s, origin, yaw_deg)
            rec = enterable_placer.place_variant(
                arch, ex, ey, surf_z, (yaw_deg + 180.0) % 360.0,
                district=district, theme=cfg["theme"],
                archetype_ids=[aid], ring=ring, band="band1_core",
                add_portal_npc=False, add_interior_light=True,
                reserve_occ_radius=12.0,
            )
            ent_records.append(rec)

        # Architectural Terminus Framing the Far End (`lx = +34.0`)!
        tx, ty = _l2w(+34.0, 0.0, origin, yaw_deg)
        arch.place(
            cfg["terminus"], tx, ty, surf_z,
            yaw=(yaw_deg + 90.0) % 360.0, scale=0.96,
            palette=palette, ring=ring, district=district,
            is_building=True, building_weight=3, band="band1_core",
        )
        if hasattr(arch, "occ"):
            arch.occ.add(tx, ty, 18.0)

        # Extra maritime harbor crane silhouette peeking right above cove_maritime!
        if alley_style == "cove_maritime":
            crx, cry = _l2w(+44.0, +24.0, origin, yaw_deg)
            arch.place("cg1_cantilever_port_crane_48m", crx, cry, base_z, yaw=(yaw_deg - 40.0) % 360.0, scale=0.92, palette=palette, ring=ring, district=district, is_building=True, band="band1_core")
        elif alley_style == "refinery_pipe_gantry":
            rfx, rfy = _l2w(+52.0, -18.0, origin, yaw_deg)
            if not (hasattr(arch, "occ") and arch.occ.overlaps(rfx, rfy, 14.0)):
                arch.place("rf3_cracker_monolith_150m", rfx, rfy, base_z, yaw=yaw_deg, scale=0.78, palette=palette, ring=ring, district=district, is_building=True, band="band1_core")

        # Elevated Pedestrian Skybridge spanning straight OVER the alley canyon at `Z = surf_z + 7.6 m`!
        if include_overhead_skybridge:
            skx, sky = _l2w(+6.0, 0.0, origin, yaw_deg)
            self.build_elevated_skybridge(
                arch,
                SkybridgeSpanSpec(
                    span_id=f"{alley_id}_skybridge",
                    cx=skx, cy=sky, base_z=surf_z,
                    yaw_deg=(yaw_deg + 90.0) % 360.0,
                    district=district, deck_offset_z=7.8, scale=0.98,
                    palette="arden_civic_slate_tower" if alley_style != "refinery_pipe_gantry" else palette,
                    ring=ring, add_support_pylons=False,
                ),
            )

        # Dress alley micro-props
        for pid_p, lx_p, ly_p, dz_p, ry_p, sc_p in cfg["props"]:
            px, py = _l2w(lx_p, ly_p, origin, yaw_deg)
            arch.place(pid_p, px, py, surf_z + dz_p, yaw=(yaw_deg + ry_p) % 360.0, scale=sc_p, palette=palette, ring=ring, district=district)
            self._track_prop(pid_p)

        # Warm practical lights down the alley
        for lx_l in (-18.0, -2.0, +14.0):
            px, py = _l2w(lx_l, 0.0, origin, yaw_deg)
            arch.add_light(f"{alley_id}_lamp", px, py, surf_z + 4.4, cfg["light_col"], 16000, 16.0)

        self.stats.themed_district_alleys += 1
        self.record_vertical_link(
            kind="themed_alley_corridor",
            name=alley_id,
            district=district,
            from_pt=_pt3(-28.0, 0.0, surf_z, origin, yaw_deg),
            to_pt=_pt3(+26.0, 0.0, surf_z, origin, yaw_deg),
            mode="alley_walk",
            extra_waypoints=[_pt3(0.0, 0.0, surf_z, origin, yaw_deg)],
        )
        info = {"alley_id": alley_id, "origin": list(origin), "yaw_deg": yaw_deg, "surf_z": surf_z, "style": alley_style, "enterables": ent_records}
        self.anchors[alley_id] = info
        return info

    def build_maintenance_catwalk_route(
        self,
        arch: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        base_z: float,
        *,
        route_id: str,
        district: str,
        palette: str = "arden_industrial_gritty",
        ring: int = 2,
        n_spans: int = 3,
        catwalk_offset_z: float = 4.2,
        add_ground_stair_access: bool = True,
    ) -> dict[str, Any]:
        """Builds a walkable gritty elevated steel-grate rear maintenance & utility catwalk route
        (`gw_industrial_deckway_16m` at `base_z + catwalk_offset_z` supported on `mktr_magrail_power_collector_pylon_6m`
        piers, flanked by `mku_rusted_fire_escape_landing_4m`, `mku_tangled_pipe_manifold_4m`,
        `mkst_exterior_conduit_cable_tray_6m`, `mku_hanging_cage_floodlight_2m`, and `mkst_hillside_stair_railing_flight_4m`
        exterior maintenance stairs connecting cleanly down to street level `base_z`!)."""
        cat_z = base_z + catwalk_offset_z
        step_x = 15.6
        span_len = n_spans * step_x
        x_start = -0.5 * (n_spans - 1) * step_x

        for si in range(n_spans):
            lx = x_start + si * step_x
            wx, wy = _l2w(lx, 0.0, origin, yaw_deg)
            # Elevated steel-grate industrial deckway catwalk (`scale_y` crisp narrow catwalk feel)
            arch.place("gw_industrial_deckway_16m", wx, wy, cat_z, yaw=yaw_deg, scale=0.88, palette=palette, ring=ring, district=district)
            # Structural support pylon anchored cleanly down to ground `base_z`
            arch.place("mktr_magrail_power_collector_pylon_6m", wx, wy, base_z, yaw=yaw_deg, scale=max(0.65, (catwalk_offset_z - 0.2) / 6.0), palette=palette, ring=ring, district=district)
            self._track_prop("mktr_magrail_power_collector_pylon_6m")
            # Steel safety balustrade / fire-escape landings & pipe manifolds along catwalk edge
            for sgn_y, ry_s in ((-1.0, 180.0), (+1.0, 0.0)):
                px, py = _l2w(lx, sgn_y * 2.5, origin, yaw_deg)
                arch.place("mkhs_curved_brass_glass_balustrade_4m", px, py, cat_z + 0.08, yaw=(yaw_deg + ry_s) % 360.0, scale=0.95, palette=palette, ring=ring, district=district)
                self._track_prop("mkhs_curved_brass_glass_balustrade_4m")
            # Wall-side conduit tray, tangled pipe manifold, hanging cage floodlight & cable reels
            for pid_m, dlx, dly, dz_m, dry_m in (
                ("mku_tangled_pipe_manifold_4m",       lx - 3.0, +2.8, -0.1,   0.0),
                ("mkst_exterior_conduit_cable_tray_6m", lx + 2.5, +2.9, +0.4,   0.0),
                ("mku_hanging_cage_floodlight_2m",     lx,        0.0, +3.1,   0.0),
                ("mkst_wall_alley_sconce_pair_2m",     lx,       +2.7, +1.9,   0.0),
            ):
                px, py = _l2w(dlx, dly, origin, yaw_deg)
                arch.place(pid_m, px, py, cat_z + dz_m, yaw=(yaw_deg + dry_m) % 360.0, scale=0.92, palette=palette, ring=ring, district=district)
                self._track_prop(pid_m)
            # Ground-level service clutter tucked under the elevated catwalk
            gx, gy = _l2w(lx + 2.0, +2.4, origin, yaw_deg)
            arch.place("mkf_cable_reel_and_hoses" if si % 2 == 0 else "mku_salvaged_generator_skid_3m", gx, gy, base_z, yaw=yaw_deg, scale=0.92, palette=palette, ring=ring, district=district)
            self._track_prop("mkf_cable_reel_and_hoses")

        # Exterior Maintenance Staircase linking street level `base_z` cleanly UP onto the elevated catwalk (`cat_z`)!
        if add_ground_stair_access:
            st_x0 = x_start - 8.5
            # Solid mid-landing pad (`top = base_z + 2.0`) + twin illuminated `mkst_hillside_stair_railing_flight_4m` climbing +X (`yaw = yaw_deg - 90°`)!
            mlx, mly = _l2w(st_x0 - 4.0, 0.0, origin, yaw_deg)
            arch.place("gw_concrete_terrace_pad_12m", mlx, mly, base_z + 1.15, yaw=yaw_deg, scale=0.58, palette=palette, ring=ring, district=district)
            s1x, s1y = _l2w(st_x0 - 6.8, 0.0, origin, yaw_deg)
            arch.place("mkst_hillside_stair_railing_flight_4m", s1x, s1y, base_z, yaw=(yaw_deg - 90.0) % 360.0, scale=1.28, palette=palette, ring=ring, district=district)
            self._track_prop("mkst_hillside_stair_railing_flight_4m")
            s2x, s2y = _l2w(st_x0 - 1.2, 0.0, origin, yaw_deg)
            arch.place("mkst_hillside_stair_railing_flight_4m", s2x, s2y, base_z + 2.05, yaw=(yaw_deg - 90.0) % 360.0, scale=1.28, palette=palette, ring=ring, district=district)
            self._track_prop("mkst_hillside_stair_railing_flight_4m")
            # Opposite end fire-escape descent landing
            fex, fey = _l2w(x_start + (n_spans - 1) * step_x + 7.5, +1.8, origin, yaw_deg)
            arch.place("mku_rusted_fire_escape_landing_4m", fex, fey, base_z + 0.5, yaw=yaw_deg, scale=1.05, palette=palette, ring=ring, district=district)
            self._track_prop("mku_rusted_fire_escape_landing_4m")

        self.stats.maintenance_catwalk_routes += 1
        self.stats.upper_mezzanine_walkways += 1
        self.record_vertical_link(
            kind="maintenance_catwalk_route",
            name=route_id,
            district=district,
            from_pt=_pt3(x_start - 10.0, 0.0, base_z + 0.1, origin, yaw_deg),
            to_pt=_pt3(x_start + span_len - 4.0, 0.0, cat_z + 0.1, origin, yaw_deg),
            mode="maintenance_catwalk",
            extra_waypoints=[
                _pt3(x_start - 2.0, 0.0, cat_z + 0.1, origin, yaw_deg),
                _pt3(0.0, 0.0, cat_z + 0.1, origin, yaw_deg),
            ],
        )
        info = {"route_id": route_id, "origin": list(origin), "yaw_deg": yaw_deg, "base_z": base_z, "cat_z": cat_z}
        self.anchors[route_id] = info
        return info

    def build_elevated_mezzanine_walkway(
        self,
        arch: Any,
        origin: tuple[float, float],
        yaw_deg: float,
        base_z: float,
        *,
        walkway_id: str,
        district: str,
        palette: str = "arden_civic_limestone",
        plinth_palette: str = "arden_urban_street",
        ring: int = 1,
        n_bays: int = 3,
        deck_offset_z: float = 4.4,
    ) -> dict[str, Any]:
        """Builds an open-air elevated pedestrian mezzanine walkway running ABOVE street level (`base_z + deck_offset_z`)
        along upper-floor storefronts with brass-glass balustrades, warm `mkst_` streetlamps/benches/planters &
        an illuminated escalator bank linking street `base_z` up onto the elevated walkway!"""
        deck_z = base_z + deck_offset_z
        bay_x = 14.0
        x0 = -0.5 * (n_bays - 1) * bay_x
        for bi in range(n_bays):
            lx = x0 + bi * bay_x
            wx, wy = _l2w(lx, 0.0, origin, yaw_deg)
            arch.place("gw_plaza_courtyard_tile_16m", wx, wy, deck_z, yaw=yaw_deg, scale=0.88, palette=plinth_palette, ring=ring, district=district)
            arch.place("mktr_magrail_power_collector_pylon_6m", wx, wy, base_z, yaw=yaw_deg, scale=max(0.68, (deck_offset_z - 0.2) / 6.0), palette=palette, ring=ring, district=district)
            self._track_prop("mktr_magrail_power_collector_pylon_6m")
            for sgn_y, ry_b in ((-1.0, 0.0), (+1.0, 180.0)):
                for sub_x in (-3.6, +3.6):
                    bx, by = _l2w(lx + sub_x, sgn_y * 6.4, origin, yaw_deg)
                    arch.place("mkhs_curved_brass_glass_balustrade_4m", bx, by, deck_z + 0.04, yaw=(yaw_deg + ry_b) % 360.0, scale=0.95, palette=palette, ring=ring, district=district)
                    self._track_prop("mkhs_curved_brass_glass_balustrade_4m")
            px, py = _l2w(lx, +4.2, origin, yaw_deg)
            arch.place("mkhs_sculpted_olive_tree_planter_3m" if bi % 2 == 0 else "mkst_cafe_bistro_patio_set_3m", px, py, deck_z + 0.04, yaw=yaw_deg, scale=0.88, palette=palette, ring=ring, district=district)
            self._track_prop("mkst_cafe_bistro_patio_set_3m")
            lx_s, ly_s = _l2w(lx - 4.0, -4.8, origin, yaw_deg)
            arch.place("mkst_tall_civic_streetlamp_7m", lx_s, ly_s, deck_z + 0.04, yaw=yaw_deg, scale=0.88, palette=palette, ring=ring, district=district)
            self._track_prop("mkst_tall_civic_streetlamp_7m")

        # Escalator climb from street level `base_z` up to elevated walkway `deck_z`!
        ex, ey = _l2w(x0 - 10.5, 0.0, origin, yaw_deg)
        arch.place("mktr_station_escalator_bank_8m", ex, ey, base_z, yaw=yaw_deg, scale=max(0.95, deck_offset_z / 4.0), palette=palette, ring=ring, district=district)
        self._track_prop("mktr_station_escalator_bank_8m")
        self.stats.escalator_banks_placed += 1
        self.stats.upper_mezzanine_walkways += 1
        self.stats.stair_and_escalator_cascades += 1
        self.record_vertical_link(
            kind="elevated_mezzanine_walkway",
            name=walkway_id,
            district=district,
            from_pt=_pt3(x0 - 14.5, 0.0, base_z + 0.1, origin, yaw_deg),
            to_pt=_pt3(x0 + (n_bays - 1) * bay_x + 5.0, 0.0, deck_z + 0.1, origin, yaw_deg),
            mode="elevated_walkway",
            extra_waypoints=[_pt3(x0 - 4.0, 0.0, deck_z + 0.1, origin, yaw_deg)],
        )
        info = {"walkway_id": walkway_id, "origin": list(origin), "yaw_deg": yaw_deg, "base_z": base_z, "deck_z": deck_z}
        self.anchors[walkway_id] = info
        return info

    # =======================================================================
    # SYSTEM 4: Walkable Rooftop Terraces & Sky-Gardens
    # =======================================================================
    def build_rooftop_sky_garden(
        self,
        arch: Any,
        spec: RooftopGardenSpec,
    ) -> dict[str, Any]:
        """Dresses a walkable mid-rise rooftop terrace sky-garden (`roof_z`) with stone roof deck pavers,
        perimeter `mkhs_curved_brass_glass_balustrade_4m` safety railings, `mkst_solar_shade_pergola_6m`,
        `mkst_cafe_bistro_patio_set_3m`, `mkst_tree_grate_planter_bed_4m`, `mkst_terraced_flowerbed_divider_6m`,
        `mkhs_sculpted_olive_tree_planter_3m`, `mkst_rooftop_solar_fin_array_6m`, `mkst_rooftop_hvac_air_handler_4m`,
        and `mkst_rooftop_access_bulkhead_4m` (plus optional solid podium pedestal if `building_base_z` is set)!"""
        origin = (spec.cx, spec.cy)
        rz = spec.roof_z
        hx = spec.span_x * 0.5
        hy = spec.span_y * 0.5

        if spec.building_base_z is not None:
            # Grounded solid architectural mid-rise terrace tower base supporting this rooftop sky-garden cleanly!
            # Stack stepped `urb_city_block_plinth_48m` / `gw_concrete_terrace_pad_24m` slabs seamlessly up to `rz`!
            bz = spec.building_base_z
            arch.place("urb_city_block_plinth_48m", spec.cx, spec.cy, bz, yaw=spec.yaw_deg, scale=0.62, palette=spec.plinth_palette, ring=spec.ring, district=spec.district)
            # Stack crisp 24 m terrace podium floors every 6.0 m (`top = z + 0.92`, skirt `-8.0 m` -> 100% solid watertight wall!)
            cur_top = bz + 6.0
            while cur_top < rz - 0.5:
                arch.place("gw_concrete_terrace_pad_24m", spec.cx, spec.cy, cur_top - 0.92, yaw=spec.yaw_deg, scale=0.92, palette=spec.palette, ring=spec.ring, district=spec.district)
                cur_top += 6.0
            arch.place("gw_concrete_terrace_pad_24m", spec.cx, spec.cy, rz - 0.92, yaw=spec.yaw_deg, scale=0.92, palette=spec.palette, ring=spec.ring, district=spec.district)
            if hasattr(arch, "occ"):
                arch.occ.add(spec.cx, spec.cy, max(hx, hy) + 6.0)

        # Clean stone courtyard rooftop paving deck flush at `rz + 0.02`
        arch.place("gw_plaza_courtyard_tile_16m", spec.cx, spec.cy, rz + 0.02, yaw=spec.yaw_deg, scale=max(0.92, min(1.30, spec.span_x / 16.0)), palette=spec.plinth_palette, ring=spec.ring, district=spec.district)

        # Perimeter glass-and-brass balustrades around ALL 4 rooftop rim edges!
        step_b = 4.0
        n_bx = max(2, int(round(spec.span_x / step_b)))
        n_by = max(2, int(round(spec.span_y / step_b)))
        for bi in range(n_bx):
            lx_b = -hx + 2.0 + bi * ((spec.span_x - 4.0) / max(1, n_bx - 1))
            for sy_b, ry_b in ((-hy + 0.5, 0.0), (+hy - 0.5, 180.0)):
                px, py = _l2w(lx_b, sy_b, origin, spec.yaw_deg)
                arch.place("mkhs_curved_brass_glass_balustrade_4m", px, py, rz + 0.04, yaw=(spec.yaw_deg + ry_b) % 360.0, scale=0.98, palette=spec.palette, ring=spec.ring, district=spec.district)
                self._track_prop("mkhs_curved_brass_glass_balustrade_4m")
        for bj in range(n_by):
            ly_b = -hy + 2.0 + bj * ((spec.span_y - 4.0) / max(1, n_by - 1))
            for sx_b, ry_b in ((-hx + 0.5, 90.0), (+hx - 0.5, -90.0)):
                px, py = _l2w(sx_b, ly_b, origin, spec.yaw_deg)
                arch.place("mkhs_curved_brass_glass_balustrade_4m", px, py, rz + 0.04, yaw=(spec.yaw_deg + ry_b) % 360.0, scale=0.98, palette=spec.palette, ring=spec.ring, district=spec.district)
                self._track_prop("mkhs_curved_brass_glass_balustrade_4m")

        # Sky-garden pergola, café bistro patios, greenery planters, solar fins, HVAC & stairwell bulkhead!
        # Keep the -Y / +Y central overlook vista completely clear of bulkheads so sightlines soar!
        garden_props: list[tuple[str, float, float, float, float]] = [
            ("mkst_tree_grate_planter_bed_4m",        -hx * 0.66, +hy * 0.62,  25.0, 0.90),
            ("mkst_tree_grate_planter_bed_4m",        +hx * 0.66, +hy * 0.62, -25.0, 0.90),
            ("mkhs_sculpted_olive_tree_planter_3m",   -hx * 0.68, -hy * 0.58,  40.0, 0.88),
            ("mkhs_sculpted_olive_tree_planter_3m",   +hx * 0.68, -hy * 0.58, -40.0, 0.88),
            ("mkst_terraced_flowerbed_divider_6m",     0.0,       +hy * 0.72,   0.0, 0.92),
            ("mkst_cafe_bistro_patio_set_3m",         -hx * 0.34, +hy * 0.16,  15.0, 0.94),
            ("mkst_cafe_bistro_patio_set_3m",         +hx * 0.36, +hy * 0.12, -20.0, 0.94),
            ("mkst_terraced_amphitheater_bench_6m",    0.0,       +hy * 0.44, 180.0, 0.92),
            ("mkst_low_path_bollard_cluster_4m",       0.0,       -hy * 0.15,   0.0, 0.90),
            ("mkst_tall_civic_streetlamp_7m",         -hx * 0.72,  0.0,        90.0, 0.86),
            ("mkst_tall_civic_streetlamp_7m",         +hx * 0.72,  0.0,       -90.0, 0.86),
        ]
        if spec.include_pergola:
            garden_props.append(("mkst_solar_shade_pergola_6m", -hx * 0.38, +hy * 0.28, 0.0, 0.96))
        if spec.include_solar_hvac:
            garden_props.extend([
                ("mkst_rooftop_solar_fin_array_6m",   +hx * 0.46, -hy * 0.62, 180.0, 0.94),
                ("mkst_rooftop_hvac_air_handler_4m",  +hx * 0.64, -hy * 0.24, -90.0, 0.86),
                ("mkst_rooftop_access_bulkhead_4m",   -hx * 0.58, -hy * 0.60,   0.0, 0.94),
            ])
            self.stats.rooftop_utility_decks += 1

        for pid_g, lx_g, ly_g, ry_g, sc_g in garden_props:
            px, py = _l2w(lx_g, ly_g, origin, spec.yaw_deg)
            arch.place(pid_g, px, py, rz + 0.04, yaw=(spec.yaw_deg + ry_g) % 360.0, scale=sc_g, palette=spec.palette, ring=spec.ring, district=spec.district)
            self._track_prop(pid_g)

        arch.add_light(f"{spec.garden_id}_lamp", spec.cx, spec.cy, rz + 4.8, [1.0, 0.86, 0.60], 18000, 18.0)

        self.stats.rooftop_sky_gardens += 1
        base_link_z = spec.building_base_z if spec.building_base_z is not None else max(3.4, rz - 12.0)
        self.record_vertical_link(
            kind="rooftop_sky_garden",
            name=f"rooftop_{spec.garden_id}",
            district=spec.district,
            from_pt=_pt3(-hx * 0.58, -hy * 0.60, base_link_z + 0.2, origin, spec.yaw_deg),
            to_pt=_pt3(0.0, 0.0, rz + 0.1, origin, spec.yaw_deg),
            mode="rooftop_bulkhead_lift",
        )
        info = {"garden_id": spec.garden_id, "origin": [spec.cx, spec.cy], "roof_z": rz, "yaw_deg": spec.yaw_deg}
        self.anchors[spec.garden_id] = info
        return info

    def auto_dress_vista_rooftops(
        self,
        arch: Any,
        rooftop_candidates: list[tuple[float, float, float, float, str, str, int]],
        *,
        max_gardens: int = 18,
    ) -> int:
        """Procedurally dresses mid-rise / terraced building roofs `(cx, cy, roof_z, yaw_deg, district, palette, ring)`
        with rooftop solar fins, HVAC scrubbers, stairwell bulkheads, and café sky-garden lounges!"""
        placed = 0
        for idx, (cx, cy, rz, yaw_deg, district, pal, ring) in enumerate(rooftop_candidates):
            if placed >= max_gardens:
                break
            if idx % 2 == 0:
                # Full walkable rooftop sky-garden lounge!
                self.build_rooftop_sky_garden(
                    arch,
                    RooftopGardenSpec(
                        garden_id=f"auto_roof_{district}_{idx}",
                        cx=cx, cy=cy, roof_z=rz, yaw_deg=yaw_deg,
                        district=district, palette=pal, ring=ring,
                        span_x=14.0, span_y=12.0,
                        include_pergola=True, include_solar_hvac=True,
                        building_base_z=None,
                    ),
                )
            else:
                # Crisp mechanical + solar fin utility roof assembly (`mkst_rooftop_*`)
                for pid_r, lx_r, ly_r, ry_r in (
                    ("mkst_rooftop_solar_fin_array_6m", -3.8, +2.0, 0.0),
                    ("mkst_rooftop_hvac_air_handler_4m", +3.8, +2.2, 90.0),
                    ("mkst_rooftop_access_bulkhead_4m",  0.0, -3.2, 0.0),
                ):
                    px, py = _l2w(lx_r, ly_r, (cx, cy), yaw_deg)
                    arch.place(pid_r, px, py, rz, yaw=(yaw_deg + ry_r) % 360.0, scale=0.92, palette=pal, ring=ring, district=district)
                    self._track_prop(pid_r)
                self.stats.rooftop_utility_decks += 1
            placed += 1
        return placed

    # =======================================================================
    # SYSTEM 5: Full 3D Multi-Level Walk-Graph Export & Validation Summary
    # =======================================================================
    def register_transit_vertical_links(
        self,
        hubs: list[dict[str, Any]],
        enterables: dict[str, dict[str, Any]],
    ) -> None:
        """Records every transit transfer hub (`Z=0 ↔ +7.5 m`) and every underground metro descent
        (`Z=0 ↔ -6.0 m`) into the city's connected 3D vertical walk-graph!"""
        for hub in hubs:
            cx, cy, cz = hub["centre"]
            hid = hub["hub_id"]
            dist = hub["district"]
            if hub.get("has_transfer_hub"):
                self.record_vertical_link(
                    kind="transit_transfer_hub_shaft",
                    name=f"vertical_hub_{hid}",
                    district=dist,
                    from_pt=[cx, cy, cz],
                    to_pt=[cx, cy, round(cz + 7.5, 2)],
                    mode="escalator_and_turbolift",
                )
            metro_id = hub.get("underground_enterable_id")
            if metro_id and metro_id in enterables:
                mc = enterables[metro_id]["centre"]
                self.record_vertical_link(
                    kind="underground_metro_descent",
                    name=f"vertical_{metro_id}",
                    district=dist,
                    from_pt=[mc[0], mc[1], mc[2]],
                    to_pt=[mc[0], mc[1], round(mc[2] - 6.0, 2)],
                    mode="underground_escalator",
                )

    def summary(self) -> dict[str, Any]:
        return {
            "elevated_skybridges": self.stats.elevated_skybridges,
            "upper_mezzanine_walkways": self.stats.upper_mezzanine_walkways,
            "stair_and_escalator_cascades": self.stats.stair_and_escalator_cascades,
            "escalator_banks_placed": self.stats.escalator_banks_placed,
            "panoramic_turbolifts_placed": self.stats.panoramic_turbolifts_placed,
            "hillside_stair_streets": self.stats.hillside_stair_streets,
            "sunken_plazas": self.stats.sunken_plazas,
            "viaduct_underpass_plazas": self.stats.viaduct_underpass_plazas,
            "rooftop_sky_gardens": self.stats.rooftop_sky_gardens,
            "rooftop_utility_decks": self.stats.rooftop_utility_decks,
            "sunken_underpass_and_rooftop_total": (
                self.stats.sunken_plazas
                + self.stats.viaduct_underpass_plazas
                + self.stats.rooftop_sky_gardens
            ),
            "themed_district_alleys": self.stats.themed_district_alleys,
            "maintenance_catwalk_routes": self.stats.maintenance_catwalk_routes,
            "mkst_props_placed": self.stats.mkst_props_placed,
            "total_vertical_props_placed": self.stats.total_vertical_props_placed,
            "total_vertical_links": len(self.vertical_links),
            "vertical_links_by_kind": dict(sorted(self.stats.vertical_links_by_kind.items())),
            "skybridges_by_district": dict(sorted(self.stats.skybridges_by_district.items())),
            "cascades_by_district": dict(sorted(self.stats.cascades_by_district.items())),
        }
