"""External skyway bearings. The last bay closes against the receiver, never a new door."""

from __future__ import annotations
import math

import numpy as np

from Tools.world.orbital_decks.parts import SLOTS
from .bridge_scan import RUN, RISE
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio

BLACK, IRON, RIB, SLATE, BLUE, CHALK, TRIM, STEEL = (
    SLOTS[k] for k in ("black", "tire", "graphite", "slate", "cobalt", "hull", "trim", "steel")
)
DECK, BRONZE, AMBER, WARM, CYAN, ORANGE = (
    SLOTS[k] for k in ("deck", "bronze", "amber", "warm", "cyan", "orange")
)


def bridge_colours(end):
    # Adjacent spans meeting at the same building share its fitting stock.
    n = (end.host * 1664525 + 1013904223) % 7
    if end.section.family in ("walk", "service"):
        return (SLATE, RIB, IRON, SLATE, BLUE, SLATE, RIB)[n], (ORANGE, BRONZE, TRIM)[n % 3], AMBER
    return (
        (CHALK, SLATE, BLUE, SLATE, CHALK, BLUE, SLATE)[n],
        (STEEL, BRONZE)[n % 2],
        CYAN if n % 3 else WARM,
    )


def reach(end, seat):
    """Stop the full width housing at the nearest reveal. Independent arms fit the rest."""
    d = seat.points[:, 0]
    forward = 0.12 + float(d.max()) if seat.mode in ("plinth", "sling") else float(d.min()) - 0.11
    limit = min(forward, seat.limit - 0.13)
    return limit if limit >= 0.28 else 0.0


def tray(end):
    """Under the open cast grating. Inset below its top ridges and above the inner framing."""
    m = studio()
    x = -end.length * 0.5
    length = end.length - 0.032
    m.solid(x, 0.0, -0.111, end.length + 0.02, 1.88, 0.094)
    for side in (-1.0, 1.0):
        m.box(x, side * 0.824, -0.122, length, 0.116, 0.104, RIB)
    return m


def _beam(m, a, b, width, slot=RIB, *, depth=None, solid=True):
    if math.dist(a, b) > 0.016:
        m.beam(a, b, width, slot, depth=depth, solid=solid)


def _bridge_deck(m, end, L, coat, trim, light):
    h = end.section.half
    # The inset threshold tucks under the old end extrusion without a coplanar seam.
    a = -0.16
    x = 0.5 * (a + L)
    m.box(x, 0.0, -0.138, L - a, 2 * h, 0.258, DECK, True)
    m.box(x, 0.0, -0.299, L - a, 2 * h - 0.15, 0.121, RIB, True)
    if L < 0.09:
        return
    width = L - 0.016
    for side in (-1, 1):
        y = side * (h - 0.047)
        m.box(0.5 * L, y, -0.174, width, 0.155, 0.282, coat)
        if L > 0.65:
            m.box(0.5 * L, y + side * 0.079, -0.111, width - 0.11, 0.018, 0.048, trim)
        m.box(0.5 * L, y, -0.356, width, 0.139, 0.181, IRON, True)
    if L < 0.74:
        return
    # Longitudinal drainage rebates and transverse panel breaks, visible in fly-bys.
    count = max(1, math.ceil(L / 2.7))
    pitch = L / count
    for j in range(1, count):
        m.box(j * pitch, 0.0, -0.007, 0.031, 2 * h - 0.37, 0.009, IRON)
    for side in (-1.0, 1.0):
        m.box(0.5 * L, side * (h - 0.264), -0.006, L - 0.12, 0.052, 0.011, trim)
    if L > 2.4:
        m.box(0.5 * L, 0.0, -0.41, L - 0.07, 0.63, 0.112, IRON, True)
        m.box(0.5 * L, 0.0, -0.481, L - 0.19, 0.36, 0.047, SLATE)


def termination(L, traces):
    """Keep a level doorway usable on every variant. A narrow ledge is not a landing."""
    if not traces:
        return "standard"
    deck = (RUN >= L) & (RUN <= L + 1.12)
    clearance = np.inf
    for trace in traces:
        faces = trace.wall[(RISE >= 0.28) & (RISE <= 1.71), 5:8]
        aperture = float(faces.min())
        if aperture >= L + 1.16 and trace.landing[:, deck].all():
            return "opening"
        clearance = min(clearance, aperture)
    if L > 0.56:
        return "standard"
    returns = {trace.edge for trace in traces}
    if "opening" in returns:
        return "opening"
    return "short" if clearance >= 0.40 or "short" in returns else "reveal"


