"""Bake local-space service wear on the opaque Wyvern.

The existing composite hull has many generations of overlapping UVs and
includes its flight deck. Six orthographic projections, each with a depth
channel, let the shader reject interior and occluded surfaces. The resulting
atlas and the seamless detail tile are independent of the ship's location.

CPU only. Requires NumPy, SciPy, Pillow and Numba. Run after build_wyvern_refit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial.transform import Rotation
from numba import njit

if __package__:
    from .wyvern_refit_mesh import Glb
else:
    from wyvern_refit_mesh import Glb

ROOT = Path(__file__).resolve().parents[3]
SHIP = ROOT / "SourceAssets/generated/ships_v7"
GLB = SHIP / "wyvern_refit/wyvern_refit.glb"
AERO = SHIP / "wyvern_aero/wyvern_aero.glb"
INDUCTION = SHIP / "wyvern_induction/wyvern_induction.glb"
OUT = SHIP / "wyvern_finish"
# UE hull coordinates, in metres. See wyvern_finish_material.py.
LOW = (-11.2, -11.2, -1.)
SPAN = (25.6, 22.4, 6.)
AXES = ((0, 1, 2), (0, 2, 1), (1, 2, 0))


def hull_geometry(path):
    """Preserve all node transforms including the repeated equipment."""
    doc = Glb(path)
    vertices = []
    triangles = []
    offset = 0
    for record in doc.doc["nodes"]:
        if "mesh" not in record:
            continue
        if "matrix" in record or "children" in record:
            raise ValueError("Expected a flat Wyvern transform hierarchy")
        rotation = Rotation.from_quat(record.get("rotation", (0., 0., 0., 1.))).as_matrix()
        basis = (rotation @ np.diag(record.get("scale", (1.,) * 3))).astype(np.float32)
        at = np.asarray(record.get("translation", (0.,) * 3), dtype=np.float32)
        for primitive in doc.doc["meshes"][record["mesh"]]["primitives"]:
            xyz = (doc.read(primitive["attributes"]["POSITION"]) @ basis.T + at)[:, (0, 2, 1)]
            vertices.append(xyz)
            triangles.append(doc.read(primitive["indices"]).astype(np.int32).reshape(-1, 3) + offset)
            offset += len(xyz)
    positions = np.ascontiguousarray(np.vstack(vertices))
    if np.any(positions.min(axis=0) < LOW) or np.any(positions.max(axis=0) > np.add(LOW, SPAN)):
        raise ValueError("Hull no longer fits the projected material")
    return positions, np.vstack(triangles)


@njit(cache=True)
def _depth(pts, triangles, height, width):
    """Record both the front and the back surface in the same pass."""
    top = np.full((height, width), -100., dtype=np.float32)
    bottom = np.full((height, width), 100., dtype=np.float32)
    for f in range(len(triangles)):
        a, b, c = triangles[f]
        x, y, z = pts[a]
        u, v, j = pts[b]
        s, t, k = pts[c]
        x0, x1 = max(0, math.ceil(min(x, u, s))), min(width-1, math.floor(max(x, u, s)))
        y0, y1 = max(0, math.ceil(min(y, v, t))), min(height-1, math.floor(max(y, v, t)))
        if x0 > x1 or y0 > y1:
            continue
        area = (u-x)*(t-y) - (s-x)*(v-y)
        if abs(area) < 1.e-9:
            continue
        inv = 1./area
        for row in range(y0, y1+1):
            for col in range(x0, x1+1):
                p = ((col-x)*(t-y)-(row-y)*(s-x))*inv
                q = ((row-y)*(u-x)-(col-x)*(v-y))*inv
                if p < -1.e-6 or q < -1.e-6 or p+q > 1.000001:
                    continue
                level = z+(j-z)*p+(k-z)*q
                top[row, col] = max(top[row, col], level)
                bottom[row, col] = min(bottom[row, col], level)
    return top, bottom


def project(positions, indices, axes, shape):
    height, width = shape
    u, v, d = axes
    xy = positions[:, axes].copy(order="C")
    xy[:, 0] = (xy[:, 0] - LOW[u]) * (width / SPAN[u]) - .5
    xy[:, 1] = (LOW[v] + SPAN[v] - xy[:, 1]) * (height / SPAN[v]) - .5
    return _depth(xy, indices, height, width)


@njit(cache=True)
def _edges(zbuf, valid, pixel_u, pixel_v, airflow):
    """Find exposed ridges and inside corners from the local horizon.

    Subtract the slope on the more continuous side of a pixel. This keeps
    long flat or angled armour panels clean. The near-field horizon drives
    grime in cracks. Broader shadows around raised features collect dust.
    """
    h, w = zbuf.shape
    sharp = np.zeros_like(zbuf)
    cracks = np.zeros_like(zbuf)
    pockets = np.zeros_like(zbuf)
    directions = ((1,0), (0,1), (-1,0), (0,-1), (1,1), (-1,1), (-1,-1), (1,-1))
    for y in range(2, h-2):
        for x in range(2, w-2):
            if not valid[y, x]:
                continue
            z = zbuf[y, x]
            chip = 0.
            occlusion = 0.
            crevice = 0.
            for du, dv in directions:
                step = math.hypot(du*pixel_u, dv*pixel_v)
                l = z-zbuf[y-dv, x-du]
                r = zbuf[y+dv, x+du]-z
                # Reject a discontinuity on the far lip of a shallow ridge.
                slope = r if abs(r) < abs(l) else l
                slope = min(2.*step, max(-2.*step, slope))
                depth = 0.
                near = 0.
                for i in (1, 2, 4, 9, 19, 37):
                    ix = x+du*i
                    iy = y+dv*i
                    if ix < 0 or ix >= w or iy < 0 or iy >= h:
                        break
                    if not valid[iy, ix]:
                        if i == 1:
                            chip = max(chip, .64 + .32*max(0, du)*airflow)
                        break
                    dz = zbuf[iy, ix]-z
                    rise = dz - slope*i
                    dist = step*i
                    if i < 5:
                        exposure = min(1., max(0., (-rise-.0016)/(.003 + dist*.75)))
                        front = .68 + .32*max(0, du)*airflow
                        chip = max(chip, front*exposure*(1. if i==1 else (.61 if i==2 else .21)))
                        gap = min(1., max(0., (rise-.0018)/(.004 + dist*.87)))
                        near = max(near, gap*(1. if i==1 else (.84 if i==2 else .54)))
                    if dz > .006:
                        depth = max(depth, min(1., max(0., (rise-.004)/(dist+.03))))
                occlusion += depth
                crevice = max(near, crevice)
            sharp[y, x] = chip
            cracks[y, x] = crevice
            pockets[y, x] = min(1., occlusion*.28)
    return sharp, cracks, pockets


def _cloud(shape, rng, sigma, wrap=False):
    a = rng.standard_normal(shape, dtype=np.float32)
    if np.max(sigma) > 0.:
        a = ndimage.gaussian_filter(a, sigma, mode="wrap" if wrap else "reflect")
    return a / max(1.e-6, float(a.std()))


def _smooth(low, high, v):
    n = np.clip((v-low)/(high-low), 0., 1.)
    return n*n*(3.-2.*n)


def _saturate(row):
    return np.clip(row, 0., 1.)


@njit(cache=True)
def _runoff(seeds, valid, down, falloff):
    """Carry a fraction of the oil across the next few panels."""
    h, w = seeds.shape
    trail = np.zeros_like(seeds)
    if down:
        for x in range(w):
            level = 0.
            for y in range(h):
                level = max(seeds[y, x], level*falloff) if valid[y, x] else 0.
                trail[y, x] = level
    else:
        for y in range(h):
            level = 0.
            for x in range(w-1, -1, -1):
                level = max(seeds[y, x], level*falloff) if valid[y, x] else 0.
                trail[y, x] = level
    return trail


def _history(uvw, axes, positive, rng, fine, broad):
    """Touch marks tied to the actual deck hardware.

    +X forward, +Y starboard. Oil is positive, replaced paint is negative.
    The stain gradients persist at LODs where the paired plugs and retainers
    are no longer visible. One side was reworked more recently.
    """
    x, y, z = uvw
    span = np.abs(y)
    ageing = np.zeros_like(fine)
    scrape = np.zeros_like(fine)
    ground = np.zeros_like(fine)
    # Both drive rings run dark towards their downstream edges.
    yz = np.hypot((span-4.05)*.83, z-1.513)
    plume = (1.-_smooth(-9.80, -8.21, x))*(1.-_smooth(.58, 1.26, yz))
    ageing += plume*(.52+.13*fine)
    ground += plume*(.21+.15*broad)
    # Abraded leading shoulders at speed. Leave the insignia intact.
    mid = np.clip((span-4.75)/2.7, 0., 1.)
    outer = np.clip((span-7.45)/2.9, 0., 1.)
    front = 1.95-2.4*mid-2.8*outer
    chord = front-x
    wings = _smooth(4.62,4.98,span)*(1.-_smooth(10.1,10.43,span))
    exposure = (1.-_smooth(.02,.38,np.abs(chord)))*wings
    scrape += exposure*(.37+.09*broad)
    scrape += _smooth(10.9,13.8,x)*.31
    if axes[2] == 2 and positive:
        # Fuel port at y=5.64, 48.8 percent of chord. Rings of wiped oil
        # around the cap become streaks along the flow. Four longer marks
        # pick out the retainers and the pylon charge ports aft.
        port_x = 1.95-2.4*(.89/2.7)
        port_x += (-5.45-.70*(.89/2.7)-port_x)*.488
        cap = np.hypot(x-port_x, span-5.64)
        wiped = (1.-_smooth(.016, .105, np.abs(cap-.212)))*(.74+.16*broad)
        scrape += wiped*.31
        ageing += wiped*.28
        for sign in (-1., 1.):
            for u, v, length, width in ((port_x-.17, 5.712, 2.1, .074),
                                         (port_x-.28, 5.39, .85, .017),
                                         (port_x-.28, 5.89, 1.2, .024),
                                         (-7.271,2.267,.94,.037), (-7.271,2.868,1.18,.05)):
                lag = u-x
                fade = _smooth(-.09,.08,lag)*(1.-_smooth(.1,length,lag))
                flow = (sign*y-v-lag*.033 + .004*broad)/width
                pigment = .59 if sign < 0. else .36
                ageing += np.exp(-flow*flow)*fade*pigment*(.95+.13*fine)
                for offset in (-.86,1.14):
                    delta = (flow-offset*rng.uniform(.90,1.20))*5.
                    ageing += np.exp(-delta*delta)*fade*.22
        # An exchanged wing tile. Edges follow the actual swept chord.
        back = -5.45-.70*mid-.80*outer
        fraction = chord/np.maximum(front-back, .01)
        seam = np.maximum(np.abs(y+6.96)-.46, (np.abs(fraction-.315)-.145)*5.)
        exchange = 1.-_smooth(-.012,.012,seam+.003*fine)
        ageing -= exchange*(.62+.08*broad)
        ground += (1.-_smooth(.0,.046,np.abs(seam)))*.52
        scrape += (1.-_smooth(0.,.021,np.abs(seam+.024)))*.53
    if axes[2] == 2 and not positive:
        # Lift well rings and the back edge of the ramp pick up blown dirt.
        plume_radius = np.hypot(np.minimum(np.abs(x-1.035),np.abs(x+5.812)),span-4.062)
        mist = 1.-_smooth(.22,1.14,plume_radius)
        ground += mist*(.43+.09*fine)
        ageing += mist*.34
        ground += (1.-_smooth(-7.1,-5.88,x))*(1.-_smooth(1.23,1.91,span))*.31
    if axes[2] == 1:
        # A rain line below the cooler hatch and two interrupted drip
        # tracks from the canopy catches. Only the port side has a hatch.
        for station in (9.78,9.98,10.18):
            shaft = (x-station+.043*(.77-z)+.004*broad)/.031
            ageing += np.exp(-shaft*shaft)*(1.-_smooth(.57,.68,z))*_smooth(-.1,.46,z)*.51
        if not positive:
            around = np.maximum(np.abs(x-3.25)-.95,np.abs(z-.15)-.47)
            ground += (1.-_smooth(.015,.22,np.abs(around)))*.35
    return _saturate(scrape), _saturate(ground), np.clip(ageing, -1., 1.)


def atlas_face(levels, axes, positive, seed):
    rng = np.random.default_rng(seed)
    valid = np.abs(levels) < 90.
    u, v, d = axes
    h, w = levels.shape
    step_u = SPAN[u]/w
    step_v = SPAN[v]/h
    zbuf = levels if positive else -levels
    sharp, cracks, pockets = _edges(zbuf,valid,step_u,step_v,float(u == 0))
    broad = _cloud((h,w),rng,(.047/step_v,.078/step_u))
    fine = _cloud((h,w),rng,(.009/step_v,.012/step_u))
    grain = rng.standard_normal((h,w),dtype=np.float32)
    uvw = [None]*3
    uvw[u] = LOW[u]+(np.arange(w,dtype=np.float32)[None,:]+.5)*step_u
    uvw[v] = LOW[v]+SPAN[v]-(np.arange(h,dtype=np.float32)[:,None]+.5)*step_v
    uvw[d] = levels
    scuff, silt, pigment = _history(uvw, axes, positive, rng, fine, broad)
    flakes = _smooth(-.44,1.35,.68*fine+.27*grain+.38*broad)
    wear = sharp*(.49+.81*flakes) + scuff*(.16+.84*flakes)
    # Avoid dark and light colouring the same lip grey.
    stain = (cracks*.68 + pockets*.34 + silt)*(.83+.07*fine+.07*broad)
    stain *= (1.-.48*_saturate(wear))
    down = d != 2
    step = step_v if down else step_u
    marks = cracks*_smooth(1.22,2.68,grain+.24*fine)
    streaks = _runoff(marks,valid,down, math.exp(-step/(.193 if down else .358)))
    stain += .324*streaks
    pigment += .34*streaks
    channels = (wear, stain, .5+.5*pigment, (levels-LOW[d])/SPAN[d])
    out = np.empty((h,w,4),dtype=np.uint8)
    for i, raw in enumerate(channels):
        out[:,:,i] = np.rint(_saturate(raw)*255.).astype(np.uint8)
    out[~valid] = (0,0,128,0)
    # Give trilinear samples at the edge of a thin fairing a guard band.
    # Keep depth zero outside so it cannot paint interior surfaces.
    for _ in range(2):
        edge = ndimage.binary_dilation(valid) & ~valid
        out[edge] = ndimage.maximum_filter(out, size=(3,3,1))[edge]
        valid |= edge
    return out


def atlas(positions, triangles, size):
    if size % 4:
        raise ValueError("Expected a multiple of four pixels")
    rgba = np.empty((size,size,4),dtype=np.uint8)
    half = size//2
    row = 0
    for face, axes in enumerate(AXES):
        rows = half if face == 0 else half//2
        near, far = project(positions,triangles,axes,(rows,half))
        for i, field in enumerate((near, far)):
            print("baking", ("roof","belly","starboard","port","nose","stern")[2*face+i], flush=True)
            rgba[row:row+rows, i*half:i*half+half] = atlas_face(field,axes, i==0, 907+face*2+i)
        row += rows
    return rgba


def assembly(aero=False, induction=False):
    # Project through the *closed* canopy and panel so the cabin stays clean.
    # Spoilers and cover are modelled in hull coordinates at rest, so the
    # same markings go with the moving panels when they are actuated.
    extras = [SHIP / "wyvern_v7/wyvern_v7_glass.glb"]
    extras += [GLB.parent / f"wyvern_{suffix}.glb"
               for suffix in ("spoiler_port", "spoiler_stbd", "service_cover")]
    if aero or induction:
        # Only the fixed collars and foils share the hull's reference
        # coordinates. Each drive vane has its own pivot and local wear.
        extras.append(AERO)
    if induction:
        extras.append(INDUCTION)
    points, frames = hull_geometry(GLB)
    for path in extras:
        vertices, faces = hull_geometry(path)
        frames = np.concatenate((frames, faces+len(points)))
        points = np.concatenate((points, vertices))
    return points, frames


@njit(cache=True)
def _hairlines(target, strokes):
    h, w = target.shape
    for cx, cy, a, b, length, width, intensity, bow in strokes:
        # Sample per pixel rather than along the curve. Coverage of a line
        # thinner than one texel remains proportional to its width.
        xmin, xmax = math.floor(cx-abs(a)*length-5.), math.ceil(cx+abs(a)*length+5.)
        ymin, ymax = math.floor(cy-abs(b)*length-5.), math.ceil(cy+abs(b)*length+5.)
        for row in range(ymin, ymax+1):
            for col in range(xmin, xmax+1):
                x, y = col-cx, row-cy
                t = (a*x+b*y)/length
                if abs(t) > 1.:
                    continue
                d = abs(a*y - b*x - t*t*bow)
                y0, x0 = row%h, col%w
                alpha = max(0., 1.-abs(t)**5)
                coverage = max(0., min(1., width*alpha+.5-d, width*alpha*2.))
                target[y0, x0] = max(target[y0, x0], coverage*intensity)


@njit(cache=True)
def _beads(target, drops):
    h, w = target.shape
    for cx, cy, radius, aspect, slant in drops:
        for row in range(math.floor(cy-radius*aspect), math.ceil(cy+radius*aspect)+1):
            for col in range(math.floor(cx-radius*2.), math.ceil(cx+radius*2.)+1):
                x = (col-cx)/radius
                y = (row-cy)/(radius*aspect)
                x += slant*y*y
                d = 1.-x*x-y*y
                if d <= 0.:
                    continue
                y0, x0 = row%h, col%w
                target[y0, x0] = max(target[y0, x0], math.sqrt(d)*radius)


def residue(size=1024):
    """RGB+A tile for sub-millimetre chips, finish pores and bead normals."""
    rng = np.random.default_rng(10049)
    grain = _cloud((size,size),rng,0.,True)
    mottling = _cloud((size,size),rng,(1.7,5.1),True)
    scum = _cloud((size,size),rng,(11.3,32.1),True)
    fibre = _cloud((size,size),rng,(.75,18.),True)
    texture = _cloud((size,size),rng,(.57,.64),True)
    flecks = _smooth(1.03,2.40, .86*texture+.47*grain+.42*mottling+.31*scum)
    lines = np.zeros_like(grain)
    strokes = []
    for _ in range(625):
        x, y = rng.uniform(0.,size,2)
        angle = rng.uniform(0.,math.pi) if rng.random()<.72 else rng.normal(.0,.12)
        run = rng.uniform(6.,52.)*(.45 if rng.random()<.7 else 1.)
        for _ in range(1+rng.poisson(1.3)):
            slope = angle+rng.normal(0.,.056)
            strokes.append((x+rng.normal(0.,4.),y+rng.normal(0.,3.2),math.cos(slope),math.sin(slope),
                            run*rng.uniform(.42,1.4),rng.uniform(.12,.64),rng.uniform(.45,1.),rng.uniform(-2.3,2.3)))
    _hairlines(lines,np.array(strokes))
    # An irregular cluster of oblong beads and finer satellites left by rain.
    data = np.stack((rng.uniform(0.,size,5314),rng.uniform(0.,size,5314),
                     np.exp(rng.uniform(-.46,1.61,5314)),rng.uniform(1.,1.64,5314),
                     rng.uniform(-.17,.17,5314)),axis=1)
    cap = np.zeros_like(grain)
    _beads(cap,data)
    cap = ndimage.gaussian_filter(cap,.61,mode="wrap")
    du = np.roll(cap,1,axis=1)-np.roll(cap,-1,axis=1)
    dv = np.roll(cap,1,axis=0)-np.roll(cap,-1,axis=0)
    inv = .486/np.sqrt(1.23+du*du+dv*dv)
    scratch = _saturate(lines*(1.13+.18*grain)+flecks*.61)
    pores = _saturate(.48+.074*grain+.113*mottling+.087*scum+.086*fibre)
    packed = np.stack((scratch,pores,.5+du*inv,.5+dv*inv),axis=2)
    return np.rint(packed*255.).astype(np.uint8)


def save(folder, key, pixels):
    path = folder/f"{key}.png"
    Image.fromarray(pixels).save(path,compress_level=5)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"filename":path.name,"width":pixels.shape[1],"height":pixels.shape[0],"sha256":sha}


def build(folder=OUT, size=4096, *, aero=False, induction=False):
    folder.mkdir(parents=True,exist_ok=True)
    points, frames = assembly(aero, induction)
    projected = atlas(points,frames,size)
    tile = residue()
    record = {"origin_m":LOW, "span_m":SPAN, "triangles":len(frames),
              "hull_sha256":hashlib.sha256(GLB.read_bytes()).hexdigest(),
              "maps":{"Flightline":save(folder,"wyvern_flightline",projected),
                      "Residue":save(folder,"wyvern_residue",tile)}}
    if aero or induction:
        record["aero_sha256"] = hashlib.sha256(AERO.read_bytes()).hexdigest()
    if induction:
        record["induction_sha256"] = hashlib.sha256(INDUCTION.read_bytes()).hexdigest()
    (folder/"manifest.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--size", type=int, default=4096, choices=(512,1024,2048,4096))
    parser.add_argument("--aero", action="store_true", help="include the fixed Wyvern aero fairings")
    parser.add_argument("--induction", action="store_true", help="include the wing profiles, scoops and chine")
    args = parser.parse_args()
    print(json.dumps(build(args.out,args.size,aero=args.aero,induction=args.induction),indent=2))

