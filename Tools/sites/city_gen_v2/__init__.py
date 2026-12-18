"""Meridian Next (V2 Clean-Sheet Procedural City Generator).

Profile-driven, multi-layer procedural city engine built cleanly from Step 1:
  Stage 1 (`tensor_road_graph`)               : Continuous 2D symmetric tensor field & RK4 hierarchical road graph
  Stage 2 (`block_parcel_subdivider`)         : Planar half-edge cycle extraction & recursive OBB parcel subdivision
  Stage 3 (`dynamic_alley_and_building_packer`): Full-catalog dense building packing + universal any-to-any organic alleys
  Stage 4 (`terrace_and_plaza_mesh_builder`)  : Seamless procedural roads/intersections/alleys + exact-polygon flat plazas & parks
  Stage 5 (`multilayer_transit_and_skypaths`) : Connected L_-1 subway + L_1 elevated magrail + L_1/L_2 skybridges/catwalks + curb-locked furniture

Strictly isolated from legacy Port Meridian (`arden_meridian_city_builder.py`, `meridian_v2.json`)
and Mos Karran (`kharis_mos_karran_builder.py`).
"""

from .city_profile import CityProfile, MeridianNextProfile, build_meridian_next_profile

__all__ = [
    "CityProfile",
    "MeridianNextProfile",
    "build_meridian_next_profile",
]
