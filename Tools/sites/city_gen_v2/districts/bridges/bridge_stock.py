"""Replay rigidly translated stock bridge boxes, before fabricating their bearings."""

from __future__ import annotations
import numpy as np

from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import intersects
from .bridge_clearance import envelope, others, subset


def reserves(assets, active, bridges):
    """The same oriented armature boxes drive both fit-out and the final survey."""
    for span in bridges:
        e = span.ends[0]
        corners = []
        for i in range(span.first, span.last + 1):
            key, pose = active[i]
            if key != span.key or len(pose) != 6:
                raise ValueError(f"Unexpected bridge pose {i}")
            for name in (key, key + "_c"):
                if name not in assets.files:
                    continue
                bounds = assets.bounds(assets.files[name])
                cube = np.array(np.meshgrid(*bounds.T)).reshape((3, -1)).T
                # End zero faces backwards. Stock modules all share one yaw.
                corners.append(
                    cube * [-1.0, -1.0, 1.0] + (pose[2:5] - e.origin) @ e.turn.T
                )
        geom = np.vstack(corners)
        lo, hi = geom.min(0) - 0.06, geom.max(0) + 0.06
        hi[2] = max(hi[2], 2.05)
        shell = np.array(np.meshgrid(*zip(lo, hi))).reshape(3, -1).T
        shape, bottom, top = envelope(e.put(shell))
        yield span, lo, hi, (shape, bottom, top)


def crosses(triangles, low, high):
    """Exact triangle vs closed local prism, including oblique and grazing cases.

    The axis ranges are the broad phase only. In bridge coordinates a long,
    angled fascia can straddle the corner on two independent axes without
    any point of the actual panel entering the reserved space.
    """
    low, high = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
    mask = intersects(triangles.min(1), triangles.max(1), low, high)
    if not mask.any():
        return mask
    t = np.asarray(triangles[mask], dtype=float)
    edges = t[:, [1, 2, 0]] - t
    axes = np.cross(edges[:, :, None, :], np.eye(3)).reshape(len(t), 9, 3)
    normal = np.cross(edges[:, 0], edges[:, 1])
    axes = np.concatenate((axes, normal[:, None, :]), axis=1)
    centre = (low + high) * 0.5
    extent = (high - low) * 0.5
    projected = (t - centre) @ axes.transpose(0, 2, 1)
    radius = abs(axes) @ extent + 1.0e-8 * np.linalg.norm(axes, axis=2)
    mask[mask] = (
        (projected.min(axis=1) <= radius) & (projected.max(axis=1) >= -radius)
    ).all(axis=1)
    return mask


def check(assets, layout, active, bridges, corridors):
    """Reserve each full transformed armature including roof ribs and side guards."""
    volumes, limits = {}, {}
    for span, lo, hi, (shape, bottom, top) in reserves(assets, active, bridges):
        limits[span.number] = lo, hi
        volumes[span.number, 3] = shape, bottom, top
        hits = list(corridors.contacts([shape], [bottom], [top]))
        if hits:
            raise ValueError(
                ("Bridge crosses a reserved movement band", span.number, hits)
            )
    nearby = others(assets, layout, active, bridges, volumes)
    for which, key, tag, f in subset(assets, nearby, volumes):
        e = bridges[which[0]].ends[0]
        tri = (f - e.origin) @ e.turn.T
        if crosses(tri, *limits[which[0]]).any():
            raise ValueError(("Obstructed bridge envelope", which[0], key, tag))
    return len(volumes)
