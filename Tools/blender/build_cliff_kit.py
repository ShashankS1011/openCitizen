"""Procedural AAA Geological Cliff & Rocky Outcrop Formation Kit builder for headless Blender 5.2.1+.

Generates 10 sharp, angular, fractured alpine granite formations inspired by Star Citizen Nyx I:
  - 3 Monumental Mountain Buttress Walls: megacliff_wall_a, b, c
  - 2 Alpine Peak Spires / Horn Buttresses: megacliff_spire_a, b
  - 3 Jagged Valley Ridge-Crest Outcrop Spines: ridgecrest_spine_a, b, c
  - 2 Coastal / Lake Sea-Cliff Ledges: shorecliff_ledge_a, b

Usage:
    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_cliff_kit.py
    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/build_cliff_kit.py -- \
        --out-dir SourceAssets/generated/cliffs \
        --preview /path/to/blender_cliff_kit_preview.jpg

Conventions:
  - Units: meters, +Z up (glTF exporter converts to Y-up per glTF 2.0 spec; UE imports back to Z-up).
  - Outward cliff face: +Y is the primary sculpted outward-facing cliff face on megacliff_* and
    shorecliff_*; -Y is a deep tapered mountain/shore anchor root.
  - Origin: bottom-center at Z = 0 (ground embed plane), with deep root skirt extending down to
    -14 m (megacliff_*) or -5 m (ridgecrest_*, shorecliff_*) so meshes never float on steep slopes.
  - Material: single material slot named "cliff_rock".
  - UVs: real-world box/triplanar projection at 1 UV unit = 4.0 meters.
  - Normals: clean outward-facing normals, sharp faceted rock shading (~40 deg crease + weighted normals).
"""

import argparse
import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEFAULT_OUT_DIR = os.path.join(REPO_ROOT, "SourceAssets", "generated", "cliffs")
MATERIAL_NAME = "cliff_rock"
UV_METERS_PER_UNIT = 4.0
SHARP_ANGLE_DEG = 40.0


# --------------------------------------------------------------------------------------------------
# Low-level geometric & math utilities
# --------------------------------------------------------------------------------------------------

