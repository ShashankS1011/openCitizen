"""Bring a changed ship_hull_composite texture set into its five existing assets.

Same names, same settings: every material that samples T_PBR_AerospacePanel_* picks the new picture up.
"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def main():
    import unreal
    import tiered_materials as tm

    source = tm.SHIP_TEX_DIR / "ship_hull_composite_orm.png"
    ao, rough, metal = tm._split_orm_channels(source, Path(tempfile.mkdtemp(prefix="sg_panel_")))
    for suffix, picture, kind in (("Col", tm.SHIP_TEX_DIR / "ship_hull_composite_col.png", "color"),
                                  ("Nor", tm.SHIP_TEX_DIR / "ship_hull_composite_nor.png", "normal_dx"),
                                  ("AO", ao, "linear"), ("Rough", rough, "linear"), ("Metal", metal, "linear")):
        name = "T_PBR_AerospacePanel_" + suffix
        if not unreal.EditorAssetLibrary.does_asset_exist(f"{tm.TEX_FOLDER}/{name}"):
            raise RuntimeError("Expected the existing texture " + name)
        tm.import_texture(picture, tm.TEX_FOLDER, name, kind, force=True)
        unreal.log("[panel] refreshed " + name)


if __name__ == "__main__":
    main()
