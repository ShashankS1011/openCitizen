"""Rigid site-space corrections for obstructed runs on Meridian NEXT's signed tape.

Alter only an intact group. Rotation, span length, inter-module spacing and
the identities of both receiving buildings are invariant.
"""

from __future__ import annotations
from dataclasses import replace
import hashlib
import json
import numpy as np
from Tools.sites.city_gen_v2.quarters import survey
from .bridge_surfaces import spans


# Span, first and last module, original hosts, rigid site-space XYZ translation [m].
# Positions were fitted on a 0.5 m search grid in the transverse/vertical
# plane, then checked against actual triangles and the authored movement bands.
# Shifts 164 and 279 preserve extra space around projecting armored ribs.
FITS = (
    (12, 12279, 12280, (414, 415), (3.548, 2.768, 4.0)),
    (16, 12287, 12288, (8126, 8127), (-5.8707, 3.8125, 0.0)),
    (53, 12370, 12371, (4458, 4463), (-2.0892, -2.808, 0.0)),
    (74, 12414, 12415, (7858, 7861), (0.4413, 0.2351, 4.5)),
    (123, 12513, 12514, (7893, 7894), (-0.6159, -0.7878, 0.0)),
    (136, 12539, 12540, (3334, 3366), (-0.2781, 0.4155, 5.5)),
    (157, 12581, 12583, (5408, 5410), (0.0, 0.0, 1.5)),
    (164, 12596, 12597, (7936, 7937), (0.1934, -0.4611, 0.0)),
    (211, 12690, 12691, (9470, 9475), (0.8359, 1.5941, 0.0)),
    (241, 12749, 12750, (2067, 2072), (-1.6015, 1.198, 0.0)),
    (279, 12825, 12826, (7951, 7954), (0.3091, 0.393, 0.0)),
    (283, 12834, 12835, (5407, 5408), (2.4887, 0.2374, 4.5)),
    (290, 12850, 12851, (7742, 7748), (0.0, 0.0, 7.0)),
    (293, 12858, 12859, (7855, 7861), (-2.951, 6.8951, 7.0)),
    (295, 12863, 12865, (8119, 8121), (-8.9406, -3.2118, 0.0)),
    (297, 12869, 12870, (8089, 8092), (3.4917, 0.2405, 2.0)),
    (298, 12871, 12873, (1345, 1349), (0.0, 0.0, 14.0)),
    (299, 12874, 12876, (7742, 7749), (0.0639, 1.999, 7.0)),
    (300, 12877, 12879, (1292, 1294), (2.9246, -0.6682, 10.0)),
    (301, 12880, 12882, (9427, 9433), (0.0, 0.0, 2.5)),
    (303, 12885, 12887, (7432, 7434), (0.0, 0.0, 4.0)),
    (304, 12888, 12890, (9614, 9620), (4.335, 6.1203, 4.0)),
    (305, 12891, 12893, (1331, 1334), (-1.2541, -5.3551, 0.0)),
)
BEFORE = "bbec8e59f3c298cc348d343474fc7c5029d33fe0863172026ca5ae7c24fb6d72"


def changes(city=None):
    """Ordered street overlay entries [base_index, key, before, after]."""
    if city is None:
        city = survey.load()
    result = []
    for _, first, last, _, xyz in FITS:
        for index in range(first, last + 1):
            row = city["instances"][index]
            key = city["block_part_ids"][row[0]]
            before = row[2:]
            if len(before) != 4:
                raise ValueError(f"Unrecognized bridge pose {index}")
            after = [round(a + b, 4) for a, b in zip(before[:3], xyz, strict=True)] + before[3:]
            result.append([index, key, before, after])
    checked = [[i, key, old] for i, key, old, _ in result]
    raw = json.dumps(checked, separators=(",", ":"), allow_nan=False).encode()
    if hashlib.sha256(raw).hexdigest() != BEFORE:
        raise ValueError("Bridge source poses changed. Repeat the rigid clearance survey.")
    return result


def positioned(city, active, refit):
    """Accept an unapplied or already-applied street overlay, without stacking adjustments."""
    before = list(active)
    adjustments = changes(city) if refit else []
    for i, key, old, new in adjustments:
        name, row = active[i]
        if name != key or row[2:] not in (old, new):
            raise ValueError(f"Conflicting bridge correction at {i}")
        before[i] = (key, city["instances"][i])
        active[i] = (key, [*row[:2], *new])
    bridges = list(spans(city, before))
    if refit:
        for n, a, b, hosts, delta in FITS:
            span = bridges[n]
            if (span.first, span.last, tuple(e.host for e in span.ends)) != (a, b, hosts):
                raise ValueError(f"Unexpected bridge or receiver change at {n}")
            ends = tuple(replace(e, origin=e.origin + np.array(delta)) for e in span.ends)
            bridges[n] = replace(span, ends=ends)
    return bridges, adjustments
