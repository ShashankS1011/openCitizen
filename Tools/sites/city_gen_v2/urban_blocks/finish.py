"""Geometry-dependent masks on static cladding, retaining other channel contracts."""
from ..exchange44.wear import bake

# Peak convex and sheltered response for the same groove in different substrates.
STRENGTH={
    'CastIronDark':(.37,.61),'SCInt_StructuralRib':(.41,.52),'SCHull_TitaniumSlate':(.42,.44),
    'SCHull_PolarisBlue':(.48,.42),'SCHull_AurelianChalk':(.4,.5),'BrushedTitanium':(.25,.48),
    'ChromePolished':(.17,.39),'AerospacePanel':(.4,.54),'PaintedSteel':(.49,.48),
    'IndustrialAmber':(.49,.58),'CopperBrass':(.39,.44),'AnodizedBronze':(.37,.44),
    'StainedConcrete':(.32,.53),'CorrugatedRust':(.36,.62),'RustyGrate':(.37,.57),
    'SCInt_FloorDeckMatte':(.37,.39),'LimestoneClad':(.2,.43),'WarmPlaster':(.26,.32),
    'TerrazzoTile':(.18,.3),'CeramicSlateTile':(.16,.35),'CeramicBathTile':(.24,.36)
}


def finish(document):
    names=(m['name']for m in document.doc['materials'])
    strength={name:STRENGTH.get(name[7:]) for name in names
              if name.startswith('MI_PBR_') and not any(
                  token in name for token in ('Foliage','Glass','Window','Bark','Leaf'))}
    bake(document,strength)
