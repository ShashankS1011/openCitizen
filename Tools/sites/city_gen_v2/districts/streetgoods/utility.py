"""A paired sorting dock and an air-to-water condenser for servicing streets."""

from math import tau

from ...waterfront_mesh import oval, rect
from .hardware import eye, stud


def _intake(q, cans, coat):
    """The same pressing folds into a round throat or a long paper slot."""

    def profile(z, w, h, r):
        if cans:
            # Match the starting corner and winding of rect(). Starting at
            # the positive X axis would fold this annulus across the opening.
            return oval(0, 0, z, w / 2, h / 2, 20, phase=tau * 0.525)
        return rect(0, 0, z, w, h, r, 4)

    mouth = (0.325, 0.325) if cans else (0.411, 0.16)
    w, h = mouth
    q.loft(
        [
            rect(0, 0, -0.173, 0.518, 0.456, 0.073, 4),
            rect(0, 0, -0.002, 0.548, 0.52, 0.108, 4),
            rect(0, 0, 0.021, 0.502, 0.469, 0.097, 4),
            profile(0.026, w, h, 0.074),
        ],
        coat,
        caps=False,
    )
    q.loft(
        [
            profile(0.024, w + 0.043, h + 0.043, 0.084),
            profile(0.041, w + 0.026, h + 0.026, 0.081),
            profile(0.047, w - 0.038, h - 0.038, 0.054),
            profile(-0.064, w - 0.059, h - 0.059, 0.049),
        ],
        q.tire,
        caps=False,
    )
    q.face(profile(-0.064, w - 0.059, h - 0.059, 0.049), q.black)
    if cans:
        q.ring(0, 0, -0.029, 0.134, 0.134, 0.017, 0.023, coat, 20)
        for i in range(3):
            tongue = q.moved(yaw=i * 120 + 30)
            tongue.box(0, 0.121, -0.014, 0.069, 0.046, 0.028, q.graphite, cut=0.014)
            tongue.beam((-0.031, 0.103, -0.011), (0.031, 0.103, -0.011), 0.022, q.steel, n=6)
    else:
        for y in (-0.049, 0.049):
            q.beam((-0.152, y, -0.031), (0.152, y, -0.031), 0.023, q.steel, n=8)


