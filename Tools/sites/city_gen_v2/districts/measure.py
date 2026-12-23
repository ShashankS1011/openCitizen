"""Full-precision block measurements shared by the district atlas and census."""
from __future__ import annotations

from ..urban_blocks.plans import union
from .retained import terraces
from . import courtyard, streetlife


def planted(outside):
    return union([*(b.base for b in outside.banks if b.role=='green'),
                  *(b.base for b in outside.margins if b.garden)])


def workshop(outside):
    """Credit only serviceable equipment and its operating apron.

    A grille across a setback is a floor finish, not evidence that people
    can use the entire space. Do not double count shade or the island.
    """
    pads=[p.base for p in outside.machines]
    service=union(b.base for b in outside.banks if b.role=='service')
    for key,frame,_ in outside.equipment:
        if key=='ub49_quay_vanes':
            continue
        _,w,d,_=courtyard.MODELS[key]
        apron=frame.box(-w-1.35,-d-1.6,w+1.35,d+1.1)
        pads.append(apron.intersection(service))
    return union(pads)


def area_shapes(g):
    """Clip every layer to its lot and count overlapping uses only once."""
    t, outside = g.d.site, g.block.outside
    footprint = union((g.d.parcel.keep, g.street_wall))
    areas = dict(plot=t.plot, previous=g.d.parcel.base, retained=g.d.parcel.keep,
                 buildings=footprint, upper=g.high, street=outside.network,
                 courts=outside.loops, gardens=planted(outside),
                 water=union(b.base for b in outside.banks if b.role=='pool'),
                 service=workshop(outside),
                 furniture=outside.spaces, shade=outside.shade, drainage=outside.collectors,
                 terraces=terraces(g))
    # Roofs and high cantilevers are excluded. Empty surfaced ground alone
    # does not count as designed space.
    areas["occupied"] = union(areas[key] for key in
                              ("buildings", "street", "gardens", "water", "service", "furniture", "shade", "drainage", "terraces"))
    return {k: shape.intersection(t.plot) for k, shape in areas.items()}


def metrics(g, shapes=None):
    """Measure in square metres before the map simplifies any polygon."""
    if shapes is None:
        shapes = area_shapes(g)
    b, outside = g.block, g.block.outside
    faces=b.district.parcel.quays
    return dict(areas={k: round(float(shape.area), 2) for k, shape in shapes.items()},
                lower_street_m=round(sum(run.length for run in faces),2),
                wall_bays=sum(len(run.drops)-1 for run in faces),
                wings=len(b.wings), stairs=len(b.town.stairs), shops=len(b.town.ports),
                benches=len(outside.seats)+int(bool(outside.perch)), banks=len(outside.banks),
                rain_gardens=sum(b.garden for b in outside.margins),
                yards=len(outside.yards), machines=len(outside.machines), cafes=len(outside.cafes),
                service_walk_m=round(sum(lane.line.length for lane in outside.service_lanes),2),
                details=len(outside.details), seats=sum(len(streetlife.SEATS.get(p.role,())) for p in outside.details),
                passages=sum(len(wing.passages) for wing in b.wings),
                floors=1 + int(bool(b.town.stairs)))
