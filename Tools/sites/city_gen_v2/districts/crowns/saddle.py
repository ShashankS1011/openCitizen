"""Paired roof shoes, lateral service panels and structural spines."""

from __future__ import annotations

from ...urban_blocks.fabrication import MAT
from ...waterfront_mesh import rect


def _slot(name):
    return next(i for i, coat in enumerate(MAT) if coat[0] == name)


INK = _slot("MI_PBR_DarkRecess")
IRON = _slot("MI_PBR_CastIronDark")
SPAR = _slot("MI_PBR_SCInt_StructuralRib")
SLATE = _slot("MI_PBR_SCHull_TitaniumSlate")
BLUE = _slot("MI_PBR_SCHull_PolarisBlue")
PEARL = _slot("MI_PBR_SCHull_AurelianChalk")
ALLOY = _slot("MI_PBR_BrushedTitanium")
DARK = _slot("MI_PBR_SCHull_GunshipDark")
BRASS = _slot("MI_PBR_AnodizedBronze")
COPPER = _slot("MI_PBR_CopperBrass")
PAINT = _slot("MI_PBR_IndustrialAmber")
WHITE = _slot("MI_Emissive_ClinicWhite4800K")
ICE = _slot("MI_Emissive_Cyan")
HONEY = _slot("MI_Emissive_WarmLantern")
RED = _slot("MI_Emissive_RedAlert")


def plinth(m, roof, coat, trim):
    """Positive X is outboard in each frame. Leave ducts inside the safety rail."""
    w, d = roof.width, roof.depth
    m.taper(0, 0, -.018, w, d, .62, [(0., 0.), (.36, 0.), (.72, .23)], IRON, True, n=4)
    m.taper(0, 0, .69, w-.34, d-.34, .56,
            [(0., .11), (.17, 0.), (1.15, 0.), (1.33, .12)], coat, True, n=3)
    for sign in (-1, 1):
        x = sign * (.5*w - .155)
        m.box(x, 0., 1.39, .09, d-2.1, .58, INK, cut=.02)
        count = int(d / .42) - 6
        for j in range(count):
            m.box(x+sign*.046, (j-(count-1)*.5)*.42, 1.41, .10, .091, .53, trim, cut=.009)
        # Flush inspection plates at the two ends of each heat exchanger.
        m.box(0, sign*(.5*d-.16), 1.32, w-.96, .12, .79, SPAR, cut=.048, segments=2)
        for k in (-1, 1):
            m.box(k*(w-.96)*.32, sign*(.5*d-.21), 1.37, .094, .31, .95, trim)
    for k in (-1, 1):
        m.box(0, k*(.5*d-1.13), 2.106, w-.78, 1.38, .22, SLATE, cut=.21, segments=3)
        for sign in (-1, 1):
            x = (w-.78)*.28*sign
            m.drum(x, k*(.5*d-1.13), 2.25, .13, .13, .125, ALLOY, 8)


def pair(m, roof, coat, trim):
    for sign in (-1, 1):
        out = m.moved(x=sign*roof.cx, side=sign)
        plinth(out, roof, coat, trim)
        yield out, sign


def foil(m, sections, coat, solid=True):
    """Stations are X, Y, Z, breadth across block and chord along the wing."""
    m.loft([rect(x, y, z, w, d, min(w, d) * .27, 4) for x, y, z, w, d in sections],
           coat, solid)


def tip(m, x, y, z, r=.145):
    """Reflector housing, low aviation lamp and raised contact ring."""
    m.drum(x, y, z, r*1.8, r*1.8, .21, IRON, 12)
    m.drum(x, y, z+.235, r, r, .29, RED, 12)
    m.drum(x, y, z+.39, r*1.35, r*1.35, .065, ALLOY, 12)