def sorter(m):
    """Separate toe releases and shaped chutes distinguish the return streams."""
    m.taper(
        0,
        0.379,
        0,
        1.172,
        0.725,
        0.103,
        [(-0.024, 0.038), (0.077, 0), (0.113, 0.019), (0.132, 0.059)],
        m.tire,
        n=3,
    )
    m.solid(0, 0.381, 0.055, 1.14, 0.679, 0.157, cut=0.116)
    for s, coat in [(-1, m.orange), (1, m.blue)]:
        q = m.moved(0.288 * s)
        q.taper(
            0,
            0.409,
            0,
            0.542,
            0.588,
            0.112,
            [(0.089, 0.039), (0.227, 0.018), (0.766, 0), (0.814, 0.021)],
            m.graphite,
            n=3,
        )
        q.taper(
            0,
            0.408,
            0,
            0.566,
            0.608,
            0.113,
            [(0.776, 0.033), (0.806, 0), (0.862, 0), (0.893, 0.019)],
            coat,
            n=3,
        )
        # The hood is moulded around the sloping throat, right up
        # to a hinge barrel at the back.
        q.loft(
            [
                rect(0, y, z, 2 * r, 2 * d, 0.096, 3)
                for z, y, r, d in [
                    (0.837, 0.438, 0.268, 0.258),
                    (0.956, 0.48, 0.263, 0.222),
                    (1.241, 0.555, 0.257, 0.132),
                    (1.309, 0.521, 0.237, 0.138),
                    (1.337, 0.504, 0.188, 0.088),
                ]
            ],
            m.graphite,
        )
        q.section(0, 0.61, 1.293).drum(0, 0, 0, 0.056, 0.056, 0.483, m.tire, 12)
        eye(q.moved(0, 0.493, 1.325), 0.246, 0.079, m.steel, 0.027)
        _intake(q.elevation(0, 0.23, 1.094).pitched(-27), s < 0, coat)
        door = q.elevation(0, 0.132, 0.474)
        door.plate(0.398, 0.551, 0.031, m.tire, 0.084, n=3)
        door.moved(z=0.022).plate(0.357, 0.503, 0.027, m.cobalt, 0.062, n=3)
        for i in range(-1, 2):
            door.box(0.081 * i, -0.028, 0.049, 0.048, 0.244, 0.027, m.graphite, cut=0.018)
        eye(door.moved(0, 0.172, 0.04), 0.152, 0.057, m.steel, 0.019)
        q.box(0, 0.117, 0.836, 0.254, 0.052, 0.062, m.tire, cut=0.011)
        q.box(0.041 * s, 0.093, 0.836, 0.121, 0.023, 0.021, m.arc)
        pedal = q.moved(0, 0.09, 0.173).pitched(12)
        pedal.box(0, 0, 0, 0.247, 0.144, 0.043, coat, cut=0.029, segments=2)
        for i in range(3):
            pedal.box(0, -0.042 + 0.035 * i, 0.022, 0.197, 0.015, 0.009, m.tire)
        rear = q.moved(0, 0.691, 0.488, 180).elevation()
        rear.plate(0.373, 0.457, 0.027, m.tire, 0.05)
        rear.box(0, 0, 0.031, 0.329, 0.426, 0.021, m.cobalt, cut=0.051)
        rear.moved(z=0.039).studs(0.261, 0.346, 0.026, m.steel)
        for i in range(4):
            rear.box(0, -0.109 + 0.063 * i, 0.044, 0.221, 0.031, 0.022, m.graphite, cut=0.011)
        for j in (-1, 1):
            q.elevation(0.222 * j, 0.159, 0.37).drum(0, 0, 0.016, 0.022, 0.022, 0.035, m.steel, 7)
        q.solid(0, 0.397, 0.49, 0.542, 0.592, 0.787, cut=0.073)
        q.loft(
            [
                rect(0, y, z, w, d, 0.081)
                for z, y, w, d in [
                    (0.831, 0.387, 0.547, 0.611),
                    (0.974, 0.396, 0.544, 0.626),
                    (1.324, 0.483, 0.511, 0.385),
                ]
            ],
            -1,
            True,
        )


def _vent(q, w, h, *, count, depth, cut=0.036):
    # Recess the backing plate into the bezel. Its edges are hidden in
    # the frame instead of sharing a plane with the lighter metal.
    q.plate(w - 0.016, h - 0.016, 0.016, q.tire, cut - 0.008)
    q.banding(w, h, 0.019, depth, q.graphite, cut, 2)
    pitch = (h - 0.034) / count
    for j in range(count):
        blade = q.moved(0, (j - (count - 1) / 2) * pitch, depth * 0.619).pitched(44)
        blade.box(0, 0, 0, w - 0.026, min(depth, pitch), 0.009, q.steel)


def _fan(q):
    """Swept impeller behind a concentric finger guard."""
    q.lathe(
        [(-0.066, 0.352), (-0.009, 0.389), (0.033, 0.372), (0.069, 0.321), (0.071, 0.309), (0.017, 0.295)],
        q.graphite,
        28,
    )
    q.ring(0, 0, 0.057, 0.343, 0.343, 0.026, 0.033, q.steel, 28)
    q.drum(0, 0, 0.02, 0.299, 0.299, 0.018, q.tire, 24)
    for i in range(8):
        blade = q.moved(yaw=45 * i)
        blade.loft(
            [
                [(x, a, 0.031), (x, b, 0.044), (x, b - 0.003, 0.055), (x, a, 0.04)]
                for x, a, b in [
                    (0.059, -0.015, 0.036),
                    (0.128, -0.034, 0.045),
                    (0.244, 0.017, 0.133),
                    (0.266, 0.066, 0.121),
                ]
            ],
            q.cobalt,
        )
    q.lathe([(0.021, 0.091), (0.073, 0.092), (0.083, 0.077), (0.086, 0.037)], q.red, 16)
    for r in (0.135, 0.192, 0.253):
        q.ring(0, 0, 0.076, r, r, 0.009, 0.012, q.steel, 24)
    for i in range(6):
        f = q.moved(yaw=60 * i + 18)
        f.beam((0.076, 0, 0.078), (0.324, 0, 0.072), 0.014, q.steel, n=6)
        stud(f.moved(0.343, 0, 0.052), 0.017, q.tire)
    q.drum(0, 0, 0.087, 0.028, 0.028, 0.021, q.steel, 6)


