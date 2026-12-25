"""Brings more of the hair, brows and beards that come with MetaHuman Creator into the game and fits them to the residents' heads.

The plugin is there in the editor only, so a style is copied with its cards and textures. The first step of detail stays
single hairs, which the game shows on the few nearest people; it wears the cards of the same step on everybody else, and
all further steps are cards. All share one set of hair materials. SpaceMetaHuman.cpp finds a style by the binding made
here for the head: PopulationFits/GB_<head>_crown_<style>. The lists below are repeated there. The assembled cast came
with cards only, so each of them gets its own styles once more, with their hairs.

  import_hair_styles.py [style ...]
"""
import json
from pathlib import Path
import sys

PLUGIN = "/MetaHumanCharacter/Optional/Grooms"
CROWN = "/Game/MetaHumans/MHC_crown"
FITS = "/Game/MetaHumans/PopulationFits"
SHARED = "/Game/MetaHumans/MHC_mechanic/Grooms/MI_WI_Hair_S_Coil_Hair"
# (Close crops are left out: their scalp is painted on the head they were made for.)
MEN = ("Hair_S_Casual", "Hair_S_Clean", "Hair_S_Messy", "Hair_S_SlickBack", "Hair_S_SweptUp", "Hair_S_BrushCut",
       "Hair_S_RecedeMessy", "Hair_S_SideSweptFringe", "Hair_S_AfroFade", "Hair_M_TwistedBraids")
WOMEN = ("Hair_S_Pixie", "Hair_S_LowPonytail", "Hair_S_Updo", "Hair_S_UpdoBuns", "Hair_M_BobMessy", "Hair_M_BobCurly",
         "Hair_M_BobSlick", "Hair_L_Straight", "Hair_L_AfroCurly", "Hair_M_TwistedBraids")
# Six styles of the cast also go to strangers, as cards only: at arm's length a curly fade ended in black tufts on bare skin. With a fit to
# the stranger's head they come with their hairs. (WithHairs in SpaceMetaHuman.cpp finds them; no list to repeat there.)
CAST_MEN = ("Hair_S_CurlyFade", "Hair_M_Layered", "Hair_M_SideSweptFringe")
CAST_WOMEN = ("Hair_S_Coil", "Hair_S_BobLayered", "Hair_L_StraightBangs")
# (Left out: the thinnest pair, of which nothing is left on cards, and the one with a shaved slit.)
BROWS_MEN = ("Eyebrows_M_Natural", "Eyebrows_M_Full", "Eyebrows_M_Messy", "Eyebrows_M_FlatThick", "Eyebrows_M_Thick",
             "Eyebrows_M_Unruly", "Eyebrows_M_Dense", "Eyebrows_M_Wide")
BROWS_WOMEN = ("Eyebrows_M_Natural", "Eyebrows_M_Full", "Eyebrows_M_Fine", "Eyebrows_M_SlightArch", "Eyebrows_M_Swept",
               "Eyebrows_M_Shaded", "Eyebrows_S_Shaded", "Eyebrows_L_Shaded")
# A beard goes with the moustache on the same place of the other list.
BEARDS = ("Beard_S_Stubble", "Beard_M_Stubble", "Beard_S_Full", "Beard_S_Uneven", "Beard_S_Curly", "Beard_L_Full")
MUSTACHES = ("Mustache_S_Stubble", "Mustache_M_Stubble", "Mustache_S_Full", "Mustache_S_Uneven", "Mustache_S_Curly", "Mustache_L_Full")
# Kind of a style by its first word: the plugin's folder, and the materials of the cast that all copies of it share.
KINDS = {
    "Hair": ("Hair", SHARED, SHARED+"_Cards", SHARED+"_Helmet"),
    "Eyebrows": ("Eyebrows", "/Game/MetaHumans/MHC_mechanic/Grooms/MI_WI_Eyebrows_M_SlightArch_Hair",
                 "/Game/MetaHumans/MHC_mechanic/Grooms/MI_WI_Eyebrows_M_SlightArch_Facial_Hair", ""),
}
for _word, _folder in (("Beard", "Beards"), ("Goatee", "Beards"), ("Mustache", "Mustaches")):
    KINDS[_word] = (_folder, "/Game/MetaHumans/MHC_dock_master/Grooms/MI_WI_Beard_S_PencilThin_Hair",
                    "/Game/MetaHumans/MHC_dock_master/Grooms/MI_WI_Beard_S_PencilThin_Facial_Hair",
                    "/Game/MetaHumans/MHC_dock_master/Grooms/MI_WI_Mustache_S_Curly_Hair_Helmet")
# The masks for the cards of the lashes: each head came with an empty one. (GiveLashes in SpaceMetaHuman.cpp.)
LASHES = ("S_Sparse", "S_Thin", "S_Fine", "L_SlightCurl")
SKIP = ("Heavyset",)       # nobody is that build any more


