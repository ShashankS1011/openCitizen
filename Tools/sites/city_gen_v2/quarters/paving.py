"""Cut the promenades and entries from the actual exposed skin of each terrace.

These are thin metal, stone and grate courses over the original walkable deck.
A single plan clipped in metres is used for both the mesh and the area report.
All height offsets are measured from a real triangle at the same elevation.
"""
from __future__ import annotations

from collections import defaultdict
from math import cos,radians,sin
from pathlib import Path
import json
import hashlib

import numpy as np
import shapely as s

from ..chunk_mesh import _GLB
from ..harbour.metal import FACES, CONCRETE, STONE, GRATE
from ..viaduct.kit import write_visual
from ....world.orbital_decks.parts import SLOTS
from .plan import Axis
from .public_space import COURSES


PALETTE = {**SLOTS,'concrete':CONCRETE,'limestone':STONE,'grate':GRATE}
DEST = Path(__file__).resolve().parents[4]/'SourceAssets/generated/loc_kit/meridian_paving'
FOLDER = '/Game/Art/Modular/MeridianPaving'


def inward(g,d):
    # GEOS buffers inherit the source grid. Rounding an inset corner on
    # the same lattice as its narrower reveal can tear a hole at a kink.
    # Build both offsets in double precision, then snap the finished panel.
    return s.set_precision(g,0.).buffer(-d,join_style='mitre',mitre_limit=1.5)


def triangulate(g):
    """Keep islands, inner rings and stair notches. Never span a void."""
    if g is None or g.is_empty:
        return np.zeros((0,3,2))
    shapes = s.get_parts(g)
    faces = shapes[(s.get_type_id(shapes)==3)&(s.area(shapes)>.0003)]
    if not len(faces):
        return np.zeros((0,3,2))
    raw = s.get_coordinates(s.constrained_delaunay_triangles(faces))
    tri = raw.reshape(-1,4,2)[:,:3].copy()
    e = tri[:,1]-tri[:,0]
    f = tri[:,2]-tri[:,0]
    det = e[:,0]*f[:,1]-e[:,1]*f[:,0]
    back = det<0.
    tri[back] = tri[back,::-1]
    return tri[np.abs(det)>1.e-5]


def panel(g):
    # GEOS triangulation needs proper polygons even when the lot and
    # thresholds meet along a single point.
    return s.set_precision(g,.01)


def transoms(plane, core, direction, interval, width, phase=0.):
    if core.is_empty or core.area<1.:
        return None
    x,y=plane.centroid.coords[0][:2]
    frame=Axis(x,y,direction)
    x0,y0,x1,y1=frame.local_geometry(core).bounds
    xs=np.arange(x0+phase+interval*.52,x1,interval)
    if not len(xs):
        return None
    strips=s.multipolygons(s.box(xs-width*.5,y0-.05,xs+width*.5,y1+.05))
    return frame.global_geometry(strips).intersection(core)


# The accents at grade reflect local trades, separately from the wall finishes.
EDGES = dict(maritime_harbor=('bronze','slate'),east_foundry=('orange','grate'),
             midtown_residential=('timber','slate'),neon_underworld=('steel','tire'),
             capitol_civic=('bronze','slate'),hillside_oldtown=('bronze','timber'),
             grand_starport=('steel','slate'))


