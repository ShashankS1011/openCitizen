"""Wall bays and deep reveals in the five street sections."""
from __future__ import annotations

from math import ceil, cos, sin, tau


def _folded(p, span, style, phase):
    """Bolted service cover. The slatted return is backed by a real dark well."""
    width = span - .289
    if phase % 3:
        p.box(0., 0., .073, width, 1.943, .075, p.graphite, cut=.143)
        p.box(0., .06, .113, width - .165, 1.541, .027, p.black, cut=.135)
        for k in range(6):
            y = .273 * (k - 2.5)
            v = p.moved(y=y, z=.137).pitched(19.)
            v.box(0., 0., 0., width - .236, .103, .102, style.rim if k == 1 else p.slate)
        p.box(0., -.847, .132, width - .427, .031, .065, style.lamp)
    else:
        p.rim(0., 0., .054, width, 2.049, .095, .197, .097, style.spine, 1)
        p.box(0., 0., .083, width - .214, 1.819, .098, p.steel, cut=.093)
        q = p.moved(z=.146, yaw=31. if phase % 2 else -31.)
        q.box(0., 0., 0., .209, 1.431, .077, style.spine, cut=.034)
        q.box(0., 0., .147, .071, 1.167, .064, style.rim, cut=.016)
        for side in (-1., 1.):
            q.box(0., side * .538, .064, .114, .097, .173, style.rim)
        for side in (-1., 1.):
            for k in (-1., 1.):
                p.drum(side * (width * .5 - .25), .764 * k, .143, .056, .056, .067, p.tire, 6)


