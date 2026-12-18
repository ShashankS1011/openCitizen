"""Small, reusable station meshes authored in site-local metres.

Opaque hulls and their load-bearing shapes are separate from the thin
translucent window surface. This lets the former use Nanite and the latter
use the same clear canopy glass as a ship. We still collide with the window.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from ...sites.city_gen_v2.chunk_mesh import ChunkMesh, _GLB
from ...sites.city_gen_v2.waterfront_mesh import Model, rect
from ...sites.city_gen_v2.wayfinding import lettering
from ...sites.city_gen_v2.walkin_survey import ROOT


KIT = ROOT/"SourceAssets/generated/loc_kit/orbital_decks"
FOLDER = "/Game/Art/Modular/OrbitalDecks"
BAR = "mkhs_upscale_cocktail_bar_4m"

# All material packages are existing instances in /Game/Materials/PBR/Instances.
# Keys are private to the modeller. The GLB exports exact package names.
PALETTE = {
    "black": ("MI_PBR_DarkRecess",(.014,.021,.033)),
    "tire": ("MI_PBR_CastIronDark",(.035,.042,.048)),
    "graphite": ("MI_PBR_SCInt_StructuralRib",(.078,.10,.138)),
    "slate": ("MI_PBR_SCHull_TitaniumSlate",(.20,.25,.30)),
    "cobalt": ("MI_PBR_SCHull_PolarisBlue",(.08,.201,.32)),
    "hull": ("MI_PBR_SCHull_AurelianChalk",(.72,.735,.69)),
    "trim": ("MI_PBR_SCGreeble_Trim",(.28,.295,.31)),
    "steel": ("MI_PBR_BrushedTitanium",(.48,.51,.53)),
    "silver": ("MI_PBR_ChromePolished",(.62,.67,.7)),
    "armour": ("MI_PBR_AerospacePanel",(.374,.399,.417)),
    "oxide": ("MI_PBR_CorrugatedRust",(.43,.177,.097)),
    "weathered": ("MI_PBR_PaintedSteel",(.351,.353,.366)),
    "lit": ("MI_Emissive_WarmWindow",(.976,.79,.421)),
    "darkport": ("MI_PBR_SCHull_GunshipDark",(.025,.052,.079)),
    "deck": ("MI_PBR_SCInt_FloorDeckMatte",(.234,.254,.28)),
    "stone": ("MI_PBR_TerrazzoTile",(.58,.57,.53)),
    "wall": ("MI_PBR_SCInt_WallMatteLight",(.88,.852,.76)),
    "blue": ("MI_PBR_AccentTeal",(.02,.419,.43)),
    "red": ("MI_PBR_AccentRed",(.64,.094,.04)),
    "orange": ("MI_PBR_IndustrialAmber",(.91,.434,.05)),
    "bronze": ("MI_PBR_AnodizedBronze",(.47,.245,.098)),
    "brass": ("MI_PBR_CopperBrass",(.72,.464,.22)),
    "wood": ("MI_PBR_WalnutPolished",(.265,.117,.062)),
    "timber": ("MI_PBR_TeakMarine",(.466,.282,.132)),
    "fabric": ("MI_PBR_VelvetEmerald",(.019,.232,.17)),
    "carpet": ("MI_PBR_OfficeCarpet",(.127,.152,.195)),
    "white": ("MI_Emissive_ClinicWhite4800K",(.968,.948,.887)),
    "cyan": ("MI_Emissive_Cyan",(.087,.729,1.)),
    "warm": ("MI_Emissive_WarmLantern",(.99,.652,.35)),
    "amber": ("MI_Emissive_Amber",(.995,.441,.073)),
    "beacon": ("MI_Emissive_RedAlert",(1.,.027,.009)),
    "glass": ("MI_Glass_CanopyClear",(.107,.279,.363)),
    "sand": ("MI_PBR_WarmSandstone",(.758,.542,.313)),
    "adobe": ("MI_PBR_AdobePlaster",(.698,.463,.256)),
    "plaster": ("MI_PBR_WarmPlaster",(.826,.683,.51)),
    "woodgrain": ("MI_PBR_WeatheredWood",(.349,.229,.156)),
    "leaf": ("MI_PBR_FoliageGreen",(.155,.37,.085)),
    "sage": ("MI_PBR_OliveArmor",(.359,.411,.136)),
    "linen": ("MI_PBR_LinenCream",(.786,.699,.565)),
    "wine": ("MI_PBR_VelvetCrimson",(.489,.063,.071)),
    "indigo": ("MI_PBR_VelvetNavy",(.049,.115,.258)),
    "hide": ("MI_PBR_LeatherWornTan",(.565,.325,.146)),
}
SLOTS = {k:i for i,k in enumerate(PALETTE)}


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"


class Part(Model):
    """Modelling frame with an optional local yaw and reflected X."""
    def __init__(self,mesh=None,point=None,mirror=False):
        self.mesh = mesh if mesh is not None else ChunkMesh(tuple(PALETTE.values()))
        self.pt = point if point else lambda x,y,z:(x,y,z)
        self.flip = mirror

    def moved(self,x=0.,y=0.,z=0.,yaw=0.,side=1.):
        c,s = math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
        def local(u,v,h):
            return self.pt(x+side*c*u-s*v,y+side*s*u+c*v,z+h)
        return Part(self.mesh,local,self.flip!=(side<0.))

    def elevation(self,x=0.,y=0.,z=0.):
        # Draw in a vertical X-Z plane, positive model height toward -Y.
        return Part(self.mesh,lambda u,v,h:self.pt(x+u,y-h,z+v),self.flip)

    def section(self,x=0.,y=0.,z=0.):
        # Draw a Y-Z cross section extruded in the direction of the walk.
        return Part(self.mesh,lambda u,v,h:self.pt(x+h,y+u,z+v),self.flip)

    def text(self,text,x,y,z,width,height,slot):
        if self.flip:
            raise ValueError("Lettering must face the reader")
        lettering(self.mesh,lambda u,v:self.pt(x+u,y,z+v),text,width,height,slot)

    def label(self,text,x,y,z,width,height,slot):
        if self.flip:
            raise ValueError("Lettering must face the reader")
        lettering(self.mesh,lambda u,v:self.pt(x+u,y+v,z),text,width,height,slot)

    def rim(self, x, y, z, w, d, t, cut, h, mat, segs=2):
        def side(delta, dz):
            return rect(x,y,z+dz,w-delta*2.,d-delta*2.,max(.005,cut-delta),segs)
        self.loft([side(.0,.0),side(.0,h),side(t,h),side(t,.0),side(.0,.0)],mat,False,False)

    def taper(self,x,y,z,w,d,cut,profile,mat,solid=False,n=2):
        # Profile gives a succession of heights and setbacks in plan.
        self.loft([rect(x,y,z+h,w-2*v,d-2*v,max(.003,cut-v),n)
                   for h,v in profile],mat,solid)

    def window(self,x,y,z,w,h):
        # A two-sided glass material only needs one plane. Include a thin
        # solid in the paired collision mesh with a normal on either side.
        upright = self.elevation(x,y,z)
        upright.face(rect(0.,0.,0.,w,h),self.glass)
        upright.box(0.,0.,0.,w,h,.055,-1,True)

    def export(self,pid,directory:Path,*,curved=()):
        directory.mkdir(exist_ok=True,parents=True)
        groups = self.mesh.triangles()
        has_glass = any(k==self.glass for k,_ in groups)
        def visual(name,pane):
            glb = _GLB(name)
            glb.doc["asset"]["generator"] = "SpaceGame orbital decks"
            mats = []
            surfaces = []
            for k in sorted({k for k,_ in groups if k>=0 and (k==self.glass)==pane}):
                faces = np.concatenate([tris for (idx,_),tris in groups.items() if idx==k])
                glb.primitive(faces,self.mesh.materials[k],smooth_cos=.52 if k in curved else None)
                mats.append(self.mesh.materials[k][0])
                surfaces.append(faces)
            glb.write(directory/(name+".glb"))
            xyz = np.concatenate(surfaces).reshape((-1,3))
            return dict(id=name,materials=mats,triangles=len(xyz)//3,glass=pane,
                        bounds_min=np.round(xyz.min(0).astype(float),4).tolist(),
                        bounds_max=np.round(xyz.max(0).astype(float),4).tolist())
        entry = visual(pid,False)
        collision = [f for (k,c),f in groups.items() if c]
        if collision:
            solid = np.concatenate(collision)
            proxy = _GLB(pid+"_c")
            proxy.primitive(solid,None)
            proxy.write(directory/(pid+"_c.glb"))
            entry["collision_triangles"] = len(solid)
        if has_glass:
            return [entry,visual(pid+"_glass",True)]
        return [entry]


for name,index in SLOTS.items():
    setattr(Part,name,index)

