"""Install the six existing Kharis rosettes in place, including their native PBR atlas.

Requires Tools/assets/prepare_desert_succulents.py and its texture maps. Use
an editor process with no loaded levels, just like import_woodland.py.
"""
import hashlib
import json
from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content as content
import import_downloaded_megascans as library
import import_v7_articulated_ships as kit
from repair_shared_materials import backup

SOURCE = Path(content.PROJECT) / "SourceAssets/generated/desert_succulents"
TARGET = "/Game/Planet/Cover"
SPECIES = "cheiridopsis_succulent"
VARIANTS = tuple(SPECIES + "_" + suffix for suffix in "defghi")
CHANNELS = {"D": "color", "N": "normal", "ARM": "masks", "Alpha": "masks"}


def keep_previous(package):
    if content.ASSETS.does_asset_exist(package):
        backup(package)


def maps():
    textures = {}
    for label, kind in CHANNELS.items():
        name = "T_Cheiridopsis_" + label
        src = SOURCE / "maps" / (name + ".png")
        keep_previous(TARGET + "/" + name)
        texture = library.import_scan_texture(src, TARGET, name, kind, 0)
        if texture.get_path_name().split(".")[0] != TARGET + "/" + name:
            raise RuntimeError("Unexpected package for " + name)
        if (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) != (4096, 4096):
            raise RuntimeError("Atlas unexpectedly resized " + name)
        if texture.get_editor_property("srgb") != (label == "D"):
            raise RuntimeError("Incorrect colour space " + name)
        if label == "N" and texture.get_editor_property("flip_green_channel"):
            raise RuntimeError("DirectX normal flipped " + name)
        if label == "Alpha":
            texture.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            texture.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(content.CLIP, 0., 0., 0.))
            if not content.ASSETS.save_loaded_asset(texture, only_if_is_dirty=False):
                raise RuntimeError("Cannot save flower cutout")
        textures[label] = texture
    return textures


def surface(textures, flower):
    name = "M_" + SPECIES + ("_flower" if flower else "")
    keep_previous(TARGET + "/" + name)
    mat, path = content.material_asset(TARGET, name)
    mp = unreal.MaterialProperty
    mode = unreal.BlendMode
    model = unreal.MaterialShadingModel
    # Leaves are actual closed geometry. Using the flower's alpha on
    # them removed entire sides at atlas seams and on smaller mips.
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_nanite", True)
    content.EDIT.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    mat.set_editor_property("blend_mode", mode.BLEND_MASKED if flower else mode.BLEND_OPAQUE)
    mat.set_editor_property("shading_model", model.MSM_TWO_SIDED_FOLIAGE if flower else model.MSM_DEFAULT_LIT)
    albedo = content.texture_sample(mat, textures["D"], "color", 0)
    normal = content.texture_sample(mat, textures["N"], "normal", 270)
    arm = content.texture_sample(mat, textures["ARM"], "data", 550)
    connect = content.connect_property
    connect(albedo, "RGB", mp.MP_BASE_COLOR)
    connect(normal, "RGB", mp.MP_NORMAL)
    connect(arm, "R", mp.MP_AMBIENT_OCCLUSION)
    connect(arm, "G", mp.MP_ROUGHNESS)
    connect(arm, "B", mp.MP_METALLIC)
    if flower:
        mat.set_editor_property("opacity_mask_clip_value", content.CLIP)
        mask = content.texture_sample(mat, textures["Alpha"], "gray", 830)
        connect(mask, "R", mp.MP_OPACITY_MASK)
        light = content.expr(mat, unreal.MaterialExpressionMultiply, -320, 1050)
        content.connect(albedo, "RGB", light, "A")
        content.connect(content.constant(mat, .33, 1050), "", light, "B")
        connect(light, "", mp.MP_SUBSURFACE_COLOR)
    return content.finish(mat, path)


def install():
    """Return the canonical paths, also used to protect the assets on a clean rebuild."""
    report = json.loads((SOURCE / "report.json").read_text(encoding="utf-8"))
    variants = {v["name"]: v for v in report["variants"]}
    active = [variants[name] for name in VARIANTS]
    for src in ([SOURCE / v["file"] for v in active] +
                [SOURCE / "maps" / ("T_Cheiridopsis_" + k + ".png") for k in CHANNELS]):
        if not src.is_file():
            raise FileNotFoundError(src)
    textures = maps()
    looks = {SPECIES: surface(textures, False), SPECIES + "_flower": surface(textures, True)}
    assets = content.ASSETS
    installed = set()
    for rec in active:
        dest = TARGET + "/" + rec["mesh"]
        src = SOURCE / rec["file"]
        tag = hashlib.sha256(b"clean-rosette-1" + src.read_bytes()).hexdigest()
        installed.add(dest)
        if content.up_to_date([dest], tag):
            continue
        keep_previous(dest)
        # Validate staging before replacing the old asset. No placement
        # rule depends on import order or material slot order.
        mesh = content.import_mesh(str(src), "/Game/_RosetteImport")
        slots = mesh.get_editor_property("static_materials")
        if len(slots) != len(rec["slots"]):
            raise ValueError(rec["name"] + " missing a material slot")
        assigned = set()
        for i, slot in enumerate(slots):
            actual = str(slot.get_editor_property("material_slot_name")).lower()
            key = SPECIES + "_flower" if "flower" in actual else SPECIES
            assigned.add(key)
            mesh.set_material(i, looks[key])
        if assigned != set(rec["slots"]):
            raise ValueError(rec["name"] + " wrongly named slots " + str(assigned))
        kit._strip_all_mesh_collision(mesh)
        content.without_distance_field(mesh)
        kit.imk._configure_nanite_mesh(mesh, fallback_pct=1.)
        if not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
            raise RuntimeError("Nanite disabled " + dest)
        bounds = mesh.get_bounding_box()
        size = [getattr(bounds.max, c)-getattr(bounds.min, c) for c in "xyz"]
        if any(abs(dim-100.*ref) > .35 for dim, ref in zip(size, rec["size_m"])):
            raise ValueError(f"{dest} wrong size {size} cm")
        if abs(bounds.min.z + 100.*rec["below_plane_m"]) > .25:
            raise ValueError(f"{dest} root moved to {bounds.min.z} cm")
        count = mesh.get_num_triangles(0)
        if abs(count - rec["triangles"]) > max(2, .01*rec["triangles"]):
            raise ValueError(f"{dest} lost geometry {count} / {rec['triangles']}")
        content.move_asset(mesh, dest)
        mesh = assets.load_asset(dest)
        assets.set_metadata_tag(mesh, "SourceStamp", tag)
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(dest)
        unreal.log(f"[rosette] {dest}: {len(slots)} slots, {count} triangles, base={bounds.min.z:.2f} cm")
    return installed


if __name__ == "__main__":
    unreal.log(f"[rosette] installed {len(install())} variants")

