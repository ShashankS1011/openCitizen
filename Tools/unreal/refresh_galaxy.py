"""Refresh the sky on the authoritative cook volume without rebuilding the planets."""
from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content as content
from repair_shared_materials import backup


def main():
    path = "/Game/Space/M_Stars"
    material = content.ASSETS.load_asset(path)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing sky at {path}")
    prefix = material.get_path_name() + ":"

    def children(kind):
        return [n for n in unreal.ObjectIterator(kind)
                if n.get_outer() == material or n.get_path_name().startswith(prefix)]

    maps = children(unreal.MaterialExpressionTextureObject)
    custom = [n for n in children(unreal.MaterialExpressionCustom)
              if "FStarSky" in str(n.get_editor_property("code"))]
    if len(custom) != 1 or len(maps) != 1:
        raise RuntimeError(f"Unexpected star dome graph layout ({len(custom)}, {len(maps)})")
    existing = maps[0].get_editor_property("texture")
    if not existing or existing.get_name() not in ("T_Stars", "T_GalacticDust"):
        raise RuntimeError(f"Unexpected sky texture {existing}")
    texture = content.import_galaxy()
    backup(path)
    maps[0].set_editor_property("texture", texture)
    maps[0].set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    custom[0].set_editor_property("code", content.STARS_CODE)
    content.finish(material, path)
    unreal.log("[NightSky] Rebuilt star dome using " + texture.get_path_name())


if __name__ == "__main__":
    main()