def _short_return(m, end, L, coat, trim, light):
    """Fold the guard back to both original jambs outside the usable tip."""
    h, roof = end.section.half, end.section.roof
    x = max(0.428, L - 0.04)
    shoulder = min(h - 0.078, 0.872)
    root = max(shoulder, h - 0.072)
    # A splayed threshold fills the pocket under the rail. Its top sits slightly
    # under both adjoining floor skins, including on very short measurements.
    ring = [(-0.066, -root), (x + 0.034, -shoulder), (x + 0.034, shoulder), (-0.066, root)]
    m.loft([[(a, b, z) for a, b in ring] for z in (-0.192, -0.015)], DECK, True)
    high = roof - 0.042 if roof else 1.13
    m.box(x, 0.0, 0.107, 0.074, 2.0 * shoulder, 0.236, coat, True)
    if roof:
        # A louvred mechanical blind. No door surround, signage or luminous arrow.
        m.box(x, 0.0, high * 0.5, 0.07, 2.0 * shoulder, high, RIB, True)
        m.box(x + 0.038, 0.0, high * 0.54, 0.035, 1.81 * shoulder, 0.84 * high, coat)
        m.box(x + 0.061, 0.0, high * 0.52, 0.029, 1.49 * shoulder, 0.62 * high, IRON)
        m.box(x - 0.038, 0.0, high * 0.56, 0.017, 1.77 * shoulder, 0.79 * high, BLACK)
        for j in range(6):
            z = high * (0.293 + j * 0.094)
            m.box(x + 0.091, 0.0, z, 0.064, 1.46 * shoulder, 0.075, trim)
            m.box(x - 0.051, 0.0, z, 0.023, 1.52 * shoulder, 0.065, coat)
        m.box(x + 0.087, 0.0, high * 0.191, 0.045, 0.61, 0.036, light)
    else:
        m.solid(x, 0.0, 0.565, 0.076, 2.0 * shoulder, 1.134)
        m.box(x, 0.0, 0.654, 0.061, 2.0 * shoulder, 0.065, RIB)
        m.box(x, 0.0, 1.082, 0.084, 2.0 * shoulder, 0.103, trim)
        _beam(m, (x, -shoulder, 0.21), (x, 0.0, 1.052), 0.044, SLATE, solid=False)
        _beam(m, (x, 0.0, 1.052), (x, shoulder, 0.21), 0.044, SLATE, solid=False)
    for sign in (-1.0, 1.0):
        y, tail = sign * shoulder, sign * root
        m.box(x, y, high * 0.5, 0.092, 0.086, high + 0.026, coat, True)
        a, b = (x, y, high * 0.5), (-0.018, tail, high * 0.5)
        if roof:
            _beam(m, a, b, 0.083, coat, depth=high, solid=True)
            _beam(m, (x, y, high - 0.21), (-0.018, tail, 0.19), 0.104, trim, solid=False)
            m.box(x + 0.055, y, high * 0.74, 0.051, 0.046, 0.227, light)
        else:
            _beam(m, a, b, 0.066, -1, depth=high, solid=True)
            for z, width, slot in ((0.106, 0.125, coat), (0.654, 0.065, RIB), (1.082, 0.082, trim)):
                _beam(m, (x, y, z), (-0.018, tail, z), width, slot, solid=False)
            m.box(x + 0.049, y, 0.219, 0.041, 0.086, 0.106, light)


