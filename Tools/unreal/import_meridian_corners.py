"""Review or import the four returning shopfronts of Meridian.

Import after Windward, the canopy leaf shader and the Night Lane lights.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_meridian_frontage import LEAF, import_shops, preflight, validate_shop
    from .import_orbital_decks import validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_meridian_frontage import LEAF, import_shops, preflight, validate_shop
    from import_orbital_decks import validate_kit

FOLDER = "/Game/Art/Modular/MeridianCorners"
MANIFEST = "meridian_corners.json"
SCHEMA = "meridian_corners_v1"
KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_corners"
STAMP = "mn-corners-v1"
SIZES = {
    "cr48_optician": (6, 6, 11.75),
    "cr48_tea": (6, 6, 14.5),
    "cr48_observatory": (10, 10, 20.8),
    "cr48_sailhouse": (10, 10, 17.6),
}


def validate(source=KIT, inventory=None, placement=None):
    parts = validate_kit(
        source,
        MANIFEST,
        SCHEMA,
        FOLDER,
        r"cr48_[a-z]+",
        set(SIZES),
        None if inventory is None else set(inventory) | {LEAF},
    )
    validate_shop(source, parts, placement, sizes=SIZES, schema=SCHEMA, folder=FOLDER, corner=True)
    for p in parts:
        key = p["id"]
        a = SIZES[key][0] * 0.5
        wall = round(a - 0.317, 3)
        end = round(a - 0.041, 3)
        door = 1.9 if a == 3 else 2.4
        route, branch = p["routes"]
        if (
            [m["point"] for m in p["doors"]] != [[0.0, -wall, 0.04], [wall, 0.0, 0.04]]
            or any(m["width_m"] != door for m in p["doors"] + p["exits"])
            or len(p.get("seats", ())) != (2 if a == 3 else 4)
            or route["role"] != "corner"
            or route["points"] != [[0.0, -end, 0.04], [0.0, 0.0, 0.04], [end, 0.0, 0.04]]
            or route["width_m"] != (1.72 if a == 3 else 2.1)
            or route["height_m"] != 2.26
            or len(branch["points"]) != 4
            or branch["points"][:2] != route["points"][:2]
            or any(m["role"] != branch["role"] for m in p["doors"])
            or len(p["lights"]) != 3
        ):
            raise ValueError("Disconnected street or branch on " + key)
    return parts


def run_editor(ue):
    import_shops(ue, validate(), KIT, FOLDER, STAMP, "MeridianCorners")


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        preflight(validate, KIT, __doc__)
    else:
        run_editor(unreal)
