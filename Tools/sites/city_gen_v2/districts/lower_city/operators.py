"""Local operators behind the shopfront. Shared finish along one street,
with distinct stock, light and opening proportions at each address."""

from __future__ import annotations
from dataclasses import dataclass
from ..crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    PAINT,
    PEARL,
    RED,
    SLATE,
    SPAR,
    WHITE,
)
from ..podia.portico.plan import ROSE
from ...nightlane.metal import AMBER, BULB, COOL
from ...quarters import wards
from .merchants import TEA, GROW, GAUGE, STORE, REPAIR, KITCHEN, ISSUE, FOLIO


@dataclass(frozen=True)
class Livery:
    shell: int
    frame: int
    counter: int
    accent: int
    lamp: int
    tint: tuple
    quality: float
    patina: float
    trade: str
    ribs: int


MERCHANTS = {
    "grand_starport": (ISSUE, GAUGE, STORE, KITCHEN, REPAIR, TEA),
    "east_foundry": (REPAIR, KITCHEN, GAUGE, STORE, TEA),
    "hillside_oldtown": (TEA, FOLIO, KITCHEN, GROW, REPAIR),
    "midtown_residential": (GROW, TEA, FOLIO, KITCHEN, GAUGE),
    "neon_underworld": (KITCHEN, REPAIR, GAUGE, ISSUE),
    "capitol_civic": (FOLIO, GROW, TEA, GAUGE),
}


def materials(home, trade):
    x, y = home.axis.xy(0.0, 0.0)
    local = wards.local(home.span.zone, home.span.bid, x, y)
    hue = (home.span.bid * 187 + home.span.edge * 19) % 3
    if home.span.zone == "neon_underworld":
        coats = (BLUE, DARK, SPAR, ALLOY, RED, (1.0, 0.162, 0.212))
    elif local.industry > 0.52:
        coats = ((SPAR, DARK, SLATE)[hue], SLATE, DARK, PAINT, HONEY, AMBER)
    elif local.wealth > 0.64:
        coats = ((PEARL, SLATE, BLUE)[hue], PEARL, ROSE, BRASS, WHITE, BULB)
    elif home.span.zone == "grand_starport":
        coats = ((PEARL, SPAR, BLUE)[hue], SLATE, DARK, ALLOY, ICE, COOL)
    else:
        coats = ((SLATE, SPAR, DARK)[hue], SPAR, ROSE, COPPER, HONEY, AMBER)
    shell, frame, desk, accent, lamp, tint = coats
    if trade in (KITCHEN, TEA):
        desk, accent = ROSE, COPPER if trade == KITCHEN else BRASS
        if lamp != RED:
            lamp, tint = HONEY, BULB
    elif trade in (GAUGE, ISSUE) and lamp != RED:
        desk, lamp, tint = DARK, ICE, COOL
    elif trade == GROW:
        desk, lamp, tint = ROSE, WHITE, BULB
    return Livery(
        shell,
        frame,
        desk,
        accent,
        lamp,
        tint,
        local.wealth,
        local.wear,
        trade,
        1 + home.seed % 3,
    )


def lets(houses):
    """Rotate the local mix towards the least frequent operator on each run."""
    last = {}
    for home in sorted(houses, key=lambda q: (q.span.bid, q.span.edge, q.a)):
        tracks = last.setdefault(home.span.bid, [])
        menu = MERCHANTS[home.span.zone]
        if home.loft:
            trade = FOLIO if not tracks else TEA
        else:

            def cost(op):
                return (
                    op in tracks[-1:],
                    op in tracks[-3:],
                    tracks.count(op),
                    wards.unit(home.seed, op),
                )

            trade = min(menu, key=cost)
        tracks.append(trade)
        yield home, materials(home, trade)
