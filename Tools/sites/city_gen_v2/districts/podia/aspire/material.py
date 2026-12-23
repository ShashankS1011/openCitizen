"""Physical finishes shared by the shell, its lightweight ribbons and its piers."""
from ....urban_blocks.fabrication import MAT


def _slot(name):
    return next(i for i, (material, _) in enumerate(MAT) if material == name)


INK = _slot("MI_PBR_DarkRecess")
IRON = _slot("MI_PBR_CastIronDark")
SPAR = _slot("MI_PBR_SCInt_StructuralRib")
SLATE = _slot("MI_PBR_SCHull_TitaniumSlate")
BLUE = _slot("MI_PBR_SCHull_PolarisBlue")
PEARL = _slot("MI_PBR_SCHull_AurelianChalk")
DARK = _slot("MI_PBR_SCHull_GunshipDark")
ALLOY = _slot("MI_PBR_BrushedTitanium")
BRASS = _slot("MI_PBR_AnodizedBronze")
COPPER = _slot("MI_PBR_CopperBrass")
STONE = _slot("MI_PBR_TerrazzoTile")
CUSHION = _slot("MI_PBR_LeatherWornTan")
DECK = _slot("MI_PBR_SCInt_FloorDeckMatte")
HONEY = _slot("MI_Emissive_WarmLantern")
ICE = _slot("MI_Emissive_Cyan")
WHITE = _slot("MI_Emissive_ClinicWhite4800K")
