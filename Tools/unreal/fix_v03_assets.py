"""Build v0.3 One-Pass UE 5.8 Asset Fixer:
1. Bug 1 (Pad/Ramp Collision): Sets CTF_USE_COMPLEX_AS_SIMPLE & clears inflated ConvexElems on ALL
   landing pads, aprons, ramps, stairs, walkways, bridges, and cargo decks in /Game/Art/Modular/
   (fixing SM_rf3_cargo_pad_apron_36m's +3.11m convex-hull trampoline at Valehaven + 7 other pads!).
2. Bug 2 & 4 (Translucent-on-Nanite): Replaces BLEND_Translucent slots (MI_PBR_Glass_Tinted, M_glass,
   MI_PBR_WaterBasin) on Nanite architectural StaticMeshes with opaque PBR equivalents (MI_PBR_ArchGlass_CurtainWall
   / MI_PBR_WaterBasin_Opaque) -> zero Invalid-material warnings & zero forced fallback.
3. Bug 3 & 4 (100% Natural Assets Nanite + Zero Multi-LOD Thinning): Enables Nanite + PreserveArea
   on all remaining non-Nanite natural meshes (/Game/Planet/Trees, /Game/Planet/Cover, /Game/Planet/Cliffs)
   and strips legacy multi-LOD chains so Nanite owns continuous micro-polygon detail and zero trees/cover
   overflow the VSM Non-Nanite Marking Job Queue.
"""

import unreal

ar = unreal.AssetRegistryHelpers.get_asset_registry()
sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
eal = unreal.EditorAssetLibrary

all_sm = [
    a for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh"), True)
    if str(a.package_name).startswith("/Game/")
]

arch_glass_opaque = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall")
water_opaque = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_WaterBasin_Opaque")
if not water_opaque:
    water_opaque = unreal.load_asset("/Game/Materials/PBR/Instances/MI_PBR_AccentTeal")

# --- 1. Bug 1: Pad/Apron/Ramp/Stair/Walkway Complex-As-Simple Collision ---
PAD_TOKENS = ("pad", "apron", "ramp", "stair", "gangway", "catwalk", "walkway", "bridge", "cargo_deck")
PAD_EXCLUDE = ("padded_", "_c")

fixed_pads = 0
for a in sorted(all_sm, key=lambda x: str(x.package_name)):
    p = str(a.package_name)
    low = p.lower()
    if not low.startswith("/game/art/modular/"):
        continue
    name = low.rsplit("/", 1)[-1]
    if name.endswith("_c") or any(ex in name for ex in ("padded_",)):
        continue
    if not any(tok in name for tok in PAD_TOKENS):
        continue
    sm = unreal.load_asset(p)
    if not sm:
        continue
    bs = sm.get_editor_property("body_setup")
    if not bs:
        continue
    ctf = bs.get_editor_property("collision_trace_flag")
    ag = bs.get_editor_property("agg_geom")
    n_conv = len(ag.get_editor_property("convex_elems"))
    n_box = len(ag.get_editor_property("box_elems"))
    n_sph = len(ag.get_editor_property("sphere_elems"))
    needs_fix = (ctf != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE) or (n_conv + n_box + n_sph > 0)
    if needs_fix:
        sm.modify()
        if sm_sub and (n_conv + n_box + n_sph > 0):
            sm_sub.remove_collisions(sm)
            bs = sm.get_editor_property("body_setup")
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        sm.set_editor_property("body_setup", bs)
        eal.save_loaded_asset(sm, only_if_is_dirty=False)
        fixed_pads += 1
        print("[v03-fix][PAD] %s: CTF=%s->COMPLEX_AS_SIMPLE, cleared conv=%d box=%d sph=%d" % (
            p, str(ctf).split(".")[-1], n_conv, n_box, n_sph))

print("[v03-fix] Total pads/ramps/stairs/aprons fixed: %d" % fixed_pads)

