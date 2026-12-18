"""Recover installed at-grade uses that are absent from the shell inventory.

Accept only the projection of actual, exposed floor triangles at the relevant
elevation. The apron, tram hall, foundations and high canopy of a single model
may differ by more than 20 metres. No hull or silhouette credit for those roofs.
"""

from functools import lru_cache
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
import shapely as s

from .plan import Axis
from .survey import ROOT, chunks
from .reserve import Layer


HOSTS = frozenset({
    'mc6_unified_skyport_apron_180m','cc01_forum','cdi2_interior_underground_tram_station_24m',
    'cdi3_elevated_tram_maglev_transfer_hub_32m','urb_transit_hub_plaza_48m',
    'urb_shopfront_arcade_24m','cg1_customs_inspection_arch_28m',
    'mc6_aspire_loop_arch_420m','mc6_airfoil_blade_310m','cg1_unified_heavy_cargo_deck_76m',
    'mc6_corporate_ziggurat_440m','mf01_archive','mf01_courts','mf01_portico',
})


def meshes(path):
    data=path.read_bytes()
    magic,version,size,n,chunk=struct.unpack_from('<4sIII4s',data)
    assert magic==b'glTF' and version==2 and chunk==b'JSON' and len(data)==size
    doc=json.loads(data[20:20+n])
    assert len(doc['nodes'])==1 and set(doc['nodes'][0])<=dict(mesh=0,name='',extras={}).keys()
    def field(ref,cols):
        a=doc['accessors'][ref]
        v=doc['bufferViews'][a['bufferView']]
        dtype=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
        return np.ndarray((a['count'],cols),buffer=data,dtype=dtype,
                          offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0),
                          strides=(v.get('byteStride',cols*dtype.itemsize),dtype.itemsize))
    for prim in doc['meshes'][0]['primitives']:
        pts=field(prim['attributes']['POSITION'],3)
        idx=field(prim['indices'],1).reshape((-1,3))
        yield pts[:,(0,2,1)][idx]*[1.,-1.,1.]


@lru_cache(None)
def floors(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('Remeasure the installed model '+str(path))
    out=[]
    for tri in meshes(path):
        # Flat upward-facing plates only. Exclude mullions, screws, furniture
        # trim, narrow individual slats and all vertical sides.
        z=tri[:,:,2]
        w=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
        mask=(z.max(axis=1)-z.min(axis=1)<.002)&(w>.25)
        if mask.any():
            out.append(tri[mask])
    if not out:
        return np.array([]),np.array([],object)
    surf=np.concatenate(out)
    return surf[:,0,2],s.polygons(surf[:,:,:2])


@lru_cache(2048)
def foot(path,signature,z,scale=1.):
    levels,shapes=floors(path,signature)
    levels=levels*scale
    include=(levels>=z+.006)&(levels<=z+.64)
    g=s.union_all(shapes[include],grid_size=.005)
    return s.transform(s.simplify(g,.003),lambda pts:pts*scale)


SURVEY=Path(__file__).with_name('platforms_v37.json')


def recipients(site,targets):
    for block,plane in zip(site.blocks,site.poly,strict=True):
        for i in site.assets.query(plane):
            if i in targets:
                yield i,block['z']


def entry(k,z,scale=1.):
    return f'{k}/{z:.4f}/{scale:.5f}'


def survey(site,catalog,override=None):
    from shapely.geometry import mapping
    targets={j for j,(k,r) in enumerate(site.rows) if k in HOSTS}
    data={}
    used={}
    for i,level in recipients(site,targets):
        k,row=site.rows[i]
        x,y,z,yaw=row[2:6]
        scale=row[8] if len(row)>8 else 1.
        if any(row[6:8]) or scale<=0:
            raise ValueError('Unmeasured tilted platform '+k)
        gap=round(level-z,4)
        key=entry(k,gap,scale)
        if key in data:
            continue
        meta=catalog[k]
        path=ROOT/meta['path']
        if override and (override/path.name).is_file():
            path=override/path.name
        local=foot(path,meta['sha256'],gap,scale)
        used[k]=meta['sha256']
        data[key]=mapping(local) if not local.is_empty else None
    return dict(digests=used,decks=data)


class AtGrade:
    def __init__(self,site,catalog):
        from shapely.geometry import shape
        survey=json.loads(SURVEY.read_bytes())
        for k,digest in survey['digests'].items():
            if digest!=catalog[k]['sha256']:
                raise ValueError('Stale ground survey for '+k)
        self.decks={k:shape(v) if v else s.Polygon() for k,v in survey['decks'].items()}
        self.catalog=catalog
        self.site=site
        self.targets={i for i,(k,r) in enumerate(site.rows) if k in HOSTS}
        gardens=[]
        heights=[]
        beds=[]
        beds_z=[]
        for row in chunks(site.world,'parks'):
            pts=np.array(row['poly'])[:,:2]
            bed=s.union_all(s.polygons(pts[np.asarray(row['tris'])]),grid_size=.001)
            if bed.is_empty:
                continue
            beds.append(bed)
            beds_z.append(row['z'])
        centres=s.points([[r[2],r[3]] for k,r in site.rows if k in ('cy01_linden','cy01_olive')])
        foliage=s.STRtree(centres)
        self.beds=Layer(beds)
        self.bed_levels=beds_z
        for g,z in zip(beds,beds_z):
            if foliage.query(g,predicate='intersects').size:
                gardens.append(g)
                heights.append(z)
        for row in chunks(site.world,'courtyards'):
            centre=row['center'][:2]
            poly=row['poly']
            gardens.append(s.union_all([s.Polygon((centre,poly[i-1],v)) for i,v in enumerate(poly)]))
            heights.append(row['center'][2])
        self.surfaces=Layer(gardens)
        self.heights=heights

    def planted(self,level,plane):
        return [self.surfaces.shapes[j] for j in self.surfaces.query(plane)
                if .005<self.heights[j]-level<.59]

    def platforms(self,level,plane):
        for i in self.site.assets.query(plane):
            if i not in self.targets:
                continue
            k,row=self.site.rows[i]
            x,y,z,yaw=row[2:6]
            scale=row[8] if len(row)>8 else 1.
            if any(row[6:8]) or scale<=0:
                raise ValueError('Unmeasured tilted platform '+k)
            local=self.decks[entry(k,round(level-z,4),scale)]
            if not local.is_empty:
                yield Axis(x,y,yaw).global_geometry(local)



if __name__=='__main__':
    import argparse
    from .reserve import Site
    from .publish import MASTER, read
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--override',type=Path)
    cli.add_argument('--output',type=Path,default=SURVEY)
    args=cli.parse_args()
    cat=read(MASTER)
    result=survey(Site(cat),cat,args.override)
    args.output.write_text(json.dumps(result,separators=(',',':'),sort_keys=True)+'\n')
    print(len(result['decks']),'levels on',len(result['digests']),'hosts')

