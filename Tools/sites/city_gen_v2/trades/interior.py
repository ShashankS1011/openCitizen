"""Flood sill, continuous floor, side corridor and two working faces of a till.

The goods line stays on the right in the modeller's local axes. A single
mirror at construction changes the entrance hand and every fitting together.
A narrow counter keeps the accessible pocket between it and the rear wall.
"""

from ..nightlane import shell
from . import catalogue as cat
from .details import toggle, vent


def shellwork(room):
    q, w, d = room.m, room.w, room.d
    shell.sole(q, w, d, style=room.i)
    shell.roof(q, w, d, cat.ROOF)
    shell.cornice(q, w, room.frame, room.i)
    # The back is closed even in a freestanding wing. The well ends at y=2.928.
    q.box(0.0, d - 0.038, 2.025, w - 0.115, 0.068, 4.02, room.wall, True)
    for sign in (-1.0, 1.0):
        x = sign * (w * 0.5 - 0.08)
        q.box(x, d * 0.5, 2.032, 0.124, d - 0.028, 4.012, room.wall, True)
        q.box(x - 0.075 * sign, d * 0.5, 0.159, 0.044, d - 0.092, 0.226, q.graphite)
        q.box(x - 0.072 * sign, d * 0.5, 3.763, 0.136, d - 0.129, 0.432, room.frame, cut=0.031)
        q.box(x - 0.124 * sign, d * 0.5, 3.588, 0.079, d - 0.171, 0.051, room.trim, cut=0.014)
        # Narrow outer casing for end plots, under the 4 m pitch.
        for i in range(3):
            q.box(x + sign * 0.0605, (i + 0.5) * d / 3.0, 2.042, 0.024, d / 3.0 - 0.047, 3.907, q.slate)
            for j in (0, 1):
                q.box(
                    x + sign * 0.0701,
                    (i + 0.5) * d / 3.0,
                    1.2 + j * 1.72,
                    0.014,
                    d / 3.0 - 0.115,
                    1.641,
                    room.frame,
                )
        post = q.moved(sign * (w * 0.5 - 0.184), 0.079)
        post.box(0.0, 0.0, 2.021, 0.267, 0.29, 4.012, room.frame, True, cut=0.044, segments=2)
        post.box(0.0, -0.134, 1.907, 0.128, 0.055, 3.603, q.graphite, cut=0.013)
        post.box(0.0, -0.164, 1.937, 0.046, 0.027, 3.563, room.trim)
        for z, h in ((0.19, 0.281), (2.835, 0.115), (3.203, 0.12)):
            post.box(0.0, -0.006, z, 0.283, 0.321, h, room.frame, cut=0.032)
            post.box(0.0, -0.165, z, 0.195, 0.029, 0.036, room.trim)
        post.box(0.0, -0.171, 2.537, 0.039, 0.037, 0.313, room.tube, cut=0.009)
    q.box(0.0, d * 0.48, 3.959, w - 0.208, d - 0.269, 0.125, room.wall, cut=0.024)
    # Fine floor slabs and brass tread guides sit flush with the rated sill.
    q.box(0.0, d * 0.5, 0.041, w - 0.231, d - 0.274, 0.006, room.floor)
    for z in (0.087, 3.759):
        q.box(0.0, d - 0.079, z, w - 0.235, 0.055, 0.088, room.trim)
    for sign in (-1.0, 1.0):
        q.box(sign * (w * 0.5 - 0.414), d * 0.5, 0.044, 0.024, d - 0.286, 0.003, room.trim)
    for i in range(w):
        q.box(i + 0.5 - w * 0.5, d - 0.006, 2.467, 0.962, 0.01, 2.894, room.frame)
        q.box(i + 0.5 - w * 0.5, d - 0.005, 0.523, 0.945, 0.008, 0.859, q.graphite)


