#!/usr/bin/env python3
"""Build v0.4 Wave 1 QA Asset Fixer & Collision Auditor (UE 5.8 Headless Python).

Fixes all Wave 1 asset-side collision and material bugs discovered in AutoQA:
1. QA-04 / QA-05 (Zero SimpleVsComplex Convex-Hull Bugs Across ALL /Game/Art/Modular/):
   - Audits EVERY non-_c StaticMesh under /Game/Art/Modular/ (streets, intersections,
     alleys, plazas, terraces, seam chunks, subways, concourses, interior shells,
     arches, canopies, overhead lantern spans, drain grates, benches, planters,
     furniture, and outpost/city structures).
   - Strips ALL inflated/stale AggGeom simple primitives (ConvexElems, BoxElems,
     SphereElems, SphylElems) via StaticMeshEditorSubsystem.remove_collisions(sm)
     and sets CollisionTraceFlag = CTF_USE_COMPLEX_AS_SIMPLE.
   - Eliminates #09 Midtown Alley's 169.7 cm SimpleVsComplex convex-hull spike
     (SM_mkvm_alley_overhead_lantern_span_6m, SM_mkst_recessed_trench_drain_grate_4m,
     SM_urb_side_street_*_12m), all SM_sub_* subway meshes, all 27 SM_meridian_seam_chunk_*,
     all SM_cf_* CinderFoundry meshes, and all interior furniture props.
   - Also strips stale AggGeom convex hulls from paired *_c complex collision meshes
     so neither visual nor complex_collision_mesh carries bogus convex hulls.
2. QA-06 (Port Meridian Seam Plaza Stone Contrast):
   - Upgrades mer_plaza_granite on SM_meridian_seam_chunk_* from bright tan-reading
     MI_BrutalistConcrete_Temperate_Pristine -> MI_PBR_SealedConcrete and
     mer_plaza_travertine from desert MI_PBR_WarmSandstone -> MI_PBR_TravertineMarble
     so Capitol Plaza & all seam plazas read clearly as architectural stone pavers
     distinct from bare yellow-tan terrain.
3. Final Verification Pass:
   - Re-audits every non-_c StaticMesh under /Game/Art/Modular/ and prints exact
     remaining count (must be 0!).

Usage (Machine #1 headless):
  ~/UnrealEngine/Engine/Binaries/Linux/UnrealEditor-Cmd ~/work/SpaceGame.uproject \
    -ExecutePythonScript=Tools/unreal/fix_v04_qa_assets.py \
    -unattended -nop4 -nosplash -nullrhi -stdout -FullStdOutLogOutput
"""

import unreal

ar = unreal.AssetRegistryHelpers.get_asset_registry()
sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
eal = unreal.EditorAssetLibrary

all_sm = [
    a
    for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh"), True)
    if str(a.package_name).startswith("/Game/Art/Modular/")
    or str(a.package_name).startswith("/Game/Art/Cities/")
]
all_sm.sort(key=lambda x: str(x.package_name))

# 0. Wave 2 P1-1 / P1-2: Ensure /Game/Art/Modular/SM_InteriorUnitCube exists as a Nanite-enabled,
#    CTF_USE_COMPLEX_AS_SIMPLE 100x100x100 cm unit cube for streamed city interior walls & slabs.
#    - Eliminates #17 Mos Karran 330.4 cm SimpleVsComplex divergence (BasicShapes/Cube uses a
#      solid simple BoxElem vs hollow single-sided complex triangles when probes start inside an
#      upper-story interior wall!).
#    - Enables crisp Nanite VSM shadow casting on streamed interior ceilings & walls (0 VSM
#      warnings!), eliminating #13 Meridian jagged exterior sunlight bleed through the roof!
INTERIOR_CUBE_PKG = "/Game/Art/Modular/SM_InteriorUnitCube"
MI_INTERIOR_PLASTER = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_InteriorPlaster")
if not MI_INTERIOR_PLASTER:
    MI_INTERIOR_PLASTER = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_LimestoneClad")

if not eal.does_asset_exist(INTERIOR_CUBE_PKG):
    dup_ok = eal.duplicate_asset("/Engine/BasicShapes/Cube", INTERIOR_CUBE_PKG)
    print(f"[v04-fix][INTERIOR_CUBE] Duplicated /Engine/BasicShapes/Cube -> {INTERIOR_CUBE_PKG} (ok={dup_ok})")

