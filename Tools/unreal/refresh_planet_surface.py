"""Update the terrain, cliffs and ocean while retaining existing material graphs.

Run prepare_ground_foundation and prepare_river_pebbles before first import.
Unchanged scan packages are reused between incremental ground builds.
SPACEGAME_SURFACE_ONLY=arden upgrades an existing library's Arden terrain
from the installed master, including its optional tree canopy variants.
"""
import os
from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content as content
from repair_shared_materials import backup
from build_precipitation import water_node, fall_material


def ground():
    path = "/Game/Planet/M_PlanetGround"
    material = content.ASSETS.load_asset(path)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing {path}")

    def owned(kind):
        name = material.get_path_name() + ":"
        return [n for n in unreal.ObjectIterator(kind)
                if n.get_outer() == material or n.get_path_name().startswith(name)]

    shaders = [n for n in owned(unreal.MaterialExpressionCustom)
               if "TDetailSampler" in str(n.get_editor_property("code"))]
    if len(shaders) != 1:
        raise RuntimeError("Expected a single ground material custom expression")
    shader = shaders[0]
    names = {str(pin.get_editor_property("input_name")) for pin in shader.get_editor_property("inputs")}
    if not {"WP", "W", "UV0", "UV1", "UV2", "UV3", "Tier2DebugMask", "TBiomeSurfD", "TBiomeSurfORM", "TBiomeSurfN"} <= names:
        raise RuntimeError("Outdated ground shader graph, requires build_ground")
    backup(path)
    if "SurfaceWater" not in names:
        inputs = list(shader.get_editor_property("inputs"))
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", "SurfaceWater")
        shader.set_editor_property("inputs", inputs + [entry])
        names.add("SurfaceWater")
    # Retire the old single-scale colour blend while retaining the
    # underlying texture object parameters and all live pin connections.
    removed = names & {"BiomeSurfWeight", "BiomeSurfScaleM"}
    if removed:
        inputs = [p for p in shader.get_editor_property("inputs")
                  if str(p.get_editor_property("input_name")) not in removed]
        shader.set_editor_property("inputs", inputs)
        names -= removed
        for old in owned(unreal.MaterialExpressionScalarParameter):
            if str(old.get_editor_property("parameter_name")) in removed:
                content.EDIT.delete_material_expression(material, old)

    folder = f"{content.ROOT}/Ground"
    textures = content.ground_textures(folder)
    moss, strength = content.woodland_textures(textures)
    textures.update(moss)
    sampler = unreal.MaterialSamplerType
    channels = [("D", sampler.SAMPLERTYPE_COLOR),
                ("N", sampler.SAMPLERTYPE_NORMAL),
                ("A", sampler.SAMPLERTYPE_MASKS)]
    inputs = list(shader.get_editor_property("inputs"))
    pins = ["WoodlandStrength","BedStrength","ErgStrength","WayLocal","WayForward","WayAcross","PatchOffsetM","TWayfield","TTrackBed"]
    pins.extend("T" + layer for layer in textures)
    scan_pins = content.scan_parameters(material, owned)
    pins.extend(key for key, _, _ in scan_pins)
    for pin in pins:
        if pin not in names:
            entry = unreal.CustomInput()
            entry.set_editor_property("input_name", pin)
            inputs.append(entry)
            names.add(pin)
    if len(inputs) != len(shader.get_editor_property("inputs")):
        shader.set_editor_property("inputs", inputs)
    params = [n for n in owned(unreal.MaterialExpressionScalarParameter)
              if str(n.get_editor_property("parameter_name"))=="WoodlandStrength"]
    woodland = params[0] if params else content.expr(material,unreal.MaterialExpressionScalarParameter,-1300,3660)
    woodland.set_editor_property("parameter_name","WoodlandStrength")
    woodland.set_editor_property("default_value",strength)
    content.connect(woodland,"",shader,"WoodlandStrength")
    for name, y in (("BedStrength",3810),("ErgStrength",3960)):
        scalar = next((p for p in owned(unreal.MaterialExpressionScalarParameter)
                       if str(p.get_editor_property("parameter_name"))==name),None)
        if not scalar:
            scalar=content.expr(material,unreal.MaterialExpressionScalarParameter,-1300,y)
        scalar.set_editor_property("parameter_name",name)
        scalar.set_editor_property("default_value",1.)
        content.connect(scalar,"",shader,name)
    kinds = dict(channels)
    objects = owned(unreal.MaterialExpressionTextureObject)
    for index, (key, texture) in enumerate(textures.items()):
        if not texture:
            raise RuntimeError(f"Missing ground texture {key}")
        old_name = "T_Pebble_" + key[-1] if key.startswith("Pebble") else None
        nodes = [n for n in objects if n.get_editor_property("texture") == texture
                 or (old_name and n.get_editor_property("texture")
                     and n.get_editor_property("texture").get_name() == old_name)]
        node = nodes[0] if nodes else content.expr(material,unreal.MaterialExpressionTextureObject,
                                                  -900,5400+index*175)
        node.set_editor_property("texture",texture)
        node.set_editor_property("sampler_type",kinds[key[-1]])
        content.connect(node,"",shader,"T"+key)
    unreal.log(f"[Surface] moss beds {strength}")
    existing = [n for n in owned(unreal.MaterialExpressionCollectionParameter)
                if str(n.get_editor_property("parameter_name")) == "SurfaceWater"]
    content.connect(water_node(material, 3420, existing[0] if existing else None), "", shader, "SurfaceWater")
    anchors = [n for n in owned(unreal.MaterialExpressionVectorParameter)
               if str(n.get_editor_property("parameter_name")) == "TextureOriginM"]
    if not anchors:
        anchor = content.expr(material, unreal.MaterialExpressionVectorParameter, -900, 3260)
        anchor.set_editor_property("parameter_name", "TextureOriginM")
        anchor.set_editor_property("default_value", unreal.LinearColor(0., 0., 0., 1.))
    else:
        anchor, = anchors
    content.connect(anchor, "", shader, "WP")
    for index, key in enumerate(("WayLocal","WayForward","WayAcross","PatchOffsetM")):
        found = [a for a in owned(unreal.MaterialExpressionVectorParameter) if str(a.get_editor_property("parameter_name"))==key]
        v = found[0] if found else content.expr(material,unreal.MaterialExpressionVectorParameter,-1360,4500+index*140)
        v.set_editor_property("parameter_name",key)
        v.set_editor_property("default_value",unreal.LinearColor(0.,0.,0.,1.))
        content.connect(v,"",shader,key)
    mask = content.wayfield()
    objects=[node for node in owned(unreal.MaterialExpressionTextureObject) if node.get_editor_property("texture")==mask]
    route = objects[0] if objects else content.expr(material,unreal.MaterialExpressionTextureObject,-1100,4970)
    route.set_editor_property("texture",mask)
    route.set_editor_property("sampler_type",unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    content.connect(route,"",shader,"TWayfield")
    survey = content.track_bed()
    objects = [o for o in owned(unreal.MaterialExpressionTextureObject) if o.get_editor_property("texture")==survey]
    profile = objects[0] if objects else content.expr(material,unreal.MaterialExpressionTextureObject,-1100,5120)
    profile.set_editor_property("texture",survey)
    profile.set_editor_property("sampler_type",unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    content.connect(profile,"",shader,"TTrackBed")
    for key, source, output in scan_pins:
        content.connect(source, output, shader, key)
    outputs = list(shader.get_editor_property("additional_outputs"))
    if "SpecularLevel" not in {str(o.get_editor_property("output_name")) for o in outputs}:
        pin = unreal.CustomOutput()
        pin.set_editor_property("output_name","SpecularLevel")
        pin.set_editor_property("output_type",unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        shader.set_editor_property("additional_outputs", outputs + [pin])
    shader.set_editor_property("code", content.fill(content.calibrated_ground_code()))
    content.connect_property(shader,"SpecularLevel",unreal.MaterialProperty.MP_SPECULAR)
    content.finish(material, path)
    unreal.log(f"[Surface] terrain expression, {len(names)} inputs")


def cliffs():
    path = "/Game/Planet/Cliffs/M_CliffRock"
    if not content.ASSETS.does_asset_exist(path):
        return
    material = content.ASSETS.load_asset(path)
    # The packaged master can also own retired or unconnected custom
    # expressions. Only replace the expression feeding base colour.
    shader = content.EDIT.get_material_property_input_node(material, unreal.MaterialProperty.MP_BASE_COLOR)
    if not isinstance(shader, unreal.MaterialExpressionCustom):
        raise RuntimeError(f"Expected a custom cliff base colour on {path}, got {shader}")
    names = {str(pin.get_editor_property("input_name")) for pin in shader.get_editor_property("inputs")}
    expected = {"TRockD", "TRockN", "TRockA", "TGrassD", "Dist", "InstRand", "CamRel"}
    if not expected <= names:
        raise RuntimeError(f"Outdated cliff material, missing {expected - names}")
    backup(path)
    shader.set_editor_property("code", content.fill(content.calibrated_cliff_code()))
    content.finish(material, path)
    unreal.log("[Surface] cliffs saved")


def arden():
    # Build each derivative from the preceding, validated graph. The grass
    # groups and cards have their own materials and require no reimport.
    import specialize_ground
    import install_sward
    import install_arden_grove
    import install_arden_crowns

    specialize_ground.install(unreal)
    install_sward.install_surface(unreal)
    install_arden_grove.install(unreal)
    install_arden_crowns.install(unreal)
    unreal.log("[Surface] Arden ground and canopy materials saved")


def main():
    target = os.environ.get("SPACEGAME_SURFACE_ONLY", "all")
    if target == "arden":
        arden()
        return
    if target == "cliffs":
        cliffs()
        return
    if target not in ("ground", "ocean", "all"):
        raise ValueError("SPACEGAME_SURFACE_ONLY should be ground, arden, cliffs, ocean or all")
    if target == "all":
        fall_material()
    if target != "ocean":
        ground()
        # Keep already installed flight materials in sync with scan changes.
        if content.ASSETS.does_asset_exist("/Game/Planet/M_PlanetGround_Arden_Sward41"):
            arden()
        cliffs()
    if target == "ground":
        unreal.log("[Surface] ground saved")
        return
    for path in ("/Game/Planet/M_Sea", "/Game/Planet/M_OrbitalOcean"):
        if content.ASSETS.does_asset_exist(path):
            backup(path)
    content.build_orbital_ocean()
    content.build_sea()
    unreal.log(f"[Surface] {target} saved")


if __name__ == "__main__":
    main()
