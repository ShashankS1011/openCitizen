"""Public galleries on residential and commercial upper floors.

Run after the two-stair links are final, before offsets for signed walks.
Any structural or furniture addition is mandatory in the subsequent complete
neighbourhood replay. A failed part cannot silently disappear from a route.
"""

from __future__ import annotations

from collections import Counter
from ...quarters.publish import packed


def install(district, data, galleries):
    from .. import deck_pockets, high_streets, foundry_walls
    from . import fixtures, places, layout

    work = district.work
    folders = district.folders
    jobs, plans = district.jobs, district.plans
    # No new occupied geometry should make a second previously free floor
    # look like a legal extension. Both tests start with the same survey.
    open_sites = deck_pockets.fit(data, jobs, galleries, folders=folders)
    upper = high_streets.stage(work, data, jobs, plans, galleries, folders=folders)
    poses = high_streets.append(jobs, plans, upper)
    parts, proposals, report = places.arrange(jobs, plans, open_sites)
    poses.extend(proposals)
    pieces = upper["parts"] + list(fixtures.export(work / "meridian_works", parts))
    foundry_walls.extend(district, data, pieces, poses)
    from .. import fixture_refits
    if fixture_refits.on_boulevards(folders):
        from ..lower_city import bake, quays
        bake.extend(district, pieces, poses)
        quays.extend(district, data, pieces, poses)
        from .. import conservatories
        conservatories.extend(district, data, pieces, poses)
    from ..refinery import HOST
    matched = HOST in data.get("tower_refits", {}).get("parts", ())
    if matched:
        from ..refinery import fit
        fit.extend(district, data, pieces, poses)
        from .. import shiftworks
        shiftworks.extend(district, data, pieces, poses)
        from .. import plantrooms
        plantrooms.extend(district, data, pieces, poses)
    from .. import arcade_returns, rainwalk
    arcade_returns.extend(district, data, pieces, poses)
    rainwalk.extend(district, data, pieces, poses, galleries)
    if pieces or poses:
        layout.attach(district, data, pieces, poses)
    if matched:
        fit.check(data)
    checks = places.prove(data, jobs, report, folders)
    summary = dict(
        settings=len(report),
        sites=len({r["bid"] for r in report}),
        models=len(parts),
        uses=dict(Counter(r["use"] for r in report)),
        **checks,
    )
    spans = upper["records"]
    active = high_streets.prove(data, jobs, spans, folders)
    third = dict(
        activity=active,
        sites=len(spans),
        models=len(upper["parts"]),
        stairs=sum(r["stairs"] for r in spans),
        rooms=sum(r["shops"] for r in spans),
        landing_rooms=sum(bool(r.get("arcade", {}).get("wing")) for r in spans),
        area=round(sum(r["area"] for r in spans), 2),
        length=round(sum(r["length"] for r in spans), 2),
    )
    (work / "lookouts.json").write_bytes(packed(dict(summary=summary, rows=report)))
    (work / "high_streets.json").write_bytes(packed(dict(summary=third, rows=spans)))
    print("Furnished upper decks", summary, flush=True)
    print("Third-floor streets", third, flush=True)
    return summary, third