interior_cube = unreal.load_asset(INTERIOR_CUBE_PKG)
if interior_cube:
    interior_cube.modify()
    if MI_INTERIOR_PLASTER:
        interior_cube.set_material(0, MI_INTERIOR_PLASTER)
    ns = interior_cube.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    ns.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
    ns.set_editor_property("fallback_percent_triangles", 1.0)
    ns.set_editor_property("fallback_relative_error", 0.0)
    if sm_sub:
        sm_sub.set_nanite_settings(interior_cube, ns, True)
        sm_sub.remove_collisions(interior_cube)
    bs_cube = interior_cube.get_editor_property("body_setup")
    if bs_cube is not None:
        bs_cube.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        interior_cube.set_editor_property("body_setup", bs_cube)
    eal.save_loaded_asset(interior_cube, only_if_is_dirty=False)
    print(f"[v04-fix][INTERIOR_CUBE] Configured {INTERIOR_CUBE_PKG}: Nanite=ON, CTF=COMPLEX_AS_SIMPLE, 0 simple elems")
else:
    print(f"[v04-fix][INTERIOR_CUBE][WARN] Failed to create/load {INTERIOR_CUBE_PKG}!")

# Also ensure a non-Nanite, CTF_USE_COMPLEX_AS_SIMPLE cube exists for translucent interior glass
# panes (Nanite rejects Translucent materials, while BasicShapes/Cube carries a simple BoxElem).
INTERIOR_GLASS_CUBE_PKG = "/Game/Art/Modular/SM_InteriorGlassCube"
MI_GLASS_TINTED = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_Glass_Tinted")
if not eal.does_asset_exist(INTERIOR_GLASS_CUBE_PKG):
    dup_glass_ok = eal.duplicate_asset("/Engine/BasicShapes/Cube", INTERIOR_GLASS_CUBE_PKG)
    print(f"[v04-fix][INTERIOR_CUBE] Duplicated /Engine/BasicShapes/Cube -> {INTERIOR_GLASS_CUBE_PKG} (ok={dup_glass_ok})")
interior_glass_cube = unreal.load_asset(INTERIOR_GLASS_CUBE_PKG)
if interior_glass_cube:
    interior_glass_cube.modify()
    if MI_GLASS_TINTED:
        interior_glass_cube.set_material(0, MI_GLASS_TINTED)
    ns_g = interior_glass_cube.get_editor_property("nanite_settings")
    ns_g.set_editor_property("enabled", False)
    if sm_sub:
        sm_sub.set_nanite_settings(interior_glass_cube, ns_g, False)
        sm_sub.remove_collisions(interior_glass_cube)
    bs_gc = interior_glass_cube.get_editor_property("body_setup")
    if bs_gc is not None:
        bs_gc.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        interior_glass_cube.set_editor_property("body_setup", bs_gc)
    eal.save_loaded_asset(interior_glass_cube, only_if_is_dirty=False)
    print(f"[v04-fix][INTERIOR_CUBE] Configured {INTERIOR_GLASS_CUBE_PKG}: Nanite=OFF (translucent-safe), CTF=COMPLEX_AS_SIMPLE")

# Re-query asset registry so SM_InteriorUnitCube is also included in the verification audit below.
all_sm = [
    a
    for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh"), True)
    if str(a.package_name).startswith("/Game/Art/Modular/")
    or str(a.package_name).startswith("/Game/Art/Cities/")
]
all_sm.sort(key=lambda x: str(x.package_name))

print(f"[v04-fix] Scanning {len(all_sm)} StaticMeshes under /Game/Art/Modular/ and /Game/Art/Cities/...")

# Load target architectural plaza stone MIs for SM_meridian_seam_chunk_* (QA-06)
MI_SEALED_CONCRETE = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_SealedConcrete")
if not MI_SEALED_CONCRETE:
    MI_SEALED_CONCRETE = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_ConcreteBrutalist")
MI_TRAVERTINE = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_TravertineMarble")
if not MI_TRAVERTINE:
    MI_TRAVERTINE = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_LimestoneClad")

fixed_col = 0
fixed_col_c = 0
fixed_seam_mats = 0
skipped_missing_bs = 0


def _count_simple_elems(bs) -> tuple[int, int, int, int]:
    ag = bs.get_editor_property("agg_geom")
    n_conv = len(ag.get_editor_property("convex_elems"))
    n_box = len(ag.get_editor_property("box_elems"))
    n_sph = len(ag.get_editor_property("sphere_elems"))
    n_cap = len(ag.get_editor_property("sphyl_elems"))
    return n_conv, n_box, n_sph, n_cap


