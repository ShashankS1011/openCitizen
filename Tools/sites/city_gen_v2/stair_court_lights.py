"""Fixed emitters aligned to modelled fixtures, in the module's local frame.

The city recycles the active set. The four independent tenancies in a
stair court share one light apiece. Each has a separate, visible source.
"""

from __future__ import annotations

import math

WARM = (1.0, 0.671, 0.364)
FROST = (0.806, 0.944, 1.0)
BRASS = (1.0, 0.799, 0.528)


def panel(name, priority, point, axis, aim, size, lm, reach, colour):
    def vector(v):
        length = math.hypot(*v)
        return [round(x / length, 6) for x in v]

    return dict(
        id=name,
        kind="rect",
        priority=priority,
        point=[round(x, 6) for x in point],
        aim=vector(aim),
        axis=vector(axis),
        width_m=round(size[0], 4),
        height_m=round(size[1], 4),
        lumens=lm,
        reach_m=round(reach, 4),
        colour=list(colour),
    )


def lights(c):
    entries = []
    for sign, names in ((1, ("task", "bench", "lintel")), (-1, ("counter", "serving", "gate"))):
        y = sign * c.west
        # On the shop ceiling or just below the carved bronze pendant.
        h = c.bridge - 0.193
        if c.bath:
            origin = (sign * 3.251, y * 3.26, h - 0.334 - 0.643 - 0.157 - 0.034)
            entries.append(
                panel(names[0], 4, origin, (sign, 0, 0), (0, 0.187 * y, -1), (0.184, 0.163), 962, 2.927, WARM)
            )
        else:
            origin = (sign * (1.336 + 0.5 * 7.43 / 3.0), y * (3.134 if sign > 0 else 3.021), h - 0.516)
            entries.append(
                panel(
                    names[0],
                    4,
                    origin,
                    (0, y, 0),
                    (0.215 * sign, 0, -1),
                    (1.584 if sign > 0 else 1.312, 0.055),
                    1822,
                    3.885,
                    FROST if sign > 0 else BRASS,
                )
            )
        # The middle overhead batten lights the upper room toward the deep end.
        bay = 2.5 / 4 if c.bath else 1.5 / 3
        u = 1.336 + bay * 7.43
        entries.append(
            panel(
                names[1],
                4,
                (u * sign, y * 3.134, c.bridge + 3.316 - 0.516),
                (0, y, 0),
                (0.157 * sign, 0, -1),
                (1.581, 0.053),
                1310 if c.bath else 1575,
                3.469,
                WARM if c.bath or sign < 0 else FROST,
            )
        )
        # Third wall light follows the centre flight and points away from the facade.
        w = 7.678 / (5 if c.bath else 6)
        z = c.ramp(-8.85 + 3 * w) + 2.639
        entries.append(
            panel(
                names[2],
                3,
                ((-8.85 + 2.5 * w) * sign, (4.374 - 0.05 - 0.226) * y, z - 0.119),
                (sign, 0, 0),
                (0, -0.432 * y, -1),
                (w - 0.363, 0.058),
                1216,
                3.906,
                BRASS if c.bath else FROST,
            )
        )
    entries.append(
        panel(
            "cross",
            3,
            (0.914, 0.0, c.bridge - 0.507),
            (0, 1, 0),
            (-0.25, 0, -1),
            (1.811, 0.113),
            2015,
            4.717,
            WARM if c.bath else FROST,
        )
    )
    return entries
