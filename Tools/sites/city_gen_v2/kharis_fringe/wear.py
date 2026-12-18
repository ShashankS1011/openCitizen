"""An optional local alpha layer for Kharis ground's existing Wayfield input.

No new wheel tracks. The current map uses R for lanes, G for blown silt,
B for gravel and A for compacted yard ground. Extend only the last channel
inside the outer workshops and their eroded service walks. Site coordinates
are metres. The original map's first scanline is the smallest site Y.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, map_coordinates

from . import build
from .survey import ROOT, smooth

SIDE = 4096
METRES = 3584.0
PITCH = METRES / SIDE
RADIUS = 624
CENTRE = SIDE // 2
BORDER = CENTRE - RADIUS
AREA = np.s_[BORDER : SIDE - BORDER, BORDER : SIDE - BORDER]
ORIGINAL = ROOT / "SourceAssets/generated/kharis/Wayfield.png"
OUTPUT = ORIGINAL.with_name("Wayfield_Fringe.png")


# Width in metres across the worn middle, strength and a sequence of
# surveyed control points. Some routes run out into the drifting sand.
# These are traces of foot traffic and hauling, never a new route graph.
TRAILS = (
    # North gallery and western pumps.
    (4.1, 0.77, ((-299, 389), (-266, 372), (-252, 352), (-237, 342), (-221, 346), (-205, 341), (-183, 331))),
    (2.5, 0.56, ((-259, 365), (-259, 345), (-243, 335), (-220, 326), (-198, 330))),
    (2.4, 0.62, ((-192, 380), (-193, 362), (-208, 342), (-230, 329))),
    (3.1, 0.56, ((-55, 403), (-54, 378), (-37, 361), (-22, 350), (0, 345))),
    (
        4.4,
        0.88,
        (
            (62, 351),
            (85, 353),
            (103, 346),
            (118, 340),
            (130, 346),
            (142, 350),
            (152, 348),
            (158, 343),
            (160, 330),
        ),
    ),
    (3.1, 0.77, ((114, 371), (132, 365), (148, 360), (158, 353), (178, 353), (196, 366))),
    (2.0, 0.52, ((148, 345), (146, 357), (144, 370), (141, 378))),
    # A second well beside the old bend. Leave the high dune intact.
    (
        4.6,
        0.81,
        ((256, 445), (284, 423), (303, 399), (316, 378), (315, 350), (316, 333), (333, 326), (356, 329)),
    ),
    (3.1, 0.72, ((303, 347), (316, 339), (335, 344), (347, 341))),
    (3.4, 0.66, ((351, 389), (339, 371), (333, 351), (321, 341), (313, 319), (299, 305))),
    (2.5, 0.54, ((372, 286), (381, 283), (389, 270), (400, 258), (416, 252))),
    (2.6, 0.47, ((445, 253), (432, 230), (418, 222), (409, 204))),
    (2.9, 0.56, ((488, 174), (469, 157), (453, 148), (451, 135), (464, 109))),
    # Loading south of the east gate.
    (4.1, 0.76, ((498, -75), (480, -113), (479, -135), (469, -149), (458, -161), (445, -152), (434, -155))),
    (2.2, 0.46, ((454, -124), (467, -135), (468, -155), (465, -169), (449, -179))),
    (2.7, 0.62, ((463, -188), (445, -197), (421, -201), (410, -208), (393, -218))),
    # The disassembly sheds and low salt beds share two turning bays.
    (4.4, 0.87, ((359, -253), (338, -269), (322, -277), (317, -299), (324, -311), (342, -323))),
    (2.5, 0.63, ((328, -310), (330, -287), (322, -284), (304, -297), (298, -313), (267, -334))),
    (3.0, 0.52, ((259, -399), (251, -376), (259, -361), (274, -355))),
    (
        5.2,
        0.88,
        ((92, -434), (117, -420), (139, -406), (148, -386), (162, -382), (171, -390), (196, -401), (219, -395)),
    ),
    (3.1, 0.67, ((157, -428), (164, -414), (163, -397), (153, -390), (136, -389), (130, -381), (134, -366))),
    (2.6, 0.55, ((172, -393), (186, -383), (198, -368), (221, -361))),
    # Southwest exchange. The avenue is interrupted by old caravan yards.
    (
        4.0,
        0.72,
        ((-326, -411), (-304, -380), (-291, -364), (-274, -350), (-255, -351), (-238, -346), (-220, -355)),
    ),
    (2.1, 0.63, ((-258, -375), (-252, -365), (-254, -349), (-268, -334))),
    # Demounting bay off the western gate and the high retaining bank.
    (4.7, 0.89, ((-471, -181), (-461, -205), (-443, -225), (-427, -236), (-408, -246), (-393, -257))),
    (3.0, 0.68, ((-459, -248), (-441, -241), (-430, -226), (-411, -215), (-398, -218))),
    (2.4, 0.51, ((-452, -216), (-448, -241), (-435, -256), (-411, -258))),
    (4.0, 0.72, ((-517, 61), (-492, 56), (-466, 45), (-455, 34), (-457, 14))),
    (2.3, 0.48, ((-480, 64), (-457, 56), (-450, 43), (-438, 38))),
    (2.9, 0.54, ((-472, 137), (-453, 128), (-437, 138), (-418, 145))),
)

# Initial lip outside the measured footprint, softness and peak work rate.
PROFILES = {
    "gallery": (2.01, 6.9, 0.81),
    "dewcomb": (1.45, 5.93, 0.9),
    "hall": (1.41, 4.8, 0.84),
    "kiln": (1.439, 5.54, 0.92),
    "keel": (1.23, 5.4, 0.88),
    "derrick": (2.0, 5.8, 0.93),
    "cowl": (0.49, 3.6, 0.58),
    "exchange": (1.63, 6.3, 0.8),
    "still": (1.17, 5.37, 0.81),
    "pan": (0.88, 4.14, 0.72),
    "header": (0.42, 3.3, 0.46),
    "rampart": (-0.26, 3.3, 0.31),
    "bank": (-0.32, 2.99, 0.235),
    "screen": (0.61, 3.7, 0.43),
    "reel": (0.71, 3.12, 0.61),
    "shipment": (0.84, 3.16, 0.56),
    "casks": (0.76, 3.4, 0.61),
}


def sample_coords():
    """Coordinates of the original map texel centres, in site metres."""
    return (np.arange(-RADIUS, RADIUS) + 0.5) * PITCH


def grain(seed, spacing):
    n = 2 * RADIUS
    count = int(np.ceil(n * PITCH / spacing)) + 4
    # Interpolate fixed noise in survey space, with two guard cells.
    a = np.random.Generator(np.random.PCG64(seed)).uniform(-1.0, 1.0, (count, count))
    u = np.arange(n) * (PITCH / spacing) + 1.5
    return map_coordinates(a, np.broadcast_arrays(u[:, None], u[None, :]), order=3, mode="nearest").astype(
        np.float32
    )


def swept_lane(x, y, width, knots):
    points = np.array(knots)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    curve = CubicSpline(s, points, axis=0, bc_type="natural")
    u = np.linspace(0.0, s[-1], int(np.ceil(s[-1] / 3.23)) + 1)
    centres = curve(u)
    low = centres.min(0) - 2.94 * width - 2.0
    high = centres.max(0) + 2.94 * width + 2.0
    part = window(low, high)
    xx, yy = x[part], y[part]
    nearest = np.full(xx.shape, np.inf)
    along = np.zeros(xx.shape)
    for j, (a, b) in enumerate(zip(centres, centres[1:])):
        dx, dy = b - a
        px, py = xx - a[0], yy - a[1]
        frac = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        square = (px - frac * dx) ** 2 + (py - frac * dy) ** 2
        along = np.where(square < nearest, u[j] + (u[j + 1] - u[j]) * frac, along)
        np.minimum(nearest, square, out=nearest)
    taper = smooth(np.minimum(along, s[-1] - along) / (2.38 * width + 0.83))
    q = np.sqrt(nearest) / width
    lane = 0.72 * np.exp(-2.47 * q * q) + 0.28 * np.exp(-0.45 * q * q)
    return part, lane * taper


def window(low, high):
    i, j = np.maximum(0, np.floor(low / PITCH + RADIUS).astype(int))
    u, v = np.minimum(RADIUS * 2, np.ceil(high / PITCH + RADIUS).astype(int))
    return np.s_[j:v, i:u]


def disturbance(scene, rows):
    coords = sample_coords()
    xx, yy = np.meshgrid(coords, coords)
    gust = grain(861, 19.7)
    cross = grain(182, 9.8)
    toss = grain(629, 2.75)
    x = xx + 1.17 * gust + 0.43 * cross + 0.217 * toss
    y = yy - 0.31 * gust + 0.94 * cross - 0.249 * toss
    spots = np.zeros_like(xx)
    for seat in rows:
        name = seat.plan.name
        if name == "shale":
            continue
        lip, soft, power = PROFILES[name]
        origin = seat.centre
        span = seat.extent
        if name in ("derrick", "dewcomb"):
            origin = seat.origin
            span = np.full(2, 3.61 if name == "derrick" else 4.12)
        radius = np.linalg.norm(span) + lip + soft + 3.2
        part = window(origin - radius, origin + radius)
        u, v = (x[part] - origin[0], y[part] - origin[1])
        a = u * seat.axes[0, 0] + v * seat.axes[1, 0]
        b = u * seat.axes[0, 1] + v * seat.axes[1, 1]
        exponent = 2 if name in ("pan", "dewcomb", "still", "derrick") else 4
        extent = span + lip
        r = ((a / extent[0]) ** exponent + (b / extent[1]) ** exponent) ** (1.0 / exponent)
        edge = (r - 1.0) * np.sqrt(extent.prod())
        k = smooth(1.0 - np.maximum(0.0, edge) / soft) * power
        # A narrow warm scuff where loads pass around a pedestal.
        if exponent == 2:
            k *= 0.85 + 0.176 * np.exp(-(((r - 1.048) * 5.4) ** 2))
        np.maximum(spots[part], k, out=spots[part])
    walks = np.zeros_like(xx)
    for width, power, path in TRAILS:
        part, lane = swept_lane(x, y, width, path)
        np.maximum(walks[part], lane * power, out=walks[part])
    value = np.minimum(0.98, np.maximum(spots, walks) + 0.157 * np.minimum(spots, walks))
    wear = value * (0.886 + 0.197 * gust + 0.161 * cross + 0.136 * toss + 0.071 * grain(301, 1.19))
    # Fade on the protected grid. The very last metre of a tread is
    # commonly lost to wind. Do not soften any old ground to meet it.
    free = scene.sample(xx, yy, scene.free)
    wear *= smooth((free - 1.05) / 5.84) * smooth((537.0 - np.hypot(xx, yy)) / 10.0)
    return np.clip(wear, 0.0, 0.969)


def protection(area):
    """BC3 eats 4×4 source blocks. Keep even partially used blocks intact.

    Faint G is a low dust tail that the original track shader ignores.
    Preserve all four channels in existing gates, yards, gravel and ruts.
    """
    keep = (area[:, :, 0] != 0) | (area[:, :, 2] != 0) | (area[:, :, 3] != 0) | (area[:, :, 1] > 22)
    h, w = keep.shape
    blocks = keep.reshape(h // 4, 4, w // 4, 4).any(axis=(1, 3))
    return blocks.repeat(4, axis=0).repeat(4, axis=1)


def read(path):
    with Image.open(path) as im:
        if im.size != (SIDE, SIDE) or im.mode != "RGBA":
            raise ValueError("Expected the linear RGBA8 4096² Karris survey")
        return np.array(im)


def bake(source, fitted):
    scene, plots, loads = fitted
    wear = disturbance(scene, plots + [s for s, _ in loads])
    target = source.copy()
    area = target[AREA]
    keep = protection(area)
    wear *= smooth(distance_transform_edt(~keep) * PITCH / 5.96)
    addition = np.uint8(np.floor(255.0 * wear + 0.5))
    np.maximum(area[:, :, 3], addition, out=area[:, :, 3])
    return target


def manifest(source, target, plan):
    return dict(
        schema="karris_yards_v1",
        side=SIDE,
        metres=METRES,
        parent_sha256=sha256(source.read_bytes()).hexdigest(),
        survey_sha256=sha256(plan.read_bytes()).hexdigest(),
        texture_sha256=sha256(target.read_bytes()).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=build.KIT)
    parser.add_argument("--plan", type=Path, default=build.OUT)
    parser.add_argument("--source", type=Path, default=ORIGINAL)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    if a.output.resolve() in (ORIGINAL.resolve(), a.source.resolve()):
        parser.error("Choose a new path for the derivative. Keep Wayfield intact.")
    build.installed(a.kit)
    fitted = build.fit(a.kit)
    if a.plan.read_text() != build.packed(build.layer(a.kit, {}, fitted=fitted)):
        raise ValueError("Expected the matching yard survey")
    source = read(a.source)
    target = bake(source, fitted)
    count = np.count_nonzero(source[:, :, 3] != target[:, :, 3])
    if not count or np.any(source[:, :, :3] != target[:, :, :3]):
        raise ValueError("No wear or modified original road channels")
    doc = a.output.with_suffix(".json")
    if a.check:
        if not np.array_equal(target, read(a.output)) or json.loads(doc.read_text()) != manifest(
            a.source, a.output, a.plan
        ):
            raise ValueError("Stale Mos Karris footprint map")
    else:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(target).save(a.output, compress_level=6)
        doc.write_text(json.dumps(manifest(a.source, a.output, a.plan), indent=2) + "\n")
    print(
        f"{count} alpha texels extended, {count * PITCH**2:.1f} m², raw RGBA SHA256 {sha256(target).hexdigest()}"
    )


if __name__ == "__main__":
    main()