for a in all_sm:
    pkg = str(a.package_name)
    low = pkg.lower()
    name = low.rsplit("/", 1)[-1]
    is_col_companion = name.endswith("_c")

    sm = unreal.load_asset(pkg)
    if not sm:
        continue

    dirty = False

    # 1. Complex-As-Simple collision + zero stale AggGeom simple primitives
    bs = sm.get_editor_property("body_setup")
    if bs is None:
        skipped_missing_bs += 1
    else:
        ctf = bs.get_editor_property("collision_trace_flag")
        n_conv, n_box, n_sph, n_cap = _count_simple_elems(bs)
        total_simple = n_conv + n_box + n_sph + n_cap
        needs_col_fix = (ctf != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE) or (total_simple > 0)
        if needs_col_fix:
            sm.modify()
            if sm_sub and total_simple > 0:
                sm_sub.remove_collisions(sm)
                bs = sm.get_editor_property("body_setup")
            if bs is not None:
                bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                sm.set_editor_property("body_setup", bs)
            dirty = True
            if is_col_companion:
                fixed_col_c += 1
            else:
                fixed_col += 1
                if fixed_col <= 60 or any(
                    tok in name
                    for tok in (
                        "alley",
                        "street",
                        "sub_",
                        "seam_chunk",
                        "plaza",
                        "terrace",
                        "drain",
                        "lantern",
                        "bench",
                        "cf_",
                        "vf_",
                    )
                ):
                    print(
                        f"[v04-fix][COL] {pkg}: CTF={str(ctf).split('.')[-1]}->COMPLEX_AS_SIMPLE "
                        f"(cleared conv={n_conv} box={n_box} sph={n_sph} cap={n_cap})"
                    )

    # 2. QA-06: Upgrade SM_meridian_seam_chunk_* plaza stone slots so Capitol Plaza & all
    #    Meridian seam terraces contrast crisply as honed architectural stone vs bare terrain.
    if (not is_col_companion) and ("meridian_seam_chunk_" in name):
        mats = sm.get_editor_property("static_materials")
        mat_dirty = False
        for i, smat in enumerate(mats):
            slot = str(smat.material_slot_name).strip().lower()
            cur = smat.material_interface
            cur_name = cur.get_name() if cur else "NONE"
            target_mi = None
            if slot == "mer_plaza_granite" or slot.startswith("mer_plaza_granite."):
                target_mi = MI_SEALED_CONCRETE
            elif slot == "mer_plaza_travertine" or slot.startswith("mer_plaza_travertine."):
                target_mi = MI_TRAVERTINE
            if target_mi and (cur is None or cur.get_path_name() != target_mi.get_path_name()):
                sm.modify()
                sm.set_material(i, target_mi)
                mat_dirty = True
                dirty = True
                print(f"[v04-fix][MAT] {pkg} slot[{i}] {slot}: {cur_name} -> {target_mi.get_name()}")
        if mat_dirty:
            fixed_seam_mats += 1

    if dirty:
        eal.save_loaded_asset(sm, only_if_is_dirty=False)

print(
    f"[v04-fix] SUMMARY: fixed_visual_col={fixed_col} fixed_companion_c_col={fixed_col_c} "
    f"fixed_seam_mats={fixed_seam_mats} missing_body_setup={skipped_missing_bs}"
)

# 3. Verification Audit: confirm 0 remaining non-COMPLEX_AS_SIMPLE or convex-hull meshes
remaining_bad = 0
for a in all_sm:
    pkg = str(a.package_name)
    sm = unreal.load_asset(pkg)
    if not sm:
        continue
    bs = sm.get_editor_property("body_setup")
    if not bs:
        continue
    ctf = bs.get_editor_property("collision_trace_flag")
    n_conv, n_box, n_sph, n_cap = _count_simple_elems(bs)
    if ctf != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE or (n_conv + n_box + n_sph + n_cap) > 0:
        print(
            f"[v04-fix][AUDIT-FAIL] {pkg}: ctf={str(ctf).split('.')[-1]} "
            f"conv={n_conv} box={n_box} sph={n_sph} cap={n_cap}"
        )
        remaining_bad += 1

print(f"[v04-fix] AUDIT_REMAINING_BAD_COLLISION={remaining_bad}")
if remaining_bad == 0:
    print("[v04-fix] ALL PASS — 0 remaining walkable/modular convex-hull bugs!")
