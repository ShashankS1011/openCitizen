"""Surveyed staging points of the original municipal furniture.

The old home of the two pergolas was over the approach to a crossing.
Its square tree bed used to be on the far threshold of the same crossing.
The two faces share the same local vertical, with .22 m of drop to the north.
"""

from __future__ import annotations

# Keep a 2 m clear turn after the oblique landing on the south-west corner.
SOUTH = (-60.795, 271.12, 3.86, 0.0)
NORTH = (-60.795, 295.4, 3.64, 180.0)
WEST_BED = (-60.795, 291.139, 3.64, 270.0)
CASE = (-54.856, 295.412, 3.64, 180.0)

# Only indices in the original city are persistent. The optional foliage
# pass contributes an additional crown, identified by its exact host pose.
REFIT = {
    13320: SOUTH,
    20630: NORTH,
    13322: CASE,
    # Set the two street olives back onto the paved triangle, in pairs.
    # Their previous round feet missed the lower edge by 7 and 27 cm.
    13323: (-60.835, 274.789, 3.86, 17.54),
    50777: (-60.835, 274.789, 3.927, 122.54, 0.0, 0.0, 0.9704),
    49796: (-60.955, 267.633, 3.86, 15.05),
    50776: (-60.955, 267.633, 3.93, 241.96, 0.0, 0.0, 0.969),
    20633: WEST_BED,
    50779: (*WEST_BED[:2], 3.535, 108.24, 0.0, 0.0, 1.0991),
    # The old curb centres fell inside the carriageway when an arterial split. These
    # unpowered masts have no point lamps on either side of the crossing.
    20637: (-92.170, 354.190, 3.977, 90.0),
    41923: (-104.0, 331.64, 3.961, 134.73),
    21889: (659.8, 310.13, 5.067, 222.03),
    # Crosswalks at the next signal north of Dispatch. One shelter now
    # backs an existing six-metre stepped public seat. The second receives
    # the displaced bench, water point and growing case on the upper terrace.
    25927: (-43.897, 380.75, 3.64, 180.0),
    20650: (-49.0, 422.34, 5.14, -12.0),
    25930: (-49.420, 420.364, 5.14, -12.0),
    25925: (-53.631, 422.717, 5.14, -12.0),
    20654: (-45.193, 419.128, 5.14, -12.0),
}
CROWN = "mf01_olive"
CROWN_FROM = (-68.65, 285.76, 3.845, 270.0)
