"""Port Meridian road cassettes. Share a repaired perimeter across visible and walkable faces."""

from ..build_meridian_next_chunks import build_chunk
from ..districts.terrace_rings import repair_chunk
from ..street_surface import StreetNetwork
from .coating import Finish
from .design import Network
from .easing import ease


def road_tiles(chunks, files, select):
    """Keep the full street network in scope even on an individual tile bake."""
    physical = StreetNetwork(chunks, district_bridges=True)
    visible = Network(chunks, district_bridges=True)
    if ease(physical) != ease(visible):
        raise ValueError("Shoulder elevations differ between street meshes")
    from ..districts.lower_city import addresses, cutting
    from ..districts.lower_city import runs
    from ..districts.lower_city.facades import residual

    fronts, houses = addresses.site_plan()
    apertures = tuple(h.slot() for h in houses)
    skin = residual.Skin(visible, fronts, runs.intervals(fronts, houses))
    bare, dressed = [], []
    for index in sorted(select):
        chunk = repair_chunk(chunks[index])
        # Both surfaces use the same parcel cuts, plinths and original address.
        base = build_chunk(chunk, physical)
        visible.finish = Finish(chunk["origin"])
        mesh = build_chunk(chunk, visible)
        # Both faces are cut before either is exported. A street ending at
        # the terrace can have a second, inward-facing apron on another tile.
        bare.append(cutting.carve(base, apertures, chunk=chunk))
        dressed.append(cutting.carve(mesh, apertures, chunk=chunk))
        coverage = skin.finish(mesh, apertures, chunk=chunk)
        if coverage.untreated:
            raise ValueError(
                ("Incomplete cut edge", chunk["chunk_id"], coverage.untreated)
            )
        row = mesh.export(chunk["chunk_id"], files, collision_source=base)
        visible.finish.apply(files, row)
        yield row, visible.finish
    cutting.verify(apertures, bare, paired=dressed)
