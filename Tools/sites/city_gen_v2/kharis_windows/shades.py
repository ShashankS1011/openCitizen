"""Inside fittings for a 152 cm opening. Work in the elevation's X, Z, depth.

The original iron is at ±60 mm, the outside tilework starts beyond it.
Stay behind the jamb and within the inner adobe face. All the dark areas
between the drawn fabrics are real views into the occupied rooms.
"""
from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import Kiln, path, point


def _hardware(p):
    for side in (-1., 1.):
        u = p.place((.752*side, 0., 0.), mirror=side<0.)
        u.tile((.013, 1.754, -.081), (.053, 1.195, .055), "cedar", .013)
        for y in (1.224, 2.251):
            u.tile((.004, y, -.116), (.067, .115, .072), "bronze", .013)
            u.rod((-.047, y, -.12), (-.027, y, -.12), .016, "brass")
    p.rod((-.756, 2.261, -.118), (.756, 2.261, -.118), .021, "bronze", 16)


def _cloth(p, start, stop, top, bottom, depth, coat, cycles, amplitude, *, tie=False, border="reed"):
    # Develop a wavy selvedge. Tension near the tie gathers the folds
    # toward the outer jamb without flattening the bottom hem.
    s, t = np.meshgrid(np.linspace(0., 1., cycles*10+1), np.linspace(0., 1., 17))
    gathered = np.exp(-((t-.595)/.13)**2) if tie else np.zeros_like(t)
    theta = 2*np.pi*(cycles*s+.065*np.sin(4.2*t+s*3.))
    x = start+(stop-start)*s*(1.-.54*gathered+.039*np.sin(np.pi*t)*np.sin(np.pi*s))
    y = top+(bottom-top)*t+np.sin(np.pi*s)*(.027*np.sin(s*18.+.3)*t**4-.023*t)
    z = depth+amplitude*(1.-.47*gathered)*np.sin(theta)-.009*np.cos(7.*t)*np.sin(np.pi*s)
    # Skin with a narrow turned edge, so the inside of the room sees cloth too.
    front = point(x, y, z+.002)
    back = point(x, y, z-.002)
    for panel, reverse in ((front, False), (back, True)):
        flip = (stop>start) != reverse
        p.skin(panel[:15], coat, flip=flip)
        p.skin(panel[14:16], border, flip=flip)
        p.skin(panel[15:], coat, flip=flip)
    for axis in (0, 1):
        for i in (0, -1):
            p.skin(np.stack([front.take(i, axis), back.take(i, axis)]), coat,
                   flip=((i==0) != (axis==0)) != (start>stop))
    if tie:
        outer = start+(stop-start)*.50
        p.brace((start, 1.611, -.078), (outer, 1.607, -.078), .034, .016, border)
        p.rod((outer, 1.606, -.078), (outer-.014, 1.393, -.084), .006, "brass")
        p.rod((outer-.014, 1.416, -.084), (outer-.014, 1.357, -.084), .015, border)


def _drapes(p, colour, light):
    for sign in (-1, 1):
        width = (.294 if sign == 1 else .178) if light else (.311 if sign == 1 else .515)
        _cloth(p, sign*.775, sign*(.775-width), 2.272, 1.226, -.133,
               colour, 4 if width>.23 else 3, .035, tie=True,
               border="linen" if not light else "lagoon")
        for j in range(5):
            x = sign*(.709-j*width*.192)
            p.rod((x-.012, 2.261, -.118), (x+.012, 2.261, -.118), .033, "brass", 12)


def _half_roll(p, pigment):
    # Differently set roller brakes for the two leaves of a shop window.
    for sign, bottom in ((-1, 2.146), (1, 1.881)):
        x = .374*sign
        q = p.place((x, 0., 0.))
        q.rod((-.341, 2.261, -.118), (.341, 2.261, -.118), .056, "canvas", 18)
        _cloth(q, -.347, .347, 2.222, bottom, -.109, pigment, 5, .020, border="canvas")
        q.rod((-.349, bottom, -.109), (.349, bottom, -.109), .014, "cedar", 9)
        for u in (-.298, .298):
            q.rod((u, bottom, -.094), (u, 2.276, -.094), .005, "iron", 6)
            q.rod((u-.011, bottom, -.109), (u+.011, bottom, -.109), .022, "brass")
        for dx in (-.366, .366):
            q.rod((dx, 2.236, -.103), (dx, 1.182, -.106), .009, "bronze")