def _outer_bays(m, end, L, coat, trim, light, termination):
    """Open guardrails, pressure-gallery ribs or continuous armored service housing."""
    if L < 0.28:
        return
    h, roof = end.section.half, end.section.roof
    service = end.section.family == "service"
    p = max(1, math.ceil(L / (2.45 if roof else 2.0)))
    step = L / p
    if roof:
        m.box(
            L * 0.5,
            0.0,
            roof + 0.092,
            L + 0.022,
            h * 2 + 0.118,
            0.196,
            coat,
            True,
            cut=min(0.108, 0.22 * L),
        )
        m.box(L * 0.5, 0.0, roof - 0.042, L + 0.026, 2 * h - 0.102, 0.113, RIB, True)
    for sign in (-1.0, 1.0):
        y = sign * (h - 0.066)
        if service:
            m.box(L * 0.5, y, roof * 0.5, L, 0.145, roof, RIB, True)
            m.box(L * 0.5, y + sign * 0.078, roof * 0.47, L - 0.063, 0.086, roof * 0.54, coat)
            if L > 0.9:
                m.box(L * 0.5, y + sign * 0.124, roof * 0.34, L - 0.18, 0.024, 0.125, trim)
        else:
            # The collision panel remains continuous between the open rails.
            m.solid(L * 0.5, y, 0.555, L, 0.108, 1.12)
            m.box(L * 0.5, y, 0.137, L, 0.105, 0.245, coat)
            m.box(L * 0.5, y, 1.074, L, 0.126, 0.118, trim)
            m.box(L * 0.5, y, 0.666, L, 0.064, 0.068, RIB)
        if roof:
            m.box(L * 0.5, sign * h, roof - 0.153, L, 0.197, 0.208, SLATE, True)
        for j in range(p + 1):
            x = 0.055 + (L - 0.11) * j / p
            if roof:
                m.box(x, y, roof * 0.5, 0.137, 0.161, roof + 0.12, coat, True)
            else:
                m.box(x, y, 0.493, 0.092, 0.082, 1.130, RIB)
        for j in range(p):
            x = step * (j + 0.5)
            if step > 0.85:
                # A sheltered guide strip has no active point light.
                z = roof - 0.156 if roof else 1.066
                outside = sign * (h + 0.104) if roof else sign * (h + 0.003)
                m.box(x, outside, z, 0.48 * step, 0.018, 0.031, light)
            if step > 1.18:
                a, b = x - 0.5 * step + 0.061, x + 0.5 * step - 0.061
                outward = sign * (h + 0.044)
                if service:
                    _beam(m, (a, outward, 0.15), (b, outward, roof * 0.90), 0.126, trim, solid=False)
                elif roof:
                    # Paired clerestory knees leave a clear view out from the upper gallery.
                    mid = (a + b) * 0.5
                    _beam(m, (a, y, 1.04), (mid, y, roof - 0.12), 0.088, trim, solid=False)
                    _beam(m, (b, y, 1.04), (mid, y, roof - 0.12), 0.088, trim, solid=False)
                else:
                    _beam(m, (a, y, 0.19), (b, y, 0.99), 0.053, SLATE, solid=False)
                if L > 3.0:
                    m.box(x, sign * (h - 0.198), -0.398, 0.114, 0.402, 0.192, coat)
    if L <= 0.56 or termination == "opening":
        # Do not erect a barrier within an original capsule radius of the cap.
        return
    x = L - 0.048
    if roof:
        # Mechanical return, without door hardware, passage lights or route markers.
        m.box(x, 0.0, roof * 0.5, 0.093, h * 2, roof, RIB, True)
        m.box(x - 0.059, 0.0, roof * 0.535, 0.063, h * 1.66, roof * 0.713, coat)
        if L > 0.82:
            for j in range(5):
                m.box(x - 0.096, 0.0, roof * (0.37 + j * 0.085), 0.04, h * 1.35, 0.061, IRON)
    else:
        m.solid(x, 0.0, 0.555, 0.088, h * 2, 1.12)
        m.box(x, 0.0, 0.176, 0.092, h * 2, 0.301, coat)
        m.box(x, 0.0, 0.681, 0.081, h * 2, 0.064, RIB)
        m.box(x, 0.0, 1.075, 0.105, h * 2, 0.118, trim)


