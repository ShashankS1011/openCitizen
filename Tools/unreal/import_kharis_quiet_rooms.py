"""Install the seven room fittings of Mos Karris without words, beside the ones with words.

Same importer and finish as import_kharis_craft. Outside Unreal this only checks the GLBs.
"""

from __future__ import annotations

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit  # noqa: E402

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/kharis_quiet_rooms"
FOLDER = "/Game/Art/Modular/KharisCraft"
REQUIRED = {"kh01_quiet_" + n for n in ("oasis", "refuge", "brass", "notes", "shifts", "receiver", "survey")}


def validate(source=SOURCE):
    parts = validate_kit(source, "kharis_quiet_rooms_manifest.json", "mos_karran_quiet_rooms_v1", FOLDER, "kh01_quiet_[a-z]+", REQUIRED)
    if len(parts) != len(REQUIRED) or any(p["glass"] or p.get("collision_triangles") for p in parts):
        raise ValueError("Expected seven opaque fittings without collision")
    return parts


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        found = validate()
        print(f"OK {len(found)} fittings, {sum(p['triangles'] for p in found)} faces")
    else:
        import_kit(unreal, validate(), SOURCE, FOLDER, "kharis-quiet-rooms-v1", "KharisQuietRooms")
