"""Groups of sculpted returns beside the wide landings of long passages.

These run between real bends. A long wall takes a continuous frieze instead
of one machine hatch every two metres. The clear width limits each shoe.
"""
from __future__ import annotations

from math import ceil, sin, pi


def _relief(f, length, style, sign):
    """A family of fins growing out of the dado and crossing a recessed band."""
    n = ceil(length / .47)
    pitch = length / n
    f.box(0., .089, 1.454, length - .042, .118, 2.053, f.black)
    f.box(0., .144, 1.723, length - .214, .062, .103, style.trace)
    for i in range(n):
        x = (i + .5 - n / 2.) * pitch
        phase = i / (n - 1)
        h = 1.49 + .506 * sin(pi * phase + sign * .621) + .396 * sin(2. * pi * phase)
        at = f.moved(x, .156)
        # Rounded raised ceramic tips, with the shadow channel left uncovered.
        depth = .106 + .216 * (h - .58) / 1.76
        w = .863 * pitch
        at.box(0., depth * .5, .346 + h * .5, w, depth, h,
               f.enamel if style.form != "flute" else f.bronze, cut=.042)
        at.box(0., depth - .014, .623 + h * .5, w - .074, .103, h - .713,
               style.field if style.form != "flute" else f.graphite, cut=.042)
        at.box(0., depth + .037, .286 + h, w - .093, .066, .066,
               style.rim if i % 4 else style.lamp)


def _sails(f, length, style, sign):
    """One asymmetric stack of folded screens. Leave the base light continuous."""
    n = ceil(length / 1.12)
    pitch = length / n
    old = style.form == "flute"
    for i in range(n):
        x = (i + .5 - n / 2.) * pitch
        y = .128 + .107 * sin(i * pi / n)
        p = f.moved(x, y, 1.747)
        # Hinges buried into the load-bearing plate.
        p.box(-sign * pitch * .274, -.046, 0., .153, .285, 2.581, style.spine)
        screen = p.moved(yaw=sign * 11.)
        screen.box(0., 0., 0., pitch - .037, .125, 2.273, f.bronze if old else f.enamel, cut=.057)
        screen.box(sign * pitch * .39, .059, 0., .069, .063, 2.273, style.rim)
        if old:
            screen.box(0., .09, 0., pitch - .279, .116, 2.07, f.graphite, cut=.047)
            for k in range(6):
                v = (k - 2.5) * .331
                screen.beam((-.285, .166, v - .139), (.285, .166, v + .139), .077, f.brass, n=5)
                screen.beam((-.285, .176, v + .139), (.285, .176, v - .139), .039, f.bronze, n=5)
        else:
            screen.box(-sign * .147, .079, .055, .22, .075, 1.631, style.field, cut=.024)
    f.box(0., .279, .337, length - .077, .239, .138, f.graphite, cut=.043)
    f.box(0., .359, .235, length - .178, .089, .074, style.trace)


def _cove(f, length, style, sign):
    """A flared ledge below a travelling ceiling of warm pin lamps."""
    f.box(0., .106, 1.966, length - .057, .137, 2.01, f.slate, cut=.052)
    p = f.moved(yaw=180.).elevation(0., -.153, 1.994)
    width = length - .31
    p.box(0., 0., .038, width, 1.379, .092, f.black, cut=.272, segments=3)
    p.rim(0., 0., .07, width, 1.379, .084, .272, .116, style.rim, 3)
    n = ceil(length / .441)
    for i in range(n):
        x = (i + .5 - .5 * n) * (width - .321) / n
        t = (i + .5) / n
        y = sin((t * 2. + .156) * pi) * .29
        r = .087 + .072 * (1. - abs(t - .5) * 2.)
        # The travelling pointers terminate against hidden upper and
        # lower rails. Each brass cap is fixed, not a floating light.
        height = .53 - abs(y)
        pos = sign if y >= 0. else -sign
        p.box(x, sign * y + pos * height * .5, .087, .047, height, .056, style.rim)
        p.box(x, pos * .531, .113, .172, .059, .079, style.spine)
        p.drum(x, sign * y, .088, r, r, .083, style.spine, 9)
        p.drum(x, sign * y, .151, r * .56, r * .56, .063, style.lamp if i % 4 else style.trace, 9)
    f.box(0., .209, .738, length - .082, .414, .304, style.spine, True, cut=.098)
    f.box(0., .297, .916, length - .143, .534, .152, style.rim, True, cut=.076)
    f.box(0., .376, .984, length - .311, .352, .106, style.field, cut=.047)
    f.box(0., .053, .364, length - .323, .497, .741, f.graphite, True, cut=.081)


def groups(f, length, style, phase):
    count = max(1, round(length / 5.96))
    themes = (_sails, _cove, _relief)
    offsets = [0., *(length * i / count + .729 * sin(i + phase) for i in range(1, count)), length]
    for i, (a, b) in enumerate(zip(offsets, offsets[1:])):
        index = (i + phase) % len(themes)
        q = f.moved((a + b - length) / 2.)
        themes[index](q, b - a - .205, style, 1 if i % 2 else -1)
        for side in (-1., 1.):
            p = q.moved(side * ((b - a) / 2. - .061))
            p.box(0., .169, 1.683, .107, .372, 3.344, style.spine, cut=.032)
            if index == 1:
                p.box(0., .351, 1.987, .052, .093, 1.944, style.lamp)
        q.solid(0., .127, 1.674, b - a - .167, .439 if index == 1 else .578, 3.332)
