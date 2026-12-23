"""Survey a terrace lip in metres against the installed road colliders."""
from __future__ import annotations

from dataclasses import dataclass
import json

import numpy as np
import shapely as s

from ...quarters import survey, terrain
from ...quarters._envelope_geometry import Chunks
from ...street_surface import StreetNetwork
from ...urban_blocks.plans import Axis, edges
from ...urban_blocks.verify.sources import Sources


class Map:
    def __init__(self, folders):
        packed = json.loads(survey.GEOMETRY.read_bytes())
        self.records, self.plots = survey.terraces(packed)
        self.lookup = {r["block_id"]:i for i, r in enumerate(self.records)}
        self.roads = StreetNetwork(packed["chunks"], district_bridges=True)
        # Backed by the actual game ground, including Tern House's recut pier.
        assets = Sources(folders)
        hosts = assets.active()[:assets.city()["counts"]["procedural_ground_chunks"]]
        self.tiles = Chunks(hosts, overrides=terrain.paired(hosts, assets.files))
        roads = []
        for arm in self.roads.edges.values():
            pts = (arm.a, arm.b, arm.end[0], arm.start[0])
            poly = s.Polygon([p[:2] for p in pts]).buffer(0)
            if not poly.is_empty:
                roads.append(poly)
        self.cars = s.STRtree(roads)

    def plot(self, bid):
        i = self.lookup[bid]
        return self.plots[i], self.records[i]["z"]

    def carriages(self, poly):
        ids = self.cars.query(poly, predicate="intersects")
        return s.union_all(self.cars.geometries[ids])

    def walls(self, bid, *, depth=7.8):
        plot, z = self.plot(bid)
        for i, (axis, width) in enumerate(edges(plot)):
            if width < 2.9:
                continue
            strip = axis.box(-width*.5, -depth, width*.5, depth)
            cars = axis.local_geometry(self.carriages(strip))
            section = self.tiles.faces(strip)
            c, u = axis.rotation
            local = (section-[axis.x,axis.y,z]) @ np.array(((c,-u,0.),(u,c,0.),(0.,0.,1.)))
            yield Wall(bid,i,z,axis,width,local,cars)


@dataclass
class Wall:
    bid: int
    edge: int
    z: float
    axis: Axis
    width: float
    faces: np.ndarray
    cars: object

    def __post_init__(self):
        t = self.faces
        self.lo = t.min(1)
        self.hi = t.max(1)
        normal = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
        self.up = normal[:,2] > .9*np.linalg.norm(normal,axis=1)

    def xyz(self, x, y, z=0.):
        return tuple(round(float(v),5) for v in (*self.axis.xy(x,y), self.z+z))

    def floor(self, x, y, *, low=-7.9, high=6.):
        """Top municipal floor. Reject unbacked inferences between corners."""
        x, y = np.broadcast_arrays(np.atleast_1d(x),np.atleast_1d(y))
        shape = x.shape
        x, y = x.reshape(-1), y.reshape(-1)
        use = self.up & (self.hi[:,0]>=x.min()-.002) & (self.lo[:,0]<=x.max()+.002)
        use &= (self.hi[:,1]>=y.min()-.002) & (self.lo[:,1]<=y.max()+.002)
        use &= (self.hi[:,2]>=low) & (self.lo[:,2]<=high)
        result = np.full(x.shape, -np.inf)
        if not use.any():
            return result.reshape(shape)
        t = self.faces[use]
        a, b, c = t[:,0],t[:,1]-t[:,0],t[:,2]-t[:,0]
        denom = b[:,0]*c[:,1]-c[:,0]*b[:,1]
        step = max(1,250000//len(t))
        for j in range(0,len(x),step):
            dx, dy = x[j:j+step,None]-a[:,0], y[j:j+step,None]-a[:,1]
            u = (dx*c[:,1]-dy*c[:,0])/denom
            v = (dy*b[:,0]-dx*b[:,1])/denom
            z = a[:,2]+b[:,2]*u+c[:,2]*v
            valid = (u>=-1.e-6) & (v>=-1.e-6) & (u+v<=1.000001) & (z>=low) & (z<=high)
            result[j:j+step] = np.where(valid,z,-np.inf).max(1)
        return result.reshape(shape)

    def backing(self):
        """Contact on the *outside*, excluding a stair's transverse closure."""
        t = self.faces
        mask = np.abs(t[:,:,1]).max(1)<.014
        mask &= (self.hi[:,2]>=-.012) & (self.lo[:,2]<-.32)
        if not mask.any():
            return s.Polygon()
        return s.union_all(s.polygons(t[mask][:,:,[0,2]]),grid_size=.002)