def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep_np(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def get_cliff_material():
    mat = bpy.data.materials.get(MATERIAL_NAME)
    if mat is None:
        mat = bpy.data.materials.new(MATERIAL_NAME)
        if not mat.node_tree:
            mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            # Realistic warm-grey Nyx I alpine granite (linear RGB)
            bsdf.inputs["Base Color"].default_value = (0.24, 0.22, 0.19, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.88
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.30
        mat.diffuse_color = (0.42, 0.39, 0.35, 1.0)
    return mat


def bisect_clean(bm, plane_co, plane_no):
    """Slices a bmesh solid with a planar cleavage cut, discarding the +normal side and capping."""
    plane_no = Vector(plane_no)
    if plane_no.length < 1e-6:
        return
    plane_no.normalize()
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    if not geom:
        return
    try:
        bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            dist=1e-4,
            plane_co=Vector(plane_co),
            plane_no=plane_no,
            use_snap_center=False,
            clear_outer=True,
            clear_inner=False,
        )
        boundary_edges = [e for e in bm.edges if e.is_boundary]
        if boundary_edges:
            bmesh.ops.contextual_create(bm, geom=boundary_edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    except Exception:
        pass


def append_bmesh(dst_bm, src_bm):
    """Copies all geometry from src_bm into dst_bm."""
    src_bm.verts.ensure_lookup_table()
    vert_map = {}
    for v in src_bm.verts:
        vert_map[v.index] = dst_bm.verts.new(v.co)
    for f in src_bm.faces:
        try:
            verts = [vert_map[v.index] for v in f.verts]
            if len(set(verts)) >= 3:
                dst_bm.faces.new(verts)
        except ValueError:
            pass


def make_cleaved_monolith(
    center_xy,
    width_x,
    depth_y,
    top_z,
    root_z,
    rng,
    lean_xy=(0.0, 0.0),
    yaw_deg=0.0,
    sides=8,
    taper_top=(0.44, 0.38),
    apron_flare=1.34,
    front_batter=0.14,
    crown_cuts=3,
    face_cuts=4,
    shoulder_cuts=2,
    ledge_steps=1,
    ridge_axis="x",
    back_taper_y=0.0,
    slab_dip_planes=False,
):
    """Creates a solid, muscular, planar-cleaved granite monolith / buttress / tilted slab.

    Uses broad flared bases and explicit planar cleavage slicing (`bisect_plane`) so every
    sub-mass has monumental geological weight and razor-sharp faceted granite planes.
    """
    bm = bmesh.new()
    total_h = top_z - root_z
    n_rings = 8

    # Irregular angular rock footprint (asymmetric polygon, never a cylinder)
    base_angles = []
    for i in range(sides):
        a = (2.0 * math.pi * i) / sides + rng.uniform(-0.18, 0.18) * (2.0 * math.pi / sides)
        base_angles.append(a)
    base_angles.sort()

    corner_rx = [rng.uniform(0.84, 1.16) for _ in range(sides)]
    corner_ry = [rng.uniform(0.84, 1.16) for _ in range(sides)]
    step_heights = sorted(rng.uniform(0.30, 0.76) for _ in range(ledge_steps))

    rings = []
    for r_idx in range(n_rings):
        t = r_idx / (n_rings - 1)
        z = root_z + t * total_h
        t_above = clamp(z / max(top_z, 1.0), 0.0, 1.0)

        if z <= 0.0:
            # Flared root skirt below ground so steep 25-68 deg slopes never expose an undercut
            sub_t = clamp((z - root_z) / max(-root_z, 1.0), 0.0, 1.0)
            sx = apron_flare + (1.06 - apron_flare) * sub_t
            sy = apron_flare + (1.06 - apron_flare) * sub_t
        else:
            # Muscular rock taper: broad lower shoulder, crisp tapering upper crag
            sx = 1.06 - (1.06 - taper_top[0]) * (t_above ** 1.15)
            sy = 1.06 - (1.06 - taper_top[1]) * (t_above ** 1.10)

        # Recessed stepped rocky ledges along height
        step_pull = 0.0
        for sh in step_heights:
            if t_above > sh:
                step_pull += 0.11
        sx *= max(0.32, 1.0 - step_pull * 0.6)
        sy *= max(0.32, 1.0 - step_pull)

        lean_factor = max(0.0, (z - root_z * 0.30) / max(total_h, 1.0))
        off_x = lean_xy[0] * top_z * lean_factor
        off_y = lean_xy[1] * top_z * lean_factor

        ring_verts = []
        for i, ang in enumerate(base_angles):
            ca = math.cos(ang)
            sa = math.sin(ang)
            px = ca * (width_x * 0.5) * sx * corner_rx[i]
            py = sa * (depth_y * 0.5) * sy * corner_ry[i]

            # Subtle natural mountain batter on +Y face (broader base than top)
            if sa > 0.0 and z >= 0.0:
                py += sa * depth_y * 0.5 * front_batter * (1.0 - t_above)
            elif sa < 0.0 and back_taper_y > 0.0 and z > 0.0:
                py *= max(0.28, 1.0 - back_taper_y * t_above)

            if r_idx == n_rings - 1:
                if ridge_axis == "x":
                    py *= 0.45
                elif ridge_axis == "y":
                    px *= 0.48
                else:
                    px *= 0.55
                    py *= 0.55
                z_jit = rng.uniform(-0.05, 0.07) * top_z
            elif r_idx == 0:
                z_jit = 0.0
            else:
                z_jit = rng.uniform(-0.015, 0.015) * total_h

            ring_verts.append(bm.verts.new(Vector((px + off_x, py + off_y, z + z_jit))))
        rings.append(ring_verts)

    for r_idx in range(n_rings - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # ------------------------------------------------------------------
    # Explicit Geological Planar Cleavage Slicing (bisect_plane)
    # ------------------------------------------------------------------
    top_center = Vector((lean_xy[0] * top_z * 0.85, lean_xy[1] * top_z * 0.85, top_z))
    mid_center = Vector((lean_xy[0] * top_z * 0.45, lean_xy[1] * top_z * 0.45, top_z * 0.48))

    # Optional parallel tilted granite slab faces (produces Image 1's broad sheared tilted slabs!)
    if slab_dip_planes:
        dip_axis = Vector((lean_xy[0], lean_xy[1], 1.0)).normalized()
        # Two broad sheared cleavage faces aligned with the fin's dip plane
        side_n = Vector((1.0, 0.0, -lean_xy[0])).normalized()
        half_t = width_x * rng.uniform(0.36, 0.44)
        bisect_clean(bm, mid_center + side_n * half_t, side_n)
        bisect_clean(bm, mid_center - side_n * half_t, -side_n)
        # Angled crown shear plane (sawtooth roof of each tilted fin)
        crown_n = Vector((-lean_xy[0] * 0.65, rng.uniform(-0.22, 0.35), 1.0)).normalized()
        bisect_clean(bm, top_center - Vector((0.0, 0.0, top_z * 0.06)), crown_n)

    # 1. Crown shear planes (angular pyramidal/ridged summits, never needle spikes)
    for _ in range(crown_cuts):
        az = rng.uniform(0.0, 2.0 * math.pi)
        tilt = rng.uniform(0.42, 0.92)
        n = Vector((math.cos(az) * math.sin(tilt), math.sin(az) * math.sin(tilt), math.cos(tilt))).normalized()
        cut_z = top_z * rng.uniform(0.78, 0.96)
        rad = min(width_x, depth_y) * rng.uniform(0.24, 0.46)
        co = Vector((top_center.x, top_center.y, cut_z)) + Vector((n.x, n.y, 0.0)) * rad
        bisect_clean(bm, co, n)

    # 2. Steep dihedral cleavage planes on +Y front face and flanks
    for _ in range(face_cuts):
        az = rng.uniform(-math.pi * 0.08, math.pi * 1.08)
        pitch = rng.uniform(-0.10, 0.28)  # Crisp battered cliff faces + occasional slight brow
        n = Vector((math.cos(az) * math.cos(pitch), math.sin(az) * math.cos(pitch), math.sin(pitch))).normalized()
        offset_dist = (abs(n.x) * width_x * 0.5 + abs(n.y) * depth_y * 0.5) * rng.uniform(0.76, 0.94)
        co = mid_center + Vector((n.x, n.y, 0.0)).normalized() * offset_dist
        bisect_clean(bm, co, n)

    # 3. Diagonal shoulder shear planes
    for _ in range(shoulder_cuts):
        az = rng.uniform(0.15 * math.pi, 0.85 * math.pi)
        tilt = rng.uniform(0.50, 0.95)
        n = Vector((math.cos(az) * math.sin(tilt), math.sin(az) * math.sin(tilt), math.cos(tilt))).normalized()
        co = Vector((
            mid_center.x + rng.uniform(-0.28, 0.28) * width_x,
            mid_center.y + depth_y * rng.uniform(0.24, 0.46),
            top_z * rng.uniform(0.38, 0.74),
        ))
        bisect_clean(bm, co, n)

    # Clean horizontal root base plane
    bisect_clean(bm, Vector((0.0, 0.0, root_z)), Vector((0.0, 0.0, -1.0)))

    rot_mat = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    trans_mat = Matrix.Translation(Vector((center_xy[0], center_xy[1], 0.0)))
    bmesh.ops.transform(bm, matrix=trans_mat @ rot_mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# --------------------------------------------------------------------------------------------------
# Archetype 1: Monumental Mountain Buttress Walls (megacliff_wall_a/b/c)
# Directly inspired by Reference Image 2: sweeping muscular vertical-ribbed granite massifs!
# --------------------------------------------------------------------------------------------------

def build_megacliff_wall(spec, rng):
    bm = bmesh.new()
    W = spec["width_x"]
    D = spec["depth_y"]
    H = spec["above_z"]
    root_z = -spec["root_depth"]
    variant = spec["variant"]

    # 1. Deep, muscular mountain-spine core (-Y tapered anchor) that integrates all buttresses
    if variant == "c":
        # Twin-summit core with a recessed central notch matching Reference Image 2!
        core_blocks = [
            (0.0,       -D * 0.20, W * 0.66, D * 0.56, H * 0.58,   0.0),
            (-W * 0.22, -D * 0.14, W * 0.44, D * 0.62, H * 0.84,  -8.0),
            ( W * 0.22, -D * 0.14, W * 0.44, D * 0.62, H * 0.80,   8.0),
        ]
    else:
        core_blocks = [
            (0.0,       -D * 0.14, W * 0.72, D * 0.66, H * 0.84,   0.0),
            (-W * 0.26, -D * 0.18, W * 0.44, D * 0.56, H * 0.62, -10.0),
            ( W * 0.26, -D * 0.18, W * 0.44, D * 0.56, H * 0.60,  10.0),
        ]
    for cx, cy, wx, dy, hz, yaw in core_blocks:
        part = make_cleaved_monolith(
            (cx, cy), wx, dy, hz, root_z, rng,
            lean_xy=(0.0, -0.16), yaw_deg=yaw, sides=8,
            taper_top=(0.56, 0.34), apron_flare=1.32, front_batter=0.18,
            crown_cuts=3, face_cuts=3, shoulder_cuts=1, ledge_steps=0,
            ridge_axis="x", back_taper_y=0.52,
        )
        append_bmesh(bm, part)
        part.free()

    # 2. Towering vertical-ribbed granite buttresses across X (broad muscular ribs with deep chimneys!)
    # Notice sweeping mountain flanks: outer ribs ramp down cleanly at ~35-48 deg like Reference Image 2!
    if variant == "a":
        # Cathedral alpine wall: broad domed-angular massif with 7 stout vertical buttresses
        rib_layout = [
            # (fx, fy, fw, fd, fh, lean_x, yaw)
            (-0.42, -0.04, 0.24, 0.46, 0.36,  0.08,  16.0),  # Sweeping left mountain apron
            (-0.30,  0.10, 0.24, 0.56, 0.66,  0.05,  10.0),
            (-0.17,  0.22, 0.25, 0.64, 0.94,  0.02,   4.0),  # Bold left-center buttress
            (-0.02,  0.14, 0.22, 0.54, 0.82, -0.01,  -2.0),  # Recessed central chimney rib
            ( 0.12,  0.25, 0.26, 0.66, 1.00, -0.02,  -5.0),  # Hero main summit buttress
            ( 0.27,  0.14, 0.24, 0.56, 0.72, -0.05, -10.0),
            ( 0.41, -0.02, 0.24, 0.46, 0.38, -0.08, -16.0),  # Sweeping right mountain apron
        ]
    elif variant == "b":
        # Sweeping asymmetric alpine prow: towering left bastion stepping down along fluted ribs
        rib_layout = [
            (-0.41,  0.02, 0.24, 0.48, 0.50,  0.06,  14.0),
            (-0.26,  0.20, 0.28, 0.66, 0.96,  0.03,   7.0),  # Massive left headwall prow
            (-0.10,  0.26, 0.27, 0.66, 1.00,  0.01,   2.0),  # Peak bastion rib
            ( 0.06,  0.16, 0.24, 0.58, 0.78, -0.03,  -5.0),  # Deep diagonal chimney step-down
            ( 0.21,  0.20, 0.25, 0.58, 0.64, -0.05,  -9.0),  # Secondary mid-cliff buttress
            ( 0.36,  0.04, 0.24, 0.48, 0.40, -0.08, -15.0),  # Lower sweeping right ridge
        ]
    else:
        # Variant "c": Iconic Nyx-I twin-massif mountain headwall (Reference Image 2!)
        # Broad left dome-peak + deep shadowed central couloir + fractured right peak + sweeping skirts!
        rib_layout = [
            (-0.44, -0.06, 0.24, 0.46, 0.34,  0.10,  18.0),  # Sweeping left scree/granite ramp
            (-0.32,  0.10, 0.25, 0.58, 0.72,  0.06,  10.0),
            (-0.20,  0.24, 0.27, 0.68, 1.00,  0.02,   4.0),  # Left monumental granite peak
            (-0.11,  0.20, 0.21, 0.60, 0.88, -0.02,  -2.0),  # Inner left sheer cliff wall
            ( 0.01, -0.06, 0.18, 0.44, 0.52,  0.00,   0.0),  # Deep central shadow couloir / twin-peak notch!
            ( 0.16,  0.24, 0.27, 0.66, 0.94,  0.02,   4.0),  # Right monumental granite peak
            ( 0.29,  0.18, 0.24, 0.58, 0.78, -0.04,  -8.0),  # Right fluted cliff wall
            ( 0.39,  0.04, 0.22, 0.48, 0.56, -0.07, -14.0),  # Dramatic right secondary horn shoulder
            ( 0.46, -0.06, 0.20, 0.42, 0.32, -0.10, -18.0),  # Sweeping right flank skirt
        ]

    for fx, fy, fw, fd, fh, lean_x, yaw in rib_layout:
        part = make_cleaved_monolith(
            (fx * W, fy * D),
            fw * W * rng.uniform(0.95, 1.08),
            fd * D * rng.uniform(0.95, 1.06),
            fh * H,
            root_z,
            rng,
            lean_xy=(lean_x, -0.08),
            yaw_deg=yaw + rng.uniform(-4.0, 4.0),
            sides=rng.choice((7, 8, 9)),
            taper_top=(rng.uniform(0.38, 0.50), rng.uniform(0.34, 0.44)),
            apron_flare=1.34,
            front_batter=0.18,
            crown_cuts=4,
            face_cuts=5,
            shoulder_cuts=2,
            ledge_steps=1,
            ridge_axis=rng.choice(("x", "peak")),
            back_taper_y=0.35,
        )
        append_bmesh(bm, part)
        part.free()

    # 3. Monumental lower buttress feet & flared talus crags along the +Y base (like Image 2's foreground crags!)
    n_feet = 6
    for i in range(n_feet):
        u = -0.34 + (0.68 * i) / max(n_feet - 1, 1) + rng.uniform(-0.03, 0.03)
        cx = u * W
        cy = D * rng.uniform(0.24, 0.36)
        wx = W * rng.uniform(0.18, 0.25)
        dy = D * rng.uniform(0.32, 0.42)
        hz = H * rng.uniform(0.24, 0.42) * (1.0 - 0.30 * abs(u))
        part = make_cleaved_monolith(
            (cx, cy), wx, dy, hz, root_z, rng,
            lean_xy=(u * -0.08, -0.08),
            yaw_deg=rng.uniform(-16.0, 16.0),
            sides=7,
            taper_top=(0.46, 0.40),
            apron_flare=1.38,
            front_batter=0.22,
            crown_cuts=3,
            face_cuts=4,
            shoulder_cuts=1,
            ledge_steps=1,
            ridge_axis="x",
        )
        append_bmesh(bm, part)
        part.free()

    return bm


# --------------------------------------------------------------------------------------------------
# Archetype 2: Alpine Peak Spires / Horn Buttresses (megacliff_spire_a/b)
# Broad-based muscular alpine pyramids with ascending knife-edge aretes!
# --------------------------------------------------------------------------------------------------

def build_megacliff_spire(spec, rng):
    bm = bmesh.new()
    W = spec["width_x"]
    D = spec["depth_y"]
    H = spec["above_z"]
    root_z = -spec["root_depth"]
    variant = spec["variant"]

    # Broad flared mountain-spine base anchor
    anchor = make_cleaved_monolith(
        (0.0, -D * 0.16), W * 0.80, D * 0.64, H * 0.64, root_z, rng,
        lean_xy=(0.0, -0.18), yaw_deg=0.0, sides=8,
        taper_top=(0.42, 0.28), apron_flare=1.36, front_batter=0.20,
        crown_cuts=3, face_cuts=3, shoulder_cuts=1, back_taper_y=0.52,
    )
    append_bmesh(bm, anchor)
    anchor.free()

    if variant == "a":
        # Monumental alpine granite horn pyramid (broad flaring arete buttresses -> razor peak!)
        spires = [
            ( 0.00,  0.08, 0.56, 0.64, 1.00,  0.02, -0.08,   0.0),  # Hero central granite pyramid
            (-0.24,  0.14, 0.40, 0.54, 0.70,  0.10, -0.06,  14.0),  # Left sweeping ascending arete
            ( 0.25,  0.12, 0.40, 0.52, 0.66, -0.10, -0.06, -14.0),  # Right sweeping ascending arete
            (-0.38,  0.00, 0.30, 0.44, 0.40,  0.14, -0.04,  22.0),  # Left flared flank spur
            ( 0.38, -0.02, 0.30, 0.44, 0.38, -0.14, -0.04, -22.0),  # Right flared flank spur
            (-0.10,  0.28, 0.34, 0.46, 0.50,  0.04, -0.04,   6.0),  # Front-left buttress prow
            ( 0.14,  0.26, 0.32, 0.44, 0.44, -0.04, -0.04,  -8.0),  # Front-right buttress prow
        ]
    else:
        # Variant "b": Razor-backed leaning alpine tooth massif with twin summit shoulder
        spires = [
            (-0.08,  0.10, 0.52, 0.62, 1.00,  0.12, -0.06,   6.0),  # Dominant leaning granite horn
            ( 0.20,  0.14, 0.42, 0.56, 0.78,  0.08, -0.05, -10.0),  # Secondary sister peak
            (-0.32,  0.04, 0.36, 0.50, 0.56,  0.12, -0.04,  18.0),  # Sweeping left buttress ramp
            ( 0.36,  0.00, 0.30, 0.44, 0.44, -0.06, -0.04, -20.0),  # Right stepped spur
            ( 0.04,  0.28, 0.36, 0.48, 0.44,  0.04, -0.03,  -4.0),  # Broad front buttress apron
            (-0.22,  0.24, 0.30, 0.42, 0.36,  0.06, -0.03,  12.0),  # Front-left crag foot
        ]

    for idx, (fx, fy, fw, fd, fh, lx, ly, yaw) in enumerate(spires):
        is_hero = (idx == 0)
        part = make_cleaved_monolith(
            (fx * W, fy * D),
            fw * W * rng.uniform(0.95, 1.06),
            fd * D * rng.uniform(0.95, 1.06),
            fh * H,
            root_z,
            rng,
            lean_xy=(lx, ly),
            yaw_deg=yaw + rng.uniform(-4.0, 4.0),
            sides=8,
            taper_top=(0.14, 0.16) if is_hero else (0.24, 0.24),
            apron_flare=1.36,
            front_batter=0.22,
            crown_cuts=6 if is_hero else 4,
            face_cuts=5,
            shoulder_cuts=2,
            ledge_steps=1,
            ridge_axis="peak",
            back_taper_y=0.32,
        )
        if is_hero and variant == "a":
            # Carve 3 converging pyramidal arete planes near the summit for a crisp alpine granite horn
            peak_pt = Vector((fx * W + lx * fh * H * 0.85, fy * D + ly * fh * H * 0.85, fh * H))
            for az_deg in (-38.0, 142.0, 52.0):
                az = math.radians(az_deg)
                n_pyr = Vector((math.cos(az) * 0.74, math.sin(az) * 0.74, 0.67)).normalized()
                bisect_clean(part, peak_pt - Vector((0.0, 0.0, fh * H * 0.03)), n_pyr)
        append_bmesh(bm, part)
        part.free()

    return bm


# --------------------------------------------------------------------------------------------------
# Archetype 3: Jagged Valley Ridge-Crest Outcrop Spines (ridgecrest_spine_a/b/c)
# DIRECTLY inspired by Reference Image 1: chunky tilted granite fins erupting from a grassy hill!
# --------------------------------------------------------------------------------------------------

def build_ridgecrest_spine(spec, rng):
    bm = bmesh.new()
    W = spec["width_x"]
    D = spec["depth_y"]
    H = spec["above_z"]
    root_z = -spec["root_depth"]
    variant = spec["variant"]
    dip_deg = spec["dip_deg"]
    lean_x = math.tan(math.radians(dip_deg)) * spec["dip_sign"]
    lean_y = math.tan(math.radians(dip_deg * 0.22))

    # Solid low rocky spine core linking the base of the fins so there are zero thin floating gaps
    core = make_cleaved_monolith(
        (0.0, 0.0), W * 0.78, D * 0.62, H * 0.46, root_z, rng,
        lean_xy=(lean_x * 0.5, 0.0), yaw_deg=0.0, sides=8,
        taper_top=(0.68, 0.56), apron_flare=1.32, front_batter=0.16,
        crown_cuts=2, face_cuts=3, shoulder_cuts=1, ledge_steps=0,
        ridge_axis="x",
    )
    append_bmesh(bm, core)
    core.free()

    if variant == "a":
        # Classic Nyx-I grassy-meadow sawtooth ridge (Reference Image 1!):
        # 7 thick, chunky tilted granite slabs stepping smoothly up to a commanding central crest
        fin_layout = [
            (-0.42, -0.04, 0.22, 0.50, 0.34,  10.0),
            (-0.29,  0.04, 0.24, 0.58, 0.58,   6.0),
            (-0.15, -0.04, 0.25, 0.66, 0.84,   3.0),
            (-0.01,  0.05, 0.26, 0.70, 1.00,   0.0),  # Commanding central tilted granite fin
            ( 0.13, -0.05, 0.25, 0.66, 0.90,  -3.0),
            ( 0.27,  0.05, 0.24, 0.58, 0.64,  -7.0),
            ( 0.41, -0.02, 0.22, 0.48, 0.36, -12.0),
        ]
    elif variant == "b":
        # Compact dramatic twin-crest tilted granite crag cluster (6 bold thick slabs with V-notch)
        fin_layout = [
            (-0.38, -0.04, 0.26, 0.54, 0.44,  10.0),
            (-0.21,  0.06, 0.29, 0.66, 0.88,   5.0),
            (-0.05, -0.05, 0.30, 0.70, 1.00,   2.0),
            ( 0.10,  0.06, 0.26, 0.62, 0.72,  -4.0),  # Stepped notch
            ( 0.25, -0.04, 0.28, 0.66, 0.90,  -6.0),  # Second proud tilted block
            ( 0.40,  0.04, 0.24, 0.52, 0.46, -12.0),
        ]
    else:
        # Variant "c": Long sweeping fractured ridge hogback (8 overlapping chunky tilted slabs)
        fin_layout = [
            (-0.44, -0.06, 0.20, 0.48, 0.30,  12.0),
            (-0.32,  0.03, 0.22, 0.56, 0.50,   8.0),
            (-0.20, -0.05, 0.23, 0.64, 0.74,   4.0),
            (-0.07,  0.05, 0.25, 0.70, 0.96,   2.0),
            ( 0.06, -0.05, 0.25, 0.70, 1.00,  -2.0),
            ( 0.19,  0.06, 0.23, 0.64, 0.82,  -5.0),
            ( 0.31, -0.03, 0.22, 0.56, 0.56,  -9.0),
            ( 0.43,  0.03, 0.20, 0.46, 0.34, -14.0),
        ]

    for fx, fy, fw, fd, fh, yaw in fin_layout:
        part = make_cleaved_monolith(
            (fx * W, fy * D),
            fw * W * rng.uniform(0.95, 1.08),
            fd * D * rng.uniform(0.95, 1.06),
            fh * H,
            root_z,
            rng,
            lean_xy=(lean_x * rng.uniform(0.92, 1.08), lean_y * rng.uniform(0.8, 1.2)),
            yaw_deg=yaw + rng.uniform(-5.0, 5.0),
            sides=7,
            taper_top=(0.44, 0.48),   # Chunky solid tilted stone slabs (NOT needles!)
            apron_flare=1.28,
            front_batter=0.14,
            crown_cuts=3,
            face_cuts=4,
            shoulder_cuts=1,
            ledge_steps=1,
            ridge_axis="y",
            slab_dip_planes=True,     # True flat sheared tilted granite slab faces!
        )
        append_bmesh(bm, part)
        part.free()

    # Chunky stepped rocky foothill boulders / shoulders hugging BOTH +Y and -Y aprons
    n_apron = 8
    for i in range(n_apron):
        side = 1.0 if (i % 2 == 0) else -1.0
        u = -0.36 + (0.72 * i) / max(n_apron - 1, 1) + rng.uniform(-0.03, 0.03)
        cx = u * W
        cy = side * D * rng.uniform(0.24, 0.36)
        wx = W * rng.uniform(0.18, 0.25)
        dy = D * rng.uniform(0.30, 0.40)
        hz = H * rng.uniform(0.22, 0.40) * (1.0 - 0.32 * abs(u))
        part = make_cleaved_monolith(
            (cx, cy), wx, dy, hz, root_z, rng,
            lean_xy=(lean_x * 0.75, side * 0.05),
            yaw_deg=rng.uniform(-18.0, 18.0),
            sides=6,
            taper_top=(0.56, 0.54),
            apron_flare=1.34,
            front_batter=0.18,
            crown_cuts=2,
            face_cuts=3,
            shoulder_cuts=1,
            ledge_steps=0,
            ridge_axis="x",
        )
        append_bmesh(bm, part)
        part.free()

    return bm


# --------------------------------------------------------------------------------------------------
# Archetype 4: Coastal / Lake Sea-Cliff Ledges (shorecliff_ledge_a/b)
# Solid monumental terraced coastal headwalls with crisp bedding ledges & vertical wave clefts!
# --------------------------------------------------------------------------------------------------

def build_shorecliff_ledge(spec, rng):
    bm = bmesh.new()
    W = spec["width_x"]
    D = spec["depth_y"]
    H = spec["above_z"]
    root_z = -spec["root_depth"]
    variant = spec["variant"]

    # Broad solid landward -Y anchor mass with terraced top
    back = make_cleaved_monolith(
        (0.0, -D * 0.20), W * 0.90, D * 0.58, H * 0.92, root_z, rng,
        lean_xy=(0.0, -0.05), yaw_deg=0.0, sides=8,
        taper_top=(0.82, 0.72), apron_flare=1.24, front_batter=0.12,
        crown_cuts=2, face_cuts=2, shoulder_cuts=1, ledge_steps=0,
        ridge_axis="x", back_taper_y=0.30,
    )
    append_bmesh(bm, back)
    back.free()

    if variant == "a":
        # Broad terraced coastal headwall: 5 monumental fractured headland blocks
        blocks = [
            (-0.37,  0.02, 0.28, 0.58, 0.76,   8.0),
            (-0.18,  0.14, 0.28, 0.66, 0.96,   3.0),
            ( 0.01,  0.18, 0.27, 0.68, 1.00,  -2.0),
            ( 0.20,  0.12, 0.28, 0.64, 0.92,  -5.0),
            ( 0.38,  0.00, 0.26, 0.56, 0.72, -10.0),
        ]
    else:
        # Variant "b": Jutting sea-cliff headland promontory nose thrusting out into +Y water
        blocks = [
            (-0.35, -0.04, 0.30, 0.54, 0.72,  14.0),
            (-0.14,  0.14, 0.32, 0.68, 0.94,   5.0),
            ( 0.04,  0.24, 0.32, 0.72, 1.00,  -3.0),  # Monumental jutting headland nose!
            ( 0.23,  0.10, 0.30, 0.62, 0.86,  -8.0),
            ( 0.37, -0.04, 0.26, 0.52, 0.64, -15.0),
        ]

    for fx, fy, fw, fd, fh, yaw in blocks:
        part = make_cleaved_monolith(
            (fx * W, fy * D),
            fw * W * rng.uniform(0.96, 1.05),
            fd * D * rng.uniform(0.96, 1.05),
            fh * H,
            root_z,
            rng,
            lean_xy=(rng.uniform(-0.02, 0.02), 0.02),
            yaw_deg=yaw + rng.uniform(-3.0, 3.0),
            sides=8,
            taper_top=(0.80, 0.74),   # Broad blocky coastal cliff top!
            apron_flare=1.28,
            front_batter=0.14,
            crown_cuts=2,
            face_cuts=4,
            shoulder_cuts=2,
            ledge_steps=2,
            ridge_axis="x",
        )
        append_bmesh(bm, part)
        part.free()

    # Stepped lower wave-cut rock shelves & angular tidepool benches along +Y waterline
    for i in range(4):
        u = -0.32 + (0.64 * i) / 3.0 + rng.uniform(-0.03, 0.03)
        cx = u * W
        cy = D * rng.uniform(0.26, 0.38)
        wx = W * rng.uniform(0.22, 0.30)
        dy = D * rng.uniform(0.32, 0.42)
        hz = H * rng.uniform(0.30, 0.48)
        part = make_cleaved_monolith(
            (cx, cy), wx, dy, hz, root_z, rng,
            lean_xy=(0.0, 0.0),
            yaw_deg=rng.uniform(-12.0, 12.0),
            sides=7,
            taper_top=(0.86, 0.80),
            apron_flare=1.32,
            front_batter=0.16,
            crown_cuts=1,
            face_cuts=3,
            shoulder_cuts=1,
            ledge_steps=1,
            ridge_axis="x",
        )
        append_bmesh(bm, part)
        part.free()

    return bm


# --------------------------------------------------------------------------------------------------
# High-Res Vectorized Geological Fracture & Cleavage Sculpting (Spike-Free, Coherent Normals)
# --------------------------------------------------------------------------------------------------

def compute_smoothed_normals(mesh, iterations=3):
    """Computes smooth coherent displacement directions by averaging vertex normals across edges.

    Displacing along smoothed normals prevents thin edges or sharp corners from folding over
    themselves or shooting out into artificial spikes!
    """
    n_verts = len(mesh.vertices)
    no = np.empty(n_verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("normal", no)
    N = no.reshape(-1, 3).copy()

    n_edges = len(mesh.edges)
    if n_edges > 0 and iterations > 0:
        ev = np.empty(n_edges * 2, dtype=np.int32)
        mesh.edges.foreach_get("vertices", ev)
        a = ev[0::2]
        b = ev[1::2]
        for _ in range(iterations):
            acc = N.copy()
            cnt = np.ones(n_verts, dtype=np.float32)
            np.add.at(acc, a, N[b])
            np.add.at(acc, b, N[a])
            np.add.at(cnt, a, 1.0)
            np.add.at(cnt, b, 1.0)
            N = acc / cnt[:, None]
            norms = np.linalg.norm(N, axis=1, keepdims=True)
            N = np.where(norms > 1e-5, N / np.maximum(norms, 1e-5), np.array([[0.0, 0.0, 1.0]], dtype=np.float32))
    return N


def ridged_trig_noise(coords, rng_np, octaves=2, lacunarity=2.1, gain=0.48):
    """Fast vectorized 3D ridged geological noise using directional plane waves."""
    n = coords.shape[0]
    acc = np.zeros(n, dtype=np.float32)
    amp = 1.0
    freq = 1.0
    norm = 0.0
    for _ in range(octaves):
        dirs = rng_np.normal(size=(5, 3)).astype(np.float32)
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-6
        phases = rng_np.uniform(0.0, 2.0 * np.pi, size=(5,)).astype(np.float32)
        proj = (coords @ dirs.T) * freq + phases[None, :]
        wave = np.mean(np.sin(proj), axis=1)
        ridge = np.power(np.clip(1.0 - np.abs(wave) * 1.35, 0.0, 1.0), 1.4)
        acc += ridge * amp
        norm += amp
        amp *= gain
        freq *= lacunarity
    return (acc / max(norm, 1e-6)) - 0.5


def sculpt_geological_fractures(mesh, spec, seed):
    """Carves crisp Voronoi fracture cracks, planar cleavage facets, vertical flutes, and strata ledges.

    Strictly conservative and inward-biased on cracks/grooves along smoothed normals so meshes stay
    monolithic, watertight, valid, and free of jagged coral spikes!
    """
    rng_np = np.random.default_rng(seed + 9173)
    n_verts = len(mesh.vertices)
    if n_verts == 0:
        return

    co = np.empty(n_verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    P = co.reshape(-1, 3).copy()
    N = compute_smoothed_normals(mesh, iterations=4)

    lo = P.min(axis=0)
    hi = P.max(axis=0)
    span = np.maximum(hi - lo, 1.0)
    char_scale = float(np.cbrt(span[0] * span[1] * span[2]))
    cat = spec["category"]
    root_z = -spec["root_depth"]

    # Protect flat subterranean root floor and soften extreme tips slightly to avoid needle artifacts
    root_mask = smoothstep_np(root_z + 0.8, root_z + max(3.5, spec["root_depth"] * 0.45), P[:, 2])
    if cat in ("megacliff_wall", "megacliff_spire", "shorecliff_ledge"):
        y_norm = (P[:, 1] - lo[1]) / span[1]
        front_mask = 0.38 + 0.72 * smoothstep_np(0.15, 0.58, y_norm)
    else:
        front_mask = np.ones(n_verts, dtype=np.float32)
    mask = root_mask * front_mask

    # ------------------------------------------------------------------
    # 1. Anisotropic 3D Voronoi Cleavage Planes + Strictly Inward V-Cracks
    # ------------------------------------------------------------------
    if cat in ("megacliff_wall", "megacliff_spire"):
        rot_q = np.eye(3, dtype=np.float32)
        aniso = np.array([1.0, 1.0, 0.34], dtype=np.float32)  # Tall vertical granite columns
        n_cells = 54
        crack_w = 0.048
        crack_amp = char_scale * 0.026
        facet_amp = char_scale * 0.015
    elif cat == "ridgecrest_spine":
        ang = math.radians(spec["dip_deg"] * spec["dip_sign"])
        c, s = math.cos(ang), math.sin(ang)
        rot_q = np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]], dtype=np.float32)
        aniso = np.array([1.30, 0.78, 0.48], dtype=np.float32)  # Broad tilted granite plates
        n_cells = 44
        crack_w = 0.052
        crack_amp = char_scale * 0.025
        facet_amp = char_scale * 0.014
    else:
        rot_q = np.eye(3, dtype=np.float32)
        aniso = np.array([0.80, 0.80, 1.85], dtype=np.float32)  # Broad horizontal coastal strata blocks
        n_cells = 38
        crack_w = 0.044
        crack_amp = char_scale * 0.015
        facet_amp = char_scale * 0.008

    P_rot = P @ rot_q.T
    P_scaled = (P_rot - P_rot.mean(axis=0)) / np.maximum(span, 1.0) * aniso

    sample_idx = rng_np.choice(n_verts, size=min(n_cells, n_verts), replace=False)
    sites = P_scaled[sample_idx] + rng_np.normal(scale=0.04, size=(len(sample_idx), 3)).astype(np.float32)
    cell_bias = rng_np.uniform(-0.8, 0.8, size=(len(sites),)).astype(np.float32)
    cell_plane_dir = rng_np.normal(size=(len(sites), 3)).astype(np.float32)
    cell_plane_dir /= np.linalg.norm(cell_plane_dir, axis=1, keepdims=True) + 1e-6

    d1 = np.empty(n_verts, dtype=np.float32)
    d2 = np.empty(n_verts, dtype=np.float32)
    nearest_id = np.empty(n_verts, dtype=np.int32)

    chunk = 4096
    for i0 in range(0, n_verts, chunk):
        i1 = min(n_verts, i0 + chunk)
        diff = P_scaled[i0:i1, None, :] - sites[None, :, :]
        dist = np.linalg.norm(diff, axis=2)
        part_idx = np.argpartition(dist, 2, axis=1)[:, :2]
        rows = np.arange(i1 - i0)
        da = dist[rows, part_idx[:, 0]]
        db = dist[rows, part_idx[:, 1]]
        swap = db < da
        d1[i0:i1] = np.where(swap, db, da)
        d2[i0:i1] = np.where(swap, da, db)
        nearest_id[i0:i1] = np.where(swap, part_idx[:, 1], part_idx[:, 0])

    edge_dist = d2 - d1
    crack = np.power(smoothstep_np(crack_w, 0.0, edge_dist), 1.5)
    rel = P_scaled - sites[nearest_id]
    plane_proj = np.sum(rel * cell_plane_dir[nearest_id], axis=1)
    facet_disp = (cell_bias[nearest_id] * 0.45 + np.clip(plane_proj * 1.8, -0.55, 0.55)) * (1.0 - crack)

    disp = (-crack * crack_amp + facet_disp * facet_amp)

    # ------------------------------------------------------------------
    # 2. Archetype-Specific Geological Relief (Inward-Carved Grooves + Crisp Ledges)
    # ------------------------------------------------------------------
    wall_mask = np.clip(1.0 - np.abs(N[:, 2]) * 0.92, 0.12, 1.0)

    if cat in ("megacliff_wall", "megacliff_spire"):
        # Bold vertical alpine granite fluting & dihedral fracture gullies (Image 2!)
        flute_c1 = P[:, 0] * 0.13 + P[:, 1] * 0.06 + np.sin(P[:, 2] * 0.035) * 0.85
        # Sharp inward V-grooves between muscular convex-flat vertical granite ribs
        gully1 = np.power(np.clip(1.0 - np.abs(np.sin(flute_c1 * 1.6 + 0.5)) * 2.2, 0.0, 1.0), 1.5)
        gully2 = np.power(np.clip(1.0 - np.abs(np.sin(P[:, 0] * 0.34 - P[:, 1] * 0.18 + P[:, 2] * 0.02)) * 2.4, 0.0, 1.0), 1.5)
        # Subtle diagonal tectonic bedding ledges
        diag_s = P[:, 2] * 0.095 + P[:, 0] * 0.032
        diag_groove = np.power(np.clip(1.0 - np.abs(np.sin(diag_s * np.pi)) * 2.8, 0.0, 1.0), 1.4)
        crag = ridged_trig_noise(P * 0.065, rng_np, octaves=2)
        disp += (-(gully1 * 1.85 + gully2 * 0.95) * wall_mask - diag_groove * 0.85 + crag * 1.15)

    elif cat == "ridgecrest_spine":
        # Tilted foliated granite cleavage grooves (carved cleanly INWARD along dip planes — Image 1!)
        sheet_s = P_rot[:, 0] * 0.28 + np.sin(P_rot[:, 1] * 0.11) * 0.32
        sheet_groove = np.power(np.clip(1.0 - np.abs(np.sin(sheet_s * np.pi)) * 2.2, 0.0, 1.0), 1.6)
        # Subtle stepped cross-fracture ledges perpendicular to tilt
        cross_s = P_rot[:, 2] * 0.22 + P_rot[:, 1] * 0.06
        cross_groove = np.power(np.clip(1.0 - np.abs(np.sin(cross_s * np.pi)) * 2.6, 0.0, 1.0), 1.5)
        crag = ridged_trig_noise(P_rot * 0.11, rng_np, octaves=2)
        disp += (-sheet_groove * 0.78 - cross_groove * 0.45 + crag * 0.62)

    else:
        # Shorecliff: monumental horizontal bedding grooves carved INWARD + vertical wave fissures!
        z_warp = P[:, 2] + np.sin(P[:, 0] * 0.10) * 0.42 + np.cos(P[:, 1] * 0.12) * 0.28
        # Clean horizontal bedding recesses (like stacked granite/sedimentary strata courses)
        bed_s = z_warp * 0.34
        bed_groove = np.power(np.clip(1.0 - np.abs(np.sin(bed_s * np.pi)) * 2.5, 0.0, 1.0), 1.5)
        # Subtle stepped shelf setback per layer (strictly smooth & monotonic, never spiky!)
        bed_step = (smoothstep_np(0.72, 0.96, bed_s - np.floor(bed_s)) - 0.5) * 0.45
        # Sharp vertical wave-cut joint clefts
        joint_s = P[:, 0] * 0.22 + P[:, 1] * 0.07
        joint_crack = np.power(np.clip(1.0 - np.abs(np.sin(joint_s * np.pi)) * 2.6, 0.0, 1.0), 1.6)
        crag = ridged_trig_noise(P * 0.10, rng_np, octaves=2)
        disp += (-(bed_groove * 0.75 + joint_crack * 0.95) * wall_mask + bed_step * wall_mask + crag * 0.55)

    # Clamp displacement magnitude strictly so thin regions can never invert or spike
    max_out = char_scale * 0.025
    max_in = char_scale * 0.065
    disp_clamped = np.clip(disp * mask, -max_in, max_out)

    P_new = P + N * disp_clamped[:, None]
    P_new[:, 2] = np.maximum(P_new[:, 2], root_z)

    mesh.vertices.foreach_set("co", P_new.reshape(-1))
    mesh.update()


# --------------------------------------------------------------------------------------------------
# Post-Processing: Voxel Remesh, Decimate, Cleanup, Exact Bounds, Weighted Normals, Box UVs
# --------------------------------------------------------------------------------------------------

def box_project_uvs(mesh, meters_per_uv=UV_METERS_PER_UNIT):
    """Vectorized triplanar/box-projected UVs scaled in real-world meters (1 UV unit = 4 m)."""
    loops = len(mesh.loops)
    corner_vert = np.empty(loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)[corner_vert] / float(meters_per_uv)

    normals = np.empty(len(mesh.polygons) * 3, dtype=np.float32)
    mesh.polygons.foreach_get("normal", normals)
    normals = normals.reshape(-1, 3)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", totals)
    normals = np.repeat(normals, totals, axis=0)

    axis = np.argmax(np.abs(normals), axis=1)
    sign = np.sign(normals[np.arange(loops), axis])
    sign[sign == 0.0] = 1.0

    uv = np.empty((loops, 2), dtype=np.float32)
    x, y, z = positions[:, 0], positions[:, 1], positions[:, 2]
    uv[:, 0] = np.where(axis == 0, -y * sign, np.where(axis == 1, x * sign, x * sign))
    uv[:, 1] = np.where(axis == 2, y, z)

    layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers[0]
    layer.data.foreach_set("uv", uv.reshape(-1))


def apply_modifier(obj, mod):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def finalize_formation(bm_raw, spec):
    """Voxel-fuses, fractures, decimates, cleans, normalizes bounds, shades, and UVs one formation."""
    name = spec["name"]
    mesh = bpy.data.meshes.new(name)
    bm_raw.to_mesh(mesh)
    bm_raw.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    # 1. OpenVDB Voxel Remesh -> single clean watertight manifold mesh, zero internal hidden faces
    remesh = obj.modifiers.new("VoxelRemesh", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = spec["voxel_size"]
    remesh.use_smooth_shade = False
    apply_modifier(obj, remesh)

    # 2. High-Res Vectorized Geological Fracture & Cleavage Sculpting
    sculpt_geological_fractures(obj.data, spec, spec["seed"])

    # 3. Curvature-Preserving Quadric Collapse Decimation to exact LOD0 target triangle budget
    obj.data.calc_loop_triangles()
    cur_tris = len(obj.data.loop_triangles)
    target_tris = spec["target_tris"]
    if cur_tris > target_tris:
        dec = obj.modifiers.new("Decimate", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = clamp(target_tris / float(cur_tris), 0.005, 1.0)
        dec.use_collapse_triangulate = True
        apply_modifier(obj, dec)

    # 4. BMesh cleanup: merge doubles, remove degenerate/loose elements, triangulate, outward normals
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.035)
    bmesh.ops.dissolve_degenerate(bm, dist=0.02, edges=bm.edges)
    # Remove any isolated tiny loose islands or stray edges/verts
    loose_verts = [v for v in bm.verts if not v.link_faces]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bm.calc_volume(signed=True) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)

    # 5. Exact origin & target dimensions (origin at bottom-center Z=0, root skirt down to -root_depth)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    cur_w = max(max_x - min_x, 1e-3)
    cur_d = max(max_y - min_y, 1e-3)
    cur_h = max(max_z - min_z, 1e-3)

    target_w = spec["width_x"]
    target_d = spec["depth_y"]
    target_total_h = spec["above_z"] + spec["root_depth"]

    sx = target_w / cur_w
    sy = target_d / cur_d
    sz = target_total_h / cur_h
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)

    root_z = -spec["root_depth"]
    for v in bm.verts:
        v.co.x = (v.co.x - cx) * sx
        v.co.y = (v.co.y - cy) * sy
        v.co.z = (v.co.z - min_z) * sz + root_z

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.validate(verbose=False)
    obj.data.update()

    # 6. Single Material Slot: cliff_rock
    obj.data.materials.clear()
    obj.data.materials.append(get_cliff_material())

    # 7. Crisp Faceted Rock Shading (auto-smooth ~40 deg crease + weighted normals)
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(SHARP_ANGLE_DEG))
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    wn.weight = 60
    wn.mode = "FACE_AREA"
    apply_modifier(obj, wn)

    # 8. Real-World Box/Triplanar UVs (1 UV unit = 4 m)
    box_project_uvs(obj.data, meters_per_uv=UV_METERS_PER_UNIT)
    obj.data.validate(verbose=False)
    obj.data.update()
    return obj


def export_glb(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_image_format="NONE",
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )


def measure_obj(obj, spec):
    obj.data.calc_loop_triangles()
    tris = len(obj.data.loop_triangles)
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", co)
    P = co.reshape(-1, 3)
    lo = P.min(axis=0)
    hi = P.max(axis=0)
    size = hi - lo

    front_mask = P[:, 1] > 0.0
    back_mask = P[:, 1] <= 0.0
    front_max_z = float(P[front_mask, 2].max()) if np.any(front_mask) else 0.0
    back_max_z = float(P[back_mask, 2].max()) if np.any(back_mask) else 0.0

    return {
        "name": spec["name"],
        "filename": spec["name"] + ".glb",
        "category": spec["category"],
        "outward_face": spec["outward_face"],
        "description": spec["description"],
        "triangles": tris,
        "vertices": len(obj.data.vertices),
        "bounds_m": {
            "min": [round(float(lo[0]), 3), round(float(lo[1]), 3), round(float(lo[2]), 3)],
            "max": [round(float(hi[0]), 3), round(float(hi[1]), 3), round(float(hi[2]), 3)],
            "size": [round(float(size[0]), 3), round(float(size[1]), 3), round(float(size[2]), 3)],
        },
        "root_depth_m": round(float(-lo[2]), 3),
        "above_ground_height_m": round(float(hi[2]), 3),
        "front_plus_y_peak_z_m": round(front_max_z, 3),
        "back_minus_y_peak_z_m": round(back_max_z, 3),
        "material_slots": [slot.name for slot in obj.material_slots],
        "uv_layers": [layer.name for layer in obj.data.uv_layers],
        "uv_meters_per_unit": UV_METERS_PER_UNIT,
        "normal_crease_angle_deg": SHARP_ANGLE_DEG,
    }


# --------------------------------------------------------------------------------------------------
# Kit Specification (10 Sculpted Formations)
# --------------------------------------------------------------------------------------------------

KIT_SPECS = [
    # 3 Monumental Mountain Buttress Walls (+Y outward cliff wall, -Y deep tapered root, -14 m skirt)
    {
        "name": "megacliff_wall_a",
        "category": "megacliff_wall",
        "variant": "a",
        "builder": build_megacliff_wall,
        "seed": 1041,
        "width_x": 76.0,
        "depth_y": 46.0,
        "above_z": 54.0,     # total Z = 68 m (within 45-78 m)
        "root_depth": 14.0,
        "voxel_size": 0.56,
        "target_tris": 4200,
        "outward_face": "+Y",
        "description": "Broad monumental cathedral granite buttress wall with 7 vertical-ribbed pillars, deep central chimney, sweeping mountain flanks, and stepped base crags.",
    },
    {
        "name": "megacliff_wall_b",
        "category": "megacliff_wall",
        "variant": "b",
        "builder": build_megacliff_wall,
        "seed": 2083,
        "width_x": 64.0,
        "depth_y": 42.0,
        "above_z": 44.0,     # total Z = 58 m (within 45-78 m)
        "root_depth": 14.0,
        "voxel_size": 0.52,
        "target_tris": 3800,
        "outward_face": "+Y",
        "description": "Asymmetric sweeping alpine bastion wall with massive left prow stepping down across fluted vertical ribs and shadowed dihedral gullies.",
    },
    {
        "name": "megacliff_wall_c",
        "category": "megacliff_wall",
        "variant": "c",
        "builder": build_megacliff_wall,
        "seed": 3119,
        "width_x": 82.0,
        "depth_y": 50.0,
        "above_z": 62.0,     # total Z = 76 m (within 45-78 m)
        "root_depth": 14.0,
        "voxel_size": 0.58,
        "target_tris": 4500,
        "outward_face": "+Y",
        "description": "Colossal twin-crowned Nyx-I mountain headwall with dramatic central shadow notch, towering vertical granite flutes, sweeping flanks, and blocky apron shoulders.",
    },
    # 2 Alpine Peak Spires / Horn Buttresses (+Y outward face, -14 m root skirt)
    {
        "name": "megacliff_spire_a",
        "category": "megacliff_spire",
        "variant": "a",
        "builder": build_megacliff_spire,
        "seed": 4177,
        "width_x": 54.0,
        "depth_y": 44.0,
        "above_z": 64.0,     # total Z = 78 m (within 60-88 m)
        "root_depth": 14.0,
        "voxel_size": 0.54,
        "target_tris": 4100,
        "outward_face": "+Y",
        "description": "Towering broad-based serrated pyramidal granite horn buttress with ascending arete ridges and cascading flank crags.",
    },
    {
        "name": "megacliff_spire_b",
        "category": "megacliff_spire",
        "variant": "b",
        "builder": build_megacliff_spire,
        "seed": 5231,
        "width_x": 48.0,
        "depth_y": 40.0,
        "above_z": 54.0,     # total Z = 68 m (within 60-88 m)
        "root_depth": 14.0,
        "voxel_size": 0.50,
        "target_tris": 3800,
        "outward_face": "+Y",
        "description": "Razor-backed leaning twin-tooth alpine horn buttress with bold diagonal cleavage shear faces for jagged mountain skylines.",
    },
    # 3 Jagged Valley Ridge-Crest Outcrop Spines (360-deg sculpted tilted granite fins, -5 m root skirt)
    {
        "name": "ridgecrest_spine_a",
        "category": "ridgecrest_spine",
        "variant": "a",
        "builder": build_ridgecrest_spine,
        "seed": 6301,
        "width_x": 36.0,
        "depth_y": 20.0,
        "above_z": 15.0,     # total Z = 20.0 m (within 13-24 m)
        "root_depth": 5.0,
        "dip_deg": 24.0,
        "dip_sign": -1.0,
        "voxel_size": 0.24,
        "target_tris": 3300,
        "outward_face": "+Y (360-sculpted)",
        "description": "Nyx-I grassy-meadow sawtooth ridge outcrop: 7 interlocking chunky 24-deg tilted granite fins rising to a jagged central crest with stepped rocky shoulders.",
    },
    {
        "name": "ridgecrest_spine_b",
        "category": "ridgecrest_spine",
        "variant": "b",
        "builder": build_ridgecrest_spine,
        "seed": 7349,
        "width_x": 28.0,
        "depth_y": 18.0,
        "above_z": 11.5,     # total Z = 16.5 m (within 13-24 m)
        "root_depth": 5.0,
        "dip_deg": 27.0,
        "dip_sign": 1.0,
        "voxel_size": 0.22,
        "target_tris": 2900,
        "outward_face": "+Y (360-sculpted)",
        "description": "Compact twin-crest jagged granite fin cluster tilted 27 deg with crisp V-notch gap and chunky angular rocky base apron.",
    },
    {
        "name": "ridgecrest_spine_c",
        "category": "ridgecrest_spine",
        "variant": "c",
        "builder": build_ridgecrest_spine,
        "seed": 8419,
        "width_x": 40.0,
        "depth_y": 22.0,
        "above_z": 17.0,     # total Z = 22.0 m (within 13-24 m)
        "root_depth": 5.0,
        "dip_deg": 21.0,
        "dip_sign": -1.0,
        "voxel_size": 0.26,
        "target_tris": 3500,
        "outward_face": "+Y (360-sculpted)",
        "description": "Long sweeping fractured ridge hogback of 8 overlapping chunky 21-deg tilted granite slabs tapering down to stepped shoulders at both ends.",
    },
    # 2 Coastal / Lake Sea-Cliff Ledges (+Y outward seaward face, -5 m submerged root skirt)
    {
        "name": "shorecliff_ledge_a",
        "category": "shorecliff_ledge",
        "variant": "a",
        "builder": build_shorecliff_ledge,
        "seed": 9463,
        "width_x": 34.0,
        "depth_y": 22.0,
        "above_z": 12.5,     # total Z = 17.5 m (within 12-20 m)
        "root_depth": 5.0,
        "voxel_size": 0.24,
        "target_tris": 3000,
        "outward_face": "+Y",
        "description": "Broad fractured coastal sea-cliff ledge with horizontal bedding courses, crisp vertical wave fissures, and stepped waterline benches.",
    },
    {
        "name": "shorecliff_ledge_b",
        "category": "shorecliff_ledge",
        "variant": "b",
        "builder": build_shorecliff_ledge,
        "seed": 10529,
        "width_x": 28.0,
        "depth_y": 20.0,
        "above_z": 9.5,      # total Z = 14.5 m (within 12-20 m)
        "root_depth": 5.0,
        "voxel_size": 0.22,
        "target_tris": 2700,
        "outward_face": "+Y",
        "description": "Jutting coastal headland promontory ledge with stepped horizontal strata courses, vertical joint clefts, and blocky wave-cut base.",
    },
]


# --------------------------------------------------------------------------------------------------
# 2x2 Sunlit Showcase Contact-Sheet Preview Renderer (EEVEE / Workbench, < 1 MB JPEG)
# --------------------------------------------------------------------------------------------------

def setup_preview_scene():
    scene = bpy.context.scene

    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue

    if scene.render.engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True

    world = bpy.data.worlds.new("PreviewWorld")
    if not world.node_tree:
        world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value = (0.34, 0.44, 0.62, 1.0)
        bg.inputs["Strength"].default_value = 0.50
    scene.world = world

    # Dramatic low-angle golden Nyx-I grazing sun (~21 deg elevation) casting razor-sharp shadows!
    sun_data = bpy.data.lights.new("SunKey", "SUN")
    sun_data.energy = 6.5
    sun_data.color = (1.0, 0.87, 0.68)
    sun_data.angle = math.radians(0.8)
    sun = bpy.data.objects.new("SunKey", sun_data)
    sun_dir = Vector((0.76, -0.52, -0.38)).normalized()
    sun.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun)

    # Subtle cool sky bounce so shadow chimneys still reveal crisp angular cleavage planes
    fill_data = bpy.data.lights.new("SkyFill", "SUN")
    fill_data.energy = 0.45
    fill_data.color = (0.52, 0.68, 1.0)
    fill = bpy.data.objects.new("SkyFill", fill_data)
    fill_dir = Vector((-0.60, -0.45, -0.66)).normalized()
    fill.rotation_euler = fill_dir.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(fill)

    # Nyx-I rolling meadow ground plane at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=4000.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "PreviewGround"
    gmat = bpy.data.materials.new("PreviewGrass")
    if not gmat.node_tree:
        gmat.use_nodes = True
    gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
    if gbsdf is not None:
        gbsdf.inputs["Base Color"].default_value = (0.075, 0.115, 0.045, 1.0)
        gbsdf.inputs["Roughness"].default_value = 0.96
    ground.data.materials.append(gmat)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.15

    return scene, cam, cam_data, ground


