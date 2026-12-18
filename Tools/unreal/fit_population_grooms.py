"""Transfer the project's groom cards onto actual resident faces in Unreal.

Create the bindings after importing the assembled cast and the Crowd Sample
pack. Reuse an existing binding only when the groom, donor and target match.
Set SPACEGAME_FIT_HEADS to a comma-separated list of model names or
SPACEGAME_FIT_GROUP to brows, hair or beard to build in smaller batches.
"""
import json
import os
from pathlib import Path
import time

ROOT = "/Game/MetaHumans/PopulationFits"
MALE_STYLES = {"dock_master", "engineer", "meridian_citizen_a", "colonist"}
FEMALE_STYLES = {"senate_aide", "mechanic", "medbay_medic"}


def fits(manifests, group="", heads=()):
    residents = json.loads((manifests/"crowd_sample_manifest.json").read_bytes())["characters"]
    cast = json.loads((manifests/"cast.json").read_bytes())["roles"]
    # Both assembled merchants ship with eyebrows only and also receive
    # a hairstyle in SpaceMetaHuman::VisitSharedGrooms.
    for role in ("trader", "merchant"):
        residents.append({"folder":role, "face":cast[role]["face"], "gender":"female"})
    seen = set()
    for resident in residents:
        # The installed TallFemale folders use Head, their mesh objects
        # spell it head. Mirror VisitSharedGrooms on case-sensitive hosts.
        face_name = resident["face"].split(".")[-1]
        head = face_name.removeprefix("SKM_MHC_").removesuffix("_FaceMesh")
        if head.casefold() != resident["folder"].casefold():
            raise ValueError(f"Unexpected head mesh {face_name} in {resident['folder']}")
        if heads and head.lower() not in heads:
            continue
        female = resident["gender"]=="female"
        for key, donor in cast.items():
            for piece in donor.get("grooms", []):
                asset = piece["groom"].split(".")[-1]
                if asset.startswith("Eyebrows_"):
                    kind = "brows"
                elif asset.startswith("Hair_"):
                    kind = "hair"
                    if key not in (FEMALE_STYLES if female else MALE_STYLES):
                        continue
                elif asset.startswith(("Mustache_", "Beard_", "Goatee_")):
                    kind = "beard"
                    if female:
                        continue
                else:
                    continue
                if (group and group != kind) or (head in ("trader","merchant") and kind!="hair"):
                    continue
                path = f"{ROOT}/GB_{head}_{key}_{asset}"
                if path in seen or not piece.get("binding"):
                    raise ValueError(path)
                seen.add(path)
                yield path, resident["face"], piece["groom"], piece["binding"], kind


def build():
    import unreal
    assets = unreal.EditorAssetLibrary
    assets.make_directory(ROOT)
    manifests = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))/"MetaHumans"
    heads = {h.strip().lower() for h in os.environ.get("SPACEGAME_FIT_HEADS","").split(",") if h.strip()}
    group = os.environ.get("SPACEGAME_FIT_GROUP","")
    plan = list(fits(manifests,group,heads))
    if not plan:
        raise RuntimeError("No matching head and groom pairs")
    count = 0
    start = time.monotonic()
    for i,(path,face_path,groom_path,origin,_) in enumerate(plan):
        face = assets.load_asset(face_path.split(".")[0])
        groom = assets.load_asset(groom_path.split(".")[0])
        author = assets.load_asset(origin.split(".")[0])
        if not all((face, groom, author)):
            raise RuntimeError(f"Cannot resolve inputs for {path}")
        source = author.get_editor_property("source_skeletal_mesh") or author.get_editor_property("target_skeletal_mesh")
        if not source or author.get_editor_property("groom") != groom:
            raise RuntimeError(f"Mismatched donor {origin} for {path}")
        if assets.does_asset_exist(path):
            binding = assets.load_asset(path)
        else:
            binding = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(
                path, groom, face, 100, source, 0)
            count += 1
        if (not binding or binding.get_path_name().split(".")[0] != path
                or binding.get_editor_property("groom") != groom
                or binding.get_editor_property("target_skeletal_mesh") != face
                or binding.get_editor_property("source_skeletal_mesh") != source):
            raise RuntimeError(f"Incorrect binding {path} {binding}")
        if not assets.does_asset_exist(path):
            if not assets.save_loaded_asset(binding, only_if_is_dirty=False):
                raise RuntimeError(f"Cannot save {path}")
        unreal.log(f"[GroomFits] {i+1}/{len(plan)} {path} in {time.monotonic()-start:.2f}s")
        if (i+1)%32==0:
            unreal.SystemLibrary.collect_garbage()
    unreal.log(f"[GroomFits] Checked {len(plan)} bindings, created {count}")


if __name__ == "__main__":
    build()
