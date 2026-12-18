"""Original night-market vendors keyed to the premises they physically fit.

Every position uses the host mesh's centre-line at the front, metres, Z up.
Custom trims are additive, never interchanged across unrelated booths.
No scientific dependencies, this module is also read by Unreal.
"""

FOLDER = "/Game/Art/Modular/MeridianMerchants"
KIT = "meridian_merchants"
MANIFEST = KIT + ".json"
SCHEMA = KIT + "_v1"
PREFIX = "mk47_"
VAPOR = "vapor_broth"
STEAM_MI = "MI_MerchantSteam"
HOT = ("broth", "brothware")

FRONTS = {
    "dye": ("washing", "quilt"),
    "splice": ("splice", "belts"),
    "broth": HOT,
    "optic": ("optics",),
    "garden": ("harvest",),
    "overhaul": ("turn",),
    "dispatch": ("mail",),
    "lung": ("check", "bypass"),
    "tap": ("taps",),
    "ice": ("seafood",),
    "iris": ("herbs", "palms", "folds"),
    "valve": ("sluice", "slip"),
    "hatch": ("patches",),
    "drop": ("courier",),
}

# The planner must approve the exposed +X wall. In local metres allow
# 0.75 out from the wall between y=0.20 and min(depth - 0.14, 4.18),
# between 0.25 and 3.47 above the threshold datum.
RETURNS = {
    "overhaul": ("rims", "dynamos"),
    "splice": ("repairman",),
    "garden": ("shade_garden",),
    "broth": ("pantry",),
    "dye": ("draper",),
}


def entries():
    for role, table in (("front", FRONTS), ("return", RETURNS)):
        for host, varieties in table.items():
            for style in varieties:
                yield style, "nl41_" + host, role
    yield VAPOR, "nl41_broth", "steam"


def key(name):
    return PREFIX + name
