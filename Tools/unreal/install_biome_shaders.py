"""Compile world constants into copies of the live UE terrain graph.

The game checks the same tuple before using a derivative. Only scalar
literals are substituted. All per-patch inputs, scan references, world
space coordinates, debug outputs and blend distances stay connected.
Re-run after a change to either terrain master or its pin bindings.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import specialize_ground as ground
import install_pelagos_canopy as islands

TAG = "// Terrain climate 34 "
# (BiomeMode, Bare, dry, source). The last entry includes the occupancy mask.
PROFILES = {
    "Desert": (1, 0, True, ground.UNIVERSAL),
    "Alpine": (2, 0, False, ground.UNIVERSAL),
    "Moon": (0, 1, True, ground.UNIVERSAL),
    "IceMoon": (5, 1, True, ground.UNIVERSAL),
    "Volcanic": (4, 1, True, ground.UNIVERSAL),
    "Toxic": (5, 0, False, ground.UNIVERSAL),
    "Ocean": (3, 0, False, ground.UNIVERSAL),
    "Islands": (3, 0, False, islands.TARGET),
}


def package(name):
    return ground.UNIVERSAL+"_"+name+"34"


def literals(name):
    mode, bare, dry, _ = PROFILES[name]
    values = {"BiomeMode":mode, "Bare":bare}
    if dry:
        values["WetShoreStrength"] = 0
    return values


def transform(master, name):
    if (name not in PROFILES or master.startswith(TAG)
            or master.startswith(islands.TAG) != (name == "Islands")):
        raise ValueError("Wrong base material for "+name)
    for token in ("float isDesertWorld =", "float isLivingWorld =", "float isAlpineWorld =",
                  "float isVolcanicWorld =", "float erg = isDesertWorld", "float3 surveyNormal = N;"):
        if master.count(token) != 1:
            raise ValueError("Check the new terrain program near "+token)
    values = literals(name)
    code = master
    for key, value in values.items():
        # Whole identifiers only. Do not change BareTint, TBareD, TBareN,
        # or text in comments, which describe the original modes.
        token = re.compile(r"//[^\n]*|\b"+key+r"\b")
        if sum(m[0] == key for m in token.finditer(code)) < 2:
            raise ValueError("Missing live use of "+key)
        code = token.sub(lambda m: f"({value}.0)" if m[0] == key else m[0], code)
    return TAG+name+" "+sha256(master.encode()).hexdigest()+"\n"+code


def install(ue):
    assets = ue.EditorAssetLibrary
    sources = {p:ground.graph(ue,p) for p in (ground.UNIVERSAL, islands.TARGET)}
    changes = []
    # Validate existing graphs and all source permutations before saving.
    for name, (_, _, _, src) in PROFILES.items():
        parent, nodes, master = sources[src]
        path = package(name)
        code = transform(master, name)
        if not set(literals(name)).issubset(nodes):
            raise ValueError("Missing scalar inputs at "+src)
        exists = assets.does_asset_exist(path)
        if exists:
            current, linked, old = ground.graph(ue,path)
            if (not old.startswith(TAG+name+" ") or current == parent
                    or current.get_path_name().split(".",1)[0] != path
                    or list(linked) != list(nodes)
                    or any(ground.signature(ue,nodes[k]) != ground.signature(ue,linked[k]) for k in nodes)):
                raise RuntimeError("Refusing unknown package or changed bindings at "+path)
            if old != code:
                changes.append(path)
    if changes:
        from pbr_snapshot import editor_snapshot
        editor_snapshot(ue,changes,"biome_shaders34")
    for name, (_, _, _, src) in PROFILES.items():
        path = package(name)
        parent, nodes, master = sources[src]
        target = transform(master, name)
        if not assets.does_asset_exist(path) and not assets.duplicate_asset(src,path):
            raise RuntimeError("Cannot duplicate "+src)
        expression, linked, old = ground.graph(ue,path)
        if (expression == parent or expression.get_path_name().split(".",1)[0] != path
                or (old != master and not old.startswith(TAG+name+" "))
                or list(linked) != list(nodes) or any(ground.signature(ue,nodes[k]) != ground.signature(ue,linked[k])
                                                     for k in nodes)):
            raise RuntimeError("Binding mismatch at "+path)
        if old != target:
            expression.set_editor_property("code",target)
            mat = assets.load_asset(path)
            ue.MaterialEditingLibrary.recompile_material(mat)
            if not assets.save_asset(path,only_if_is_dirty=False):
                raise RuntimeError("Could not save "+path)
        _, installed, result = ground.graph(ue,path)
        if (result != target or list(installed) != list(nodes)
                or any(installed[k] != linked[k] for k in nodes)
                or str(parent.get_editor_property("code")) != master):
            raise RuntimeError("Climate or original changed during save at "+path)
        ue.log(f"[BiomeShaders] Verified {path} pins={len(nodes)} parent={sha256(master.encode()).hexdigest()}")


if __name__ == "__main__":
    import unreal
    install(unreal)