def counter(room):
    q = room.m
    s = room.p.counter
    half = {"vault": 0.63, "reed": 0.593, "drum": 0.538, "stereo": 0.57}[s]
    # A small post extension carries goods and the payment reader. Never
    # narrow the staff turn to achieve a larger merchandise display.
    width = half * 2.0
    p = q.moved(room.x, room.reach + 0.13)
    h = {"vault": 1.068, "reed": 1.018, "drum": 1.031, "stereo": 1.042}[s]
    p.solid(0.0, 0.0, h * 0.5 + 0.018, width, 0.208, h - 0.036, cut=0.031)
    p.box(0.0, 0.0, 0.147, width - 0.056, 0.183, 0.219, q.graphite, cut=0.029)
    p.box(0.0, 0.0, h * 0.5 + 0.046, width - 0.047, 0.176, h - 0.163, room.frame, cut=0.052, segments=2)
    p.box(0.0, 0.0, 0.186, width - 0.027, 0.195, 0.043, room.trim, cut=0.034)
    p.taper(
        0.0,
        0.0,
        h,
        width,
        0.222,
        0.048,
        [(-0.071, 0.009), (-0.058, 0.0), (-0.015, 0.0), (0.0, 0.008)],
        room.top,
    )
    p.box(0.0, -0.11, h - 0.047, width - 0.089, 0.014, 0.016, room.trim)
    face = p.elevation(0.0, -0.086, 0.557)
    from . import tills

    tills.build(room, face, p, width)
    # Merchandise is fitted to the other end, safely off the centre sight line.
    room.bar = p.moved(-0.313, z=h)
    stand = p.moved(x=0.332, z=h, yaw=-14.0)
    stand.drum(0.0, 0.0, 0.014, 0.085, 0.085, 0.036, q.graphite, 12)
    stand.drum(0.0, 0.0, 0.067, 0.043, 0.043, 0.103, room.trim, 9)
    card = stand.moved(z=0.135).pitched(43.0)
    card.plate(0.218, 0.169, 0.035, q.tire, 0.024)
    card.box(-0.032, 0.0, 0.033, 0.12, 0.129, 0.011, room.top, cut=0.013)
    for j in range(3):
        card.box(
            -0.043 + 0.009 * j,
            0.034 - j * 0.036,
            0.041,
            0.081 - 0.019 * j,
            0.007,
            0.007,
            room.tube if j == 0 else q.steel,
        )
    toggle(card.moved(0.064, 0.027, 0.032), 0.024, room.trim, room.lens, 8)


def goods(room):
    q = room.m
    sill = room.p.sill
    p = q.moved(0.934, 0.326)
    # Finish goods counters on both sides. The customer and merchant can
    # pass between the back of this island and the narrow working counter.
    p.solid(0.0, 0.0, 0.5 * sill + 0.017, 1.672, 0.746, sill - 0.034, cut=0.046)
    p.box(0.0, 0.0, 0.159, 1.643, 0.678, 0.249, q.graphite, cut=0.049)
    p.box(0.0, 0.0, 0.53 * sill + 0.016, 1.626, 0.716, sill - 0.143, room.frame, cut=0.074, segments=2)
    p.taper(
        0.0,
        0.0,
        sill,
        1.684,
        0.759,
        0.075,
        [(-0.091, 0.014), (-0.076, 0.0), (-0.012, 0.0), (0.0, 0.009)],
        room.top,
    )
    p.box(0.0, -0.376, sill - 0.059, 1.529, 0.023, 0.018, room.trim)
    p.box(0.0, 0.351, 0.17, 1.53, 0.021, 0.102, room.trim)
    room.case = p.moved(z=sill)
    front = p.elevation(0.0, -0.356, sill * 0.5 + 0.005)
    if room.p.counter == "vault":
        vent(front, 1.43, sill - 0.214, 6, q.graphite, room.trim)
    elif room.p.counter == "stereo":
        for i in (-1, 0, 1):
            f = front.moved(i * 0.465)
            f.plate(0.435, sill - 0.236, 0.039, q.graphite, 0.055)
            for j in range(4):
                f.moved((j - 1.5) * 0.079, z=0.037, yaw=-17.0).box(
                    0.0,
                    0.0,
                    0.001,
                    0.035,
                    (sill - 0.29) * (0.84 if i == 0 else 0.56),
                    0.019,
                    room.tube if (i + j) % 4 == 0 else room.trim,
                )
    else:
        for i in range(17):
            front.box(
                (i - 8) * 0.085,
                0.003,
                0.017,
                0.046,
                sill - 0.147,
                0.045,
                room.trim if (i + room.i) % 5 == 0 else room.top,
                cut=0.012,
            )
        front.box(0.0, sill * 0.5 - 0.1, 0.023, 1.421, 0.031, 0.042, room.trim)


def build(room):
    shellwork(room)
    counter(room)
    goods(room)
    from . import backs, treads

    backs.build(room)
    treads.build(room)
    q = room.m
    for x in (room.x - 0.582, room.x + 0.582):
        q.box(x, 0.928, 0.044, 0.02, 1.655, 0.005, room.trim)
        for j in range(5):
            q.box(x, 0.29 + 0.342 * j, 0.046, 0.058, 0.024, 0.003, q.steel)
    q.box(room.x, 0.059, 0.045, 1.436, 0.219, 0.014, room.trim, cut=0.018)
    for i in range(11):
        q.box(room.x + 0.107 * (i - 5), 0.071, 0.052, 0.069, 0.112, 0.004, q.tire)
