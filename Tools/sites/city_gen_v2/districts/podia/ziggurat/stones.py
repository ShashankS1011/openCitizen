"""Shared local dimensions and finishes. The survey is installed at two scales."""

from ...crowns.saddle import _slot

# Both municipal terraces are at pose.z + 0.14 m. At 0.439x and 0.482x
# this gives a 9–24 mm nosing, with one collision slab for the whole interior.
WALK = 0.34
RAIL = 76.0
ROOM = 34.0
LOW = 10.86
VAULT = 21.54
TILE = _slot("MI_PBR_TerrazzoTile")
INKSTONE = _slot("MI_PBR_CeramicSlateTile")
WOOD = _slot("MI_PBR_WalnutPolished")
GREEN = _slot("MI_PBR_VelvetEmerald")
LEATHER = _slot("MI_PBR_LeatherWornTan")
JADE = _slot("MI_NL41_Jade")
IVORY = _slot("MI_Emissive_ClinicWhite4800K")


def sides(m):
    for n in range(4):
        yield m.moved(yaw=90.0 * n), n
