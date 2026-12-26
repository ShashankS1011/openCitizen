"""Which buildings get new side walls, on which sides, and by which plan of bays. Sides as in wallfronts: 0 is the front."""
from .bays import CIVIC, HOMES, LANES, QUAYS, SHOPS, STEPS, STORE, TRADE, WORKS

HOSTS = {
    "cdi3_hillside_terrace_townhomes_24m": (HOMES, (180, 90, 270)),
    "cdi_sawtooth_workshop_lofts_32m": (WORKS, (180, 90, 270)),
    "cg1_sorting_warehouse_interior_44m": (STORE, (180, 90, 270)),
    "st2_trade_guildhall_32m": (TRADE, (180, 90, 270)),
    "cdi_civic_library_pavilion_32m": (CIVIC, (180, 90, 270)),
    "st2_arcade_townhouse_wide_20m": (LANES, (180, 90, 270)),
    "st2_arcade_townhouse_narrow_12m": (LANES, (180, 90, 270)),
    "cdi3_harbor_maritime_guildhouse_28m": (QUAYS, (180, 90, 270)),
    "cdi_stepped_terrace_apartments_32m": (STEPS, (180, 90, 270)),
    "ms01_arcade": (SHOPS, (180,)),
    "cdi2_cantilever_research_lab_32m": (CIVIC, (180, 90, 270)),
    # The small shop and hall types, whose three plain sides stand open in many streets.
    "cdi_interior_industrial_dive_diner_16m": (WORKS, (180, 90, 270)),
    "cdi_interior_city_cantina_bar_16m": (HOMES, (180, 90, 270)),
    "cdi_interior_tech_market_shop_16m": (QUAYS, (180, 90, 270)),
    "cdi2_interior_bounty_armory_guild_16m": (QUAYS, (180, 90, 270)),
    "cdi3_interior_walkin_apartment_block_18m": (HOMES, (180, 90, 270)),
    "cdi_interior_apartment_lobby_stairs_16m": (HOMES, (180, 90, 270)),
    "cdi_brutalist_concrete_tenement_32m": (HOMES, (90, 270)),
    "urb_dense_midrise_row_48m": (HOMES, (180, 90, 270)),
    "urb_courtyard_block_48m": (HOMES, (180, 90, 270)),
    "cg1_automated_container_vault_44m": (STORE, (180, 90, 270)),
    "urb_transit_hub_plaza_48m": (CIVIC, (90, 270)),
}
