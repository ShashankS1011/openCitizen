"""Site-tested gallery piers and small exhibitions in the original shopping courts.

The fittings are one reversible subset of the shared decks batch. An old
retail chamber gets stock only when the same run already uses the tested
lower-city cabinet library. Add no new door, worktop, light actor or NPC slot.
"""

from __future__ import annotations

from collections import Counter
import numpy as np

from ...quarters.publish import packed
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from ..rainwalk import clearance, sweeps
from . import survey, cases, services, sails, millwork, allocation


STYLES = {
    "case": tuple(cases.CASES),
    "alcove": ("arbor", "compressor", "steel", "brass"),
    "cornice": ("louver", "awning"),
    "vault": ("palm", "quench"),
    "soffit": ("palm", "quench"),
    "retail": ("market", "optics"),
    "brow": tuple(sails.AWNINGS),
    "louver": tuple(sails.AWNINGS),
    "insert": ("fold", "register"),
}


def model(profile, style):
    if style not in STYLES[profile]:
        raise ValueError(("Unknown gallery model", profile, style))
    w, h, d = survey.PROFILES[profile]
    m = kit.studio()
    p = m.elevation()
    if profile == "soffit":
        services.soffit(m, style)
    elif profile == "vault":
        services.vault(p, style)
    elif profile == "cornice":
        millwork.cornice(p, style)
    elif profile == "retail":
        millwork.shop(p, style)
    elif profile in ("louver", "brow", "insert"):
        sails.upper(p, style, w, h, d)
    elif style in ("steel", "brass"):
        services.riser(p, w, h, style)
    else:
        cases.lower(p, style, w, h)
    _verify(m, profile, style)
    return m


def _verify(m, profile, style):
    """The prisms used during surveying must also contain the emitted triangles."""
    cells = list(survey.Seat("", 0, 0, None, 0.0, profile).regions())
    triangles = np.concatenate(list(m.mesh.triangles().values()))
    inside = np.zeros(len(triangles), dtype=bool)
    for left, right, low, high, reach in cells:
        ok = (triangles >= [left + 0.001, -reach + 0.001, max(0.011, low + 0.001)]) & (
            triangles <= [right - 0.001, 0.0275, high - 0.001]
        )
        inside |= ok.all((1, 2))
    if not inside.all() or m.lights:
        raise ValueError(
            ("Unmeasured gallery geometry", profile, style, len(inside) - int(inside.sum()))
        )


def measure(assets, data, jobs, poses, parts):
    stocked = millwork.inventory(assets, parts)
    candidates, excluded = survey.offer(assets, data, jobs, stocked)
    protected = sweeps.protect(assets, data, jobs, candidates)
    contacts = clearance.intruders(assets, data, poses, candidates, protected, host=survey.bearing)
    if changed := list(assets.changed()):
        raise ValueError(("Gallery inputs changed", changed[:3]))
    good = survey.approve(
        [q for i, q in enumerate(candidates) if i not in protected and i not in contacts]
    )
    installed = list(allocation.schedule(good))
    summary = dict(
        candidates=len(candidates),
        protected=len(protected),
        obstructed=len(contacts),
        clear=len(good),
        fitted=len(installed),
        hosts=len({i.fit.index for i in installed}),
        blocks=len({i.fit.bid for i in installed}),
        models=len({i.name for i in installed}),
        displays=sum(i.fit.socket.profile == "retail" for i in installed),
        placements=sum(1 for item in installed for _ in item.placements()),
    )
    reasons = dict(
        excluded=dict(excluded),
        uses=dict(Counter(protected.values())),
        meshes=dict(Counter(contacts.values())),
    )
    return installed, summary, reasons


def extend(district, data, pieces, poses):
    out = district.work / "meridian_works"
    if out.resolve() == kit.DEST.resolve():
        raise ValueError("Stage fitted gallery bays outside the installed library")
    if any(name.startswith(survey.PREFIX) for name, _ in poses) or any(
        name.startswith(survey.PREFIX) for name in data["block_part_ids"]
    ):
        raise ValueError("Repeated gallery batch")
    installed, summary, reasons = measure(
        Sources(district.folders), data, district.jobs, poses, pieces
    )
    builders = {i.name: (i.fit.socket.profile, i.style) for i in installed}
    parts = []
    for name, args in sorted(builders.items()):
        record = kit.export(model(*args), name, out, study=False)
        if record["lights"] or not record["collision_triangles"]:
            raise ValueError(("Missing paired passive fitting", name))
        parts.append(record)
    receipts = []
    for item in installed:
        rows = list(item.placements())
        poses.extend(rows)
        q = item.fit
        receipts.append(
            dict(
                index=q.index,
                bid=q.bid,
                key=item.name,
                pose=q.pose,
                bay=q.socket.address,
                stock=rows[1:],
            )
        )
    pieces.extend(parts)
    (district.work / "archivolt.json").write_bytes(
        packed(dict(summary=summary, skipped=reasons, rows=receipts))
    )
    print("Galleria wall returns", summary, flush=True)
    return summary
