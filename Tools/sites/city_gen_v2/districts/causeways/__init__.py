"""River structures that reuse Meridian's published streets and public routes."""

from __future__ import annotations

from pathlib import Path

from ...urban_blocks import kit
from . import banks, guides
from . import quay, tension

PREFIX = "ub49_causeway_"


def pockets(river, side):
    # Stay between the shoes of the supported structure. On the rail
    # crossing carry the walk outside the measured pier on the left bank.
    a, b = river.common
    if river.theme == "fan":
        base = a + 0.373 * (b - a)
        if side > 0:
            return (base - 18.0, base - 4.3)
        return (base + 4.3, base + 18.0)
    if river.theme == "siding" and side > 0:
        return (101.7, 126.1)
    if river.theme == "truss":
        centre = (a + b) * 0.5 + side * 12.0
        return (centre - 9.0, centre + 9.0)
    return None


def edge(river, model, bank):
    q = bank.fit(model, river.length * 0.5)
    if river.theme == "arch":
        metal, signal = q.cobalt, q.honey
    elif river.theme == "siding":
        metal, signal = q.trim, q.warm
    else:
        metal, signal = q.slate, q.arc
    ledge = pockets(river, bank.sign)
    runs = [(bank.start, bank.stop)]
    if ledge:
        runs = [(bank.start, ledge[0]), (ledge[1], bank.stop)]
        quay.turnout(q, ledge, river.theme == "siding")
    for a, b in runs:
        quay.rail(q, a, b, 0.037, metal, signal)
        quay.haunch(q, a, b, metal, signal)
        if river.theme in ("truss", "siding"):
            tension.trellis(q, a + 0.89, b - 0.89, river.theme == "truss")
    return q


def model(river):
    m = kit.studio()
    p = edge(river, m, river.left)
    q = edge(river, m, river.right)
    if river.theme == "fan":
        tension.fan(river, m, p, q)
    elif river.theme == "arch":
        tension.arch(river, m, p, q)
    guides.bands(m, river)
    return m


def stage(work, plan, jobs, *, folders, refits, supports):
    target = Path(work) / "meridian_works"
    if target.resolve() == kit.DEST.resolve():
        raise ValueError("Stage the river in a working directory")
    target.mkdir(parents=True, exist_ok=True)
    parts, placements = [], []
    rivers = banks.survey(plan, jobs, folders, supports, refits)
    for river in rivers:
        name = PREFIX + river.theme
        if any(key == name for key, _ in placements):
            raise ValueError("Repeated major river crossing")
        parts.append(kit.export(model(river), name, target))
        placements.append([name, river.pose])
    return dict(parts=parts, placements=placements, rivers=rivers)
