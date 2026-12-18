"""Painted miniature landscapes, signwriters' marks and equipment labels.

Build with python3 -B -m Tools.site_letters.enamels. The two layouts preserve
the UVs of the existing panels. Pixel coordinates start at the upper left.
"""

from pathlib import Path


OUT = Path(__file__).resolve().parents[3] / "SourceAssets/pbr_library/enamels"
REGIONS = ("Dune", "Port", "Service")
LAYOUTS = ("Field", "Urban")


def rectangles(layout):
    if layout == "Field":
        return ([(x, 20+i*392, x+984, 388+i*392) for i in range(4) for x in (24, 1040)]
                + [(0, 1604, 2048, 1796), (0, 1832, 2048, 2024)])
    if layout == "Urban":
        return ([(x, 12+i*206, x+1000, 202+i*206) for i in range(8) for x in (16, 1032)]
                + [(x, 1676, y, 2034) for x, y in ((16,356), (372,712), (728,1372), (1388,2032))])
    raise KeyError(layout)
