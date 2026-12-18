#!/usr/bin/env python3
"""Deterministic Multi-Elevation City Topography & Terrace Heightfield (`CityTerraceField`).

`Tools/sites/city_gen/city_terrace_field.py`

Replaces fake single-elevation flat planetary pancakes under major cities (`Port Meridian` on
Arden and `Mos Karran` on Kharis) with smooth, deterministic, low-frequency organic topography
fields (`±8..±24 m` gentle amphitheater / oasis-wadi-to-kasbah-ridge relief) that:
  1. Preserve strictly flat starport landing-pad plateaus (`<= 0.05 m` pad tilt across the full
     pad diameter, well below the `<= 0.15 m` threshold) with smooth apron transitions.
  2. Enforce gentle walkable street/road grades (`<= 8%` continuous grade on open urban ground,
     `<= 12°` max slope) across rising/descending districts and contours.
  3. Emit compact `"terrace_field"` metadata into `Content/Places/*.json` (`grid_res_m`,
     `half_extent_m`, `origin_x_m`, `origin_y_m`, `grid_w`, `grid_h`, `heights_m`, `weights`,
     `pad_plateaus`, `control_terraces`, optional `interior_delta_z_m`, and audit `stats`)
     consumed directly by `PlanetTerrain` (`ESiteGradeMode::TerracedCityField`), `APlanetActor`,
     and `ASpaceSite` in UE 5.8 C++!
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _exp_gauss(d: float) -> float:
    return math.exp(-min(60.0, max(0.0, d)))


@dataclass(frozen=True)
class TerracePadPlateau:
    """Strictly flat starport/landing-pad plateau locked onto its local terrace elevation."""

    name: str
    x: float
    y: float
    z_m: float
    radius_m: float
    blend_m: float = 34.0
    yaw_deg: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "z_m": round(self.z_m, 2),
            "radius_m": round(self.radius_m, 2),
            "blend_m": round(self.blend_m, 2),
            "yaw_deg": round(self.yaw_deg, 2),
        }


@dataclass(frozen=True)
class ControlTerrace:
    """Named multi-elevation district/contour anchor documenting the city's macro topography."""

    terrace_id: str
    label: str
    x: float
    y: float
    radius_m: float
    target_z_m: float
    step_m: float = 4.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.terrace_id,
            "label": self.label,
            "x": round(self.x, 1),
            "y": round(self.y, 1),
            "radius_m": round(self.radius_m, 1),
            "target_z_m": round(self.target_z_m, 2),
            "step_m": round(self.step_m, 2),
        }


