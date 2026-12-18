"""Independent static modules. Only the arcade and five runs carry collision."""
from __future__ import annotations

from Tools.world.orbital_decks.parts import Part
from . import cabinets,fountain,layout,marks,spine


def catalogue():
    parts={'basin':(fountain.body,None)}
    for i,key in enumerate((*layout.RUNS,"shut")):
        parts[key]=(spine.run,i)
    for i,key in enumerate(layout.TRADE):
        parts["case_"+key]=(cabinets.shop,i)
        parts["blade_"+key]=(marks.blade,i)
    for i,key in enumerate(layout.HALLS):
        parts["hall_"+key]=(marks.bazaar,i)
    return parts


def piece(key):
    fn,i=catalogue()[key]
    p=Part()
    if i is None:
        fn(p)
    else:
        fn(p,i)
    return p
