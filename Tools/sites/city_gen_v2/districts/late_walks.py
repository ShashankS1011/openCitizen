"""Signed sidecars for the two walk batches which follow the public lanes.

old_streets.json describes the inherited blocks' street walks, borough_walks.json
the visits to their furniture. The audit reads them back against the final layout.
"""

from __future__ import annotations

from collections import Counter

from ..quarters.publish import packed
from .legacy_links.verify import digest

STREETS, BOROUGHS = "old_streets.json", "borough_walks.json"


def streets(work, data, batch, first):
    rows = batch["rows"]
    if data["walks"][first : first + len(rows)] != rows:
        raise ValueError("The street batch is not at this address")
    roles = [[i, tag] for i, _, tag, _ in batch["served"]]
    doc = dict(version=1, first=first, walks=len(rows), proof=digest(rows), roles=roles,
               gates=batch["index"]["gates"], links=batch["streets"],
               summary=dict(Counter(tag for _, tag in roles)))
    (work / STREETS).write_bytes(packed(doc))
    return doc["summary"]


def boroughs(work, data, first):
    rows = data["walks"][first:]
    places = [p for p in data["activity"]["places"] if p["walk"] >= first]
    doc = dict(version=1, first=first, walks=len(rows), proof=digest(rows), places=len(places),
               proof_places=digest(places), kinds=dict(Counter(p["kind"] for p in places)))
    (work / BOROUGHS).write_bytes(packed(doc))
    return dict(walks=len(rows), places=len(places))