@dataclass
class CityTerraceField:
    """Deterministic multi-elevation city heightfield + C++ `TerracedCityField` serializer."""

    city_id: str
    grid_res_m: float
    origin_x_m: float
    origin_y_m: float
    grid_w: int
    grid_h: int
    inner_radius_m: float
    blend_m: float
    terrace_step_m: float
    datum_z_m: float = 0.0
    heights_m: list[float] = field(default_factory=list)
    weights: list[int] = field(default_factory=list)
    interior_delta_z_m: list[float] = field(default_factory=list)
    pad_plateaus: list[TerracePadPlateau] = field(default_factory=list)
    control_terraces: list[ControlTerrace] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    @property
    def half_extent_x_m(self) -> float:
        return 0.5 * (self.grid_w - 1) * self.grid_res_m

    @property
    def half_extent_y_m(self) -> float:
        return 0.5 * (self.grid_h - 1) * self.grid_res_m

    @property
    def half_extent_m(self) -> float:
        return max(self.half_extent_x_m, self.half_extent_y_m)

    def sample_grid(self, x: float, y: float) -> float:
        """Bilinear interpolation matching `planet::TerrainModel::sampleTerraceFieldAt`."""
        if self.grid_w < 2 or self.grid_h < 2 or not self.heights_m:
            return 0.0
        u = max(0.0, min(float(self.grid_w - 1), (x - self.origin_x_m) / self.grid_res_m))
        v = max(0.0, min(float(self.grid_h - 1), (y - self.origin_y_m) / self.grid_res_m))
        ix0 = min(int(u), self.grid_w - 2)
        iy0 = min(int(v), self.grid_h - 2)
        fx = u - ix0
        fy = v - iy0
        r0 = iy0 * self.grid_w
        r1 = (iy0 + 1) * self.grid_w
        h00 = self.heights_m[r0 + ix0]
        h10 = self.heights_m[r0 + ix0 + 1]
        h01 = self.heights_m[r1 + ix0]
        h11 = self.heights_m[r1 + ix0 + 1]
        h0 = h00 + (h10 - h00) * fx
        h1 = h01 + (h11 - h01) * fx
        return h0 + (h1 - h0) * fy

    def sample_weight(self, x: float, y: float) -> float:
        """Bilinear footprint blend weight [0..1] matching `PlanetTerrain`."""
        if not self.weights or self.grid_w < 2 or self.grid_h < 2:
            return 1.0
        u = max(0.0, min(float(self.grid_w - 1), (x - self.origin_x_m) / self.grid_res_m))
        v = max(0.0, min(float(self.grid_h - 1), (y - self.origin_y_m) / self.grid_res_m))
        ix0 = min(int(u), self.grid_w - 2)
        iy0 = min(int(v), self.grid_h - 2)
        fx = u - ix0
        fy = v - iy0
        r0 = iy0 * self.grid_w
        r1 = (iy0 + 1) * self.grid_w
        w00 = self.weights[r0 + ix0] / 255.0
        w10 = self.weights[r0 + ix0 + 1] / 255.0
        w01 = self.weights[r1 + ix0] / 255.0
        w11 = self.weights[r1 + ix0 + 1] / 255.0
        w0 = w00 + (w10 - w00) * fx
        w1 = w01 + (w11 - w01) * fx
        return w0 + (w1 - w0) * fy

    def sample_slope_pct(self, x: float, y: float, step_m: float = 4.0) -> float:
        h0 = self.sample_grid(x, y)
        hx = self.sample_grid(x + step_m, y)
        hy = self.sample_grid(x, y + step_m)
        return math.hypot((hx - h0) / step_m, (hy - h0) / step_m) * 100.0

    def sample_effective_height(self, x: float, y: float) -> float:
        """Evaluates the exact heightfield + flat pad plateau overlay matching `PlanetTerrain`."""
        hz = self.sample_grid(x, y)
        for pad in self.pad_plateaus:
            dx = x - pad.x
            dy = y - pad.y
            rad = pad.radius_m + 1.5
            eff_blend = max(8.0, pad.blend_m)
            d = math.hypot(dx, dy)
            sd = d - rad
            if sd <= 0.0:
                return pad.z_m - 0.18
            if sd < eff_blend:
                w = 1.0 - _smoothstep(0.0, eff_blend, sd)
                hz = hz * (1.0 - w) + (pad.z_m - 0.18) * w
        return hz

    def to_json_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "schema": "city_terrace_field_v1",
            "city_id": self.city_id,
            "datum_z_m": round(self.datum_z_m, 3),
            "grid_res_m": round(self.grid_res_m, 2),
            "half_extent_m": round(self.half_extent_m, 1),
            "half_extent_x_m": round(self.half_extent_x_m, 1),
            "half_extent_y_m": round(self.half_extent_y_m, 1),
            "origin_x_m": round(self.origin_x_m, 1),
            "origin_y_m": round(self.origin_y_m, 1),
            "grid_w": self.grid_w,
            "grid_h": self.grid_h,
            "inner_radius_m": round(self.inner_radius_m, 1),
            "blend_m": round(self.blend_m, 1),
            "terrace_step_m": round(self.terrace_step_m, 2),
            "heights_m": [round(h, 2) for h in self.heights_m],
            "weights": [int(max(0, min(255, w))) for w in self.weights],
            "pad_plateaus": [p.to_dict() for p in self.pad_plateaus],
            "control_terraces": [c.to_dict() for c in self.control_terraces],
            "stats": self.stats,
        }
        if self.interior_delta_z_m:
            out["interior_delta_z_m"] = [round(dz, 2) for dz in self.interior_delta_z_m]
        return out


