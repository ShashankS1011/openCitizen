"""Upper stories of retained Meridian shop rows and small workplace courts."""

from math import radians, tan

from ...waterfront_mesh import rect
from ...windward import crescent
from ...windward.panes import window

HOSTS = {
    "balcony": "cdi2_artdeco_residential_crescent_32m",
    "lantern": "cdi3_underworld_noodle_alley_block_24m",
    "woven": "cdi_diagrid_corporate_midrise_32m",
    "terrace": "urb_dense_midrise_row_48m",
}


def cassette(q, width, height, seed, trim, *, bar=None):
    """A sealed bay supported from the sill, with the hood returned to the wall."""
    aperture = width - 0.16
    window(
        q,
        0.0,
        -0.132,
        0.0,
        aperture,
        height - 0.176,
        (seed * 13 + seed // 5) % 16,
        (seed + seed // 7) % 4,
    )
    q.box(0.0, -0.013, 0.0, width, 0.19, height, q.graphite)
    q.box(0.0, -0.097, -0.5 * height + 0.052, width + 0.048, 0.309, 0.107, trim)
    q.box(0.0, -0.144, 0.5 * height - 0.04, width + 0.089, 0.378, 0.116, q.slate)
    if bar is not None:
        q.box(aperture * bar, -0.151, 0.0, 0.057, 0.123, height - 0.121, trim)


def eave(q, width, reach, finish):
    """Sloping rain shield, with a folded lip and two diagonal struts."""
    q.loft(
        [
            rect(0.0, -0.47 * reach, -0.13, width, reach, 0.196),
            rect(0.0, -0.415 * reach, 0.093, width - 0.183, reach, 0.138),
        ],
        finish,
    )
    q.box(0.0, -0.929 * reach, -0.109, width - 0.368, 0.129, 0.094, q.graphite)
    for sign in (-1, 1):
        x = sign * (0.5 * width - 0.133)
        q.beam((x, 0.031, -0.506), (x - sign * 0.107, -0.75 * reach, -0.066), 0.088, q.steel)


def rain_stack(q, z, height):
    """Clip the external header to the blank back wall, clear of the alley."""
    q.box(0.0, -0.093, z + 0.5 * height, 0.667, 0.32, height, q.graphite, cut=0.084)
    for x, half, mat in ((-0.117, 0.117, q.steel), (0.141, 0.068, q.oxide)):
        bend = z + 0.76 * height
        q.drum(x, -0.284, (z + bend) * 0.5, half, half, bend - z, mat, n=10)
        q.beam((x, -0.284, bend - 0.046), (x, -0.11, bend + 0.48), half * 2, mat, n=10)
        q.beam((x, -0.284, z + 0.044), (x, 0.045, z - 0.34), half * 2, mat, n=10)
    for level in (0.11, 0.47, 0.69):
        q.box(0.0, -0.293, z + height * level, 0.518, 0.269, 0.087, q.slate, cut=0.074)


def lantern(p, *, high=False):
    """Tenements either side of the covered noodle alley.

    The south and passage elevations already carry signs, louvers, conduits
    and a fire stair. Fit only the rear concrete and the two 4-panel flanks.
    """
    for side in (-1, 1):
        tall = side < 0
        end = 21.1 if tall else 18.7
        rear = p.moved(8.1 * side, 9.8, yaw=180.0, side=-side)
        z, h = (18.96, 2.495) if tall else (17.809, 1.125)
        if high:
            # A bridge terminating on the rear wall can span a complete
            # wing. Use only the high flank panels above the bearings.
            high_flank = p.moved(side * 12.116, 0.0, yaw=90.0 * side)
            for col in range(4):
                center = 18.837 if tall else 17.873
                q = high_flank.moved((col - 1.5) * 4.58, 0.0, center)
                cassette(q, 3.637, 2.154 if tall else 1.01, 57 + side * 17 + col, q.weathered, bar=-0.137)
            continue
        q = rear.moved(-0.351, 0.0, z)
        cassette(q, 5.625, h, 129 + side, q.oxide, bar=0.116)
        q.box(-1.238, -0.141, 0.0, 0.103, 0.157, h - 0.149, q.weathered)
        eave(q.moved(z=h * 0.5 + 0.077), 5.998, 1.221 if tall else 0.93, q.oxide)
        q.box(0.0, -0.224, -h * 0.5 - 0.051, 5.825, 0.54, 0.187, q.weathered, cut=0.122)
        rain_stack(rear.moved(x=3.062), 11.973, end - 12.14)
        # The service level is lower and narrower than the main loft.
        # Wind screens and condenser louvres share a single overhanging roof.
        shop = rear.moved(-0.864, 0.0, 14.31)
        cassette(shop, 4.42, 2.384, 36 + side, q.slate, bar=-0.084)
        eave(shop.moved(z=1.24), 4.91, 0.909, q.weathered)
        shop.box(-0.06, -0.278, -1.347, 4.84, 0.864, 0.243, q.slate, cut=0.185)
        for post in (-1, 1):
            shop.box(post * 2.045, -0.436, -0.954, 0.069, 0.49, 0.86, q.steel)
        for h in (-0.589, -0.929):
            shop.box(0.0, -0.632, h, 4.156, 0.082, 0.074, q.steel)
        shop.box(2.963, -0.17, 0.001, 0.931, 0.5, 3.326, q.graphite, cut=0.134)
        for k in range(7):
            shop.box(2.965, -0.421, -1.102 + 0.388 * k, 0.778, 0.237, 0.113, q.weathered)
        rear.box(-0.332, -0.166, 12.168, 5.75, 0.452, 0.19, q.graphite)
        for k in range(3):
            shop.box(-0.52, -0.196, 1.613 + 0.169 * k, 2.982, 0.457, 0.053, q.oxide)
        # Follow the actual joints of the 18.4 m armour belt. Keep both
        # unbroken scrap-metal rails (11.4, 16.4) and the cap above them.
        flank = p.moved(side * 12.116, 0.0, yaw=90.0 * side)
        for col in range(4):
            x = (col - 1.5) * 4.58
            seed = col * 11 + 43 + side
            for row in range(2):
                if not tall and row and col in (0, 3):
                    continue
                z, h = (14.034, 2.406) if not row else ((18.655, 2.051) if tall else (17.666, 1.118))
                q = flank.moved(x, 0.0, z)
                cassette(q, 3.637, h, seed + row * 17, q.weathered, bar=(0.176 if col % 2 else -0.137))
                if (seed + row) % 3 != 0:
                    eave(q.moved(z=h * 0.5 + 0.066), 3.95, 0.762, q.oxide if row else q.slate)
                else:
                    for k in range(3):
                        q.box(0.0, -0.204, h * 0.5 + 0.132 * k, 3.849, 0.475, 0.056, q.weathered)
                if row or col != 2:
                    q.box(1.751, -0.196, -0.044, 0.22, 0.434, h - 0.163, q.graphite, cut=0.063)
                    for k in range(3):
                        q.box(1.756, -0.404, 0.054 + 0.165 * k, 0.187, 0.057, 0.08, q.oxide)


def woven(p):
    """Double-height offices inside the tethers of a steel diagrid.

    The two halves of each X have different clear spans on front and flank.
    Keep the windows behind the gussets and the ribs. The lower arrivals
    meet the central 2 diamonds on the south wall at level 19.6 m.
    """
    for face in range(4):
        pitch, r = (6.2, 15.175) if face % 2 else (7.2, 13.175)
        side = p.moved(yaw=90.0 * face).moved(y=-r)
        width = pitch * 0.457 - 0.39
        for i in range(4):
            for tier in range(-1, 3):
                bottom = 22.4 + tier * 7.4
                x = (i - 1.5) * pitch
                seed = face * 173 + 37 * tier + 19 * i
                for sign in (-1, 1):
                    if tier < 0 and (sign < 0 or (face == 0 and i in (1, 2))):
                        continue
                    z = bottom + 3.7 + sign * 2.565
                    q = side.moved(x, 0.0, z)
                    window(
                        q,
                        0.0,
                        -0.091,
                        0.0,
                        width,
                        1.314,
                        (seed + sign * 7) % 16,
                        (i + tier + face + sign) % 4,
                    )
                    q.box(0.0, -0.024, 0.0, width + 0.19, 0.101, 1.49, q.graphite)
                    q.box(0.0, -0.082, sign * 0.698, width + 0.405, 0.218, 0.11, q.steel)
                    q.box(0.0, -0.078, -sign * 0.685, width + 0.073, 0.182, 0.137, q.bronze)
                    if (tier + i + face + sign) % 3:
                        q.box(0.14 * width * sign, -0.093, 0.0, 0.042, 0.085, 1.394, q.slate)
                # Narrow ventilators immediately below a stepped cap. These
                # taper in plan to keep the head of each brace unobstructed.
                if tier < 0:
                    continue
                for j in range(3):
                    side.box(
                        x,
                        -0.083,
                        bottom + 1.99 + 0.174 * j,
                        width * (0.919 - 0.137 * j),
                        0.208,
                        0.081,
                        q.slate,
                    )


def exchange(p, high):
    """West wing. The two linked floors step back between limestone piers."""
    for face in range(2 if high else 3):
        q = p.moved(yaw=180.0 * face if face < 2 else -90.0).moved(y=-10.55 if face < 2 else -8.15)
        span, count = (3.6, 4) if face == 0 else ((4.416, 3) if face == 1 else (4.774, 3))
        for col in range(count):
            w = 2.137 if face == 0 else span - 0.382
            x = span * (col - (count - 1) * 0.5)
            pilot = q.moved(x, 0.0, 24.961)
            cassette(pilot, w, 1.361, col * 17 + face * 19, q.steel, bar=0.141)
            if face == 0:
                for k in range(2):
                    pilot.box(0.0, -0.178, 0.44 - 0.192 * k, w - 0.096, 0.395, 0.052, q.bronze)
            for level in range(2 if high else 0, 4):
                offset = 1.144 if level % 2 else -1.144
                bay = q.moved(x, 0.0, 14.5 + (level // 2) * 6.0 + offset)
                seed = (col + face * 11) * 36 + level * 7
                cassette(bay, w, 2.089, seed, q.bronze, bar=None if face == 0 else -0.143)
                if level % 2:
                    bay.box(0.0, -0.093, 1.046, w + 0.146, 0.591, 0.117, q.steel)
                if face and (level + col) % 3 == 0:
                    for k in range(3):
                        bay.box(0.0, -0.167, 0.88 - k * 0.169, w - 0.187, 0.405, 0.048, q.bronze)


def loggia(q, w, mat):
    """A clipped metal gallery with a continuous rail and a split wind-break."""
    q.loft(
        [
            rect(0.0, -0.337, -0.257, w - 0.378, 0.862, 0.254),
            rect(0.0, -0.561, -0.093, w, 1.225, 0.286),
            rect(0.0, -0.548, 0.067, w, 1.219, 0.286),
        ],
        mat,
    )
    for sign in (-1, 1):
        x = sign * (w * 0.5 - 0.402)
        q.box(x, -1.058, 0.501, 0.089, 0.112, 1.012, q.graphite)
        q.beam((x, 0.064, 0.714), (x, -1.064, 1.004), 0.082, q.steel)
        q.beam((x, 0.032, -0.74), (x, -0.776, -0.112), 0.137, q.graphite)
    q.box(0.0, -1.046, 0.983, w - 0.687, 0.134, 0.097, q.steel)
    q.box(-0.102 * w, -1.06, 0.334, w * 0.634, 0.174, 0.548, q.graphite, cut=0.073)
    q.box(-0.146 * w, -1.146, 0.337, w * 0.513, 0.071, 0.366, mat)


def dispatch(p, high):
    """Slate-clad workrooms split by the original louvred service band."""
    for face in range(2):
        q = p.moved(yaw=180.0 * face).moved(y=-10.95)
        for level, z in enumerate((13.45, 16.986, 20.385, 25.766, 28.928, 32.09, 35.252)):
            if high and level < 3:
                continue
            side = -1.0 if (face == 1) != (level >= 3) else 1.0
            level_bay = q.moved(z=z, side=side)
            for i, (x, w) in enumerate(((-4.17, 2.15), (-0.823, 4.178), (3.453, 3.677))):
                bay = level_bay.moved(x=x)
                seed = face * 101 + level * 17 + i * 13
                cassette(bay, w, 2.573 if level != 2 else 2.338, seed, q.steel, bar=0.107 if i else None)
                if i == 1 and level in (1, 4, 6) and not high:
                    loggia(bay.moved(z=-1.353), w + 0.091, q.cobalt)
                elif i == 0 and level % 3 == 1:
                    for j in range(3):
                        bay.box(0.0, -0.183, 0.598 + j * 0.23, w - 0.133, 0.509, 0.059, q.cobalt)
            level_bay.box(-2.96, -0.245, 0.0, 0.169, 0.571, 3.031, q.cobalt, cut=0.058)
            level_bay.box(-2.97, -0.544, -0.177, 0.076, 0.073, 1.85, q.steel)
        if face:
            for j in range(3):
                air = q.moved(3.578 * (j - 1), 0.0, 23.0)
                air.box(0.0, -0.1, 0.0, 3.245, 0.29, 1.555, q.graphite, cut=0.142)
                for k in range(5):
                    air.box(0.0, -0.247, (k - 2) * 0.255, 3.054, 0.196, 0.091, q.slate)
        # A pair of tapered hoods on either side of the exposed cooling grilles.
        for z, w, x in ((21.736, 6.956, -1.984), (36.839, 10.813, 0.0)):
            q.loft(
                [
                    rect(x, -0.411, z - 0.118, w, 0.945, 0.311),
                    rect(x, -0.507, z + 0.108, w - 0.549, 1.205, 0.421),
                ],
                q.cobalt,
            )


def boarding(p, high):
    """East wing. Deeper outdoor bays wrap the corner on alternating floors."""
    for face in range(2 if high else 3):
        q = p.moved(15.4 if face < 2 else 16.7, 1.2, yaw=(0.0, 180.0, 90.0)[face])
        q = q.moved(y=-10.55 if face < 2 else -7.45)
        pitch = 5.093 if face < 2 else 4.921
        for level in range(2 if high else 0, 4):
            z = 13.35 + 5.5 * level
            for col in range(3):
                side = 1 if (col + level) % 2 == 1 else -1
                x = (col - 1) * pitch
                gallery = col == (face + level) % 3
                w = pitch - 0.395
                bay = q.moved(x, 0.0, z, side=side)
                cassette(bay, w, 2.855, 73 * level + 37 * face + 13 * col, p.bronze, bar=0.162)
                if high:
                    continue
                if gallery:
                    loggia(bay.moved(z=-1.465), w + 0.235, p.slate)
                    eave(bay.moved(z=1.544), w + 0.271, 1.02, p.slate)
                else:
                    # Narrow vertical shades fold over the return of the
                    # neighbouring balcony, exposing the rail between.
                    for j in range(3):
                        fin = bay.moved(-0.5 * w + 0.102 + j * 0.26, -0.277, yaw=23.0)
                        fin.box(0.0, 0.0, 0.0, 0.079, 0.659, 2.92, p.bronze)
                    bay.box(0.0, -0.23, -1.539, w + 0.129, 0.542, 0.269, p.graphite, cut=0.142)


def terrace(p, *, high=False):
    """The three linked buildings on one retained shopfront share no floor datum."""
    exchange(p.moved(-16.0, 1.2), high)
    dispatch(p.moved(-1.0, 1.4), high)
    boarding(p, high)


def lanterns(p):
    """Short frieze above ground lobbies, below the first outdoor tier."""
    angle = 8.2
    pitch = 2.0 * tan(radians(angle)) * 12.2
    for k in range(5):
        q = p.moved(yaw=(2 * k - 4) * angle).moved(y=-12.141, z=11.94, yaw=180.0)
        cassette(q, pitch - 0.26, 2.32, 11 * k + 97, q.bronze, bar=0.131)
        q.box(0.0, -0.144, -1.264, pitch - 0.091, 0.449, 0.181, q.bronze, cut=0.053)
        q.box(0.0, -0.095, 1.158, pitch - 0.055, 0.429, 0.193, q.hull, cut=0.067)
        q.box(0.46 * pitch, -0.145, 0.0, 0.177, 0.432, 2.594, q.hull)
    for side in (-1, 1):
        wing = p.moved(yaw=36.9 * side)
        q = wing.moved(x=side * (radians(angle) * 23.2 + 0.16) * 0.47, y=-17.7, z=11.94, yaw=90.0 * side)
        for j in (-1, 0, 1):
            cassette(q.moved(x=3.462 * j), 3.094, 2.29, 84 + 11 * j + side, q.bronze, bar=-0.166)
        q.box(0.0, -0.166, -1.31, 10.446, 0.536, 0.225, q.bronze)
        for j in (-1.5, -0.5, 0.5, 1.5):
            q.box(j * 3.462, -0.167, 0.0, 0.13, 0.524, 2.557, q.hull, cut=0.05)


def balcony(p, *, high=False):
    """Preserve the lobby and all original railings. Reuse the measured Windward tiers."""
    q = p.moved(y=13.5)
    if not high:
        lanterns(q)
        crescent.tier(q, 13.6, 25.6, 10, 82.0, 23.2, 12.2, 3, 0)
        crescent.tier(q, 25.6, 33.6, 6, 52.0, 21.4, 12.8, 2, 0)
    else:
        # The inner court can take a transfer landing and struts up to
        # +29.93 m. Keep only the convex front on this floor, then resume
        # the wraparound above the bearing canopy and its head-clearance.
        for i in range(6):
            bay = q.moved(yaw=(i - 2.5) * 52.0 / 6.0).moved(y=-21.51, z=27.946)
            cassette(bay, 1.956, 2.15, 21 * i + 68, q.bronze, bar=-0.136)
        crescent.tier(q, 30.26, 33.6, 6, 52.0, 21.4, 12.8, 1, 0)
    crescent.tier(q, 33.6, 39.6, 4, 32.0, 19.6, 13.6, 2, 2)
