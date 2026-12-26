"""Read structurally credible anchors from retained, rendered street façades.

A support is a region of one real planar wall *after* subtracting its joinery,
windows, overhangs and fittings. Never use the extent of a shell as a wall.
An edge table keeps horizontal sections of these regions cheap across blocks.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json
from math import cos, sin, radians
import struct

import numpy as np
import shapely as s

from ...quarters import existing, renewal
from ...urban_blocks.verify.geometry import Triangles
from ..rainwalk import clearance
from .. import _walk_scene as scene

# Names in multiple generations of the asset kit. No shop fittings, inset
# windows, letters, rails, trim, clothing or general-purpose recess material.
MASONRY = (
    "limestone", "sandstone_conc", "concrete", "plaster", "travertine",
    "ceramicwhite", "pearlcomposite", "clinicceramic", "hullsteel",
    "corrugatedsteel", "tenementsteel", "gunmetal_hvy", "marinetitanium",
)
EXCLUDE = ("container_stack", "monument", "hopper_silo", "_arch_", "control_monolith",
           "transfer_hub", "rail_yard", "sensor_spire", "_tank_", "_spire_", "crane_")

# Anchor back-plate ±115 mm in the plane, ±95 mm vertically. 0.154 m is
# slightly more than the corner radius. Include a little extra at nearby trim.
PLATE_EDGE = .154


@dataclass(frozen=True)
class Host:
    address: int
    key: str
    pose: tuple


def retained(assets, data, blocks):
    """The original signed row must still be installed at the measured pose."""
    occupied = defaultdict(list)
    base = assets.city()
    first = base["counts"]["procedural_ground_chunks"]
    end = first + base["stage3_buildings_alleys_report"]["total_buildings"]
    owner = renewal.load()
    factors = scene.calibration(assets)
    for key, row, label in clearance.installed(assets, data, ()):
        if not label.startswith("base["):
            continue
        address = int(label[5:-1])
        if not first <= address < end or key in factors or any(row[6:8]):
            continue
        if (len(row) == 9 and row[8] != 1.) or any(part in key for part in EXCLUDE):
            continue
        bid = owner.block(address)
        if bid in blocks:
            occupied[bid].append(Host(address, key, tuple(row[2:6])))
    return occupied


def _materials(path):
    with open(path, "rb") as source:
        size = struct.unpack_from("<I", source.read(20), 12)[0]
        doc = json.loads(source.read(size))
    names = doc.get("materials", [])
    return [names[p["material"]].get("name", "").lower() if "material" in p and names else ""
            for p in doc["meshes"][0]["primitives"]]


def _groups(faces):
    edge = faces[:, 1:] - faces[:, :1]
    n = np.cross(edge[:, 0], edge[:, 1])
    w = np.linalg.norm(n, axis=1)
    z = faces[:, :, 2]
    usable = ((w > .135) & (np.abs(n[:, 2]) < .0001*w)
              & (z.max(1) >= 3.7) & (z.min(1) < 14.4) & (np.ptp(z, axis=1) > .24))
    if not usable.any():
        return
    t = faces[usable]
    n = n[usable, :2] / w[usable, None]
    plane = np.c_[n.round(5), np.einsum("ij,ij->i", n, t[:, 0, :2]).round(3)]
    for nx, ny, offset in np.unique(plane, axis=0):
        mask = (plane == [nx, ny, offset]).all(axis=1)
        if w[usable][mask].sum() < .78:
            continue
        norm = n[mask][0]
        yield norm, float(norm @ t[mask][0, 0, :2]), t[mask]


def _trim(bounds, u, z):
    """Union near-face shadow boxes by scanlines before polygon subtraction.

    Dense window frames can project tens of thousands of small overlapping
    triangles onto one panel. Always expand the rectangle outwards to the next
    1 cm, never free space by rounding. Compress equal runs before any GEOS
    work. This does not alter the anchoring plane or its precise edges.
    """
    x0,y0,x1,y1 = bounds
    lo=np.maximum(np.c_[u.min(1)-.136,z.min(1)-.118],[x0-.012,y0-.012])
    hi=np.minimum(np.c_[u.max(1)+.136,z.max(1)+.118],[x1+.012,y1+.012])
    keep = (lo < hi).all(1)
    lo,hi = lo[keep],hi[keep]
    if len(lo)<24:
        return s.union_all(s.box(*lo.T,*hi.T))
    flat = np.vstack([np.floor(100.*lo),np.ceil(100.*hi)])
    x,ix = np.unique(flat[:,0],return_inverse=True)
    y,iy = np.unique(flat[:,1],return_inverse=True)
    a,b = np.split(ix,2)
    c,d = np.split(iy,2)
    grid=np.zeros((len(y),len(x)),np.int32)
    np.add.at(grid,(c,a),1)
    np.add.at(grid,(d,b),1)
    np.add.at(grid,(c,b),-1)
    np.add.at(grid,(d,a),-1)
    grid.cumsum(0,out=grid)
    grid.cumsum(1,out=grid)
    fill=grid>0
    rows=np.r_[0, np.flatnonzero((fill[1:]!=fill[:-1]).any(1))+1]
    heads=np.diff(fill[rows],axis=1,prepend=False)
    yi,xi=np.nonzero(heads)
    bands=yi[::2]
    return s.union_all(s.box(x[xi[::2]]*.01,y[rows[bands]]*.01,
                              x[xi[1::2]]*.01,y[rows[bands+1]]*.01))


def _open(normal, depth, surface, obstacles, inset):
    """Closed trim in front of the plate, including coplanar window surfaces.

    Use conservative rectangular extents of protrusions just around the plate.
    The full length of projecting fittings is tested separately in world space.
    """
    tangent = np.array((-normal[1], normal[0]))
    flat = np.stack([surface[:, :, :2] @ tangent, surface[:, :, 2]], axis=2)
    raw = s.union_all(s.polygons(flat), grid_size=.0001)
    if raw.is_empty or raw.area < .36:
        return
    support = s.buffer(raw, -PLATE_EDGE, join_style="mitre")
    if not support.is_empty:
        l,_,r,_=support.bounds
        support=s.intersection(support,s.box(l-1.,3.5,r+1.,14.5))
    if support.is_empty:
        return
    u0, z0, u1, z1 = support.bounds
    # Select a small window before doing precise projection on dense meshes.
    p = depth * normal
    ends = p + np.array([[u0], [u1]]) * tangent
    p0 = np.r_[ends.min(0) - .48, z0 - .15]
    p1 = np.r_[ends.max(0) + .48, z1 + .15]
    local = obstacles.box(p0,p1)
    if len(local):
        near = obstacles.tri[local]
        d = near[:, :, :2] @ normal - depth
        ok = (d.min(1) < .31) & (d.max(1) > inset[local])
        near = near[ok]
        if len(near):
            u = near[:, :, :2] @ tangent
            z = near[:, :, 2]
            support = s.difference(support, _trim(support.bounds,u,z))
    return support


def _edges(geo, n, depth, plane):
    for shape in s.get_parts(geo):
        if shape.area < .045:
            continue
        for ring in s.get_rings(shape):
            pts = s.get_coordinates(ring)
            for (u0, z0), (u1, z1) in zip(pts, pts[1:]):
                if abs(z0-z1) < 1.e-10:
                    continue
                if z1 < z0:
                    u0, z0, u1, z1 = u1, z1, u0, z0
                yield (z0,z1,u0,(u1-u0)/(z1-z0),plane,n[0],n[1],depth)


def read(assets, key):
    """One table per rendered asset. Includes nearby collision-only trim."""
    if any(name in key for name in EXCLUDE):
        return np.empty((0,8))
    path = assets.files[key]
    assets.watch(path)
    names = _materials(path)
    if not any(any(m in name for m in MASONRY) for name in names):
        return np.empty((0,8))
    solids = []
    inset = []
    groups = []
    for name, tri in zip(names, existing.meshes(path), strict=True):
        structural = any(m in name for m in MASONRY)
        if structural:
            groups.extend(_groups(tri))
        solids.append(tri)
        inset.append(np.full(len(tri), .003 if structural else -.018))
    if not groups:
        return np.empty((0,8))
    for proxy in clearance.parts(assets,key):
        if proxy != path:
            assets.watch(proxy)
            for tri in existing.meshes(proxy):
                solids.append(tri)
                inset.append(np.full(len(tri), .003))
    all_faces = np.concatenate(solids)
    obs = Triangles()
    obs.index_faces(all_faces)
    limit = np.concatenate(inset)
    segments = []
    for i,(n,d,tri) in enumerate(groups):
        geo = _open(n,d,tri,obs,limit)
        if geo is not None:
            segments.extend(_edges(geo,n,d,i))
    return np.asarray(segments, dtype=float).reshape(-1,8)


def _slice(edges, z):
    """Horizontal intervals, including all differences/inner rings by parity."""
    lines = edges[(edges[:,0] <= z) & (edges[:,1] > z)]
    if not len(lines):
        return np.empty((0,5))
    u = lines[:,2]+(z-lines[:,0])*lines[:,3]
    ix = np.lexsort((u,lines[:,4]))
    if len(ix) % 2 or (lines[ix[::2],4] != lines[ix[1::2],4]).any():
        raise ValueError("Unpaired support edges in a wall section")
    w = np.column_stack((lines[ix[::2],5:], u[ix[::2]],u[ix[1::2]]))
    return w[w[:,4]-w[:,3]>.024]


class Sections:
    def __init__(self,assets):
        self.assets = assets
        self._tables = {}
        self._levels = {}

    def section(self,host,z):
        x,y,z0,yaw = host.pose
        key = host.key
        if key not in self._tables:
            self._tables[key] = read(self.assets,key)
        local = round(z-z0,5)
        if (key,local) not in self._levels:
            self._levels[key,local] = _slice(self._tables[key],local)
        intervals = self._levels[key,local]
        if not len(intervals):
            return None
        c,t = cos(radians(yaw)), sin(radians(yaw))
        nx = intervals[:,0]*c - intervals[:,1]*t
        ny = intervals[:,0]*t + intervals[:,1]*c
        u = nx*y - ny*x
        return np.column_stack((nx,ny,intervals[:,2] + nx*x+ny*y,
                                intervals[:,3]+u,intervals[:,4]+u,
                                np.full(len(intervals),host.address)))