def aim_camera(cam, cam_data, eye, target, lens=36.0):
    cam.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 5000.0


def render_panel_to_array(scene, tmp_png):
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = tmp_png
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp_png, check_existing=False)
    w, h = img.size[0], img.size[1]
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def render_contact_sheet(objects_by_name, preview_path):
    """Renders a well-framed 2x2 sunlit showcase contact sheet (< 1 MB JPEG) of all 10 formations."""
    os.makedirs(os.path.dirname(os.path.abspath(preview_path)), exist_ok=True)
    scene, cam, cam_data, ground = setup_preview_scene()

    pw, ph = 1024, 576
    scene.render.resolution_x = pw
    scene.render.resolution_y = ph
    scene.render.resolution_percentage = 100

    all_objs = list(objects_by_name.values())

    def show_group(layout, ground_z=0.0):
        ground.location.z = ground_z
        for o in all_objs:
            o.hide_render = True
            o.location = (0.0, 0.0, -500.0)
            o.rotation_euler = (0.0, 0.0, 0.0)
        for name, loc, yaw_deg in layout:
            o = objects_by_name[name]
            o.hide_render = False
            o.location = loc
            o.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    tmp_png = preview_path + ".panel.png"
    panels = []

    # Panel 1 (Top-Left): 3 Monumental Mountain Buttress Walls (+Y outward cliff faces!)
    show_group([
        ("megacliff_wall_a", (-92.0, 0.0, 0.0), 0.0),
        ("megacliff_wall_b", ( -4.0, 0.0, 0.0), 0.0),
        ("megacliff_wall_c", ( 88.0, 0.0, 0.0), 0.0),
    ], ground_z=0.0)
    aim_camera(cam, cam_data, eye=(-18.0, 325.0, 52.0), target=(0.0, 0.0, 26.0), lens=36.0)
    panels.append(render_panel_to_array(scene, tmp_png))

    # Panel 2 (Top-Right): 2 Alpine Peak Spires + 3/4 side view of megacliff_wall_c showing -14m root & -Y taper!
    show_group([
        ("megacliff_spire_a", (-68.0, 0.0, 0.0), 0.0),
        ("megacliff_spire_b", (  0.0, 0.0, 0.0), 0.0),
        ("megacliff_wall_c",  ( 76.0, 0.0, 14.0), -68.0),
    ], ground_z=0.0)
    aim_camera(cam, cam_data, eye=(-16.0, 295.0, 56.0), target=(4.0, 0.0, 30.0), lens=36.0)
    panels.append(render_panel_to_array(scene, tmp_png))

    # Panel 3 (Bottom-Left): 3 Jagged Valley Ridge-Crest Outcrop Spines (Nyx-I meadow horizon view!)
    show_group([
        ("ridgecrest_spine_a", (-44.0, 0.0, 0.0), 0.0),
        ("ridgecrest_spine_b", (  0.0, 0.0, 0.0), 0.0),
        ("ridgecrest_spine_c", ( 46.0, 0.0, 0.0), 0.0),
    ], ground_z=0.0)
    aim_camera(cam, cam_data, eye=(-12.0, 148.0, 16.0), target=(2.0, 0.0, 7.0), lens=36.0)
    panels.append(render_panel_to_array(scene, tmp_png))

    # Panel 4 (Bottom-Right): 2 Coastal Sea-Cliff Ledges (+Y seaward faces) + hero close-up of ridgecrest_spine_a
    show_group([
        ("shorecliff_ledge_a", (-40.0, 0.0, 0.0), 0.0),
        ("shorecliff_ledge_b", (  2.0, 0.0, 0.0), 0.0),
        ("ridgecrest_spine_a", ( 44.0, 2.0, 0.0), 28.0),
    ], ground_z=0.0)
    aim_camera(cam, cam_data, eye=(-10.0, 138.0, 18.0), target=(2.0, 0.0, 6.0), lens=36.0)
    panels.append(render_panel_to_array(scene, tmp_png))

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    gap = 6
    out_w = pw * 2 + gap
    out_h = ph * 2 + gap
    canvas = np.full((out_h, out_w, 4), (0.06, 0.07, 0.08, 1.0), dtype=np.float32)
    canvas[ph + gap :, :pw, :] = panels[0]
    canvas[ph + gap :, pw + gap :, :] = panels[1]
    canvas[:ph, :pw, :] = panels[2]
    canvas[:ph, pw + gap :, :] = panels[3]

    out_img = bpy.data.images.new("CliffKitPreview", width=out_w, height=out_h, alpha=False)
    out_img.pixels.foreach_set(canvas.reshape(-1))
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    out_img.save_render(filepath=preview_path, scene=scene)
    bpy.data.images.remove(out_img)
    size_kb = os.path.getsize(preview_path) / 1024.0
    print(f"PREVIEW rendered: {preview_path} ({out_w}x{out_h}, {size_kb:.1f} KB)")


