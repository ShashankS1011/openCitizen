"""Folded stock, lined aprons and tied panels in local gravity."""

from math import sin, cos


def panel(q, w, path, cloth, trim, *, lace=True, bias=0.0, amplitude=0.023, phase=0.0, fringe=0.0):
    """A variable-width sewn drape following a section through a rail.

    Start at the back binding, end at the hem. Ripples and scallops grow
    below the support. A second skin follows the actual bend of the drape.
    """
    n = 20
    depth = 0.007
    rows = [[], []]
    for j, (y, z) in enumerate(path):
        v = j / (len(path) - 1)
        before = path[max(0, j - 1)]
        after = path[min(len(path) - 1, j + 1)]
        ny, nz = after[1] - before[1], before[0] - after[0]
        length = (ny * ny + nz * nz) ** 0.5
        for side in range(2):
            b = (0.5 - side) * depth / length
            row = []
            for i in range(n + 1):
                u = i / n
                wave = sin(phase + u * 21.37 + v * 0.826) + 0.39 * sin(u * 43.19 + 0.81 * phase - v * 0.861)
                dx = w * (u - 0.5) * (1.0 + 0.051 * v) + bias * v + 0.011 * sin(v * 8.0 + phase)
                dy = amplitude * wave * (0.21 + 0.883 * v)
                dz = 0.007 * sin(3.164 * u + 0.1) + v**3 * (
                    0.023 * sin(6.598 * u + phase) - 0.067 * (1.0 - u) * v
                )
                row.append((dx, y + dy + ny * b, z + dz + nz * b))
            rows[side].append(row)
    for side, grid in enumerate(rows):
        for j, (a, b) in enumerate(zip(grid, grid[1:])):
            for i in range(n):
                pts = (a[i], b[i], b[i + 1], a[i + 1])
                thread = i in (0, n - 1) or j == len(path) - 3 or (lace and j == len(path) - 5 and i % 2)
                q.face(pts[::-1] if side else pts, trim if thread else cloth)
    front, back = rows
    for i in (0, n):
        for j in range(len(path) - 1):
            face = (front[j][i], back[j][i], back[j + 1][i], front[j + 1][i])
            q.face(face if i == 0 else face[::-1], trim)
    for j in (0, len(path) - 1):
        for i in range(n):
            face = (front[j][i], front[j][i + 1], back[j][i + 1], back[j][i])
            q.face(face if j == 0 else face[::-1], trim)
    if fringe:
        for i, (x, y, z) in enumerate(front[-1]):
            stop = (
                x + 0.021 * sin(phase + i * 0.407),
                y + 0.01 * cos(i * 0.944),
                z - fringe * (0.95 + 0.11 * cos(0.77 * i)),
            )
            q.cable([(x, y, z + 0.011), (x + 0.004, y, z - 0.017), stop], 0.009, trim if i % 3 else cloth, 5)


def fold(q, w, d, slot, piping):
    """A folded length of cloth with an open turn visible at the selvedge."""
    q.box(0.0, 0.0, 0.042, w, d, 0.087, slot, cut=0.037, segments=2)
    q.box(0.0, -0.008, 0.072, w * 0.969, d - 0.018, 0.036, slot, cut=0.044)
    q.box(0.0, -0.5 * d, 0.041, w - 0.032, 0.016, 0.019, piping)
    q.box(0.0, -0.5 * d, -0.001, w - 0.049, 0.009, 0.011, slot)
    for s in (-1.0, 1.0):
        q.box(w * 0.346 * s, 0.0, 0.084, 0.036, d + 0.009, 0.018, piping, cut=0.008)
        q.box(w * 0.346 * s, -d * 0.495, 0.041, 0.036, 0.026, 0.091, piping)


def runner(q, width, depth, length, cloth, edge, bias):
    path = [(depth - 0.011, 0.004), (0.087, 0.001), (0.023, -0.001), (-0.007, -0.014), (-0.026, -0.059)]
    path.extend(
        [(-0.029 - 0.026 * sin(i * 0.411), -0.058 - i * (length - 0.061) / 10.0) for i in range(1, 11)]
    )
    panel(q, width, path, cloth, edge, bias=bias, amplitude=0.028, fringe=0.052)
