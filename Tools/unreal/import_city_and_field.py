"""Install the housing, skyline, field materials and outposts in one UE session.

The children check their own sources and package identity. The original
architectural meshes and universal materials remain installed. Source files
must be present before launching -ExecutePythonScript in the project.
Set SPACEGAME_CITY_PACK=streets to install the separate street revision.
Set SPACEGAME_CITY_PACK=quarters for fitted streets, civic and field revisions.
Set SPACEGAME_CITY_PACK=works for Meridian's signed districts, tower bases and shops.
Set SPACEGAME_CITY_PACK=windward for bays, galleries, facades, margins and inlays.
"""
from pathlib import Path
import os
import runpy
import sys


HERE = Path(__file__).resolve().parent
STEPS = (
    "import_meridian_homes",
    "install_arden_crowns",
    "install_biome_shaders",
    "import_bedrock",
    "import_meridian_skyline",
    "import_meridian_civic",
    "import_kharis_souk",
    "import_kharis_skyline",
    "import_frontier_works",
)
STREET_KITS = (
    "import_meridian_shops",
    "install_site_enamels",
    "import_kharis_windows",
    "import_kharis_street",
    "import_meridian_viaduct",
    "import_meridian_decks",
)

QUARTERS = (
    "import_kharis_fringe",
    "install_kharis_fringe_wear",
    "import_meridian_harbour",
    "import_meridian_reading",
    "import_kharis_roofs",
    "import_kharis_eaves",
    "install_city_finishes",
    "import_fractured_bedrock",
    "import_meridian_ribbons",
)

WINDWARD = (
    "install_meridian_bays",
    "import_meridian_windward",
    "import_meridian_galleries",
    "import_kharis_facades",
    "import_frontier_margins",
    "import_meridian_decks",
    "import_meridian_ribbons",
)


COURTS = (
    "install_meridian_bays",
    "import_meridian_bark",
    "import_meridian_crossroads",
    "import_kharis_type",
    "import_court_city",
    "import_meridian_night_lane",
    "import_meridian_passages",
    "import_meridian_conservatory",
    "import_stair_court",
    "import_meridian_rain_court",
    "import_meridian_beacons",
    "import_meridian_paving",
)


WORKS = (
    "import_exchange44",
    "import_meridian_frontage",
    "import_meridian_corners",
    "import_meridian_tenants",
    "import_meridian_trades",
    "import_meridian_merchants",
    "import_meridian_foundry",
    "import_meridian_ground",
    "import_meridian_nursery",
    "import_meridian_topiary",
    "install_meridian_basin",
    "import_meridian_podia",
    "import_meridian_works",
    "import_meridian_paving",
)


def main():
    import unreal

    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    pack = os.environ.get("SPACEGAME_CITY_PACK") or "field"
    recipe = {"field": STEPS, "streets": STREET_KITS, "quarters": QUARTERS, "windward": WINDWARD, "courts": COURTS, "works": WORKS}[pack]
    first = os.environ.get("SPACEGAME_CITY_FIRST") or recipe[0]
    last = os.environ.get("SPACEGAME_CITY_LAST") or recipe[-1]
    steps = recipe[recipe.index(first):recipe.index(last)+1]
    if not steps or not all((HERE/(name+".py")).is_file() for name in steps):
        raise ValueError("Incomplete city and field program list")
    for name in steps:
        unreal.log("[city-field] Starting "+name)
        runpy.run_path(str(HERE/(name+".py")),run_name="__main__")
        unreal.SystemLibrary.collect_garbage()
        unreal.log("[city-field] Completed "+name)
    unreal.log(f"[city-field] All requested groups complete {len(steps)} from {first} to {last}")


if __name__ == "__main__":
    main()