# --------------------------------------------------------------------------------------------------
# Main CLI Entry Point
# --------------------------------------------------------------------------------------------------

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build AAA Procedural Cliff & Rocky Outcrop Kit")
    parser.add_argument("--out-dir", default=DEFAULT_OUT_DIR, help="Output directory for GLBs and report.json")
    parser.add_argument("--preview", default="", help="Optional path to render 2x2 sunlit JPEG contact sheet")
    parser.add_argument("--only", default="", help="Optional comma-separated mesh names to build")
    return parser.parse_args(argv)


def main():
    args = parse_args()
    out_dir = os.path.abspath(args.out_dir)
    only = set(args.only.split(",")) if args.only else None
    os.makedirs(out_dir, exist_ok=True)

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    objects_by_name = {}
    entries = []
    total_tris = 0

    for spec in KIT_SPECS:
        if only is not None and spec["name"] not in only:
            continue
        t_mesh = time.time()
        rng = random.Random(spec["seed"])
        bm_raw = spec["builder"](spec, rng)
        obj = finalize_formation(bm_raw, spec)
        glb_path = os.path.join(out_dir, spec["name"] + ".glb")
        export_glb(obj, glb_path)
        info = measure_obj(obj, spec)
        info["file_bytes"] = os.path.getsize(glb_path)
        entries.append(info)
        objects_by_name[spec["name"]] = obj
        total_tris += info["triangles"]

        assert info["triangles"] > 0, f"{spec['name']} has 0 triangles"
        assert info["material_slots"] == [MATERIAL_NAME], f"{spec['name']} bad slots: {info['material_slots']}"
        assert "UVMap" in info["uv_layers"], f"{spec['name']} missing UVMap"
        assert info["root_depth_m"] >= spec["root_depth"] - 0.1, f"{spec['name']} root too shallow: {info['root_depth_m']}"

        sz = info["bounds_m"]["size"]
        print(
            f"CLIFF {spec['name']:20s} | {spec['category']:16s} | "
            f"{sz[0]:5.1f} x {sz[1]:5.1f} x {sz[2]:5.1f} m "
            f"(z: {info['bounds_m']['min'][2]:+.1f}..{info['bounds_m']['max'][2]:+.1f} m) | "
            f"{info['triangles']:5d} tris | {time.time() - t_mesh:.2f}s"
        )

    if only is None:
        report = {
            "kit": "nyx_cliff_kit",
            "version": 1,
            "blender_version": bpy.app.version_string,
            "units": "meters",
            "coordinate_system": "Z-up (glTF 2.0 Y-up on export, UE imports to Z-up)",
            "outward_cliff_axis": "+Y on megacliff_* and shorecliff_* (-Y is tapered mountain/shore anchor root)",
            "origin_convention": "Bottom-center at Z=0 ground embed plane; root skirt extends below Z=0 (-14m megacliffs, -5m ridgecrests/shorecliffs)",
            "material_slot": MATERIAL_NAME,
            "uv_meters_per_unit": UV_METERS_PER_UNIT,
            "normal_crease_angle_deg": SHARP_ANGLE_DEG,
            "mesh_count": len(entries),
            "total_triangles": total_tris,
            "meshes": entries,
        }
        report_path = os.path.join(out_dir, "report.json")
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        print(f"REPORT written: {report_path} ({len(entries)} meshes, {total_tris} total tris)")

    if args.preview:
        render_contact_sheet(objects_by_name, args.preview)

    print(f"DONE in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
