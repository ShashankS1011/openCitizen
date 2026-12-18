"""Measure real deck and cabin geometry before laying out routes and staff.

The imported modular kits contain open trusses, window frames, entire
rooms and curved furnishings. Their bounds alone cannot tell us whether
the player can walk through a doorway. Rasterise both the walkable and the
blocking surfaces from the actual kit and its collision companion.
"""
from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from ...sites.city_gen_v2.walkin_survey import ROOT, read_triangles


BASE = ROOT/"SourceAssets/generated/loc_kit"
FLOOR = -8.64


# A subset of ASpaceSite::GetHumanScalePropCalibration. The Build path also
# clamps overscaled loose props, before it registers the furniture entries.
# All six GLB pivots are within the runtime's 5 mm floor tolerance.
CALIBRATION = {
    "mkhs_velvet_stanchion_barrier_3m":(1.,.88,.88),
    "mkhs_marble_brass_coffee_table_2m":(.84,.82,.64),
    "mkhs_concierge_reception_desk_4m":(.92,.88,.90),
    "mku_oil_drum_spill_cluster_2m":(.82,.82,.80),
    "mkf_strapped_cargo_cluster":(.86,.86,.86),
    "mkh_ammo_magazine_crate_bank":(.88,.88,.86),
}


def runtime_row(pid,row):
    scale = CALIBRATION.get(pid)
    if scale is None:
        return row
    result = list(row)
    # Rotation and uniform scale are optional on unscaled city instances.
    while len(result) < 9:
        result.append(1. if len(result) == 8 else 0.)
    result[8] = tuple(v*(1. if result[8]>1.05 else result[8]) for v in scale)
    return result


@lru_cache(maxsize=192)
def mesh(path: Path):
    return read_triangles(path.read_bytes())


def local_triangles(source, row):
    return _world(mesh(source),row)


@lru_cache(maxsize=192)
def corners(source):
    t = mesh(source)
    extents = tuple(zip(t.min(axis=(0,1)),t.max(axis=(0,1))))
    return np.float32([[(x,y,z) for x in extents[0] for y in extents[1] for z in extents[2]]])


def _world(t,row):
    xyz = t * (row[8] if len(row)>8 else 1.)
    # Z yaw, Y pitch, X roll in the right-handed site frame.
    for i,j,t in ((1,2,row[7] if len(row)>7 else 0.),
                  (2,0,row[6] if len(row)>6 else 0.),(0,1,row[5])):
        if not t:
            continue
        theta = math.radians(t)
        c,s = math.cos(theta),math.sin(theta)
        xy = xyz[:,:,(i,j)]
        xyz[:,:,(i,j)] = xy @ np.float32([[c,s],[-s,c]])
    xyz += row[2:5]
    return xyz


class MeshDirectory:
    def __init__(self, extra=None):
        self.sources = {p.stem:p for p in BASE.glob("*/*.glb")}
        if extra:
            self.sources.update({p.stem:p for p in Path(extra).glob("*.glb")})

    def query(self,site,lo,hi,collision=True,skip=()):
        """Baked local transforms including non-unit scales and inverted decks."""
        lo,hi = np.asarray(lo),np.asarray(hi)
        skip = set(skip)
        for i,r in enumerate(site["instances"]):
            if i in skip:
                continue
            pid = site["block_part_ids"][r[0]]
            if collision and pid.endswith("_glass") and pid[:-6]+"_c" in self.sources:
                # These are pure translucent surfaces with a solid pane on the paired hull.
                continue
            asset = pid+"_c" if collision and pid+"_c" in self.sources else pid
            r = runtime_row(pid,r)
            path = self.sources[asset]
            xyz = _world(corners(path),r)[0]
            if np.any(xyz.max(axis=0)<lo) or np.any(xyz.min(axis=0)>hi):
                continue
            yield i,local_triangles(path,r)

    def project(self, site, section, collision=True, skip=()):
        lo = section.x0,section.y0,section.z-.23
        hi = section.x1,section.y1,section.z+2.08
        for i,t in self.query(site,lo,hi,collision,skip):
            section.add(t,i)
        section.finish()
        return section


class Section:
    def __init__(self,bounds,z=FLOOR,res=10):
        self.x0,self.y0,self.x1,self.y1 = bounds
        self.pitch = res
        self.z = z
        shape = (math.ceil((self.x1-self.x0)*res)+1,math.ceil((self.y1-self.y0)*res)+1)
        self.surfaces = Image.new("I",shape,0)
        self.barriers = Image.new("I",shape,0)
        self.floor_at = Image.new("F",shape,-1000.)
        self.patch = ImageDraw.Draw(self.surfaces)
        self.mask = ImageDraw.Draw(self.barriers)
        self.height = ImageDraw.Draw(self.floor_at)
        self.parts = set()

    def add(self,t,idx):
        if not len(t):
            return
        # Broad phase on the extents of a module, followed by the
        # individual faces that intersect the sampled height.
        lo = t.min(axis=(0,1))
        hi = t.max(axis=(0,1))
        if (hi[0]<self.x0 or hi[1]<self.y0 or hi[2]<self.z-.23 or
                lo[0]>self.x1 or lo[1]>self.y1 or lo[2]>self.z+2.08):
            return
        low,high = t[:,:,2].min(axis=1),t[:,:,2].max(axis=1)
        blocked = (high>self.z+.204)&(low<self.z+2.056)
        floor = (low>=self.z-.205)&(high<=self.z+.205)
        if not (np.any(blocked) or np.any(floor)):
            return
        self.parts.add(idx)
        def cells(q):
            return np.rint((q[:,:,:2] - (self.x0,self.y1)) * (self.pitch,-self.pitch)).astype("i4").reshape(-1,6)
        if np.any(blocked):
            for pts in cells(t[blocked]).tolist():
                self.mask.polygon(pts,fill=idx+1)
        if np.any(floor):
            flat = t[floor]
            n = np.cross(flat[:,1]-flat[:,0],flat[:,2]-flat[:,0])
            flat = flat[n[:,2]>.000001]
            for pts,h in zip(cells(flat).tolist(),flat[:,:,2].mean(axis=1).tolist()):
                self.patch.polygon(pts,fill=idx+1)
                self.height.polygon(pts,fill=h)

    def finish(self,radius=.45):
        self.floor = np.asarray(self.surfaces)
        self.solid = np.asarray(self.barriers)
        self.elevation = np.asarray(self.floor_at)
        self.clear = ndimage.distance_transform_edt((self.solid==0)&(self.floor!=0))/self.pitch
        self.active = self.clear>=radius
        self.regions, _ = ndimage.label(self.active)
        return self

    def grid(self,x,y):
        return round((self.y1-y)*self.pitch), round((x-self.x0)*self.pitch)

    def point(self,i,j):
        return round(self.x0+j/self.pitch,4),round(self.y1-i/self.pitch,4)

    def describe(self,site,point):
        i,j = self.grid(*point[:2])
        if not (0<=i<self.active.shape[0] and 0<=j<self.active.shape[1]):
            return "outside survey"
        def piece(n):
            if n==0:
                return "-"
            return f"{n-1} {site['block_part_ids'][site['instances'][n-1][0]]}"
        return (int(self.regions[i,j]),round(float(self.clear[i,j]),2),
                piece(self.floor[i,j]),piece(self.solid[i,j]))