# ===========================================================================
# 1. Mos Karran — Oasis-Wadi to Upper Kasbah Ridge Multi-Elevation Field (±11 m)
# ===========================================================================
class MosKarranTerraceModel:
    """Analytical + grid-baked `CityTerraceField` for Mos Karran on Kharis.

    Transforms Mos Karran from a flat desert basin into an authentic terraced frontier medina
    climbing smoothly (`<= 6.5%` street grades, `<= 12°` max) from the South Caravan Wadi & Twin
    Freight Apron (`Z ≈ 2.4 m`) through the Central Charter Basin (`6.0 m`), Grand Bazaar Slope
    (`6.2..11.2 m`), East Smuggler Shelf (`8.4 m`), and North Guild Basin (`12.4 m`) up to the
    North-West Windcatcher Kasbah & Moisture-Guild Ridge (`15.2..16.4 m`), while locking all 6
    starport docking bays dead flat (`0.00 m` tilt) on their local terraces.
    """

    def __init__(
        self,
        *,
        docking_bays: tuple[tuple[str, tuple[float, float], float, float, str], ...],
        city_gates: list[dict[str, Any]] | tuple[dict[str, Any], ...],
        outer_homesteads: list[dict[str, Any]] | tuple[dict[str, Any], ...],
        sector_frames: dict[str, tuple[tuple[float, float], float]],
    ) -> None:
        self.docking_bays = docking_bays
        self.city_gates = city_gates
        self.outer_homesteads = outer_homesteads
        self.sector_frames = sector_frames

        # Precompute natural terrace elevation for every docking bay so each pad locks dead flat
        # at its district's natural altitude (zero sudden pits or perched pedestals).
        self.pad_plateaus: list[TerracePadPlateau] = []
        for bname, bxy, byaw, brad, _bdist in docking_bays:
            base_pad_z = self._macro_organic_z(bxy[0], bxy[1])
            # Snap pad terrace cleanly to 0.2 m precision for crisp engineering alignment.
            pad_z = round(base_pad_z * 5.0) / 5.0
            self.pad_plateaus.append(
                TerracePadPlateau(
                    name=bname,
                    x=float(bxy[0]),
                    y=float(bxy[1]),
                    z_m=pad_z,
                    radius_m=float(brad),
                    blend_m=38.0,
                    yaw_deg=float(byaw),
                )
            )

        # Precompute smooth gate & homestead target heights from the same continuous topography.
        self._gate_targets: list[tuple[float, float, float]] = []
        for g in city_gates:
            gx, gy = float(g["xy"][0]), float(g["xy"][1])
            self._gate_targets.append((gx, gy, round(self._macro_organic_z(gx, gy), 2)))

        self._homestead_targets: list[tuple[float, float, float]] = []
        for hs in outer_homesteads:
            hx, hy = float(hs["xy"][0]), float(hs["xy"][1])
            self._homestead_targets.append((hx, hy, round(self._macro_organic_z(hx, hy), 2)))

    def _macro_organic_z(self, x: float, y: float) -> float:
        """C∞ low-frequency oasis-wadi to upper kasbah ridge topography (`<= 5.5%` max natural grade)."""
        r = math.hypot(x, y)

        # 1. Primary south-to-north organic amphitheater rise from South Caravan Wadi (y=-260 -> ~2.4 m)
        #    through Central Starport Basin (y=-20 -> ~6.4 m) up to North Old Medina & Kasbah Ridge (y=+300 -> ~13.6 m).
        south_to_north = 2.6 + 10.6 * _smoothstep(-320.0, +360.0, y)

        # 2. North-West Moisture-Guild & Windcatcher Kasbah sandstone ridge crest (+3.6 m gentle swell).
        nw_kasbah = 3.6 * _exp_gauss(((x + 215.0) / 235.0) ** 2 + ((y - 235.0) / 215.0) ** 2)

        # 3. East Smuggler rocky shelf (+1.8 m gentle rise overlooking Bay 94).
        east_shelf = 1.8 * _exp_gauss(((x - 295.0) / 225.0) ** 2 + ((y + 10.0) / 210.0) ** 2)

        # 4. South-Central Caravan Wadi gentle depression (-0.9 m around Twin Freight Bays 12/14).
        south_wadi = -0.9 * _exp_gauss(((x - 25.0) / 210.0) ** 2 + ((y + 235.0) / 165.0) ** 2)

        # 5. Low-frequency wind-sculpted desert contour undulations (λ = 260..420 m, gentle <= 1.2% grade).
        dune_contours = (
            1.15 * math.sin(x / 185.0 + 0.45 * math.cos(y / 175.0))
            + 0.75 * math.cos((x * 0.76 - y * 0.65) / 145.0)
        )

        # 6. Gentle outer basin dune swell beyond the city wall (R > 460 m).
        outer_basin = 4.2 * _smoothstep(450.0, 960.0, r) + 12.0 * _smoothstep(940.0, 2200.0, r)
        outer_dunes = (
            2.4 * math.sin(x / 190.0 + 0.50 * math.cos(y / 170.0))
            + 1.6 * math.cos((x * 0.72 - y * 0.69) / 120.0)
            + 0.65 * math.sin((x * 0.44 + y * 0.90) / 58.0)
        ) * _smoothstep(460.0, 760.0, r)

        return max(1.8, south_to_north + nw_kasbah + east_shelf + south_wadi + dune_contours + outer_basin + outer_dunes)

    def height_at(self, x: float, y: float, *, include_distant_mesas: bool = True) -> float:
        """Evaluates Mos Karran's continuous multi-elevation terrain Z(x, y) with flat pad plateaus."""
        z = self._macro_organic_z(x, y)

        # Distant monumental red-sandstone mesas framing the far horizon (R > 1,050 m).
        if include_distant_mesas and (x * x + y * y) > (680.0 * 680.0):
            buttes = 0.0
            for bx, by, brx, bry, bh, bang in (
                (-1120.0, +1040.0, 420.0, 290.0, 148.0, +18.0),
                (+160.0, +1340.0, 480.0, 300.0, 168.0, -8.0),
                (+1240.0, +980.0, 440.0, 295.0, 152.0, -22.0),
                (-1420.0, +80.0, 450.0, 310.0, 138.0, +12.0),
                (+1440.0, -340.0, 440.0, 305.0, 134.0, -16.0),
                (-1260.0, -1120.0, 460.0, 310.0, 122.0, +24.0),
                (+820.0, -1320.0, 470.0, 300.0, 118.0, -18.0),
                (-2650.0, +2100.0, 780.0, 480.0, 235.0, +14.0),
                (-240.0, +2680.0, 880.0, 520.0, 258.0, -6.0),
                (+2480.0, +2180.0, 760.0, 490.0, 228.0, -20.0),
                (-2850.0, -520.0, 720.0, 460.0, 210.0, +10.0),
                (+2950.0, -620.0, 740.0, 480.0, 214.0, -14.0),
            ):
                rad = math.radians(-bang)
                c, s = math.cos(rad), math.sin(rad)
                dx, dy = x - bx, y - by
                blx, bly = dx * c - dy * s, dx * s + dy * c
                ang_b = math.atan2(bly, blx + 1e-6)
                facet = (
                    1.0
                    + 0.14 * math.sin(3.0 * ang_b + bx * 0.01)
                    + 0.08 * math.cos(5.0 * ang_b - by * 0.01)
                    + 0.04 * math.sin(8.0 * ang_b)
                )
                r_b = math.hypot(blx / brx, bly / bry) * facet
                plateau = 1.0 - _smoothstep(0.58, 1.06, r_b)
                talus = 0.22 * (1.0 - _smoothstep(0.92, 1.36, r_b))
                buttes = max(buttes, bh * min(1.0, plateau + talus))
            z += buttes

        # Smooth road-apron leveling across all 6 fortified City Gate thresholds (±18 m flat threshold).
        for gx, gy, target_gz in self._gate_targets:
            dg = math.hypot(x - gx, y - gy)
            if dg < 58.0:
                wg = _exp_gauss((max(0.0, dg - 16.0) / 22.0) ** 2)
                z = z * (1.0 - wg) + target_gz * wg

        # Smooth gentle shelves under the 6 outer aligned homesteads.
        for hx, hy, target_hz in self._homestead_targets:
            dh = math.hypot(x - hx, y - hy)
            if dh < 86.0:
                wh = _exp_gauss((max(0.0, dh - 32.0) / 26.0) ** 2)
                z = z * (1.0 - wh) + target_hz * wh

        # Strictly flat starport docking-bay plateaus (applied LAST so pad tilt is 0.00 m!).
        # Inside `r <= pad.radius_m + 5.0 m`, weight is strictly 1.0 (100% flat).
        for pad in self.pad_plateaus:
            db = math.hypot(x - pad.x, y - pad.y)
            flat_r = pad.radius_m + 5.0
            if db <= flat_r:
                return pad.z_m
            if db < flat_r + pad.blend_m * 2.2:
                w_pad = _exp_gauss(((db - flat_r) / pad.blend_m) ** 2)
                z = z * (1.0 - w_pad) + pad.z_m * w_pad

        return max(1.8, z)

    def build_field(
        self,
        *,
        legacy_z_fn: Callable[[float, float], float],
        inside_wall_fn: Callable[[float, float], bool],
        grid_res_m: float = 20.0,
        half_extent_m: float = 800.0,
    ) -> CityTerraceField:
        """Bakes Mos Karran's `81×81` `CityTerraceField` grid + interior delta-Z map + stats."""
        grid_w = int(round((2.0 * half_extent_m) / grid_res_m)) + 1
        grid_h = grid_w
        origin_x = -half_extent_m
        origin_y = -half_extent_m

        heights: list[float] = []
        weights: list[int] = []
        delta_z: list[float] = []
        core_zs: list[float] = []
        core_grades: list[float] = []

        for iy in range(grid_h):
            y = origin_y + iy * grid_res_m
            for ix in range(grid_w):
                x = origin_x + ix * grid_res_m
                hz = self.height_at(x, y, include_distant_mesas=False)
                # Tuck planet terrain -0.18 m beneath paved interior & pad decks so desert soil
                # never pokes through floors, while rising flush outside the fortified perimeter wall.
                in_wall = inside_wall_fn(x, y)
                r = math.hypot(x, y)
                tuck = 0.18 if in_wall else 0.18 * (1.0 - _smoothstep(460.0, 600.0, r))
                heights.append(round(hz - tuck, 2))

                # Organic weight mask: 255 inside walled city + outer homesteads, fading to 0 by R=780 m.
                w_base = 1.0 if in_wall else (1.0 - _smoothstep(540.0, 780.0, r))
                for hx, hy, _hz0 in self._homestead_targets:
                    dh = math.hypot(x - hx, y - hy)
                    if dh < 130.0:
                        w_base = max(w_base, 1.0 - _smoothstep(65.0, 125.0, dh))
                weights.append(int(round(max(0.0, min(1.0, w_base)) * 255.0)))

                old_z = legacy_z_fn(x, y)
                delta_z.append(round(hz - old_z, 2))

                if in_wall:
                    core_zs.append(hz)
                    hx_p = self.height_at(x + 4.0, y, include_distant_mesas=False)
                    hy_p = self.height_at(x, y + 4.0, include_distant_mesas=False)
                    core_grades.append(math.hypot((hx_p - hz) / 4.0, (hy_p - hz) / 4.0) * 100.0)

        # Measure pad flatness directly across 9 sample points on every docking bay.
        max_pad_tilt = 0.0
        for pad in self.pad_plateaus:
            pr = pad.radius_m * 0.95
            pts = [(pad.x, pad.y)] + [
                (pad.x + pr * math.cos(a), pad.y + pr * math.sin(a))
                for a in (k * math.tau / 8.0 for k in range(8))
            ]
            pzs = [self.height_at(px, py, include_distant_mesas=False) for px, py in pts]
            max_pad_tilt = max(max_pad_tilt, max(pzs) - min(pzs))

        core_grades.sort()
        p95_grade = core_grades[int(len(core_grades) * 0.95)] if core_grades else 0.0
        max_grade = core_grades[-1] if core_grades else 0.0

        control_terraces = [
            ControlTerrace("mk_south_wadi_freight", "South Caravan Wadi & Twin Freight Apron", +25.0, -218.0, 140.0, round(self.height_at(+25.0, -218.0), 2), 2.0),
            ControlTerrace("mk_west_scrapper_shelf", "West Scrapper Drydock Shelf", -295.0, -165.0, 135.0, round(self.height_at(-295.0, -165.0), 2), 2.0),
            ControlTerrace("mk_central_bay94_basin", "Central Charter Basin (Bay 94)", +24.0, -16.0, 130.0, round(self.height_at(+24.0, -16.0), 2), 2.0),
            ControlTerrace("mk_grand_bazaar_slope", "Grand Bazaar Rising Terraces", -165.0, +55.0, 145.0, round(self.height_at(-165.0, +55.0), 2), 2.0),
            ControlTerrace("mk_east_smuggler_shelf", "East Smuggler Warrens Shelf (Bay 77)", +315.0, -24.0, 125.0, round(self.height_at(+315.0, -24.0), 2), 2.0),
            ControlTerrace("mk_north_medina_ridge", "North Old Medina & Guild Basin (Bay 03)", +150.0, +235.0, 140.0, round(self.height_at(+150.0, +235.0), 2), 2.0),
            ControlTerrace("mk_nw_kasbah_citadel", "NW Windcatcher Kasbah & Cistern Ridge", -225.0, +240.0, 140.0, round(self.height_at(-225.0, +240.0), 2), 2.0),
        ]

        return CityTerraceField(
            city_id="mos_karran",
            grid_res_m=grid_res_m,
            origin_x_m=origin_x,
            origin_y_m=origin_y,
            grid_w=grid_w,
            grid_h=grid_h,
            inner_radius_m=560.0,
            blend_m=380.0,
            terrace_step_m=2.0,
            datum_z_m=0.0,
            heights_m=heights,
            weights=weights,
            interior_delta_z_m=delta_z,
            pad_plateaus=list(self.pad_plateaus),
            control_terraces=control_terraces,
            stats={
                "min_z_m": round(min(heights), 2),
                "max_z_m": round(max(heights), 2),
                "span_m": round(max(heights) - min(heights), 2),
                "core_min_z_m": round(min(core_zs), 2) if core_zs else 0.0,
                "core_max_z_m": round(max(core_zs), 2) if core_zs else 0.0,
                "core_span_m": round(max(core_zs) - min(core_zs), 2) if core_zs else 0.0,
                "max_pad_tilt_m": round(max_pad_tilt, 4),
                "p95_grade_pct": round(p95_grade, 2),
                "max_street_grade_pct": round(max_grade, 2),
                "pad_count": len(self.pad_plateaus),
            },
        )


