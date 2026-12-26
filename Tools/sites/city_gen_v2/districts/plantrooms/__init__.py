"""Ground-level heat recovery and service fittings on the three large castings."""

from __future__ import annotations

from ..refinery import HOST as CRACKER
from ..shiftworks import EXHAUST

WING = "indc_battered_wing_monolith_150m"
HOSTS = (CRACKER, EXHAUST, WING)
PREFIX = "ub49_plantroom_"

# Metres along the wall, up the actual incline, out from the concrete.
SIZES = {
    "console": (5.40, 2.28, 2.375),
    "sampler": (5.40, 2.28, 2.375),
    "controls": (5.40, 2.28, 0.72),
    "feed": (5.40, 2.28, 0.83),
    "dampers": (5.40, 2.28, 0.50),
    "visor": (5.40, 1.29, 1.66),
    "stack": (5.40, 8.80, 1.92),
    "hood": (5.40, 6.51, 1.84),
    "drum": (11.84, 9.08, 2.30),
    "branch": (11.84, 10.94, 2.12),
    "cowl": (5.57, 3.799, 1.49),
    "brake": (5.49, 0.555, 0.582),
    "yoke": (0.728, 7.04, 1.28),
    "jacket": (11.84, 2.28, 0.70),
    "tie": (6.314, 0.504, 1.348),
    "lip": (5.488, 0.504, 1.348),
    "plinth": (6.314, 0.172, 0.556),
    "shoe": (5.488, 0.172, 0.556),
    "joint": (0.768, 2.304, 1.046),
    "upright": (0.734, 10.226, 1.539),
    "return": (2.72, 10.67, 0.96),
}


def extend(district, data, pieces, poses):
    """Install late in the work kit, before permanent route numbering."""
    from . import layout, models, instruments

    reserved = ([a, *legs, b] for (a, b), legs in district.resident_approaches.items())
    alternatives = {}
    fitted, stats = layout.select(
        data, district.jobs, poses, district.folders, reserved, instruments=alternatives
    )
    if not fitted:
        return
    folder = district.work / "meridian_works"
    parts, mounts = models.make(folder, fitted)
    stats["samplers"] = instruments.install(district, data, poses, fitted, parts, mounts, alternatives)
    pieces.extend(parts)
    poses.extend(mounts)
    print(
        "Pressure galleries",
        len(mounts),
        "hosts",
        len({s.address for s in fitted}),
        "models",
        len(parts),
        "checks",
        stats,
        flush=True,
    )
