"""Solar louvres with a vent aisle to the tower's existing fan deck."""

from __future__ import annotations

from .fascia import fascia
from .saddle import (
    ALLOY, BRASS, BLUE, DARK, ICE, IRON, SLATE, SPAR, WHITE, foil, pair, tip,
)

def shade(m, roof):
    """Cantilevered louvre banks catch morning light. Leave a central vent."""
    fascia(m, roof, 7.52, SLATE, DARK, ICE)
    for q, sign in pair(m, roof, DARK, ALLOY):
        w, d = roof.width*.76, roof.depth
        height = roof.top*(.51 if sign > 0 else .372)
        reach = roof.cx*(.742 if sign > 0 else .64)
        y = -.163*d
        pitch = 14 if sign > 0 else 7
        # Forks taper to the bearings. The lower tie passes outboard of the mast.
        for j in range(2):
            v = y+(-.181 if j == 0 else .181)*d
            foil(q, [(0., v*.85, 1.79, w, d*.182),
                     (0., v*.89, height*.74, w*.67, d*.073),
                     (.21*w, v, height+.27, w*1.08, d*.094)], SLATE)
            q.beam((0., v*.827, height*.71), (0., v, height), w*.36, ALLOY)
            q.beam((0., v, height), (-.5*reach, v, height+.117*reach), .59, SPAR, .874, True)
            q.box(0, v, height, w*1.37, 1.76, .84, DARK, True, cut=.38, segments=3)
        bank = q.moved(y=y, z=height, yaw=90.).pitched(pitch)
        # Local Y points inboard. Keep the open gaps between vanes real at
        # street level, with a separate opaque leading edge on every blade.
        wide = .539*d
        for sign_y in (-1, 1):
            bank.box(wide*.34*sign_y, .401*reach, .0, .674, reach*1.236, .96, IRON, True)
        n = 11 if sign > 0 else 8
        step = 1.21*reach/n
        for i in range(n):
            p = (i+.48)*step-.2*reach
            slat = bank.moved(0, p, .548).pitched(-13)
            length = wide*(1.0-.21*(i/(n-1))**3)
            slat.taper(0, 0, -.094, length, .748*step, .248,
                       [(0., .12), (.135, .0), (.381, .04), (.453, .13)],
                       BLUE if i % 4 else SLATE, True, n=3)
            for end in (-1, 1):
                slat.box((length*.5-.096)*end, 0., .115, .279, step*.502, .484,
                         ALLOY, cut=.096, segments=2)
            slat.box(0, .339*step, .173, length-.67, .217, .097,
                     WHITE if i in (0, n-1) else BRASS)
        # An exposed, continuous trim line gives the wing a readable edge against the sky.
        for side in (-1, 1):
            bank.box(.34*wide*side, .407*reach, -.489, .237, reach*1.162, .088, ICE)
        tip(bank, -.34*wide, reach*.979, .836)

