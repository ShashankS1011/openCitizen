"""Weather the original closed cliff kit and seat it in deep, tapered roots.

From the project root run python -m Tools.assets.sculpt_bedrock (NumPy,
SciPy and scikit-image 0.25). Input is the Blender kit in metres. Nothing
in the editor or the running game needs the generator's dependencies.

Build an inside field by scan conversion rather than sampling and pushing
split UV vertices. Cutting the field across the whole solid lets bedding
planes meet around a corner, keeps the back closed and leaves genuine
recesses in the silhouettes, including on the low fallback mesh.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.sites.city_gen_v2.walkin_survey import read_triangles

BASE = Path(__file__).resolve().parents[2] / "SourceAssets/generated"
OLD = BASE / "cliffs"
OUT = BASE / "bedrock"
KINDS = {"megacliff_wall": 1., "shorecliff_ledge": .36, "ridgecrest_spine": .36}
PARTS = [k+"_"+c for k in KINDS for c in ("ab" if k=="shorecliff_ledge" else "abc")]


def scan(shell, shape):
    """Parity along Z. Half-open grid offset keeps rays off shared vertices."""
    crossing = np.zeros(shape, np.uint8)
    for a, b, c in shell:
        v, w = b-a, c-a
        det = v[0]*w[1]-v[1]*w[0]
        if abs(det)<1.e-9:
            continue
        lo = np.ceil(np.minimum(a, np.minimum(b, c))).astype(int)
        hi = np.floor(np.maximum(a, np.maximum(b, c))).astype(int)
        x, y = np.ogrid[lo[0]:hi[0]+1, lo[1]:hi[1]+1]
        s = ((x-a[0])*w[1]-(y-a[1])*w[0])/det
        t = ((y-a[1])*v[0]-(x-a[0])*v[1])/det
        i, j = np.nonzero((s>=0)&(t>=0)&(s+t<=1))
        z = np.ceil(a[2]+s[i,j]*v[2]+t[i,j]*w[2]).astype(int)
        crossing[i+lo[0], j+lo[1], z] ^= 1
    solid = np.bitwise_xor.accumulate(crossing, axis=2)
    if np.any(solid[:,:,-1]):
        raise ValueError("Open source or unpaired crossings")
    return solid


def ease(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def joints(x, y, z, phase):
    """Two dipping families of fault cuts crossing thin, uneven hard beds."""
    strike = x+.21*y+.125*z
    width = np.sin(.073*y-.12*z+phase)
    beds = z - .275*x + .16*y + 1.25*np.sin(.094*strike+phase) + .71*np.cos(.21*y)
    # Change the spacing of each band and let it pinch out down strike.
    layer = beds*.722 + 1.04*np.sin(.207*beds+.32*phase)
    seam = np.maximum(0., 1. - 2.05*np.abs(np.sin(layer*.5)))**1.2
    ribs = strike*.219 + .84*np.sin(.186*strike+phase) + .048*np.cos(.87*z+.28*y)
    cross = .292*y-.145*x+.155*z+.31*np.cos(.19*z+phase)
    slit = np.maximum(0., 1.-3.6*np.abs(np.sin(ribs)))**1.15
    step = np.maximum(0., 1.-2.25*np.abs(np.sin(cross)))**1.4
    chips = (np.sin(2.38*x+.329*y-.17*z+phase)*np.cos(1.18*z+.659*x-.642*y)
             + .52*np.sin(2.23*y-.81*z+.711*x))
    # Inclined slivers on one side of the joint, rougher fractured
    # surfaces in the lower beds. Keep broad load-bearing faces intact.
    flutes = np.abs(np.sin(1.024*strike+.131*y-.242*z+.6*np.cos(.27*y)))
    flank = np.abs(np.sin(1.219*y-.62*x+.062*z + phase))
    cleave = ((.69-flutes)*(.37+.26*np.sin(.18*beds+.19*x))
              + (.69-flank)*(.21-.16*width))
    # A mineral vein breaks back along the dip direction instead of
    # eroding both sides uniformly. Let the fractures die away in hard rock.
    soft = ease(.54+.54*np.sin(.146*x-.052*z+.121*y+phase))
    rift = np.mod(.074*strike+.004*z+.023*y+phase, 1.)
    ledge = np.mod(.182*beds+.14*np.sin(.18*x-.15*y), 1.)
    slant = np.minimum(rift*18., (1.-rift)*1.82)-.65
    ledge = np.minimum(ledge*1.47, (1.-ledge)*6.0)-.55
    return (cleave + .081*chips + .61*slant*(1.-soft) + .32*ledge
            - (.17+.39*soft)*seam - (.61+.59*width)*slit
            - (.55-.45*soft)*step + .063*np.sin(2.13*beds))


def weather(source, kind, phase, cell):
    from skimage.measure import marching_cubes

    # Work in standard wall metres. Smaller outcrops get the same geometric
    # fidelity. A separate input volume avoids stretching the top with the foot.
    scale = KINDS[kind]
    mesh = np.asarray(source, np.float64)/scale
    lower = mesh.min(axis=(0,1))
    upper = mesh.max(axis=(0,1))
    start = lower - np.array([8.128, 8.416, 8.853])*cell
    shape = np.ceil((upper-start)/cell+9).astype(int)
    solid = scan((mesh-start)/cell, shape)
    # Narrow-band signed distance. Keep only the six outermost voxels.
    inside = nd.distance_transform_edt(solid).astype('f')
    inside -= nd.distance_transform_edt(~solid.astype(bool)).astype('f')
    inside -= np.sign(inside)*.5
    np.clip(inside, -6., 6., out=inside)
    nd.gaussian_filter(inside, .765, output=inside)
    start2 = start.copy()
    start2[2] -= 19.
    shape[2] += math.ceil(19./cell)
    field = np.empty(shape, 'f')
    a, b, c = [np.arange(n, dtype='f')*cell+m for n, m in zip(shape, start2)]
    x, y = a[:,None,None], b[None,:,None]
    for i in range(0,len(c),14):
        z = c[None,None,i:i+14]
        # Turn the full-width sawn lower face into a deep weathered spur.
        # The original visible shoulder above the old foundation is retained.
        toe = ease((7.-z)/37.)
        fall = .84+.107*np.cos(.19*x+.09*y+phase)
        taper = 1.-toe*fall
        u = x/(.033+.967*taper) + .385*np.sin(.128*y+.085*z+phase) + .125*np.sin(.424*z-.22*y)
        v = y/taper + .335*np.cos(.219*x-.042*z) + .145*np.cos(.84*z-.13*x)
        w = (z + 15.*ease((2.-z)/34.) + .64*np.sin(.108*x+.07*y)
             - .37*np.cos(.185*y-.13*x+phase) + .087*np.sin(.39*y+.38*x))
        coords = np.stack([(s-m)/cell for s,m in zip(np.broadcast_arrays(u,v,w),start)])
        distance = nd.map_coordinates(inside, coords, order=1, cval=-7.)
        rock = distance*cell + joints(x,y,z,phase)
        field[:,:,i:i+14] = rock
    nd.gaussian_filter(field, .54, output=field)
    if any(np.any(np.take(field,[0,-1],axis=d)>=0.) for d in range(3)):
        raise ValueError("Weathered field overflow")
    p, faces, _, _ = marching_cubes(field, level=0., allow_degenerate=False)
    p = p.astype('d')
    # Remove any isolated spalls, then apply one mild spring relaxation.
    graph = coo_matrix((np.ones(3*len(faces), 'f'),
                        (faces.ravel(), np.roll(faces,1,axis=1).ravel())),shape=(len(p),)*2).tocsr()
    _, labels = connected_components(graph, directed=False)
    select = labels == np.bincount(labels).argmax()
    faces = faces[select[faces[:,0]]]
    weights = np.maximum(1, graph.sum(axis=1).A)
    p += .38*((graph@p)/weights-p)
    output = ((p[faces]*cell + start2)*scale).astype('<f4')
    if volume(output)<0:
        output=output[:,::-1].copy()
    return output


def volume(mesh):
    m = np.asarray(mesh, np.float64)
    return float(np.sum(m[:,0]*np.cross(m[:,1],m[:,2]))/6.)


def topology(triangles):
    vertices, ids = np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
    n = len(vertices)
    ids = ids.reshape(-1,3).astype(np.int64)
    nxt = np.roll(ids, -1, axis=1)
    edges = (ids*n+nxt).ravel()
    if (np.any(ids==nxt) or len(np.unique(edges)) != len(edges)
            or not np.array_equal(np.sort(edges), np.sort((nxt*n+ids).ravel()))):
        raise ValueError("Crack or non-manifold edge")
    return {"vertices": n, "triangles":len(ids), "euler": n-len(ids)//2,
            "bounds_min":vertices.min(0).tolist(), "bounds_max":vertices.max(0).tolist(),
            "volume_m3":volume(triangles)}


def make_part(name, output, step):
    raw = (OLD/(name+".glb")).read_bytes()
    source = read_triangles(raw)
    phase = (PARTS.index(name)+1)*2.39996323
    mesh = weather(source,name.rsplit("_",1)[0],phase,step)
    stats = topology(mesh)
    ratio = stats["volume_m3"]/volume(source)
    if not .58<ratio<1.35:
        raise ValueError(f"{name} unexpectedly retained {ratio:.3f} of original volume")
    obj = _GLB(name)
    obj.doc["asset"]["generator"] = "SpaceGame Bedrock"
    obj.primitive(mesh, ("cliff_rock",(.33,.294,.238)), smooth_cos=math.cos(math.radians(43.)))
    dest = output/(name+".glb")
    obj.write(dest)
    data = dest.read_bytes()
    if topology(read_triangles(data)) != stats:
        raise ValueError("Transform or connectivity lost on export")
    print(f"{name} {len(mesh):,} triangles, Euler {stats['euler']} volume {ratio:.2%}",flush=True)
    return dict(name=name, file=dest.name, sha256=hashlib.sha256(data).hexdigest(),
                original=hashlib.sha256(raw).hexdigest(), **stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--part", choices=PARTS)
    parser.add_argument("--step",type=float,default=.435)
    args=parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.part:
        make_part(args.part,args.output,args.step)
        return
    meshes = [make_part(name,args.output,args.step) for name in PARTS]
    manifest = dict(schema="bedrock_v1", units="m", step=args.step, meshes=meshes)
    (args.output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":
    main()