def heads(manifests):
    """(name of the head, its mesh, its styles)"""
    for one in json.loads((manifests/"crowd_sample_manifest.json").read_bytes())["characters"]:
        if not one["folder"].startswith(SKIP):
            name = one["face"].split(".")[-1].removeprefix("SKM_MHC_").removesuffix("_FaceMesh")
            yield name, one["face"].split(".")[0], (WOMEN+CAST_WOMEN+BROWS_WOMEN if one["gender"] == "female" else MEN+CAST_MEN+BROWS_MEN+BEARDS+MUSTACHES)
    cast = json.loads((manifests/"cast.json").read_bytes())["roles"]
    # (Who has a close-up portrait has the hairs already.)
    portraits = json.loads((manifests.parent/"Data/Portraits.json").read_bytes())
    for role, one in cast.items():
        if one.get("face") and role not in portraits:
            own = tuple(g["groom"].split(".")[-1] for g in one["grooms"])
            # (The two merchants came without a style and with that thinnest pair of brows.)
            yield role, one["face"].split(".")[0], WOMEN+CAST_WOMEN+BROWS_WOMEN if role in ("trader", "merchant") else own


def styles_worn(manifests):
    return sorted({style for _, _, styles in heads(manifests) for style in styles})


def main():
    import unreal
    assets = unreal.EditorAssetLibrary
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([PLUGIN, "/MetaHumanCharacter/Textures/Eyelashes"], True)

    def copy(package, folder):
        """(The editor's advanced copy refuses everything that comes with the engine, so each file is copied alone.)"""
        made = f"{folder}/{package.rsplit('/', 1)[1]}"
        new = assets.load_asset(made) if assets.does_asset_exist(made) else assets.duplicate_asset(package, made)
        if not new:
            raise RuntimeError(f"{package} was not copied")
        return new

    def save(asset):
        if not assets.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"{asset.get_path_name()} was not saved")

    def own(package):
        """Nothing in the packaged game may ask for the plugin."""
        options = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
        registry.scan_modified_asset_files([unreal.Paths.convert_relative_path_to_full(
            unreal.Paths.project_content_dir()) + package.removeprefix("/Game/") + ".uasset"])
        left = [str(d) for d in registry.get_dependencies(package, options) or () if str(d).startswith("/MetaHumanCharacter")]
        if left:
            raise RuntimeError(f"{package} still needs {left[:4]}")

    def head_for(donor):
        """The bare head a style was combed on, with a skeleton of its own and without what only its editor needs."""
        path = f"{CROWN}/Face/{donor.rsplit('/', 1)[1]}"
        if not assets.does_asset_exist(path):
            bones = assets.load_asset(donor).get_editor_property("skeleton").get_path_name().split(".")[0]
            head, bones = copy(donor, CROWN+"/Face"), copy(bones, CROWN+"/Face")
            head.call_method("SetSkeleton", (bones,))
            if head.get_editor_property("skeleton") != bones:
                raise RuntimeError(f"{path} kept the plugin's skeleton")
            for name, empty in (("physics_asset", None), ("post_process_anim_blueprint", None), ("default_animating_rig", None), ("asset_user_data", [])):
                try:
                    head.set_editor_property(name, empty)
                except Exception as error:      # (own() below says whether it mattered)
                    unreal.log_warning(f"[hair] {path}: {name} stays: {error}")
            plain = assets.load_asset("/Engine/EngineMaterials/WorldGridMaterial")
            skins = list(head.get_editor_property("materials"))
            for skin in skins:
                skin.set_editor_property("material_interface", plain)
            head.set_editor_property("materials", skins)
            save(bones)
            save(head)
        own(path)
        return assets.load_asset(path)

    def styled(style):
        """The groom with its own cards, helmets and textures."""
        path = f"{CROWN}/Grooms/{style}"
        if assets.does_asset_exist(path):
            return assets.load_asset(path)
        folder, parts = f"{PLUGIN}/GroomAssets/{KINDS[style.split('_')[0]][0]}/{style}", {}
        for found in registry.get_assets_by_path(folder, recursive=False):
            package = str(found.package_name)
            parts[package] = copy(package, CROWN+"/Grooms")
        groom = parts.pop(f"{folder}/{style}")

        def mine(old):
            if old is None:
                return None
            package = old.get_path_name().split(".")[0]
            if package not in parts and package.startswith(PLUGIN):     # (a part lent by another style)
                parts[package] = copy(package, CROWN+"/Grooms")
            return parts.get(package, old)
        for name in ("hair_groups_cards", "hair_groups_meshes"):
            pieces = list(groom.get_editor_property(name))
            for piece in pieces:
                piece.set_editor_property("imported_mesh", mine(piece.get_editor_property("imported_mesh")))
                look = piece.get_editor_property("textures")
                look.set_editor_property("textures", [mine(t) for t in look.get_editor_property("textures")])
                piece.set_editor_property("textures", look)
            groom.set_editor_property(name, pieces)
        for part in parts.values():
            save(part)
        return groom

    for lash in LASHES:
        name = f"T_Eyelashes_{lash}_Coverage"
        if not assets.does_asset_exist(f"{CROWN}/Lashes/{name}"):
            save(copy(f"/MetaHumanCharacter/Textures/Eyelashes/{name}", CROWN+"/Lashes"))
    manifests = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))/"MetaHumans"
    wanted = sys.argv[1:] or styles_worn(manifests)
    failed, made = [], 0
    for style in wanted:
        try:
            fits = [f"{PLUGIN}/Bindings/{KINDS[style.split('_')[0]][0]}/{style}{end}" for end in ("_Binding", "")]      # (two of them go without the ending)
            binding = assets.load_asset(next(f for f in fits if assets.does_asset_exist(f)))
            source = head_for(binding.get_editor_property("source_skeletal_mesh").get_path_name().split(".")[0])
            path = f"{CROWN}/Grooms/{style}"
            groom = styled(style)
            slots = list(groom.get_editor_property("hair_groups_materials"))
            for slot in slots:
                name = f"{slot.get_editor_property('slot_name')} {slot.get_editor_property('material').get_name()}"
                _, hairs, cards, helmet = KINDS[style.split("_")[0]]
                look = cards if "Card" in name or "Facial" in name else helmet if "Helmet" in name or "Mesh" in name else hairs
                slot.set_editor_property("material", assets.load_asset(look or cards))
            groom.set_editor_property("hair_groups_materials", slots)
            carded = {(c.get_editor_property("group_index"), c.get_editor_property("lod_index")) for c in groom.get_editor_property("hair_groups_cards")}
            helmets = {(c.get_editor_property("group_index"), c.get_editor_property("lod_index")) for c in groom.get_editor_property("hair_groups_meshes")}
            covered = {lod for _, lod in carded | helmets}
            groups = list(groom.get_editor_property("hair_groups_lod"))
            hidden = 0
            for index, group in enumerate(groups):
                lods = list(group.get_editor_property("lods"))
                for lod, detail in enumerate(lods):
                    if lod == 0:        # single hairs, for whoever stands close
                        detail.set_editor_property("geometry_type", unreal.GroomGeometryType.STRANDS)
                        detail.set_editor_property("visible", True)
                        continue
                    if detail.get_editor_property("geometry_type") == unreal.GroomGeometryType.STRANDS:
                        if (index, lod) not in carded:
                            # Down and flyaway hairs come as strands only. The game draws cards: that group stays off, the other carries the style.
                            # (Stubble has none anywhere: there is nothing of it left to see further off.)
                            if covered and lod not in covered:
                                raise RuntimeError(f"no cards at all at step {lod}")
                            detail.set_editor_property("visible", False)
                            hidden += 1
                            continue
                        detail.set_editor_property("geometry_type", unreal.GroomGeometryType.CARDS)
                group.set_editor_property("lods", lods)
            groom.set_editor_property("hair_groups_lod", groups)
            save(groom)
            own(path)
            unreal.log(f"[hair] {style}: {len(slots)} materials, {len(groups)} groups, hairs near, {hidden} further steps of them left off, cards {sorted(lod for _, lod in carded)}, from {source.get_name()}")

            for head, face, styles in heads(manifests):
                if style not in styles:
                    continue
                fit = f"{FITS}/GB_{head}_crown_{style}"
                # (Cooking fits it anew to a groom that has changed. Deleted and made again it came back as "<fit>1", which nobody looks for.)
                if assets.does_asset_exist(fit):
                    continue
                target = assets.load_asset(face)
                bound = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(fit, groom, target, 100, source, 0)
                if not bound or bound.get_editor_property("target_skeletal_mesh") != target or not assets.save_loaded_asset(bound, only_if_is_dirty=False):
                    raise RuntimeError(f"no binding {fit}")
                made += 1
        except Exception as error:      # (one bad style must not cost the others: without its bindings nobody wears it)
            failed.append(style)
            unreal.log_warning(f"[hair] {style} left out: {error}")
            if not made and len(failed) == 3:      # what stops the first three stops them all
                raise
        unreal.SystemLibrary.collect_garbage()
    unreal.log(f"[hair] {len(wanted)-len(failed)} of {len(wanted)} styles, {made} bindings, left out: {failed}")
    if failed and len(failed) == len(wanted):
        raise RuntimeError("no hairstyle came through")


if __name__ == "__main__":
    main()
