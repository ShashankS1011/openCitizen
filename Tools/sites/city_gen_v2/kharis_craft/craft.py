"""Fired clay, dyed cloth and timberwork used across the Kharis Medina."""
from __future__ import annotations

from dataclasses import dataclass
from random import Random
from math import sin,cos,pi,hypot

from ..rain_house.craft import prism,pot,quatrefoil
from ....world.orbital_decks.parts import Part,PALETTE,SLOTS
from ..chunk_mesh import ChunkMesh

EXTRA=(
    ("MI_PBR_BurlapSack",(.529,.37,.225)),
    ("MI_PBR_CanvasTarp",(.771,.557,.37)),
    ("MI_PBR_DesertDirt",(.641,.441,.258)),
    ("MI_PBR_KilimRug",(.64,.244,.074)),
    ("MI_PBR_WovenWoolRug",(.713,.47,.261)),
    ("MI_PBR_EmeraldGoldRug",(.217,.392,.29)),
    ("MI_PBR_CharredTimber",(.105,.075,.056)),
    ("MI_PBR_WarmWood",(.489,.231,.146)),
    ("MI_PBR_CeramicSlateTile",(.224,.253,.272)),
    ("MI_PBR_CeramicBathTile",(.768,.748,.611)),
    ("MI_PBR_TerracottaPot",(.612,.274,.158)),
    ("MI_PBR_InteriorPlaster",(.712,.653,.542)),
    ("MI_PBR_LimestoneClad",(.718,.623,.461)),
    ("MI_PBR_LeatherCognac",(.406,.192,.116)),
)
SACK,AWNING,DUST,KILIM,WOOL,RUG,CHAR,WOOD,SLATE,IVORY,CLAY,LIME,CHALK,BELT=range(len(PALETTE),len(PALETTE)+len(EXTRA))


def piece():
    materials=dict(PALETTE)
    materials.update(deck=("MI_PBR_KharisDampFlagstone",(.241,.205,.19)),
                     stone=("MI_PBR_KharisSandstoneFlag",(.587,.427,.266)),
                     hull=("MI_PBR_SandstoneBlock",(.615,.41,.228)),
                     trim=("MI_PBR_RustyGrate",(.25,.171,.111)),
                     wall=("MI_PBR_GlazedCeramicWhite",(.913,.843,.718)))
    mesh = ChunkMesh(tuple(materials.values())+EXTRA)
    mesh.lettering_style = "copper"
    return Part(mesh)


@dataclass(frozen=True)
class Finish:
    main: int
    edge: int
    slip: int
    accent: int
    key: int


def order(p,style):
    return {
        "cistern":Finish(p.cobalt,p.blue,p.wall,p.brass,p.blue),
        "saffron":Finish(p.woodgrain,CHAR,p.hull,p.bronze,p.red),
        "hearth":Finish(p.sand,p.adobe,p.plaster,WOOD,p.sage),
        "foundry":Finish(p.trim,p.tire,p.weathered,p.bronze,p.orange),
        "claret":Finish(CHAR,p.wine,IVORY,p.brass,p.red),
        "spice":Finish(p.hull,p.wood,p.sand,p.bronze,p.sage),
    }[style]


def plate(p,x,y,w,h,z,mat,depth=.015):
    prism(p,[(x-w*.5,y),(x,y-h*.5),(x+w*.5,y),(x,y+h*.5)],z,depth,mat)


def rivet(p,x,y,z,r,mat):
    p.drum(x,y,z,r,r,r*.789,mat,6)


def crest(p,x,y,z,r,a,b,c):
    """Eight-point azimuth rose in an inset glazed bed."""
    u=p.moved(x,y,z)
    u.drum(.0,.0,.0,r,r,.013,a,16)
    for i in range(8):
        q=u.moved(yaw=i*45.)
        prism(q,[(.0,.07*r),(.212*r,.416*r),(.0,.891*r),(-.212*r,.416*r)],.009,.011,b if i%2 else c)
    rivet(u,.0,.0,.023,.128*r,c)


def rosary(p,width,count,depth,a,b,c):
    pitch=width/count
    for j in range(count):
        x=(j-(count-1)*.5)*pitch
        plate(p,x,.0,pitch*.922,pitch*.837,depth,b if j%4 else c)
        plate(p,x,.0,pitch*.559,pitch*.474,depth+.005,a)
