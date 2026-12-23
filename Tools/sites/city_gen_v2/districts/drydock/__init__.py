"""Hardware for Meridian overhaul yards in full metres, origin at deck centre."""

from . import compressor, rotor, vanebench


SIZES = {
    "rotor": (9.60, 5.40, 7.80),
    "vanebench": (4.60, 2.40, 2.68),
    "compressor": (5.20, 3.10, 3.32),
}
BUILDERS = {
    "rotor": rotor.build,
    "vanebench": vanebench.build,
    "compressor": compressor.build,
}
