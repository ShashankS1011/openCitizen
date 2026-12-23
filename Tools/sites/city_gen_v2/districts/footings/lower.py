"""Fit shallow structural details within an opaque wall or an interrupted pier.

A fifteen-metre pier needs a deep toe and a clear shoulder. Its mounting
plane can still carry a shallow assembly, or independent sections to either
side of a terrace. Every alternative gets its own complete clearance test.
"""

from __future__ import annotations

from dataclasses import replace


# Material suffixes belong to measured, opaque hosts only. Stop below the
# first upper-storey kit and keep window, opening and ledge masks intact.
# The whole surface, including unmodified trim, comes from the checked GLB.
HALL = 'cdi3_harbor_maritime_guildhouse_28m'
LAB = 'cdi2_cantilever_research_lab_32m'
HOSTS = {
    'urb_dense_midrise_row_48m': ('_LimestoneFacade_Day', 10.55, 'fin'),
    'cdi2_artdeco_residential_crescent_32m': ('_pearl_limestone', 9.95, 'branch'),
    'cdi_civic_library_pavilion_32m': ('_PearlLimestone', 10.25, 'branch'),
    'cdi2_botanical_greenhouse_tower_32m': ('_pearl_limestone', 15.2, 'frond'),
    'mc6_double_wide_civic_plaza_hall_72m': ('_pearl_cladding', 15.2, 'branch'),
    'cdi3_underworld_noodle_alley_block_24m': ('_UnderworldConcrete', 10.8, 'feed'),
    HALL: (('_MarineTitanium', '_CompositeConcrete'), 10.8, 'feed'),
    LAB: ('_LabCeramicWhite', 16.25, 'fin'),
}
# These two high returns overlook an open-front dock or an undercroft.
# Other hosts keep the usual exterior-only rule, including the apron.
RETURNS = {HALL, LAB}
STYLES = {'fin', 'branch', 'frond', 'feed'}
DEPTH = .286
OFFSET = 1_000_000


def courses(key, plane, index, bounds):
    """Only broad, uninterrupted returns merit a second skin."""
    from .faces import Bay
    x0, y0, x1, y1 = bounds
    length, high = x1-x0, y1-y0
    if length < 3.4 or high < 3.4 or length*high < 21.:
        return
    style = HOSTS[key][2]
    pitch = 6.25 if style == 'feed' else 7.35
    n = max(1, round(length/pitch))
    step = length/n
    for j in range(n):
        yield Bay(plane, float(x0 + (j+.5)*step), float(y0+.14),
                  float(step-.25), float(high-.31), style, index*5+j+round(y0*.5))


def alternatives(bay):
    """Disjoint layouts within one original load-bearing rectangle.

    The integer IDs also identify *specific* meshes at instancing time.
    A missing neighbour never changes an ID, aperture, or fitting shape.
    """
    if bay.style != 'pier' and bay.style not in STYLES:
        return
    w, h = bay.span, bay.rise
    shallow = bay
    if bay.style == 'pier':
        shallow = replace(bay, span=w-.18, rise=h-.22, sill=bay.sill+.11, style='feed')
        yield ((1, shallow),)
    w, h = shallow.span, shallow.rise
    if h >= 6.8:
        # The top element can spring over occupied sills and display cases.
        at = min(5.55, h*.48)
        yield ((2, replace(shallow, rise=at-.10)),
               (3, replace(shallow, sill=shallow.sill+at+.10, rise=h-at-.10, phase=shallow.phase+1)))
    if w >= 6.25 and h >= 4.:
        # Keep a tall, narrow return beside a perpendicular building.
        yield tuple((4+j, replace(shallow, mid=shallow.mid+x*w, span=w*.5-.10,
                                  phase=shallow.phase+j)) for j, x in enumerate((-.25,.25)))


def expand(slots):
    """Reserve independent candidates. Road skirting never competes for wall panels."""
    layouts = {}
    for i in range(len(slots)):
        slot = slots[i]
        for set_ in alternatives(slot.bay):
            ids = []
            for piece, bay in set_:
                order = OFFSET + slot.ordinal*8 + piece
                ids.append(len(slots))
                slots.append(type(slot).at(slot.building, slot.bid, order, bay))
            layouts.setdefault(i, []).append(ids)
    return layouts


def decide(slots, layouts, blocked):
    """Keep every successful original. Recover the largest clear sections otherwise."""
    added = []
    for parent, variants in layouts.items():
        if parent not in blocked:
            continue
        def coverage(ids):
            return sum(slots[i].bay.span*slots[i].bay.rise for i in ids if i not in blocked)
        added.extend(slots[i] for i in max(variants, key=coverage) if i not in blocked)
    return added