def _lights(p, span, style, phase):
    if style.form == "keel":
        radius = min(.533, span * .5 - .21)
        p.drum(0., .21, .063, radius, radius, .072, p.slate, 20)
        p.ring(0., .21, .116, radius, radius, .084, .082, style.rim, 20)
        p.ring(0., .21, .104, radius - .111, radius - .111, .043, .051, style.lamp, 20)
        for k in range(6):
            g = p.moved(y=.21, z=.112, yaw=phase * 11. + k * 60.)
            g.box(.15, 0., 0., .173, .077, .054, p.steel, cut=.026)
        p.drum(0., .21, .115, .084, .084, .088, style.trace, 10)
        p.beam((-radius, -.469, .109), (radius, -.581, .109), .074, p.bronze)
        return
    count = 7 if span > 1.61 else 5
    pitch = (span - .55) / count
    for n in range(count):
        x = (n - (count - 1) / 2.) * pitch
        angle = (n + phase) * tau / count
        if style.form == "shell":
            h = 1.899 - 1.424 * abs(x) / span
            centre = .043
        else:
            h = 1.391 + .399 * sin(angle)
            centre = .173 * cos(angle)
        p.box(x, centre, .095, pitch * .58, h, .094, style.spine, cut=.024)
        if (style.form == "flute" and phase % 3 == 1) or (n + phase) % 3 == 1:
            p.box(x, centre, .153, pitch * .193, h - .08, .045,
                  style.trace if n == count // 2 else style.lamp)


def flank(f, length, style, phase, wide=False):
    """Positive Y faces into the gallery, away from the pressure seal."""
    if length < .149:
        return
    f.box(0., .025, 2.07, length - .015, .057, 4.138, f.tire)
    f.box(0., .048, .23, length - .019, .143, .459, f.graphite)
    f.box(0., .039, 3.694, length - .027, .166, .869, style.spine)
    if length < .43:
        return
    f.box(0., .097, .408, length - .063, .084, .061, style.rim)
    f.box(0., .086, 3.243, length - .047, .171, .155, f.slate)
    if wide and length >= 4.41:
        from .pockets import groups
        groups(f, length, style, phase)
        return
    f.box(0., .103, 3.16, length - .169, .046, .044, style.lamp)
    count = ceil(length / (style.pitch * .805))
    pitch = length / count
    for j in range(count):
        step = j + phase
        bay = f.moved((j + .5 - count / 2.) * pitch)
        plate = bay.moved(yaw=180.).elevation(0., -.042, 1.807)
        radius = min(pitch * .133, .176)
        plate.box(0., 0., .019, pitch - .038, 2.608, .067, style.field, cut=radius)
        if pitch < .846:
            continue
        plate.box(pitch * .5 - .071, 0., .073, .114, 2.777, .128, style.spine)
        plate.box(pitch * .5 - .071, .44, .137, .043, 1.663, .023,
                  style.trace if step % 5 == 0 else style.rim)
        if pitch < 1.32:
            continue
        if style.form == "truss":
            _folded(plate, pitch, style, step)
        elif step % 7 in (0, 2, 3, 5):
            _lights(plate, pitch, style, step)
        else:
            width = pitch - .392
            plate.box(0., -.024, .068, width, 2.144, .076, f.slate, cut=radius)
            for i in range(4):
                plate.box(.033 * i, -.97 + .069 * i, .123, width - .247 - .083 * i,
                          .029, .066, f.graphite)
            plate.box(0., .784, .095, width, .174, .147, style.spine)
            plate.box(0., .712, .16, width - .154, .061, .081, style.lamp)
            if step % 7 == 4:
                plate.rim(0., 0., .104, width - .126, 1.11, .049, .124, .088, style.rim)
                for k in range(3):
                    plate.box(0., -.298 + .299 * k, .127, width - .295, .264, .066, style.field)
                    plate.box(-width / 2. + .256, -.298 + .299 * k, .161, .145, .052, .058, style.trace)
            else:
                q = plate.moved(x=.198 - width / 2., z=.136)
                q.box(0., 0., 0., .093, 1.307, .079, style.rim)
                for y in (-.281, .373):
                    q.box(.061, y, .033, .17, .084, .147, style.spine)
                q.box(.113, .046, .096, .082, .694, .069, f.steel)


def niche(f, style):
    """A supported, deep wall cabinet in the widened elbow of a long route."""
    f.box(0., -.336, .248, 4.18, .965, .494, f.slate, True, cut=.226, segments=3)
    f.box(0., -.422, .493, 4.036, .829, .098, style.rim, True, cut=.134, segments=3)
    f.box(0., -.397, 3.49, 4.284, 1.211, .493, f.graphite, True, cut=.164)
    f.box(0., -.727, 3.226, 3.833, .287, .093, style.lamp, cut=.122)
    f.solid(0., -.357, 1.899, 3.931, .776, 2.943)
    p = f.elevation(0., -.245, 1.911)
    p.box(0., 0., -.021, 4.097, 2.88, .147, f.tire, cut=.157)
    p.rim(0., 0., .055, 4.021, 2.782, .097, .208, .088, style.spine)
    for side in (-1., 1.):
        f.box(side * 1.93, -.613, 1.857, .146, .41, 2.847, style.spine, cut=.065)
        f.box(side * 1.93, -.815, 1.961, .051, .035, 2.189, style.trace)
    if style.form == "flute":
        # Laid-up fan with counterweights, flanked by a pair of pipes.
        for side in (-1, 1):
            for k in range(8):
                a = p.moved(x=.42 * side, y=-.891, z=.103, yaw=-side * (k * 8.1 - 8.1))
                tip = 1.263 + .637 * cos(.39 * k - .88)
                a.box(0., tip / 2., .031 * k, .099, tip, .078, style.rim)
                a.drum(0., tip, .058 + .031 * k, .112, .112, .116, style.lamp if k % 2 else style.trace, 10)
            p.drum(.42 * side, -.891, .284, .247, .247, .369, f.bronze, 20)
    else:
        # A tidal phase recorder and two banks of travelling picks.
        p.drum(0., 0., .091, 1.109, 1.109, .122, f.graphite, 28)
        for i in range(12):
            b = p.moved(z=.144, yaw=i * 30.)
            b.box(0., .838, .039, .118, .246, .093, style.rim)
            b.drum(0., .867, .109, .047, .047, .047, style.trace, 8)
        for i in range(4):
            r = 1.093 - .176 * i
            p.ring(0., 0., .149 + .039 * i, r, r, .058, .101, style.rim if i % 2 else style.lamp, 28)
        p.drum(0., 0., .277, .335, .335, .36, style.spine, 28)
        p.drum(0., 0., .456, .245, .245, .063, style.trace, 24)
        for side in (-1., 1.):
            for i in range(7):
                width = .355 + .162 * sin(i)
                p.box(side * 1.46, .286 * (i - 3), .155, width, .126, .221, style.field)
                p.box(side * 1.46, .286 * (i - 3), .274, width * .69, .056, .035, style.lamp)
