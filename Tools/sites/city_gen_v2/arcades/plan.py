"""The central stair axis faces +Y inside a 28 × 20 m galleria plot."""

from dataclasses import dataclass
from Tools.sites.city_gen_v2.walkin_survey import ROOT

PART="cdi3_skybridge_arcade_galleria_28m"
BASE=ROOT/"Content/Places/meridian_next_v2.json"
ORIGINAL=ROOT/"SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3"/(PART+".glb")
SCHEMA="meridian_arcades_v1"
KIT=ROOT/"SourceAssets/generated/loc_kit/meridian_arcades"
MANIFEST="meridian_arcades_manifest.json"
FOLDER="/Game/Art/Modular/MeridianArcades"
OUT=BASE.with_name("meridian_next_arcades_v1.json")
FLOOR=4.4
TOP=8.5
RUN=6.74
STEPS=22
AXIS=6.636
FRONT=-7.824
DX=9.733
ENTRY_X=8.047
POINT=6422
HOTEL=6432

@dataclass(frozen=True)
class Tenant:
    key: str
    title: str
    label: str
    color: str
    sign: str
    item: str

TENANTS=(
    Tenant("tempo","TEMPO","FINE INSTRUMENTS","cobalt","white","scanner"),
    Tenant("selvedge","SELVEDGE","FLIGHT TAILOR","wine","lit","jacket"),
    Tenant("clement","CLEMENT","PROVISIONS","sage","lit","ration"),
    Tenant("orchid","ORCHID","APOTHECARY","fabric","white","medkit"),
    Tenant("lucent","LUCENT","CRYSTAL CUTTER","indigo","cyan","shard"),
    Tenant("trundle","TRUNDLE","WORKSHOP SUPPLY","red","lit","spares"),
)
SHOPS={t.key:t for t in TENANTS}


@dataclass(frozen=True)
class Arcade:
    key: str
    title: str
    motif: str
    slot: str
    finish: str
    lamp: str
    tenant: tuple

# The two signs are visible both across the street and from the atrium.
HOUSES=(
    Arcade("meridian","UPTOWN","clock","cobalt","bronze","lit",("tempo","selvedge")),
    Arcade("dusk","NEON","sunset","wine","graphite","cyan",("lucent","trundle")),
    Arcade("civic","CIVIC","petals","fabric","brass","lit",("orchid","clement")),
    Arcade("midtown","MIDTOWN","nest","sage","wood","warm",("tempo","clement")),
    Arcade("hills","SUMMIT","star","timber","bronze","warm",("orchid","selvedge")),
)


# The player approaches across the aisle and faces outward. The clerk
# is at the registry's original +84 cm operator anchor, facing inward.
TILL=(11.246,-3.338,.0)
CHECKOUT="arch_checkout_pos_counter"
CUSTOMER=(10.174,-3.338,.0)
ORDER=(11.18,-5.022,.935)
COLLECT=(10.24,-5.022,.0)
BALANCE=(-10.799,-.988,5.787)
MODEL=(9.541,6.538,9.575)
ONLINE=(8.034,-2.697,.0)
REAR=(8.14,2.794,.0)
SEAT="mkhs_designer_accent_armchair_1m"
SOFA="mkl_lounge_sofa_curved"


INTERIORS=BASE.parent/"CityInteriors/meridian_next_v2_interior_manifest_v2.json"
LAYERS=("concord","capital_quay","saffron","winter_garden","tern_house","starling_post")
COUNT=96
PILOTS=(POINT,182,136,467,10408)
DISTRICTS=("grand_starport","neon_underworld","capitol_civic","midtown_residential","hillside_oldtown")
# The name over the arch follows the nearest high line exit. The shop
# combination below the arch responds to the businesses on adjacent lots.
PRECINCTS=dict(river_north="DELTA",west_ridge="RIDGE",starport_east="FLIGHT",
               uptown_north="CEDAR",uptown_east="UPTOWN",grand_central="CENTRAL",
               neon_market="NEON",midtown_south="VICTORIA",midtown_west="ATLAS",
               capitol="CIVIC",starport="ASTRA",north_hills="SUMMIT")


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"
