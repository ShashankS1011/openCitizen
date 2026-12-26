"""Geometry-dependent masks on static cladding, retaining other channel contracts."""
import numpy as np

from ..exchange44.wear import _stream, bake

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


def soil(document,at):
    """Raise the grime channel where at(x,y,z), in the part's own metres, says that water leaves dirt."""
    for q in document.doc['meshes'][0]['primitives']:
        name=document.doc['materials'][q['material']]['name']
        if not name.startswith('MI_PBR_') or name[7:] not in STRENGTH: continue
        p=_stream(document,q['attributes']['POSITION'],'<f4',3);c=_stream(document,q['attributes']['COLOR_0'],'u1',4)
        c[:,1]=np.maximum(c[:,1],[round(255*min(max(at(x,-z,y),0.),1.)) for x,y,z in p.tolist()])
