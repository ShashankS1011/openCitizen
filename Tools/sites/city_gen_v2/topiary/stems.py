"""Branch cross sections and scanned, folded blades for the mature street stock."""

from __future__ import annotations

from collections import defaultdict
from math import tau
from random import Random

import numpy as np

from ..nursery import branches, charts
from ..nursery.marsh import Plant, norm


def smooth(a, b, offset, steps):
    t = np.linspace(0.0, 1.0, steps + 1)[:, None]
    return a + (b - a) * t + offset * 4.0 * t * (1.0 - t)


class Crown(branches.Shrub):
    """The same leaf profiles, masks, UVs and normals as the city Nursery."""

    def __init__(self, host, folder, variant, seed):
        self.host = host
        self.variant = variant
        self.family = "leaf"
        self.folder = folder
        self.rng = Random(seed + variant * 21191)
        self.u = self.rng.uniform
        self.pieces = []
        self.count = {}
        self.slot = host.crowns[0]

    def add(self, lane, points, uv, ix, smooth=False):
        super().add(lane, points, uv, ix, smooth)
        self.pieces[-1] = (self.slot, *self.pieces[-1][1:])

    def twig(self, points, radius, *, sides=6, flute=0.0, collars=0):
        """Transport the seam along a branch. The bark scale follows the taper."""
        pts = np.asarray(points)
        r = np.broadcast_to(radius, len(pts))
        tangent = norm(np.gradient(pts, axis=0))
        direction = norm(np.cross(tangent[0], np.eye(3)[np.argmin(abs(tangent[0]))]))
        first = []
        for d in tangent:
            direction = norm(direction - (d @ direction) * d)
            first.append(direction)
        first = np.asarray(first)
        second = np.cross(tangent, first)
        u = np.linspace(0.0, 1.0, sides + 1)[None, :, None]
        t = np.linspace(0.0, 1.0, len(pts))[:, None, None]
        angle = tau * u
        outer = first[:, None, :] * np.cos(angle) + second[:, None, :] * np.sin(angle)
        # Slow twisting buttresses, or the old leaf scars on a palm.
        rr = r[:, None, None] * (
            1.0 + flute * (0.68 * np.cos(5 * angle - 2.83 * t) + 0.32 * np.cos(3 * angle + 4.0 * t))
        )
        if collars:
            rr *= 1.0 + 0.156 * np.maximum(0.0, np.sin(t * tau * collars)) ** 2
        xyz = pts[:, None, :] + outer * rr
        xyz[:, -1] = xyz[:, 0]
        lengths = np.r_[0.0, np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()]
        period = max(0.27, min(1.4, r.mean() * tau))
        across = np.linspace(0.0, 1.0, sides + 1)
        uv = np.stack(np.meshgrid(across, -lengths / period), axis=-1)
        uv[:, :, 1] += round(self.u(0.0, 1.0) * 64.0) / 64.0
        self.slot = self.host.wood
        self.family = "bark"
        self.add(None, xyz, uv, branches.grid(xyz), True)
        # Close thicker cuts, including the open heads visible from a
        # raised walk above the palms. Keep the normal sharp at the lip.
        if r[-1] >= 0.01:
            cut = np.vstack((pts[-1], xyz[-1, :-1]))
            grain = np.array([first[-1], second[-1]])
            coords = (cut - pts[-1]) @ grain.T / period + 0.5
            ring = np.arange(1, sides + 1)
            faces = np.stack([np.zeros_like(ring), ring, np.roll(ring, -1)], axis=1)
            self.add(None, cut, coords, faces)
        return pts

    def branch(self, a, b, offset, r, tip=0.0034, n=5, sides=5):
        arc = smooth(a, b, offset, n)
        return self.twig(arc, np.linspace(r, tip, n + 1), sides=sides)

    def spray(self, shoot, direction, reach, width, *, pairs=5, colour=0, broad=False):
        """Alternating decussate pairs with a younger standing tip."""
        self.slot = self.host.crowns[colour]
        scans = charts.QUINCE if broad else charts.BAY
        roll = self.u(-0.48, 0.48)
        for i in range(pairs):
            t = (i + 0.38) / pairs
            point = branches.pick(shoot, 0.086 + 0.918 * t)
            for side in (-1.0, 1.0):
                a = direction + side * self.u(0.52, 1.53)
                size = reach * self.u(0.83, 1.19) * (1.0 - 0.27 * t)
                self.blade(
                    point,
                    a,
                    size,
                    size * width * self.u(0.75, 1.19),
                    self.u(-0.71, 0.29) + t * 0.55,
                    self.u(0.36, 0.91 if broad else 1.31),
                    self.u(-0.38, 0.38),
                    self.rng.choice(scans),
                    steps=5 if broad else 4,
                    roll=roll * side + self.u(-0.27, 0.27),
                    crest=self.u(0.13, 0.33),
                )
        self.blade(
            branches.pick(shoot, 0.987),
            direction,
            reach * 0.71,
            reach * width * 0.69,
            self.u(0.22, 0.81),
            0.61,
            self.u(-0.33, 0.33),
            self.rng.choice(scans),
            steps=5 if broad else 4,
        )

    def crown_parts(self, limits, origin, leaf_min=None, bed=None):
        """Pin both crowns and roots to the source envelope, keeping trunks centred."""
        lower, upper = limits
        pos = np.vstack([p for _, p, *_ in self.pieces])
        low, high = pos.min(0), pos.max(0)
        # Anchor the stems even when wind has biased one side of the crown.
        start = np.array([*origin, low[2]])
        end = np.array([*origin, lower[2]])
        if leaf_min is not None:
            start[2] = min(p[:, 2].min() for k, p, *_ in self.pieces if k in self.host.crowns)
            end[2] = leaf_min
        down = (end - lower) / np.where(start > low, start - low, 1.0)
        up = (upper - end) / (high - start)
        by_slot = defaultdict(list)
        for slot, p, n, uv, ix in self.pieces:
            if bed:
                from .beds import fit

                positions, normal = fit(p, n, low, high, limits, bed)
            else:
                scale = np.where(p < start, down, up)
                positions = (p - start) * scale + end
                normal = n / scale
            by_slot[slot].append((slot, positions, norm(normal), uv, ix))
        self.pieces = []
        for slot, parts in by_slot.items():
            self.pieces = parts
            yield slot, Plant.arrays(self)