def courses(plan):
    from .inlays import dial
    from .pocket_gardens import surfaces
    for garden in plan.beds:
        yield from surfaces(garden,plan.level,plan.zone)
    if plan.court is not None and not plan.court.is_empty:
        yield from dial(plan.court)
    _,_,side,apron = COURSES[plan.zone]
    line, trim = EDGES[plan.zone]
    curb = plan.circuit
    where = plan.fronts
    angle = plan.orientation
    # The outer strip is a walking slab, a recessed housing and an inner ribbon.
    # Metallic accents are narrow enough to remain believable from eye height.
    for g,face,depth,is_edge in ((curb,side,.16,True),(where,apron,.21,False)):
        if g.is_empty:
            continue
        yield g,face,.012,angle
        # A short return to a shop should not have two tiny, crushed bands.
        # Give it a complete sill instead.
        outline = inward(g,depth)
        centre = inward(g,depth+(.242 if is_edge else .162))
        rail = outline.difference(centre)
        yield rail,trim,.021,angle
        if is_edge:
            ribbon = inward(g,depth+.06).difference(inward(g,depth+.122))
            yield ribbon,line,.029,angle
        if centre.area<1.5:
            continue
        # Cut the long expanses across, drawing the eye along their route.
        # The control joints traverse the stone. They stop before the metal sill.
        pitch = 4.36 if is_edge else 5.65
        joints=[transoms(plan.plane,centre,axis,pitch,.046) for axis in (angle,angle+90.)]
        yield s.union_all(joints),trim,.021,angle
    if not plan.strip.is_empty:
        yield plan.strip,trim,.014,angle
        yield inward(plan.strip,.19),side,.023,angle


def chart_block(plan, relief=courses):
    draw = defaultdict(list)
    for area,finish,lift,angle in relief(plan):
        if area is None or area.is_empty:
            continue
        tri = triangulate(panel(area))
        if not len(tri):
            continue
        xy=tri.reshape(-1,2)
        # Centimetre XY construction precision. UVs use one continuous grid
        # per block and wrap the four-metre PBR sources along the street.
        centre=np.array(plan.plane.centroid.coords[0])
        c,u=cos(radians(angle)),sin(radians(angle))
        uv=(xy-centre)@np.array([[c,u],[u,-c]])*.25
        uv=uv.reshape((-1,3,2))
        uv-=np.rint(uv.mean(axis=1,keepdims=True)/4.)*4.
        packed=np.empty((len(xy),5),'<f4')
        packed[:,0]=xy[:,0]
        packed[:,1]=plan.level+lift
        packed[:,2]=-xy[:,1]
        packed[:,3:]=uv.reshape(-1,2)
        draw[PALETTE[finish]].append(packed)
    return {key:np.concatenate(group) for key,group in draw.items()}


def store_piece(chart, data, finish, centre):
    packed=np.concatenate(data).astype('<f4')
    packed[:,:3] -= np.asarray([centre[0],centre[2],-centre[1]],dtype='<f4')
    if not np.isfinite(packed).all() or len(packed)%3:
        raise ValueError('Invalid pavement matrix')
    _,indices,faces = np.unique(packed.view('V20').ravel(),return_index=True,return_inverse=True)
    cols=packed[indices]
    name,rgb=finish
    up = np.broadcast_to(np.array([0.,1.,0.],'<f4'),(len(cols),3))
    # These horizontal courses have no turned edges. White disables the
    # convex/cavity masks without changing surface dirt, UVs or the swatch.
    rgba = (255,255,255,255) if name.startswith('MI_PBR_') else np.rint(np.r_[rgb,1.]*255)
    colour=np.broadcast_to(np.asarray(rgba,np.uint8),(len(cols),4))
    attrs=dict(POSITION=chart.add(cols[:,:3],position=True),NORMAL=chart.add(up),
               TEXCOORD_0=chart.add(cols[:,3:5]),COLOR_0=chart.add(colour))
    table=chart.doc.setdefault("materials",[])
    chart.doc["meshes"][0]["primitives"].append(dict(
        attributes=attrs,indices=chart.add(faces.astype('<u4').ravel()),material=len(table)))
    table.append(dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=[*rgb,1.],
                                                         metallicFactor=0.,roughnessFactor=.8)))


def sector(name,plans,directory,centre,*,relief=courses):
    chart=_GLB(name)
    mesh=defaultdict(list)
    for p in plans:
        for mat,piece in chart_block(p,relief).items():
            mesh[mat].append(piece)
    for k,group in sorted(mesh.items()):
        store_piece(chart,group,FACES[k],centre)
    item=write_visual(chart,directory)
    item.update(path=f'{FOLDER}/SM_{name}.SM_{name}',position=centre)
    return item