def _bearings(m, end, seat, L, coat, trim):
    """Two independent load paths aligned to actual contact points in the receiver."""
    h = end.section.half
    heavy = end.section.family == "service"
    depth = 0.32 if heavy else 0.234
    if seat.mode in ("plinth", "haunch") and max(seat.points[:, 2]) < -2.2:
        # Crossed ties between the two legs prevent a tall vertical assembly reading as
        # a pair of unsupported rods. Keep the joints just below the outer floor.
        p, q = seat.points.copy()
        for point, side in zip((p, q), (-1.0, 1.0)):
            if seat.mode == "haunch":
                point[:2] = min(point[0] - 0.25, max(-0.21, L - 0.56)), side * 0.74 * h
        depth0 = abs(max(p[2], q[2]))
        n = max(1, math.ceil(depth0 / 3.4))
        for j in range(n):
            z0 = -0.54 - (depth0 - 0.88) * j / n
            z1 = -0.54 - (depth0 - 0.88) * (j + 1) / n
            _beam(m, (*p[:2], z0), (*q[:2], z1), 0.115, trim)
            _beam(m, (*q[:2], z0), (*p[:2], z1), 0.115, trim)
            _beam(m, (*p[:2], z1), (*q[:2], z1), 0.171, RIB)
    for side, q in zip((-1, 1), seat.points):
        x, y, z = map(float, q)
        sy = side * 0.74 * h
        anchor = (x, y, z)
        start = (max(-0.116, L - 0.28), sy, -0.236)
        if seat.mode in ("plinth", "sling"):
            direction = -1 if seat.mode == "plinth" else 1
            top = -0.223 if direction < 0 else 0.18
            # Terminate the crosshead between the original outer spars.
            post = (x, y, top)
            _beam(m, start, post, depth, coat)
            _beam(m, post, anchor, depth, coat)
            m.box(x, y, z, 0.438, 0.441, 0.224, IRON, True, cut=0.045)
            if abs(z - top) > 0.68:
                m.box(x, y, z - direction * 0.206, 0.333, 0.337, 0.14, trim)
                m.box(x, y, top + direction * 0.104, 0.332, 0.329, 0.181, RIB)
            if abs(z - top) > 1.06:
                # Below a deck the knee can project back towards the original truss.
                b = (x, y, top + 0.73 * (z - top))
                a = (max(-0.12, min(L - 0.17, x - abs(z) * 0.54)), sy, -0.175)
                _beam(m, a, b, 0.138, SLATE)
        elif seat.mode == "haunch":
            # A shared lower socket can be several metres below an overhanging floor.
            # Drop outside the reveal and turn in at the measured common height.
            xx = min(x - 0.25, max(-0.21, L - 0.56))
            a, b = (xx, sy, -0.235), (xx, sy, z)
            _beam(m, start, a, depth, coat)
            _beam(m, a, b, depth, coat)
            _beam(m, b, anchor, depth, SLATE)
            _beam(m, (xx, sy, z + min(0.78, abs(z) * 0.4)), anchor, 0.159, trim)
            m.box(x, y, z, 0.244, 0.401, 0.403, IRON, True, cut=0.031)
        elif seat.mode == "tie":
            x0 = min(start[0], x - 0.132)
            # Keep every high member on the outside of the original walk.
            yy = side * 0.84 * h
            a = (x0, yy, -0.122)
            upper = (x0, yy, z)
            if x0 < start[0] - 0.02:
                _beam(m, start, a, 0.136, RIB)
            _beam(m, a, upper, 0.137, coat)
            _beam(m, upper, anchor, 0.141, SLATE)
            _beam(m, a, anchor, 0.104, trim)
            m.box(x, y, z, 0.218, 0.194, 0.236, RIB, True, cut=0.021)
        else:
            # On an oblique wall the first receiver may lie behind the nominal
            # end plane. Run back under the deck from the transverse beam.
            # A local stub on the receiving wall alone can miss the rib.
            if seat.mode == "flank":
                m.box(x, y, z, 0.366, 0.238, 0.331, IRON, True, cut=0.034)
            else:
                m.box(x, y, z, 0.245, 0.353, 0.294, IRON, True, cut=0.035)
            if math.dist(start, anchor) > 2.5:
                _truss(m, start, anchor, 0.204 if heavy else 0.156, SLATE, trim)
            else:
                _beam(m, start, anchor, 0.216 if heavy else 0.172, SLATE, depth=depth)
            if 0.57 < math.dist(start, anchor) <= 2.5:
                # Tapered knee and separate web make the attachment readable from below.
                a = (start[0], start[1], -0.405)
                b = (x, y, z - 0.106)
                _beam(m, a, b, 0.089, trim, solid=False)
                mid = tuple((u + v) * 0.5 for u, v in zip(a, b))
                _beam(m, mid, start, 0.081, RIB, solid=False)


def _truss(m, start, end, width, coat, trim):
    delta = np.subtract(end, start)
    length = np.linalg.norm(delta)
    if length < 1.6:
        _beam(m, start, end, width, coat)
        return
    layer = min(0.94, 0.137 * length + 0.16)
    lower = np.array([0.0, 0.0, -layer])
    a, b = np.asarray(start), np.asarray(end)
    _beam(m, a, b, width, coat)
    _beam(m, a + lower, b + lower, width * 0.70, RIB)
    n = 2 * max(1, math.ceil(length / 2.5))
    p = a
    for j in range(n):
        q = a + delta * ((j + 1.0) / n) + (lower if not j % 2 else 0.0)
        _beam(m, p, q, width * 0.42, trim, solid=False)
        p = q
    for point in (a, b):
        _beam(m, point, point + lower, width, RIB)


def _wing(m, end, seat, L, coat, trim):
    # A large arch may have no wall ahead at bridge height. Carry it into
    # the real jamb or two sections of an adjacent hopper instead.
    h = end.section.half
    a, b = seat.points
    x = max(-0.13, L - 0.24)
    for side, root in zip((-1.0, 1.0), (a, b)):
        _truss(m, (x, side * h * 0.63, -0.26), root, 0.21, coat, trim)
        m.box(*root, 0.304, 0.304, 0.382, IRON, True, cut=0.04)
    if a[1] * b[1] > 0:
        _truss(m, a, b, 0.17, RIB, trim)
    if L > 0.5 and h > 1.4:
        m.box(x, 0.0, -0.298, 0.33, 1.65 * h, 0.242, IRON, True)


def fitting(end, seat, closure="standard"):
    if seat.mode == "nested":
        return None
    m = studio()
    coat, trim, light = bridge_colours(end)
    L = reach(end, seat)
    _bridge_deck(m, end, L, coat, trim, light)
    _outer_bays(m, end, L, coat, trim, light, closure)
    if closure == "short":
        _short_return(m, end, L, coat, trim, light)
    if seat.mode in ("outrigger", "traverse"):
        _wing(m, end, seat, L, coat, trim)
    else:
        _bearings(m, end, seat, L, coat, trim)
    return m
