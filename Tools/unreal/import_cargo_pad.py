"""Re-import only the 36 m cargo pad (31 sites park ships on it), leaving the rest of its kit alone."""
from __future__ import annotations

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import import_modular_kits as modular  # noqa: E402

PART = "rf3_cargo_pad_apron_36m"


def kit_row():
    """The kit as its installed manifest describes it, reduced to what the importer reads."""
    import json
    data = json.loads((modular.KIT_DATA_DIR / "refinery_v3_kit.json").read_text(encoding="utf-8"))
    row = next(r for r in data["rows"] if r["Name"] == PART)
    glb = modular.PROJECT / "SourceAssets/generated/loc_kit/refinery_v3" / f"{PART}.glb"
    if not glb.is_file():
        raise FileNotFoundError(glb)
    return data, row, glb


if __name__ == "__main__":
    data, row, glb = kit_row()
    ue = modular.unreal
    final = f"{data['ue_content_folder']}/SM_{PART}"
    slots = modular.read_glb_material_slots(glb)
    mesh = modular._import_glb_static_mesh(modular.prepare_multimat_glb(glb, PART, slots), f"{data['ue_content_folder']}/_StagingVis", final)
    modular._configure_nanite_mesh(mesh, fallback_pct=modular.DEFAULT_NANITE_FALLBACK_PCT)
    modular._attach_walkable_collision(mesh, None, force_complex=True)       # as every landing pad: people walk on the drawn surface
    count = modular._assign_materials_to_mesh(mesh, data["culture"], row["DefaultMaterial"], slots)
    ue.EditorAssetLibrary.save_asset(final, only_if_is_dirty=False)
    modular._cleanup_staging_folder(f"{data['ue_content_folder']}/_StagingVis")
    if count != len(slots):
        raise RuntimeError(f"{count} materials for {len(slots)} slots")
    ue.log(f"[cargo pad] {PART}: {count} materials")
