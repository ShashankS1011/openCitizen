"""Assignments between physical stock and merchant variants."""

from . import arcade, kitchen, maintenance, nursery, reels, returns, spanners, stock, tenter, workshop
from .joinery import Bench

MAKE = {
    "washing": tenter.washing,
    "quilt": tenter.quilt,
    "splice": spanners.splice,
    "belts": spanners.belts,
    "broth": kitchen.broth,
    "brothware": stock.brothware,
    "optics": arcade.optics,
    "harvest": stock.harvest,
    "turn": spanners.turn,
    "mail": arcade.mail,
    "check": maintenance.check,
    "bypass": maintenance.bypass,
    "taps": stock.taps,
    "seafood": stock.seafood,
    "herbs": nursery.herbs,
    "palms": nursery.palms,
    "folds": tenter.folds,
    "sluice": maintenance.sluice,
    "slip": maintenance.slip,
    "patches": tenter.patches,
    "courier": stock.courier,
    "rims": workshop.rims,
    "dynamos": reels.dynamos,
    "repairman": returns.repairman,
    "shade_garden": returns.shade_garden,
    "pantry": kitchen.pantry,
    "draper": returns.draper,
}


def build(key):
    m = Bench()
    MAKE[key.removeprefix("mk47_")](m)
    return m
