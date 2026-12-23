"""Measured floor joints in Meridian's four high-rise frames.

Preserve both sides of each edge in the original local coordinates. A
retained top is the other half of the very same shell. The interchangeable
upper floors meet the same level, just above the last whole row of glazing.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from ...urban_blocks import kit
from ..uppers.profiles import Profile, pane_faces


@dataclass(frozen=True)
class Joint:
    z: float
    width: float
    depth: float
    corner: float
    segments: int
    cy: float = 0.0

    @property
    def bearing(self):
        # The original structural wall rises 144 mm above the last trim.
        # The new ring laps the wall by 46 mm without fouling a mullion.
        return self.z + 0.144


JOINTS = {
    "pier": Joint(112.996, 61.72, 47.02, 5.87, 7),
    "hall": Joint(66.986, 45.18, 42.12, 4.66, 6),
    "cape": Joint(94.079, 70.88, 47.56, 8.31, 6),
    "ridge": Joint(78.26, 91.04, 61.27, 1.04, 2, -0.42),
}


def clip(t, height, *, above=False):
    """Split triangles on a common plane without changing winding or UV projection.

    Always compute the intersection from the lower endpoint. Two independent
    exporters therefore produce bit-identical coordinates along shared edges.
    Exactly coplanar faces belong to the lower half.
    """
    t = np.asarray(t, dtype="<f4").reshape(-1, 3, 3)
    height = float(np.float32(height))
    over = t[:, :, 2] > height
    take = over if above else ~over
    chunks = [t[take.all(1)]]
    for count in (1, 2):
        where = np.flatnonzero(take.sum(1) == count)
        if not len(where):
            continue
        one = np.argmax(take[where] == (count == 1), axis=1)
        tri = t[where[:, None], (one[:, None] + np.arange(3)) % 3].astype(float)
        x, y, z = tri.transpose(1, 0, 2)

        def cut(other):
            lo, hi = (x, other) if above != (count == 1) else (other, x)
            u = ((height - lo[:, 2]) / (hi[:, 2] - lo[:, 2]))[:, None]
            point = lo + (hi - lo) * u
            point[:, 2] = height
            return point

        a, b = cut(y), cut(z)
        if count == 1:
            batch = np.stack([x, a, b], axis=1)
        else:
            batch = np.concatenate(
                [np.stack([a, y, z], axis=1), np.stack([a, z, b], axis=1)]
            )
        batch = batch.astype("<f4")
        normals = np.cross(batch[:, 1] - batch[:, 0], batch[:, 2] - batch[:, 0])
        chunks.append(batch[(normals != 0.0).any(1)])
    return np.concatenate(chunks)


def section(model, tag, *, above=False):
    """Cut only the surveyed shaft. Leave street rooms and landing faces alone."""
    height = JOINTS[tag].bearing
    groups = model.mesh.faces
    for key, triangles in list(groups.items()):
        part = clip(triangles, height, above=above)
        if len(part):
            groups[key] = list(part)
        else:
            del groups[key]


def original(roof):
    from ..podia import receiver, survey

    source = receiver.SOURCE.parent / "meridian_survey" / (roof.key + ".glb")
    m = kit.studio()
    survey.shaft(m, source, survey.HOSTS[roof.key])
    section(m, roof.tag, above=True)
    top = np.concatenate(
        [t for (slot, _), t in m.mesh.triangles().items() if slot >= 0]
    )
    roof.survey(top)
    return m, top


def lower(profile, tag):
    """Use the original bay charts. Never halve a window or a room."""
    h = JOINTS[tag].z
    groups = {}
    for finish, mesh in profile.faces.items():
        part = clip(mesh, h)
        if len(part):
            groups[finish] = part
    bays = []
    for quad, room, blind in profile.bays:
        z = np.asarray(quad)[:, 2]
        if z.min() < h < z.max():
            raise ValueError(
                f"Joint on {tag} cuts through glass by {h - z.min():.3f} / {z.max() - h:.3f}"
            )
        if z.max() <= h:
            bays.append((quad, room, blind))
    parts = list(groups.values())
    if bays:
        parts.append(pane_faces(bays))
    return Profile(profile.name + "_low", groups, bays, np.concatenate(parts))