def _louvre(p, finish, closed):
    for sign in (-1., 1.):
        x = sign*.375
        for i in range(12 if closed else (5 if sign<0 else 3)):
            cy = 2.248-i*.091
            o = p.place((x, cy, -.122), roll=-31 if closed else -64)
            o.tile((0., 0., 0.), (.741, .109, .019), finish, .009, .003)
            if i%3 == 0:
                o.tile((0., -.039, .011), (.704, .013, .006), "brass", .005)
        for xx in (x-.286, x+.286):
            p.rod((xx, 2.284, -.083), (xx, 1.191, -.083), .005, "iron", 6)


def _blind(p, colour):
    # A closed, lined dust screen for unoccupied upper workshops. Do not
    # expose an empty shell or the back side of a neighbouring room.
    p.tile((0., 1.75, -.191), (1.596, 1.207, .014), "cedar", .014)
    if colour in ("blue", "timber"):
        _louvre(p, colour, True)
    else:
        _cloth(p, -.780, .780, 2.303, 1.18, -.119, colour, 13, .022, border="madder")
        for sign in (-1., 1.):
            for z in (1.248, 2.148):
                p.tile((sign*.384, z, -.077), (.756, .028, .018), "cedar", .006)
            p.rod((sign*.621, 2.24, -.082), (sign*.617, 1.216, -.082), .005, "brass", 6)


def _sill(piece, key):
    # The original sandstone cap ends at Z=1.156 m. Fit things to it
    # within the reveal, behind every exterior fan and grille.
    z = 1.154
    if key == "studio":
        # A sun-driven still with a finned spindle, divided collector,
        # drain bend and a stubby return bottle in its cradle.
        tray = piece.place((.314, -.123, z))
        tray.tile((0., 0., .016), (.396, .128, .033), "iron", .018)
        for x, radius, height, coat in ((-.12,.046,.137,"slip"),(.105,.054,.291,"bronze")):
            r, h = radius, height
            tray.pot((x, 0., .028), [(0., .74*r), (.02, r), (.77*h, r), (.86*h, .55*r),
                                     (.96*h, .55*r), (h, .44*r)], ["brass",coat,coat,"iron","brass"], 14)
        for i in range(5):
            tray.pot((.105, 0., .143+i*.021), [(0., .061),(.008, .061)], "brass", 16)
        pipe = point(.105+.036*np.sin(np.linspace(0., np.pi, 16)), 0.,
                     np.linspace(.302, .377, 16))
        tray.tube(pipe, .009, "bronze")
        tray.tube(path(pipe[-1], (.071,.0,.413), (-.116,.0,.385), (-.118,.0,.157), n=20), .009, "brass")
    elif key == "archive":
        # Thin brass clasps interrupt the stacked paper silhouettes.
        for j, (w, x, tint) in enumerate(((.346,-.47,"madder"),(.298,-.451,"reed"),(.326,-.493,"indigo"))):
            book = piece.place((x,-.126,z+j*.044), yaw=3.-j*3.)
            book.tile((0.,0.,.022), (w,.121,.042), tint, .009)
            book.tile((.118,.0,.022), (.023,.129,.047), "brass", .006)
            for dz in (.011, .032):
                book.tile((-.031,.061,dz), (w*.65,.005,.006), "linen", .002, .0006)
    else:
        # Thrown jars with a narrow brass ring and a recessed neck.
        centre = {"water":-.39, "hearth":.12, "inn":.43}[key]
        for i, (h, r) in enumerate(((.155, .057),(.227,.067),(.115,.051))):
            x = centre+(i-1)*.14
            y = -.124-(.008 if i==2 else 0.)
            if key=="hearth" and i<1:
                continue
            tint = "clay" if i==0 else ("lagoon" if i==1 else "slip")
            piece.pot((x,y,z), [(0.,.55*r),(.017,.65*r),(.36*h,r),(.52*h,r),
                                (.61*h,.94*r),(.81*h,.48*r),(.92*h,.51*r),
                                (.97*h,.58*r),(h,.52*r),(h,.39*r),(.86*h,.37*r)],
                      ["bronze",tint,tint,"brass",tint,tint,"brass",tint,tint,"iron"], n=16)
            if i==1:
                piece.rod((x,y,z+h-.014), (x,y,z+h+.023), .025, "cedar", 11)


OPEN = ("studio", "water", "archive", "inn", "hearth")
PRIVACY = ("reed", "timber", "blue", "canvas")
KEYS = OPEN + PRIVACY


def make(key):
    panel = Kiln()
    p = panel.front()
    _hardware(p)
    if key == "studio":
        _louvre(p, "timber", False)
    elif key in ("water", "archive"):
        _half_roll(p, "lagoon" if key=="water" else "reed")
    elif key in ("inn", "hearth"):
        _drapes(p, "linen" if key=="inn" else "madder", key=="inn")
    elif key in PRIVACY:
        _blind(p, key)
    else:
        raise ValueError("Unknown finish "+key)
    if key in OPEN:
        _sill(panel, key)
    return panel