def _filter(q):
    q.lathe(
        [(0.151, 0.096), (0.22, 0.146), (0.309, 0.154), (0.914, 0.152), (0.98, 0.115), (1.031, 0.075)],
        q.steel,
        16,
    )
    for z in (0.248, 0.84):
        q.ring(0, 0, z, 0.174, 0.174, 0.032, 0.094, q.graphite, 16)
        q.box(-0.131, 0.044, z, 0.259, 0.192, 0.068, q.red, cut=0.029)
    q.drum(0, 0, 1.036, 0.091, 0.091, 0.076, q.tire, 12)
    q.cable(
        [
            (0, 0, 1.031),
            (0, 0, 1.118),
            (-0.028, 0, 1.166),
            (-0.075, 0, 1.184),
            (-0.401, 0, 1.184),
            (-0.447, 0, 1.161),
            (-0.464, 0, 1.089),
        ],
        0.062,
        q.brass,
        9,
    )
    q.drum(-0.464, 0, 1.141, 0.054, 0.054, 0.061, q.graphite, 8)
    # Sight tube between the two isolation unions.
    for z in (0.382, 0.72):
        q.elevation(0, -0.158, z).drum(0, 0, 0, 0.051, 0.051, 0.146, q.brass, 9)
    q.drum(0, -0.196, 0.552, 0.022, 0.022, 0.333, q.tire, 8)
    q.drum(0, -0.196, 0.496, 0.023, 0.023, 0.203, q.arc, 8)


def service(m):
    """A closed-loop condenser with a removable cartridge and service tails."""
    m.taper(
        0,
        0.36,
        0,
        1.136,
        0.631,
        0.095,
        [(-0.019, 0.026), (0.057, 0), (0.138, 0.016), (0.169, 0.043)],
        m.graphite,
        n=2,
    )
    m.solid(0, 0.364, 0.076, 1.104, 0.598, 0.194, cut=0.081)
    q = m.moved(-0.141, 0.384)
    q.taper(0, 0, 0, 0.828, 0.581, 0.109, [(0.141, 0.046), (0.19, 0), (1.051, 0), (1.102, 0.04)], m.red, n=3)
    q.taper(
        0,
        0,
        0,
        0.851,
        0.61,
        0.115,
        [(1.048, 0.036), (1.078, 0), (1.116, 0.012), (1.133, 0.049)],
        m.graphite,
        n=3,
    )
    q.solid(0, -0.032, 0.628, 0.824, 0.619, 0.985, cut=0.089)
    _fan(q.elevation(0, -0.269, 0.68))
    _vent(q.elevation(0, -0.281, 0.236), 0.621, 0.118, count=3, depth=0.036, cut=0.027)
    _vent(q.moved(-0.401, 0, 0.681, -90).elevation(), 0.387, 0.623, count=8, depth=0.03)
    for i in range(4):
        q.box(-0.168, 0.19 - 0.099 * i, 1.143, 0.291, 0.049, 0.039, m.steel, cut=0.016)
    _filter(m.moved(0.393, 0.318))
    m.drum(0.394, 0.318, 0.593, 0.17, 0.173, 0.944, -1, 9, True)
    rear = q.moved(0, 0.281, 0.644, 180).elevation()
    _vent(rear.moved(y=0.163), 0.578, 0.384, count=7, depth=0.039)
    rear.moved(y=-0.223).plate(0.557, 0.284, 0.021, m.graphite, 0.053)
    rear.moved(y=-0.223, z=0.019).studs(0.47, 0.201, 0.024, m.steel)
    rear.drum(-0.119, -0.237, 0.01, 0.071, 0.071, 0.051, m.steel, 10)
    m.cable(
        [
            (0.398, 0.339, 0.599),
            (0.412, 0.531, 0.555),
            (0.37, 0.615, 0.507),
            (0.292, 0.671, 0.437),
            (0.221, 0.685, 0.412),
            (0.068, 0.686, 0.407),
            (-0.022, 0.681, 0.407),
        ],
        0.042,
        m.brass,
        7,
    )
