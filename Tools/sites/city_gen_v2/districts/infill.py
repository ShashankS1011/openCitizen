"""Reproduce a street expansion from the last audited neighbourhood.

The reference only supplies walk topology and demand. Geometry and plot
reservations always come from the live city survey. Choose different prefix
sizes from the *same* reference to keep frontage assignments stable, even
when only one street in an exchange will be built in this pass.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import frontage_mix, growth, neighbourhood_use, neighbourhoods


def edges(layout):
    base, streets, anchors, quiet = neighbourhood_use.survey(layout)
    return dict(
        base=sorted(base),
        streets=sorted(sorted(pair) for pair in streets),
        anchors=sorted(anchors.items()),
        quiet=sorted(quiet),
    )


def from_graph(rows, graph):
    if len(set(graph["base"])) != len(graph["base"]):
        raise ValueError("Repeated reference address")
    pairs = graph["streets"]
    if len({frozenset(pair) for pair in pairs}) != len(pairs):
        raise ValueError("Repeated reference crossing")
    return neighbourhoods.Programme(
        growth.Growth(rows, base=graph["base"]),
        pairs,
        anchors=dict(graph["anchors"]),
        quiet=graph["quiet"],
    )


def signature(rows):
    canonical = json.dumps([rows[k] for k in sorted(rows)], sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(canonical).hexdigest()


def production(rows, extra=0):
    """Rebuild the last signed demand graph without a second copy of the city."""
    snapshot = json.loads(Path(__file__).with_name("reference.json").read_bytes())
    if snapshot["survey"] != signature(rows):
        raise ValueError("The production crossing map and survey are from different cities. "
                         "Use --extend-from with the matching signed observation set.")
    if type(extra) is not int or extra < 0:
        raise ValueError("Expected a nonnegative expansion")
    plan = from_graph(rows, snapshot["graph"])
    return plan, plan.select(snapshot["count"] + extra)


def read(rows, folder):
    root = Path(folder)
    observations = json.loads((root / "observations.json").read_bytes())
    if len(observations) != len(rows) or {r["bid"]: r for r in observations} != rows:
        raise ValueError("The street reference and the construction survey disagree")
    path = root / "architecture" / "meridian_next_quarters_v1.json"
    return from_graph(rows, edges(json.loads(path.read_bytes())))


def prepare(source, plan, *, held=()):
    eligible = plan.eligible(held=held)
    ids = set(source.buildable)
    if not plan.base <= ids <= eligible:
        raise ValueError(
            "The construction set is inconsistent with the street reference"
        )
    revised, pairs = frontage_mix.rebalance(
        source.rows, available=eligible, preserve=plan.base
    )
    if any(revised[i] != source.briefs[i] for i in plan.base):
        raise ValueError("Changed an existing occupation")
    # Civic exhibits are assigned across the whole pre-expansion survey.
    # Keep that allocation as well as every public gateway in the reference.
    source.briefs = revised
    return tuple((a, b) for a, b in pairs if a in ids or b in ids)