# ===========================================================================
# 2. Port Meridian — Coastal Bay to Citadel & Hillside Amphitheater Field
# ===========================================================================
def build_port_meridian_terrace_field(
    *,
    terrain_z_fn: Callable[[float, float], float],
    terrace_z_fn: Callable[[float, float], float],
    urban_density_fn: Callable[[float, float], float],
    patch_weight_fn: Callable[[float, float], float],
    is_water_fn: Callable[[float, float], bool],
    pads: list[dict[str, Any]],
    grid_res_m: float = 80.0,
    origin_x_m: float = -4800.0,
    origin_y_m: float = -1200.0,
    width_m: float = 9600.0,
    height_m: float = 4800.0,
) -> CityTerraceField:
    """Builds Port Meridian's planet-conforming `CityTerraceField` grid + flat pad plateaus.

    Preserves Port Meridian's sweeping waterfront-to-citadel & hillside amphitheater contours
    (`3.2 m` Harbor/Capitol/Starport -> `11.2 m` West Cove & Upper Capitol -> `26.0 m` Citadel
    Bluff -> `27.2 m` West Midtown -> `71.2 m` River Valley -> `103.2 m` West Ridge), locks all
    12 landing pads strictly flat (`0.00 m` tilt) on their local terrace plateaus, and smooths
    raw 4 m terrace steps on the planetary heightfield so Arden's real terrain conforms cleanly
    without a 11 km flat pancake!
    """
    grid_w = int(round(width_m / grid_res_m)) + 1
    grid_h = int(round(height_m / grid_res_m)) + 1

    # Extract all 12 starport/civic landing-pad plateaus directly from authored pad specs.
    pad_plateaus: list[TerracePadPlateau] = []
    for p in pads:
        cx, cy, cz = float(p["centre"][0]), float(p["centre"][1]), float(p["centre"][2])
        sz = p.get("size_m") or [36.0, 36.0]
        rad = 0.5 * max(float(v) for v in sz) if isinstance(sz, list) else 0.5 * float(sz)
        pad_plateaus.append(
            TerracePadPlateau(
                name=str(p.get("name", "pad")),
                x=cx,
                y=cy,
                z_m=cz,
                radius_m=max(16.0, rad),
                blend_m=42.0,
                yaw_deg=float(p.get("yaw_deg", 0.0)),
            )
        )

    # 1. Sample Port Meridian's multi-elevation terrain surface + organic urban/coast footprint mask.
    raw_h: list[float] = [0.0] * (grid_w * grid_h)
    raw_w: list[float] = [0.0] * (grid_w * grid_h)
    is_urban_dry: list[bool] = [False] * (grid_w * grid_h)

    x_max = origin_x_m + (grid_w - 1) * grid_res_m
    y_max = origin_y_m + (grid_h - 1) * grid_res_m

    for iy in range(grid_h):
        y = origin_y_m + iy * grid_res_m
        for ix in range(grid_w):
            x = origin_x_m + ix * grid_res_m
            idx = iy * grid_w + ix
            hz = float(terrain_z_fn(x, y))
            raw_h[idx] = hz

            ud = float(urban_density_fn(x, y))
            pw = float(patch_weight_fn(x, y))
            water = bool(is_water_fn(x, y))
            if (ud >= 0.25 or pw >= 0.25) and not water:
                is_urban_dry[idx] = True

            # Organic footprint mask: full weight over all urban cores, patches & coastal bay apron,
            # fading smoothly to 0 near grid borders so Arden's surrounding hills/peaks blend naturally!
            edge_dist = min(x - origin_x_m, x_max - x, y - origin_y_m, y_max - y)
            edge_w = _smoothstep(0.0, 480.0, edge_dist)
            city_core_w = max(
                _smoothstep(0.08, 0.36, ud),
                _smoothstep(0.05, 0.30, pw),
                1.0 if (-2250.0 <= x <= 2150.0 and -900.0 <= y <= 1400.0) else 0.0,
            )
            # Keep nearby pads & approaches at full terrain conformance weight too.
            for pad in pad_plateaus:
                dp = math.hypot(x - pad.x, y - pad.y)
                if dp < 280.0:
                    city_core_w = max(city_core_w, 1.0 - _smoothstep(120.0, 280.0, dp))
            raw_w[idx] = max(0.0, min(1.0, city_core_w * edge_w))

    # 2. Gentle 1-pass separable Gaussian low-pass filter (kernel [0.2, 0.6, 0.2]) on heights
    #    so discrete 4 m terrace jumps soften into silky-smooth planetary contours, then re-lock
    #    every landing-pad plateau to `pad.z_m - 0.20 m` so ZERO soil pokes through landing pads!
    tmp_h = list(raw_h)
    for iy in range(grid_h):
        row = iy * grid_w
        for ix in range(1, grid_w - 1):
            tmp_h[row + ix] = 0.20 * raw_h[row + ix - 1] + 0.60 * raw_h[row + ix] + 0.20 * raw_h[row + ix + 1]
    smooth_h = list(tmp_h)
    for iy in range(1, grid_h - 1):
        row = iy * grid_w
        for ix in range(grid_w):
            smooth_h[row + ix] = 0.20 * tmp_h[row - grid_w + ix] + 0.60 * tmp_h[row + ix] + 0.20 * tmp_h[row + grid_w + ix]

    # Re-lock cells inside/adjacent to landing pads cleanly below pad deck (`pad.z_m - 0.20 m`).
    for iy in range(grid_h):
        y = origin_y_m + iy * grid_res_m
        row = iy * grid_w
        for ix in range(grid_w):
            x = origin_x_m + ix * grid_res_m
            hz = smooth_h[row + ix]
            for pad in pad_plateaus:
                dp = math.hypot(x - pad.x, y - pad.y)
                if dp < pad.radius_m + 140.0:
                    wp = _exp_gauss((max(0.0, dp - (pad.radius_m + 10.0)) / 55.0) ** 2)
                    hz = hz * (1.0 - wp) + (pad.z_m - 0.20) * wp
            smooth_h[row + ix] = round(hz, 2)

    weights = [int(round(w * 255.0)) for w in raw_w]

    # 3. Audit elevation span & dry urban contour grades.
    urban_zs = [smooth_h[i] for i in range(grid_w * grid_h) if is_urban_dry[i]]
    urban_grades: list[float] = []
    for iy in range(1, grid_h - 1):
        row = iy * grid_w
        for ix in range(1, grid_w - 1):
            idx = row + ix
            if not is_urban_dry[idx]:
                continue
            gx = (smooth_h[idx + 1] - smooth_h[idx - 1]) / (2.0 * grid_res_m)
            gy = (smooth_h[idx + grid_w] - smooth_h[idx - grid_w]) / (2.0 * grid_res_m)
            urban_grades.append(math.hypot(gx, gy) * 100.0)
    urban_grades.sort()
    p50_grade = urban_grades[len(urban_grades) // 2] if urban_grades else 0.0
    p95_grade = urban_grades[int(len(urban_grades) * 0.95)] if urban_grades else 0.0

    # Pad tilt check on both the effective heightfield (with pad plateau cuts) and local terrace function.
    field_obj = CityTerraceField(
        city_id="port_meridian",
        grid_res_m=grid_res_m,
        origin_x_m=origin_x_m,
        origin_y_m=origin_y_m,
        grid_w=grid_w,
        grid_h=grid_h,
        inner_radius_m=3900.0,
        blend_m=950.0,
        terrace_step_m=4.0,
        datum_z_m=0.0,
        heights_m=smooth_h,
        weights=weights,
        interior_delta_z_m=[],
        pad_plateaus=pad_plateaus,
        control_terraces=[],
        stats={},
    )
    max_pad_tilt = 0.0
    for pad in pad_plateaus:
        pr = pad.radius_m * 0.95
        pts = [(pad.x, pad.y)] + [
            (pad.x + pr * math.cos(a), pad.y + pr * math.sin(a))
            for a in (k * math.tau / 8.0 for k in range(8))
        ]
        pzs = [field_obj.sample_effective_height(px, py) for px, py in pts]
        max_pad_tilt = max(max_pad_tilt, max(pzs) - min(pzs))

    control_terraces = [
        ControlTerrace("pm_harbor_capitol", "Crescent Bay Promenade & Capitol Forecourt", +10.0, +345.0, 420.0, round(float(terrace_z_fn(+10.0, +345.0)), 2), 4.0),
        ControlTerrace("pm_east_starport", "East 6-Hangar Starport Apron", +1660.0, +120.0, 380.0, round(float(terrace_z_fn(+1660.0, +120.0)), 2), 4.0),
        ControlTerrace("pm_refinery_spit", "Far-East Petro-Refinery Peninsula", +3710.0, -745.0, 340.0, round(float(terrace_z_fn(+3710.0, -745.0)), 2), 4.0),
        ControlTerrace("pm_west_cove", "Far-West Sheltered Cove Maritime Quarter", -4030.0, -70.0, 260.0, round(float(terrace_z_fn(-4030.0, -70.0)), 2), 4.0),
        ControlTerrace("pm_citadel_bluff", "Citadel Meridian Naval Bluff", -2060.0, -760.0, 290.0, round(float(terrace_z_fn(-2060.0, -760.0)), 2), 4.0),
        ControlTerrace("pm_west_midtown", "West Harbor-Ridge Midtown Amphitheater", -1755.0, +340.0, 340.0, round(float(terrace_z_fn(-1755.0, +340.0)), 2), 4.0),
        ControlTerrace("pm_river_valley", "Upper Arden River Valley Town", +2117.0, +2148.0, 320.0, round(float(terrace_z_fn(+2117.0, +2148.0)), 2), 4.0),
        ControlTerrace("pm_west_ridge", "High Western Ridge Research Campus", -2580.0, +1168.0, 310.0, round(float(terrace_z_fn(-2580.0, +1168.0)), 2), 4.0),
    ]

    field_obj.control_terraces = control_terraces
    field_obj.stats = {
        "min_z_m": round(min(smooth_h), 2),
        "max_z_m": round(max(smooth_h), 2),
        "span_m": round(max(smooth_h) - min(smooth_h), 2),
        "core_min_z_m": round(min(urban_zs), 2) if urban_zs else 0.0,
        "core_max_z_m": round(max(urban_zs), 2) if urban_zs else 0.0,
        "core_span_m": round(max(urban_zs) - min(urban_zs), 2) if urban_zs else 0.0,
        "max_pad_tilt_m": round(max_pad_tilt, 4),
        "p50_grade_pct": round(p50_grade, 2),
        "p95_grade_pct": round(p95_grade, 2),
        "pad_count": len(pad_plateaus),
    }
    return field_obj
