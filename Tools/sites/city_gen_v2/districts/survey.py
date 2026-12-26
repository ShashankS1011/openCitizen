"""Prepare ordinary Meridian blocks from the installed city.

    from .survey import Source
    from .construction import full
    source = Source(range(416, 424))
    for bid in source.ids:
        district = source.plan(bid)
        if district is not None:
            ground = full(district)

Run from the repository root with NumPy, SciPy, Shapely >= 2.1 and the matching
Meridian SourceAssets/generated library, including the loc_kit collision GLBs.
To reuse the citywide measurements across processes, run

    python3 -m Tools.sites.city_gen_v2.districts.habitat /tmp/blocks.json
    python3 -m Tools.sites.city_gen_v2.districts.survey --observations /tmp/blocks.json 416 417

Regenerate that JSON whenever the base city or its meshes change. It supplies
neighbourhood context only. Geometry, access and retirement permissions always
come from the current city and the verified renewal registry.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
from pathlib import Path

from ..quarters import renewal, reserve, survey as city
from . import commons, fabric, ground, habitat, public_art


@lru_cache(maxsize=1)
def _measure_city(basis, folders=()):
    # Cache measurements for one renewal revision, never the heavy spatial
    # indices. JSON keeps each Source's mutable design inputs independent.
    atlas = habitat.city_data(habitat.candidates(), folders=folders)
    survey = habitat.Survey(atlas)
    baseline = habitat.envelope(reserve.Site(json.loads(renewal.CATALOGUE.read_bytes())))
    rows = [survey.observation(bid, baseline) for bid in sorted(atlas.site.by_id)]
    return json.dumps(rows, allow_nan=False, separators=(",", ":"))


def _observations(data, blocks, plots):
    """A truncated survey would change where squares and facing gates are sited."""
    rows = {}
    for item in data:
        bid = item["bid"]
        if type(bid) is not int or bid in rows:
            raise ValueError(f"Invalid or duplicate observation for block {bid}")
        rows[bid] = item
    if rows.keys() != {b["block_id"] for b in blocks}:
        raise ValueError("Observations must cover the entire current Meridian city")
    for block, plot in zip(blocks, plots, strict=True):
        bid = block["block_id"]
        item = rows[bid]
        if (item["zone"] != block["district"] or item["z"] != round(block["z"], 3)
                or item["centre"] != [round(x, 3) for x in plot.centroid.coords[0]]
                or item["area"] != round(plot.area, 3)):
            raise ValueError(f"Observation for block {bid} does not match the current city")
    return dict(sorted(rows.items()))


class Source:
    """Compose briefs citywide, then open a shared construction survey for a batch.

    Pass the complete set to be built together. Only those blocks can release
    buildings or repair stairs. Each plan sees every retained neighbour.
    """
    def __init__(self, ids, observations=None, *, folders=()):
        ids = tuple(ids)
        if not ids or any(type(i) is not int for i in ids) or len(set(ids)) != len(ids):
            raise ValueError("Expected distinct integer block IDs")
        self.ids = tuple(sorted(ids))
        blocks, plots = city.terraces(json.loads(city.GEOMETRY.read_bytes()))
        unknown = set(ids) - {b["block_id"] for b in blocks}
        if unknown:
            raise ValueError(f"Unknown Meridian blocks {sorted(unknown)}")

        folders = tuple(Path(f).resolve() for f in folders)
        raw = (_measure_city(renewal.load().basis, folders) if observations is None
               else Path(observations).read_bytes())
        self.rows = _observations(json.loads(raw), blocks, plots)
        self.briefs, self.pairs = fabric.compose(self.rows.values())
        self.civic = public_art.programme(self.rows, self.briefs)
        self.buildable = tuple(i for i in self.ids
                               if i not in habitat.FIXED and self.briefs[i]["form"] != "edge")
        self.omitted = {}
        if self.buildable:
            lots = ground.Lots(self.buildable, habitat.candidates(), folders=folders)
            self.omitted = lots.omitted
            # A caller often examines a parcel and then builds it. Bound
            # retained geometry when a whole district is processed in turn.
            self._parcel = lru_cache(maxsize=8)(lots.parcel)

    def parcel(self, bid):
        if bid not in self.buildable:
            raise ValueError(f"Block {bid} is outside this ordinary construction batch")
        return self._parcel(bid)

    def plan(self, bid):
        """Return None for protected edges and landmarks, which retain their plots."""
        if bid not in self.ids:
            raise ValueError(f"Block {bid} was not surveyed for construction")
        if bid not in self.buildable:
            return None
        brief = dict(self.briefs[bid], civic=self.civic[bid])
        district = commons.arrange(self.parcel(bid), brief)
        if district is None:
            # The brief expected a viable street. Silently dropping a plan
            # here could leave its old buildings on the retirement list.
            raise ValueError(f"Block {bid} has no accessible public ground. Rebuild the batch without it.")
        if {87, 112} <= set(self.buildable):
            from .podia import forecourt
            district = forecourt.reserve(district)
        return district


def main():
    parser = argparse.ArgumentParser(description="Inspect Meridian's ordinary street plans.")
    parser.add_argument("--observations", type=Path, help="Complete districts.habitat JSON")
    parser.add_argument("--folder", type=Path, action="append", default=[])
    parser.add_argument("ids", type=int, nargs="+")
    args = parser.parse_args()
    source = Source(args.ids, args.observations, folders=args.folder)
    for bid in source.ids:
        district = source.plan(bid)
        print(json.dumps(dict(bid=bid, form=source.briefs[bid]["form"],
                              gates=list(district.spine) if district else [],
                              streets=len(district.lanes.links) if district else 0,
                              renewed=list(district.parcel.removed) if district else [])))


if __name__ == "__main__":
    main()