# --- 2. Bug 2 & 4: Strip Translucent Materials on Nanite Architectural Meshes ---
fixed_trans = 0
for a in sorted(all_sm, key=lambda x: str(x.package_name)):
    p = str(a.package_name)
    if not (p.startswith("/Game/Art/Modular/") or p.startswith("/Game/Art/Cities/") or p.startswith("/Game/Places/")):
        continue
    sm = unreal.load_asset(p)
    if not sm:
        continue
    ns = sm.get_editor_property("nanite_settings")
    if not ns.enabled:
        continue
    mats = sm.get_editor_property("static_materials")
    dirty = False
    for i, smat in enumerate(mats):
        mi = smat.material_interface
        if not mi:
            continue
        try:
            base = mi.get_base_material() if hasattr(mi, "get_base_material") else mi
            bm = str(base.get_editor_property("blend_mode")).upper()
        except Exception:
            continue
        if "TRANSLUCENT" in bm:
            mname = mi.get_name().lower()
            repl = water_opaque if "water" in mname else arch_glass_opaque
            if repl:
                sm.set_material(i, repl)
                dirty = True
                print("[v03-fix][TRANS] %s slot[%d] %s: %s -> %s" % (
                    p, i, smat.material_slot_name, mi.get_name(), repl.get_name()))
    if dirty:
        sm.modify()
        eal.save_loaded_asset(sm, only_if_is_dirty=False)
        fixed_trans += 1

print("[v03-fix] Total translucent-on-Nanite meshes fixed: %d" % fixed_trans)

# --- 3. Bug 3 & 4: 100% Natural Assets -> Nanite + PreserveArea + Single LOD (Zero Old LOD Thinning) ---
NAT_FOLDERS = ("/Game/Planet/Trees", "/Game/Planet/Cover", "/Game/Planet/Cliffs", "/Game/Art/Megascans")
fixed_nat = 0
for a in sorted(all_sm, key=lambda x: str(x.package_name)):
    p = str(a.package_name)
    if not any(p.startswith(f) for f in NAT_FOLDERS):
        continue
    sm = unreal.load_asset(p)
    if not sm:
        continue
    ns = sm.get_editor_property("nanite_settings")
    low = p.lower()
    is_foliage = (
        "/trees/" in low or "/plants/" in low
        or any(k in low for k in ("grass", "fern", "flower", "bush", "plant", "tree", "shrub", "branch", "alder", "spruce"))
    )
    dirty = False
    if not ns.enabled:
        ns.enabled = True
        ns.fallback_target = unreal.NaniteFallbackTarget.PERCENT_TRIANGLES
        ns.fallback_percent_triangles = 0.25
        dirty = True
    if is_foliage and hasattr(ns, "shape_preservation"):
        if ns.shape_preservation != unreal.NaniteShapePreservation.PRESERVE_AREA:
            ns.shape_preservation = unreal.NaniteShapePreservation.PRESERVE_AREA
            dirty = True
    # Remove legacy multi-LOD chains on newly Nanite natural assets so Nanite owns continuous detail cleanly.
    if sm.get_num_lods() > 1 and (p.startswith("/Game/Planet/") or p.startswith("/Game/Art/Megascans/")):
        try:
            if sm_sub:
                sm_sub.remove_lods(sm)
                dirty = True
        except Exception as e:
            print("[v03-fix][WARN] remove_lods failed on %s: %s" % (p, e))
    if dirty:
        sm.modify()
        if sm_sub:
            sm_sub.set_nanite_settings(sm, ns, apply_changes=True)
        else:
            sm.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(sm, only_if_is_dirty=False)
        fixed_nat += 1
        print("[v03-fix][NAT] %s: nanite=True lods=%d foliage=%s" % (p, sm.get_num_lods(), is_foliage))

print("[v03-fix] Total natural meshes upgraded to Nanite/single-LOD: %d" % fixed_nat)
print("[v03-fix] ALL DONE!")
