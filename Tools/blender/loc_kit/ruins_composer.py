"""Multi-Biome Modular Ancient / Alien Ruins & Navigable Buried Vaults Composer (`ancient_ruins`).

Composes 3 radically distinct planetary ruin sites from the EXACT SAME 28 high-poly Nanite-tier
components (`ruins_components.py`) on SpaceGame's Universal `4.0 m x 3.6 m` Grid using Blender
mesh instancing + object-level biome PBR overrides:

  1. `kharis_sun_vault` — Kharis Sunken Sun-Vault (Arid Red/Gold Desert, Wealth 0.15)
     Complete connected navigable temple & subterranean Relic Vault:
       Desert Expedition Camp (survey canopy, LIDAR tripod, floodlights, core-sample crates)
       -> Monumental 8m Weathered Causeway Stair (Z = 0.0 -> +1.8m) framed by 14m Obelisks & Broken Flying Arch
       -> Upper Sanctuary Terrace (Z = +1.8m) w/ Fluted Colonnade, Breached Walls & Giant Tilted Precursor Ring
       -> Towering 8m Trapezoidal Sanctuary Portal (2.60m x 3.25m clear opening)
       -> Upper Entry Vestibule (Z = +1.8m)
       -> Sunken Carved Stone Stairwell descending 3.6m (Z = +1.8m -> -1.8m)
       -> Navigable Carved Vault Corridor (3.64m clear width, 12m long) w/ Breached Vaulted Ceiling
          slashing golden desert sunlight onto glyph flagstones & expedition work-lights!
       -> Iconic Stepped Trapezoidal Interior Threshold Portal (2.40m x 3.05m clear)
       -> Grand 12m x 12m x 7.2m Double-Height Octagonal Relic Sanctum Chamber
          (4 interlocking 8m x 7.2m megalithic sanctum arch ribs, central Hero Artifact Dais
           w/ 3 concentric floating bronze astrolabe rings & glowing star-system crystal core,
           carved stasis sarcophagi, relay nodes, stone coolant basins & sanctuary braziers!)

  2. `arden_moss_sanctuary` — Arden Moss-Bound Forest Sanctuary (Temperate Overgrown, Wealth 0.10)
  3. `vesper_glacial_monolith` — Vesper Glacial Buried Monolith (Arctic Snow/Ice, Wealth 0.15)
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import ruins_components as rc  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M  # noqa: E402


# ---------------------------------------------------------------------------
# Component Mesh Cache (Builds each of the 28 high-poly meshes ONCE!)
# ---------------------------------------------------------------------------
class RuinsComponentCache:
    """Builds and caches all 28 Tier-1 ruins meshes for fast zero-duplication instancing."""

    def __init__(self, base_biome: str = "kharis"):
        self.base_biome = base_biome
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.tris: dict[str, int] = {}
        self.meta: dict[str, dict[str, Any]] = {}

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        mesh = self.meshes.get(name)
        if mesh is not None:
            return mesh
        obj, col_obj, meta = rc.build_component(name, biome=self.base_biome)
        mesh = obj.data
        mesh.use_fake_user = True
        self.meshes[name] = mesh
        self.tris[name] = int(meta["tris"])
        self.meta[name] = meta
        for o in (obj, col_obj):
            if o is not None:
                for col in list(o.users_collection):
                    col.objects.unlink(o)
                bpy.data.objects.remove(o)
        return mesh

    @staticmethod
    def _semantic_slot(mat_name: str) -> str | None:
        for slot in rc.RUINS_SLOTS:
            if mat_name.endswith(f"_{slot}") or mat_name == slot:
                return slot
        return None

    def place(
        self,
        collection: bpy.types.Collection,
        comp_name: str,
        loc: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        biome: str = "kharis",
        interior: bool | None = None,
        label: str | None = None,
    ) -> bpy.types.Object:
        mesh = self.get_mesh(comp_name)
        obj_name = label or f"{biome}_{comp_name}"
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        obj.scale = Vector(scale)
        collection.objects.link(obj)

        use_int = rc.RUINS_COMPONENTS[comp_name]["interior"] if interior is None else interior
        for idx, slot_obj in enumerate(obj.material_slots):
            base_mat = mesh.materials[idx] if idx < len(mesh.materials) else None
            if base_mat is None:
                continue
            sem = self._semantic_slot(base_mat.name)
            if sem is None:
                continue
            target_mat = rc.get_ruins_material(sem, biome=biome, interior=use_int)
            slot_obj.link = "OBJECT"
            slot_obj.material = target_mat
        return obj


# ---------------------------------------------------------------------------
# Sculpted Planetary Ruins Terrain (Dunes / Mossy Forest Hills / Glacial Ridges)
# ---------------------------------------------------------------------------
def build_ruins_terrain(
    collection: bpy.types.Collection,
    biome: str = "kharis",
    carve_subterranean_vault: bool = True,
) -> list[bpy.types.Object]:
    """Builds sculpted planetary terrain that wraps tightly around the -4.0m burial skirts while:
      - Keeping camp forecourt & causeway approach cleanly at Z <= -0.04
      - Carving away / omitting terrain polygons directly over the subterranean vault &
        breached ceiling skylight so ZERO terrain ever pokes through interiors or blocks sunlight!
    """
    objs: list[bpy.types.Object] = []

    if biome == "kharis":
        ground_mat = pbr.get_layered_material(
            "RN_terrain_kharis", "desert_dirt",
            tint=(0.74, 0.42, 0.20), climate="arid", climate_amount=0.52,
            wealth=0.10, wear=0.82, uv_scale=0.14, triplanar=True,
            rough_bias=0.18, bump_strength=1.35,
        )
    elif biome == "arden":
        ground_mat = pbr.get_layered_material(
            "RN_terrain_arden", "cliff_rock",
            tint=(0.18, 0.30, 0.16), climate="temperate", climate_amount=0.86,
            wealth=0.08, wear=0.85, uv_scale=0.16, triplanar=True,
            rough_bias=0.16, bump_strength=1.35,
        )
    else:
        ground_mat = pbr.get_layered_material(
            "RN_terrain_vesper", "cliff_rock",
            tint=(0.24, 0.30, 0.40), climate="arctic", climate_amount=0.82,
            wealth=0.15, wear=0.70, uv_scale=0.16, triplanar=True,
            rough_bias=0.10, bump_strength=1.30,
        )

    bm = bmesh.new()
    nx, ny = 96, 84
    xs = np.linspace(-95.0, 95.0, nx + 1)
    ys = np.linspace(-72.0, 96.0, ny + 1)
    pts = [(float(xs[ix]), float(ys[iy]), 0.0) for ix in range(nx + 1) for iy in range(ny + 1)]
    pts_arr = np.array(pts, dtype=np.float64)
    seed_b = 307 if biome == "kharis" else (419 if biome == "arden" else 521)
    n_macro = rc.eval_fbm_3d(pts_arr, seed=seed_b, scale=0.036, octaves=3)
    n_dune = rc.eval_fbm_3d(pts_arr + 17.3, seed=seed_b + 11, scale=0.085, octaves=2)
    n_fine = rc.eval_fbm_3d(pts_arr + 33.1, seed=seed_b + 29, scale=0.22, octaves=2)

    verts = [[None] * (ny + 1) for _ in range(nx + 1)]
    idx = 0
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            x, y = float(xs[ix]), float(ys[iy])

            # Flattened archaeological camp & causeway forecourt (X in [-13, +13], Y in [-24, -10])
            dx_camp = max(0.0, abs(x) - 12.5)
            dy_camp = max(0.0, max(-24.0 - y, y - (-9.5)))
            camp_dist = math.hypot(dx_camp, dy_camp)
            camp_blend = min(1.0, camp_dist / 8.5)
            camp_blend = camp_blend * camp_blend * (3.0 - 2.0 * camp_blend)

            # Wind-swept dune / hillside undulation
            if biome == "kharis":
                dune_wave = math.sin(x * 0.095 + y * 0.065 + float(n_macro[idx]) * 1.8) * 1.45
                base_undul = (dune_wave + float(n_macro[idx]) * 2.4 + float(n_dune[idx]) * 0.75 + float(n_fine[idx]) * 0.20) * camp_blend
            elif biome == "arden":
                base_undul = (float(n_macro[idx]) * 3.4 + float(n_dune[idx]) * 1.15 + float(n_fine[idx]) * 0.28) * camp_blend
            else:
                # Glacial drifts & wind-scoured snowbanks
                drift = math.sin(x * 0.11 - y * 0.08 + float(n_macro[idx]) * 1.4) * 1.35
                base_undul = (drift + float(n_macro[idx]) * 2.8 + float(n_dune[idx]) * 0.85) * camp_blend

            # Dramatic desert mesa / alpine ridge / emerald valley hills behind & flanking the temple!
            rear_y = 38.0 if carve_subterranean_vault else 14.0
            ridge_h = 0.0
            if y > rear_y:
                ry = y - rear_y
                slope = 0.42 if biome == "kharis" else (0.46 if biome == "arden" else 0.50)
                ridge_h = min(21.0, (ry ** 1.12) * slope)
                ridge_h *= (0.72 + 0.48 * math.sin(x * 0.072 + 0.5) ** 2 + 0.32 * float(n_macro[idx]))
            # Flanking canyon walls / misty hills on left and right (|X| > 22)
            flank_h = 0.0
            if abs(x) > 21.0:
                rx = abs(x) - 21.0
                flank_h = min(16.0, (rx ** 1.14) * 0.30) * (0.65 + 0.55 * max(0.0, (y + 32.0) / 85.0))

            # Gentle burial mound rising around the temple terrace flanks (Y in [-4, +12], |X| in [10, 22])
            burial_mound = 0.0
            if -6.0 <= y <= 24.0 and abs(x) >= 9.0:
                bx = max(0.0, min(1.0, (abs(x) - 9.0) / 8.0))
                by = math.sin(max(0.0, min(1.0, (y + 6.0) / 30.0)) * math.pi)
                burial_mound = 2.6 * bx * by

            z = -0.08 + base_undul + ridge_h + flank_h + burial_mound

            # Keep camp & approach strictly below Z = -0.05 so expedition props sit grounded cleanly
            if -12.5 <= x <= 12.5 and -23.5 <= y <= -9.5:
                z = min(z, -0.06)

            # Wrap terrain smoothly right up against the exterior terrace flanks (|X| in [10..13], Y in [-4..4])
            # so ZERO subterranean cut void is ever visible from exterior camera angles!
            # Only depress & omit terrain strictly inside the subterranean vault footprint (Y > 4.0)!
            if carve_subterranean_vault:
                if (-3.2 <= x <= 3.2 and 3.5 <= y <= 22.5) or (-7.2 <= x <= 7.2 and 21.5 <= y <= 35.5):
                    z = min(z, -2.55)
                elif -12.0 <= x <= 12.0 and -4.5 <= y <= 4.0:
                    # Smooth sand floor hugging the exterior -4.0m plinth skirts!
                    z = min(z, 0.15)
            else:
                if -12.5 <= x <= 12.5 and -4.5 <= y <= 8.5:
                    z = min(z, -0.10)

            verts[ix][iy] = bm.verts.new(Vector((x, y, z)))
            idx += 1

    # Skip terrain faces ONLY directly inside the subterranean vault rooms so exterior sunbeams pour
    # straight through the ceiling breaches and zero terrain pokes through subterranean interiors!
    for ix in range(nx):
        for iy in range(ny):
            xc = 0.5 * (float(xs[ix]) + float(xs[ix + 1]))
            yc = 0.5 * (float(ys[iy]) + float(ys[iy + 1]))
            if carve_subterranean_vault:
                in_corridor = (-2.6 <= xc <= 2.6 and 4.2 <= yc <= 22.2)
                in_sanctum = (-6.6 <= xc <= 6.6 and 22.0 <= yc <= 34.8)
                if in_corridor or in_sanctum:
                    continue
            bm.faces.new([verts[ix][iy], verts[ix + 1][iy], verts[ix + 1][iy + 1], verts[ix][iy + 1]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"RuinsTerrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(ground_mat)
    mesh.shade_smooth()
    obj = bpy.data.objects.new(f"RuinsTerrain_{biome}", mesh)
    collection.objects.link(obj)
    objs.append(obj)

    # On Arden (Temperate Forest Sanctuary), add organic sculpted multi-lobe ancient trees & mossy crags
    # on the outer hills (subdivided 3D-noise displaced foliage crowns — zero simple Christmas-tree cones!)
    if biome == "arden":
        foliage_mat = pbr.get_layered_material(
            "RN_arden_foliage", "weathered_wood",
            tint=(0.09, 0.24, 0.11), climate="temperate", climate_amount=0.55,
            wealth=0.10, wear=0.75, uv_scale=0.65, triplanar=True,
            rough_bias=0.22, metallic_override=0.0, bump_strength=1.20,
        )
        trunk_mat = pbr.get_layered_material(
            "RN_arden_bark", "weathered_wood",
            tint=(0.24, 0.18, 0.12), climate="temperate", climate_amount=0.65,
            wealth=0.10, wear=0.85, uv_scale=0.80, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.35,
        )
        tbm = bmesh.new()
        tree_spots = [
            (-19.5, -12.0, 1.25), (-23.5, -2.0, 1.55), (-19.5, +11.5, 1.45), (-13.5, +17.5, 1.35),
            (-24.5, +17.0, 1.75), (+19.0, -10.5, 1.25), (+22.5, 0.0, 1.50), (+19.5, +13.0, 1.60),
            (+13.5, +19.0, 1.40), (+24.5, +18.5, 1.75), (-5.5, +21.5, 1.55), (+6.0, +22.5, 1.65),
            (0.0, +25.5, 1.85),
        ]
        for ti, (tx, ty, sc) in enumerate(tree_spots):
            tz = 1.6 if abs(tx) > 20 or ty > 16 else 0.0
            lean_x = math.sin(ti * 1.7) * 0.45 * sc
            lean_y = math.cos(ti * 2.1) * 0.35 * sc
            # Gnarled tapering trunk (material index 1)
            m_tr = (
                Matrix.Translation(Vector((tx + lean_x * 0.4, ty + lean_y * 0.4, tz + 2.6 * sc)))
                @ Euler((lean_y * 0.08, -lean_x * 0.08, ti * 0.5), "XYZ").to_matrix().to_4x4()
            )
            res_t = bmesh.ops.create_cone(tbm, cap_ends=True, segments=8, radius1=0.42 * sc, radius2=0.18 * sc, depth=5.6 * sc, matrix=m_tr)
            tvset = set(res_t["verts"])
            for f in tbm.faces:
                if all(v in tvset for v in f.verts):
                    f.material_index = 1

            # 5 organic 3D-noise-displaced billowing canopy lobes per ancient forest tree (material index 0)
            lobe_offs = [
                (0.0, 0.0, 6.2, (2.6, 2.5, 2.0)),
                (-1.4, -0.8, 5.2, (2.0, 1.9, 1.5)),
                (+1.5, -0.6, 5.4, (2.1, 1.8, 1.6)),
                (-0.4, +1.4, 5.5, (2.0, 2.0, 1.5)),
                (+0.6, +0.3, 7.6, (1.8, 1.8, 1.6)),
            ]
            for li, (ox, oy, oz, rads) in enumerate(lobe_offs):
                res_c = bmesh.ops.create_icosphere(tbm, subdivisions=2, radius=1.0)
                cverts = res_c["verts"]
                cvset = set(cverts)
                pts_c = np.array([[v.co.x, v.co.y, v.co.z] for v in cverts], dtype=np.float64)
                disp = rc.eval_fbm_3d(pts_c * 1.8 + (ti * 7 + li * 3), seed=901 + ti * 13 + li, scale=1.1, octaves=2)
                center = Vector((tx + lean_x + ox * sc, ty + lean_y + oy * sc, tz + oz * sc))
                for v, dval in zip(cverts, disp):
                    s = 1.0 + float(dval) * 0.34
                    v.co = center + Vector((v.co.x * rads[0] * sc * s, v.co.y * rads[1] * sc * s, v.co.z * rads[2] * sc * s))
                for f in tbm.faces:
                    if all(v in cvset for v in f.verts):
                        f.material_index = 0

        bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
        tmesh = bpy.data.meshes.new("ArdenForestTrees")
        tbm.to_mesh(tmesh)
        tbm.free()
        tmesh.materials.append(foliage_mat)
        tmesh.materials.append(trunk_mat)
        tmesh.shade_smooth()
        tobj = bpy.data.objects.new("ArdenForestTrees", tmesh)
        collection.objects.link(tobj)
        objs.append(tobj)

    return objs


# ---------------------------------------------------------------------------
# Site 1: Kharis Sunken Sun-Vault (Hero Exterior + Full Navigable Vault!)
# ---------------------------------------------------------------------------
def _compose_kharis_sun_vault(
    col: bpy.types.Collection,
    cache: RuinsComponentCache,
    biome: str = "kharis",
) -> list[dict[str, Any]]:
    placed: list[dict[str, Any]] = []

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior, label=tag or None)
        placed.append({"comp": comp, "loc": list(loc), "rot": list(rot), "tris": cache.tris[comp]})

    # =========================================================================
    # A. COLOSSAL FORERUNNER / DUNE HALF-BURIED MEGASTRUCTURE RINGS & MONOLITHS
    # =========================================================================
    # Colossal 30m shattered Precursor orbital ring erupting out of the left desert dunes, arching cleanly clear of the portal!
    P("rn_broken_ring_arch", (-21.8, +4.8, -1.8), rot=(0.0, 0.0, -22.0), scale=(2.55, 2.10, 2.55), interior=False, tag="HeroMegaRingL")
    # Opposing 27m half-buried ring fragment erupting on the right flank!
    P("rn_broken_ring_arch", (+21.8, +11.5, -2.2), rot=(6.0, -8.0, 154.0), scale=(2.35, 1.95, 2.35), interior=False, tag="HeroMegaRingR")
    # Distant 46m horizon titan ring silhouette rising behind the rear canyon mesa for staggering sci-fi scale!
    P("rn_broken_ring_arch", (-6.0, +46.0, +2.5), rot=(8.0, -6.0, -14.0), scale=(3.80, 2.60, 3.80), interior=False, tag="HorizonTitanRing")

    # Monumental 8m Weathered Ceremonial Causeway Stair (Y = -12..-4, climbing Z = 0.0 -> +1.8m!)
    P("rn_causeway_stair_8m", (0.0, -8.0, 0.0), interior=False, tag="CeremonialCauseway")
    # Dramatic Broken Flying Arch Rib spanning 8.0m overhead across the causeway approach!
    P("rn_arch_rib_broken_8m", (0.0, -9.2, 0.0), interior=False, tag="CausewayBrokenArch")

    # Towering Angled Forerunner Sentinel Obelisk Spires (20m-23m tall!) framing the temple in dramatic symmetry!
    P("rn_obelisk_spire_tall", (-8.8, -10.8, 0.0), rot=(0.0, +9.0, 12.0), scale=(1.22, 1.22, 1.42), interior=False, tag="ObeliskWest")
    P("rn_obelisk_spire_tall", (+8.8, -10.8, 0.0), rot=(0.0, -9.0, -14.0), scale=(1.22, 1.22, 1.42), interior=False, tag="ObeliskEast")
    # Outer colossal sentinel monoliths rising 23m on the upper temple flanks (cleanly spaced from mega-rings!)
    P("rn_obelisk_spire_tall", (-15.2, -2.5, 0.2), rot=(4.0, +12.0, 22.0), scale=(1.35, 1.35, 1.55), interior=False, tag="OuterSentinelW")
    P("rn_obelisk_spire_tall", (+15.2, -2.5, 0.2), rot=(4.0, -12.0, -22.0), scale=(1.35, 1.35, 1.55), interior=False, tag="OuterSentinelE")

    # Upper Sanctuary Forecourt Terraces at Z = +1.80m (flush with top of Causeway Stair!)
    P("rn_plinth_terrace_8m", (0.0, 0.0, 1.80), interior=False, tag="TerraceCenter")
    P("rn_plinth_terrace_8m", (-8.0, 0.0, 1.80), interior=False, tag="TerraceWest")
    P("rn_plinth_terrace_8m", (+8.0, 0.0, 1.80), interior=False, tag="TerraceEast")

    # TOWERING 8m TRAPEZOIDAL PRECURSOR SANCTUARY PORTAL at (0.0, +2.0, +1.80)
    # Crowned overhead by a colossal 12m cantilevered broken megastructure arch rib!
    P("rn_monolith_portal_8m", (0.0, 2.0, 1.80), interior=False, tag="SanctuaryPortal")
    P("rn_arch_rib_broken_8m", (0.0, 2.4, 1.80), rot=(0.0, 0.0, 180.0), scale=(1.68, 1.40, 1.68), interior=False, tag="PortalCrownArch")

    # 2-Tier Monumental Cyclopean & Breached Sanctuary Bastion Walls extending West & East from the Portal!
    P("rn_wall_cyclopean_4m", (-6.0, 2.0, 1.80), interior=False)
    P("rn_wall_breached_4m", (-6.0, 2.0, 5.40), interior=False)
    P("rn_wall_breached_4m", (-10.0, 2.0, 1.80), interior=False)
    P("rn_wall_cyclopean_4m", (+6.0, 2.0, 1.80), interior=False)
    P("rn_wall_breached_4m", (+6.0, 2.0, 5.40), rot=(0, 0, 180), interior=False)
    P("rn_wall_breached_4m", (+10.0, 2.0, 1.80), interior=False)
    # Return flank walls framing the elevated sanctuary precinct
    P("rn_wall_breached_4m", (-11.6, -2.0, 1.80), rot=(0, 0, 90), interior=False)
    P("rn_wall_cyclopean_4m", (+11.6, -2.0, 1.80), rot=(0, 0, -90), interior=False)

    # Fluted Megalithic Colonnade Pillars lining the upper terrace + broken colonnade rhythm!
    P("rn_colonnade_pillar_4m", (-5.6, -2.8, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (-9.4, -2.8, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (+5.6, -2.8, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (+9.4, -2.8, 1.80), interior=False)
    # Second broken flying arch rib spanning diagonally over the East terrace ruin!
    P("rn_arch_rib_broken_8m", (+8.2, -1.8, 1.80), rot=(0, 0, 18.0), interior=False)

    # Ruined Fallen Pillars, Rubble Mounds, Carved Steles & Ritual Basins around exterior!
    P("rn_fallen_pillar_chunk", (+5.8, -6.2, 0.0), rot=(0, 0, -34.0), interior=False)
    P("rn_fallen_pillar_chunk", (-7.4, -0.4, 1.80), rot=(0, 0, 26.0), interior=False)
    P("rn_rubble_mound_4m", (-6.2, -6.5, 0.0), rot=(0, 0, 18.0), interior=False)
    P("rn_rubble_mound_4m", (+9.2, -7.8, 0.0), rot=(0, 0, -42.0), interior=False)
    P("rn_rubble_mound_4m", (-9.5, +4.8, 1.80), rot=(0, 0, 75.0), interior=False)
    P("rn_carved_stele_slab", (+5.2, -12.4, 0.0), rot=(0, 0, -24.0), interior=False, tag="SteleScanned")
    P("rn_carved_stele_slab", (-5.4, -1.2, 1.80), rot=(0, 0, 16.0), interior=False)
    P("rn_stone_basin_channel", (+6.4, +0.2, 1.80), rot=(0, 0, 90.0), interior=False)
    P("rn_int_braziers_pylon", (-3.8, -0.6, 1.80), interior=False)
    P("rn_int_braziers_pylon", (+3.8, -0.6, 1.80), interior=False)

    # =========================================================================
    # B. HUMAN ARCHAEOLOGICAL EXPEDITION SURVEY CAMP (SCALE & STORYTELLING!)
    # =========================================================================
    # Modern survey canopy tent on West side of desert approach forecourt (Z = 0.0)
    P("rn_expedition_tent_frame", (-7.6, -17.2, 0.0), rot=(0, 0, -22.0), interior=False, tag="ExpCampTent")
    P("rn_expedition_crate_gear", (-4.6, -15.4, 0.0), rot=(0, 0, 14.0), interior=False)
    P("rn_expedition_crate_gear", (+6.2, -16.2, 0.0), rot=(0, 0, -35.0), interior=False)
    # Archaeological Laser-LIDAR Scanner Tripod right on the approach aimed at the Carved Stele & Portal!
    P("rn_expedition_scanner_tripod", (+2.1, -13.6, 0.0), rot=(0, 0, -18.0), interior=False, tag="ExpLidarCauseway")
    # Crisp white portable expedition floodlights illuminating the causeway & ancient carvings!
    P("rn_expedition_floodlight", (-3.6, -13.4, 0.0), rot=(0, 0, -24.0), interior=False, tag="ExpFloodL")
    P("rn_expedition_floodlight", (+4.8, -14.8, 0.0), rot=(0, 0, 18.0), interior=False, tag="ExpFloodR")
    P("rn_expedition_floodlight", (-2.6, -2.4, 1.80), rot=(0, 0, -28.0), interior=False, tag="ExpFloodTerrace")

    # =========================================================================
    # C. 100% MODULAR NAVIGABLE SUBTERRANEAN TEMPLE & RELIC VAULT INTERIOR!
    #    Path: Portal (Y=2, Z=1.8) -> Upper Vestibule (Y=4, Z=1.8) ->
    #          Sunken Stair (Y=8, Z=1.8 -> -1.8) -> Sunlit Breached Corridor (Y=10..22, Z=-1.8) ->
    #          Trapezoidal Portal (Y=22) -> Grand 12m x 12m x 7.2m Relic Sanctum (Y=22..34, Z=-1.8)
    # =========================================================================

    # 1. Upper Entry Vestibule directly behind Sanctuary Portal (Y = 4.0, Z = +1.8m)
    P("rn_int_floor_glyph_4m", (0.0, 4.0, 1.80), interior=True)
    P("rn_int_corridor_wall_4m", (-2.0, 4.0, 1.80), rot=(0, 0, 90), interior=True)
    P("rn_int_corridor_wall_4m", (+2.0, 4.0, 1.80), rot=(0, 0, -90), interior=True)
    P("rn_int_vault_ceiling_4m", (0.0, 4.0, 1.80), interior=True)

    # 2. Sunken Carved Stone Stairwell descending 3.6m (Y = 8.0, Z = +1.8m down to -1.8m!)
    P("rn_int_sunken_stair_4m", (0.0, 8.0, -1.80), interior=True, tag="VaultSunkenStair")
    for sx, yaw in ((-2.0, 90), (+2.0, -90)):
        P("rn_int_corridor_wall_4m", (sx, 8.0, -1.80), rot=(0, 0, yaw), interior=True)
        P("rn_int_corridor_wall_4m", (sx, 8.0, +1.80), rot=(0, 0, yaw), interior=True)
    P("rn_int_vault_ceiling_4m", (0.0, 8.0, +1.80), interior=True)
    # Upper wall bulkhead closing stairwell head at Y = 10.0, Z = +1.8m so zero sky leak at stair end!
    P("rn_int_corridor_wall_4m", (0.0, 10.0, +1.80), interior=True)

    # 3. Navigable Carved Vault Corridor (3 full bays: Y = 12, 16, 20; 3.64m clear width; Z = -1.8m!)
    for iy, cy in enumerate((12.0, 16.0, 20.0)):
        P("rn_int_floor_glyph_4m", (0.0, cy, -1.80), interior=True)
        P("rn_int_corridor_wall_4m", (-2.0, cy, -1.80), rot=(0, 0, 90), interior=True)
        P("rn_int_corridor_wall_4m", (+2.0, cy, -1.80), rot=(0, 0, -90), interior=True)
        if iy == 1:
            # MIDDLE BAY (Y = 16.0): BREACHED VAULTED CEILING letting golden sunlight pour in!
            P("rn_int_vault_breach_4m", (0.0, cy, -1.80), interior=True, tag="CorridorSunBreach")
        else:
            P("rn_int_vault_ceiling_4m", (0.0, cy, -1.80), interior=True)

    # Storytelling props inside the Sunlit Breached Corridor (leaving >= 2.6m clear central aisle!)
    P("rn_rubble_mound_4m", (-1.18, 16.3, -1.80), rot=(0, 0, 32.0), scale=(0.46, 0.46, 0.50), interior=True, tag="CorridorBreachRubble")
    P("rn_int_braziers_pylon", (+1.32, 13.4, -1.80), interior=True)
    P("rn_int_braziers_pylon", (-1.32, 19.2, -1.80), interior=True)
    P("rn_relic_relay_node", (+1.30, 19.6, -1.80), rot=(0, 0, -35.0), interior=True)
    # Expedition survey gear set up right inside the sunlit vault corridor!
    P("rn_expedition_floodlight", (-1.34, 14.0, -1.80), rot=(0, 0, -52.0), interior=True, tag="CorridorFloodlight")
    P("rn_expedition_crate_gear", (+1.18, 16.8, -1.80), rot=(0, 0, 165.0), scale=(0.75, 0.75, 0.75), interior=True)
    P("rn_expedition_scanner_tripod", (+1.05, 14.8, -1.80), rot=(0, 0, 32.0), interior=True)

    # 4. Iconic Stepped Trapezoidal Interior Portal (Y = 22.0, Z = -1.8m; 2.40m x 3.05m clear!)
    P("rn_int_doorway_trap_4m", (0.0, 22.0, -1.80), interior=True, tag="SanctumTrapDoorway")

    # 5. GRAND 12m x 12m x 7.2m DOUBLE-HEIGHT OCTAGONAL RELIC SANCTUM CHAMBER!
    #    Span: X in [-6, +6], Y in [22, 34], Floor Z = -1.80m, Ceiling Z = +5.40m (2 x 3.6m tall!)
    for gx in (-4.0, 0.0, +4.0):
        for gy in (24.0, 28.0, 32.0):
            P("rn_int_floor_glyph_4m", (gx, gy, -1.80), interior=True)
            # Double-height vaulted ceiling at Z = +1.80m (underside headroom = 6.95..7.4m above floor!)
            if gx == 0.0 and gy == 28.0:
                # Subtle fractured skylight directly above the floating star-core astrolabe rings!
                P("rn_int_vault_breach_4m", (gx, gy, +1.80), interior=True, tag="SanctumSkylightBreach")
            else:
                P("rn_int_vault_ceiling_4m", (gx, gy, +1.80), interior=True)

    # Double-height carved sanctuary perimeter walls around all 4 sides of the 12m x 12m Sanctum!
    for z_tier in (-1.80, +1.80):
        # West (X = -6.0) & East (X = +6.0) walls
        for gy in (24.0, 28.0, 32.0):
            P("rn_int_corridor_wall_4m", (-6.0, gy, z_tier), rot=(0, 0, 90), interior=True)
            P("rn_int_corridor_wall_4m", (+6.0, gy, z_tier), rot=(0, 0, -90), interior=True)
        # North apse wall (Y = 34.0)
        for gx in (-4.0, 0.0, +4.0):
            P("rn_int_corridor_wall_4m", (gx, 34.0, z_tier), interior=True)
        # South entry wall (Y = 22.0): leave center (0, 22, -1.8) open for Trapezoidal Doorway!
        for gx in (-4.0, +4.0):
            P("rn_int_corridor_wall_4m", (gx, 22.0, z_tier), interior=True)
        if z_tier > 0.0:
            P("rn_int_corridor_wall_4m", (0.0, 22.0, z_tier), interior=True)

    # 4 INTERLOCKING 8.0m x 7.2m SWEEPING MEGALITHIC SANCTUM ARCH RIBS framing the Relic Vault!
    P("rn_int_sanctum_rib_8m", (0.0, 24.45, -1.80), rot=(0, 0, 0), interior=True, tag="SanctumRibS")
    P("rn_int_sanctum_rib_8m", (0.0, 31.55, -1.80), rot=(0, 0, 0), interior=True, tag="SanctumRibN")
    P("rn_int_sanctum_rib_8m", (-3.55, 28.0, -1.80), rot=(0, 0, 90), interior=True, tag="SanctumRibW")
    P("rn_int_sanctum_rib_8m", (+3.55, 28.0, -1.80), rot=(0, 0, 90), interior=True, tag="SanctumRibE")

    # HERO CENTRAL RELIC ARTIFACT DAIS dead-center under the 7.2m cathedral vault!
    P("rn_int_artifact_dais", (0.0, 28.0, -1.80), interior=True, tag="HeroArtifactDais")

    # Carved Relic Alcoves, Sealed Stasis Sarcophagi, Relay Nodes, Coolant Basins & Braziers!
    P("rn_int_sarcophagus_plinth", (-4.85, 28.0, -1.80), rot=(0, 0, 0), interior=True)
    P("rn_int_sarcophagus_plinth", (+4.85, 28.0, -1.80), rot=(0, 0, 0), interior=True)
    P("rn_carved_stele_slab", (0.0, 32.95, -1.80), rot=(0, 0, 0), interior=True)
    P("rn_relic_relay_node", (-2.6, 32.4, -1.80), rot=(0, 0, -25.0), interior=True)
    P("rn_relic_relay_node", (+2.6, 32.4, -1.80), rot=(0, 0, +25.0), interior=True)
    P("rn_relic_relay_node", (-4.6, 24.4, -1.80), rot=(0, 0, -55.0), interior=True)
    P("rn_relic_relay_node", (+4.6, 24.4, -1.80), rot=(0, 0, +55.0), interior=True)
    P("rn_stone_basin_channel", (-4.7, 31.4, -1.80), rot=(0, 0, 0), interior=True)
    P("rn_stone_basin_channel", (+4.7, 31.4, -1.80), rot=(0, 0, 0), interior=True)

    # 4 Warm Amber Sanctuary Brazier Pylons illuminating the octagonal nave piers!
    for bx, by in ((-2.65, 25.15), (+2.65, 25.15), (-2.65, 30.85), (+2.65, 30.85)):
        P("rn_int_braziers_pylon", (bx, by, -1.80), interior=True)

    # Subtle modern human survey scanner + floodlight at Sanctum entrance for scale contrast!
    P("rn_expedition_scanner_tripod", (-2.1, 23.4, -1.80), rot=(0, 0, -30.0), interior=True)
    P("rn_expedition_crate_gear", (+2.6, 23.2, -1.80), rot=(0, 0, 22.0), scale=(0.82, 0.82, 0.82), interior=True)

    return placed


# ---------------------------------------------------------------------------
# Site 2: Arden Moss-Bound Forest Sanctuary (Temperate Overgrown, Wealth 0.10)
# ---------------------------------------------------------------------------
def _compose_arden_moss_sanctuary(
    col: bpy.types.Collection,
    cache: RuinsComponentCache,
) -> list[dict[str, Any]]:
    placed: list[dict[str, Any]] = []
    biome = "arden"

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior, label=tag or None)
        placed.append({"comp": comp, "loc": list(loc), "rot": list(rot), "tris": cache.tris[comp]})

    # Overgrown hillside megastructure sanctuary courtyard (colossal mossy Forerunner rings & leaning spires!)
    P("rn_broken_ring_arch", (-14.5, +4.0, -1.2), rot=(0, 0, -24.0), scale=(2.35, 1.95, 2.35), interior=False)
    P("rn_broken_ring_arch", (+18.0, +14.0, -1.8), rot=(8, -6, 152.0), scale=(2.20, 1.85, 2.20), interior=False)
    P("rn_causeway_stair_8m", (0.0, -8.0, 0.0), interior=False)
    P("rn_arch_rib_broken_8m", (0.0, -8.8, 0.0), interior=False)
    P("rn_plinth_terrace_8m", (0.0, 0.0, 1.80), interior=False)
    P("rn_plinth_terrace_8m", (-8.0, 0.0, 1.80), interior=False)
    P("rn_plinth_terrace_8m", (+8.0, 0.0, 1.80), interior=False)
    P("rn_monolith_portal_8m", (0.0, 2.0, 1.80), interior=False)
    P("rn_arch_rib_broken_8m", (0.0, 2.6, 1.80), rot=(0, 0, 180.0), scale=(1.58, 1.32, 1.58), interior=False)

    # Sanctuary chamber glimpse directly behind the open mossy portal!
    P("rn_int_floor_glyph_4m", (0.0, 5.2, 1.80), interior=True)
    P("rn_int_corridor_wall_4m", (-2.0, 5.2, 1.80), rot=(0, 0, 90), interior=True)
    P("rn_int_corridor_wall_4m", (+2.0, 5.2, 1.80), rot=(0, 0, -90), interior=True)
    P("rn_int_corridor_wall_4m", (0.0, 7.2, 1.80), interior=True)
    P("rn_int_vault_breach_4m", (0.0, 5.2, 1.80), interior=True)
    P("rn_relic_relay_node", (0.0, 5.6, 1.80), interior=True)

    # Moss-draped towering angled obelisks, 2-tier broken bastion walls, colonnade & fallen ruins
    P("rn_obelisk_spire_tall", (-8.6, -10.2, 0.0), rot=(0, +9.0, 18.0), scale=(1.22, 1.22, 1.40), interior=False)
    P("rn_obelisk_spire_tall", (+8.6, -9.8, 0.0), rot=(0, -9.0, -22.0), scale=(1.22, 1.22, 1.40), interior=False)
    P("rn_wall_cyclopean_4m", (-6.0, 2.0, 1.80), interior=False)
    P("rn_wall_breached_4m", (-6.0, 2.0, 5.40), interior=False)
    P("rn_wall_cyclopean_4m", (+6.0, 2.0, 1.80), interior=False)
    P("rn_wall_breached_4m", (+6.0, 2.0, 5.40), rot=(0, 0, 180), interior=False)
    P("rn_wall_breached_4m", (+10.0, 2.0, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (-5.5, -2.5, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (+5.5, -2.5, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (+9.5, -2.5, 1.80), interior=False)
    P("rn_fallen_pillar_chunk", (-7.6, -2.2, 1.80), rot=(0, 0, 38.0), interior=False)
    P("rn_fallen_pillar_chunk", (+5.8, -6.8, 0.0), rot=(0, 0, -48.0), interior=False)
    P("rn_rubble_mound_4m", (-6.4, -6.6, 0.0), rot=(0, 0, 24.0), interior=False)
    P("rn_rubble_mound_4m", (+9.2, -1.2, 1.80), rot=(0, 0, -30.0), interior=False)
    P("rn_carved_stele_slab", (+4.8, -11.8, 0.0), rot=(0, 0, -28.0), interior=False)
    P("rn_stone_basin_channel", (-4.4, -0.4, 1.80), rot=(0, 0, 0), interior=False)
    P("rn_int_braziers_pylon", (-3.4, -0.8, 1.80), interior=False)
    P("rn_int_braziers_pylon", (+3.4, -0.8, 1.80), interior=False)

    # Warm floodlit archaeological expedition camp in the misty mossy clearing!
    P("rn_expedition_tent_frame", (-7.2, -16.4, 0.0), rot=(0, 0, -26.0), interior=False)
    P("rn_expedition_floodlight", (-3.8, -12.6, 0.0), rot=(0, 0, -20.0), interior=False)
    P("rn_expedition_floodlight", (+4.2, -13.5, 0.0), rot=(0, 0, 22.0), interior=False)
    P("rn_expedition_scanner_tripod", (+2.2, -12.4, 0.0), rot=(0, 0, -24.0), interior=False)
    P("rn_expedition_crate_gear", (-4.2, -14.8, 0.0), rot=(0, 0, 12.0), interior=False)

    return placed


# ---------------------------------------------------------------------------
# Site 3: Vesper Glacial Buried Monolith (Arctic Snow/Ice, Wealth 0.15)
# ---------------------------------------------------------------------------
def _compose_vesper_glacial_monolith(
    col: bpy.types.Collection,
    cache: RuinsComponentCache,
) -> list[dict[str, Any]]:
    placed: list[dict[str, Any]] = []
    biome = "vesper"

    def P(comp: str, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interior: bool | None = None, tag: str = "") -> None:
        cache.place(col, comp, loc, rot_deg=rot, scale=scale, biome=biome, interior=interior, label=tag or None)
        placed.append({"comp": comp, "loc": list(loc), "rot": list(rot), "tris": cache.tris[comp]})

    # Snow-entombed dark basalt/obsidian precursor megastructure complex (colossal glacial rings & leaning spires!)
    P("rn_broken_ring_arch", (+14.2, +3.5, -1.4), rot=(0, 0, 152.0), scale=(2.45, 2.05, 2.45), interior=False)
    P("rn_broken_ring_arch", (-18.5, +12.0, -2.0), rot=(6.0, 0.0, -32.0), scale=(2.25, 1.90, 2.25), interior=False)

    P("rn_causeway_stair_8m", (0.0, -8.0, 0.0), interior=False)
    P("rn_plinth_terrace_8m", (0.0, 0.0, 1.80), interior=False)
    P("rn_plinth_terrace_8m", (-8.0, 0.0, 1.80), interior=False)
    P("rn_plinth_terrace_8m", (+8.0, 0.0, 1.80), interior=False)
    P("rn_monolith_portal_8m", (0.0, 2.0, 1.80), interior=False)
    P("rn_arch_rib_broken_8m", (0.0, 2.6, 1.80), rot=(0, 0, 0.0), scale=(1.58, 1.32, 1.58), interior=False)

    # Ice-cyan relic vault chamber glowing right behind the dark basalt portal!
    P("rn_int_floor_glyph_4m", (0.0, 5.2, 1.80), interior=True)
    P("rn_int_sanctum_rib_8m", (0.0, 5.2, 1.80), interior=True)
    P("rn_int_artifact_dais", (0.0, 5.8, 1.80), scale=(0.76, 0.76, 0.76), interior=True)

    # Twin towering angled frost-encrusted obelisks + fractured arch + 2-tier jagged basalt walls
    P("rn_obelisk_spire_tall", (-8.4, -10.5, 0.0), rot=(0, +10.0, 10.0), scale=(1.22, 1.22, 1.42), interior=False)
    P("rn_obelisk_spire_tall", (+8.4, -10.5, 0.0), rot=(0, -10.0, -10.0), scale=(1.22, 1.22, 1.42), interior=False)
    P("rn_arch_rib_broken_8m", (0.0, -9.0, 0.0), rot=(0, 0, 180.0), interior=False)
    P("rn_wall_cyclopean_4m", (-6.0, 2.0, 1.80), interior=False)
    P("rn_wall_breached_4m", (-6.0, 2.0, 5.40), interior=False)
    P("rn_wall_breached_4m", (-10.0, 2.0, 1.80), interior=False)
    P("rn_wall_cyclopean_4m", (+6.0, 2.0, 1.80), interior=False)
    P("rn_wall_breached_4m", (+6.0, 2.0, 5.40), rot=(0, 0, 180), interior=False)
    P("rn_colonnade_pillar_4m", (-5.8, -2.6, 1.80), interior=False)
    P("rn_colonnade_pillar_4m", (+5.8, -2.6, 1.80), interior=False)
    P("rn_fallen_pillar_chunk", (-6.5, -6.5, 0.0), rot=(0, 0, 32.0), interior=False)
    P("rn_rubble_mound_4m", (+6.4, -6.2, 0.0), rot=(0, 0, -28.0), interior=False)
    P("rn_carved_stele_slab", (-4.8, -11.8, 0.0), rot=(0, 0, 24.0), interior=False)
    P("rn_relic_relay_node", (-3.8, -1.2, 1.80), interior=False)
    P("rn_relic_relay_node", (+3.8, -1.2, 1.80), interior=False)
    P("rn_int_braziers_pylon", (-3.4, -11.0, 0.0), interior=False)
    P("rn_int_braziers_pylon", (+3.4, -11.0, 0.0), interior=False)

    # High-vis orange arctic archaeological camp contrasting starkly against snow & dark basalt!
    P("rn_expedition_tent_frame", (+7.2, -16.4, 0.0), rot=(0, 0, 24.0), interior=False)
    P("rn_expedition_floodlight", (+3.8, -12.6, 0.0), rot=(0, 0, 18.0), interior=False)
    P("rn_expedition_floodlight", (-4.0, -13.2, 0.0), rot=(0, 0, -20.0), interior=False)
    P("rn_expedition_scanner_tripod", (-2.2, -12.8, 0.0), rot=(0, 0, 20.0), interior=False)
    P("rn_expedition_crate_gear", (+4.4, -14.8, 0.0), rot=(0, 0, -16.0), interior=False)

    return placed


def compose_ruins_site(
    scene: bpy.types.Scene,
    site: str,
    cache: RuinsComponentCache,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes one of the 3 planetary ruin sites into a dedicated Blender collection."""
    col = bpy.data.collections.new(f"RuinsSite_{site}")
    scene.collection.children.link(col)

    if site == "kharis_sun_vault":
        biome = "kharis"
        build_ruins_terrain(col, biome=biome, carve_subterranean_vault=True)
        placed = _compose_kharis_sun_vault(col, cache, biome=biome)
    elif site == "arden_moss_sanctuary":
        biome = "arden"
        build_ruins_terrain(col, biome=biome, carve_subterranean_vault=False)
        placed = _compose_arden_moss_sanctuary(col, cache)
    elif site == "vesper_glacial_monolith":
        biome = "vesper"
        build_ruins_terrain(col, biome=biome, carve_subterranean_vault=False)
        placed = _compose_vesper_glacial_monolith(col, cache)
    else:
        raise ValueError(f"Unknown ruins site '{site}'")

    summary = {
        "site": site,
        "biome": biome,
        "instances": len(placed),
        "unique_parts": len({p["comp"] for p in placed}),
        "instanced_tris": int(sum(p["tris"] for p in placed)),
    }
    return col, summary
