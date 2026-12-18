"""Panel clearances in metres in the donor's own local frame.

These boxes select complete islands. None reprojects a surface, rolls a
surviving corner or produces an exposed cut edge. Sha256-pinned input and
per-slot triangle counts guard the millimetre clearances on the survivors.
"""

import numpy as np
from .metalwork import load, site_xyz, retired

CART = "mkst_street_food_synth_cart_3m"
SHADE = "sh2_multilayer_catenary_canopy_8m"
STAND = "fs_market_stall_4m"
DATES = "kh01_scales"
SALVAGE = "sh2_bazaar_salvage_stall_4m"
PYLON = "sh2_holo_banner_pylon"
KIOSK = "mkf_street_kiosk_counter_4m"
ORDERS = "mku_worn_holo_menu_board_2m"

CUTS = {
    CART: (
        ((5, 14), (-1.172, -0.84, 2.299, 1.172, -0.72, 2.741)),
        ((9, 14), (1.339, -0.433, 1.329, 1.542, 0.351, 1.991)),
    ),
    SHADE: (
        ((0, 1, 2, 9, 11), (-2.407, -0.038, 3.176, -0.893, 0.043, 3.782)),
        ((0, 1, 2, 10, 11), (0.993, -0.038, 3.256, 2.507, 0.043, 3.862)),
    ),
    STAND: (((5, 10), (-0.722, 0.758, 2.038, 0.722, 0.883, 2.342)),),
    DATES: ((None, (-0.621, 0.867, 2.058, 0.621, 0.94, 2.296)),),
    SALVAGE: (((0, 4, 7, 16, 19), (-0.926, 1.085, 2.21, 0.926, 1.162, 2.83)),),
    PYLON: (((0, 2, 3, 8, 11), (0.134, -0.038, 2.691, 1.386, 0.043, 4.149)),),
    KIOSK: (((2, 13), (-2.031, -1.106, 2.169, 2.031, -0.979, 2.511)),),
    ORDERS: (((0, 7, 8, 10), (-0.712, -0.124, 0.459, 0.712, 0.124, 2.061)),),
}


def bare(base, key):
    host = load(base, key)
    for i, (v, t) in enumerate(host.arrays):
        for groups, box in CUTS[key]:
            if groups is None or i in groups:
                host.cuts[i] |= retired(site_xyz(v)[t], box)
        # A cap at the very end of a surviving round bar or the rim of a
        # screw can extend into a panel seat. Remove only whole islands.
        mask = host.cuts[i]
        if mask.any() and not mask.all():
            _, idx = np.unique(site_xyz(v), axis=0, return_inverse=True)
            adjacent = idx.ravel()[t]
            while True:
                lost = np.any(np.isin(adjacent[mask], adjacent[~mask]), axis=1)
                if not lost.any():
                    break
                mask[np.flatnonzero(mask)[lost]] = False
    return host
