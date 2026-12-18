"""Extract individual rush/sedge tissues from the local tefocd1r plant.

Fourteen measured leaf swatches plus two numerical, periodic spike surfaces.
No opacity masks are applied in the shader. No external downloads.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "SourceAssets").is_dir())
SOURCE = ROOT / "SourceAssets/megascans_downloaded/plants/arden/swamp_grass_tefocd1r/Textures"
DIGEST = {
    "B-O": "601ee449e8ac5124843bc50fbe5ab795abb7c8704c839b18e60e44c6aa48a015",
    "N":   "17783ad3293726a874cb444c103e2844ca3e1d2530cd8cf422d2cd3bb1a82fdd",
    "ORT": "44779539b9e3f3c6791c93030427e000885443d12906c3425fbe56cdda3fa72c",
}
# Exclusive bounds in the 4096 x 4096 tier-1 atlas. Each encloses exactly
# one connected >75% opaque leaf. First twelve blades, last two stalks.
BOXES = (
    (3620, 630, 3709, 3999), (3860, 97, 3963, 4052), (328, 192, 470, 3837),
    (957, 106, 1082, 2208), (1506, 125, 1606, 3063), (1703, 130, 1771, 2974),
    (1900, 159, 1978, 3036), (86, 102, 219, 3946), (739, 171, 871, 3941),
    (516, 159, 665, 3953), (2455, 1645, 2648, 4044), (3006, 1462, 3090, 4015),
    (3230, 2493, 3322, 4004), (1395, 2060, 1474, 4063),
)
DIMS = 2048
PAD = 16
STRIDE = DIMS//16
H, W = DIMS-2*PAD, STRIDE-2*PAD
FILES = ("T_Reeds_D.png", "T_Reeds_N.png", "T_Reeds_RT.png")


def swatch_uv(lane, u, t):
    """UV on texel centres. U follows width and V follows physical length."""
    return np.array([(lane*STRIDE+PAD+.5+(W-1)*u)/DIMS, (PAD+.5+(H-1)*t)/DIMS])


def decode_srgb(rgb):
    return np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)


def encode_srgb(rgb):
    rgb = np.maximum(0., rgb)
    return np.where(rgb <= .0031308, rgb*12.92, 1.055*rgb**(1/2.4)-.055)


def byte(data):
    if not np.isfinite(data).all():
        raise ValueError("Non-finite texture")
    return np.rint(np.clip(data, 0., 1.)*255).astype("u1")


def smooth(data, radius, axis=0):
    v = np.moveaxis(data, axis, 0)
    v = np.pad(v, [(radius+1, radius)]+[(0, 0)]*(v.ndim-1), mode="edge")
    s = np.cumsum(v, axis=0, dtype=np.float64)
    n = 2*radius+1
    return np.moveaxis((s[n:]-s[:-n])/n, 0, axis)


def normalize(x):
    return x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1.e-10)


def signed_derivatives(norm, valid):
    """Test image Y direction on locally front-facing parts of a leaf.

    For a surface with a height field, mixed slope derivatives should agree
    when image row and encoded +Y have the same sign. Negative correlation
    across a large sample indicates green-up, not DirectX green-down.
    """
    slopes = norm[..., :2]/np.maximum(.35, norm[..., 2:])
    du = np.gradient(slopes[..., 1], axis=1)
    dv = np.gradient(slopes[..., 0], axis=0)
    mask = valid & (norm[..., 2] > .5)
    for axis in (0, 1):
        mask &= np.roll(valid, 1, axis) & np.roll(valid, -1, axis)
    mask[:, [0, -1]] = False
    mask[[0, -1]] = False
    return float(np.corrcoef(du[mask], dv[mask])[0, 1])


def reorient(norm, slope):
    # The source is glTF green-up. The new atlas is DX green-down with
    # rows *reversed* to follow old UV0. Project into the basis of the
    # curved guide in the source image, restoring both signed components.
    x, y, z = np.moveaxis(norm, -1, 0)
    scale = 1/np.sqrt(1+slope*slope)
    return normalize(np.stack(((x+slope*y)*scale, (y-slope*x)*scale, z), axis=-1))


def residual_normal(n):
    # Work in angle space to remove baked folds and lighting-scale twist
    # without losing the corrugations, fibres and small tears. The new
    # geometry already carries a rounded cross-leaf fold.
    x, y, z = np.moveaxis(n, -1, 0)
    angles = np.stack((np.arctan2(x, np.maximum(.035, z)),
                       np.arctan2(y, np.hypot(x, z))), axis=-1)
    tilt = smooth(smooth(angles, 14, 1), 11, 0)
    delta = angles-tilt
    # Gentle shoulder on extreme residuals near the original cut edge.
    delta = .54*np.tanh(delta/.54)
    return normalize(np.dstack((delta, np.ones_like(x))))


def nearest(valid):
    """Repair only small transparent notches inside a tightly cropped strip."""
    n = valid.shape[1]
    ix = np.arange(n)[None, :]
    left = np.maximum.accumulate(np.where(valid, ix, -n), axis=1)
    right = np.minimum.accumulate(np.where(valid, ix, 2*n)[:, ::-1], axis=1)[:, ::-1]
    return np.where(ix-left < right-ix, left, right)


def periodic(data):
    # Blend narrow duplicate margins on the two stalks. Their normals and
    # colours now match at both ends of the circumference, without mirroring
    # the rest of the photographed leaf.
    out = data.copy()
    average = (data[:, :1]+data[:, -1:])*.5
    weight = np.linspace(1., 0., 11)[None, :, None]
    weight = weight**2*(3.-2*weight)
    out[:, :11] += weight*(average-data[:, :11])
    out[:, -11:] += weight[:, ::-1]*(average-data[:, -11:])
    return out


def unwrap(source, lane):
    l, t, r, b = BOXES[lane]
    rgb, norm, packed = [s[t:b, l:r] for s in source]
    valid = rgb[..., 3] >= 192
    if not valid.any(1).all():
        raise ValueError("Disconnected scan inside swatch")
    left, right = valid.argmax(1), valid.shape[1]-1-valid[:, ::-1].argmax(1)
    width = right-left+1
    top = int(.04*len(width))
    last = int(.985*len(width))
    # Thin ends can collapse onto one pixel. Stay within rows with enough
    # coverage for a stable tangent. Retain the entire original leaf shape
    # on the mesh, independently from the scan length used here.
    reliable = (width >= 8) & (np.arange(len(width)) >= top) & (np.arange(len(width)) < last)
    rows = np.flatnonzero(reliable)
    y = np.linspace(rows[-1], rows[0], H*2)
    y0 = y.astype(int)
    fy = (y-y0)[:, None, None]
    xcenter = smooth((left+right)*.5, 7)
    tilt = smooth(np.gradient(xcenter), 16)
    nearest_index = nearest(valid)
    # Restabilize the edge with a longitudinal blur. Keep a small margin
    # for the alpha fringe on the original, never sampling the black matte.
    edge = np.maximum(1., width*.04)
    lo = np.minimum(xcenter, np.maximum(left, smooth(left, 4))+edge)
    hi = np.maximum(xcenter, np.minimum(right, smooth(right, 4))-edge)
    lo = np.maximum(left, np.minimum(right, lo))
    hi = np.minimum(right, np.maximum(left, hi))
    u = np.linspace(0., 1., W)[None, :]

    def samples(line):
        sx = (1-u)*lo[line, None]+u*hi[line, None]
        i = sx.astype(int)
        fx = (sx-i)[..., None]
        rr = line[:, None]
        i0 = nearest_index[rr, i]
        i1 = nearest_index[rr, np.minimum(i+1, valid.shape[1]-1)]
        return rr, i0, i1, fx

    a, b = samples(y0), samples(y0+1)

    def dewarp(values):
        def line(samples):
            rr, i0, i1, fx = samples
            return (1.-fx)*values[rr, i0]+fx*values[rr, i1]
        pair = line(a)*(1.-fy)+line(b)*fy
        return .5*(pair[::2]+pair[1::2])

    n = norm[..., :3].astype(float)/127.5-1.
    direction = signed_derivatives(n, rgb[..., 3] > 249)
    if direction > -.16:
        raise ValueError(f"Unverified source normal orientation in lane {lane}")
    n = reorient(n, tilt[:, None])
    detail = residual_normal(normalize(dewarp(n)))
    albedo = dewarp(decode_srgb(rgb[..., :3]/255.))
    rt = dewarp(packed[..., 1:3]/255.)
    # The blue output stores a derived relative ridge signal centred at
    # 0.5. Never use ORT.R as AO. It contains opacity and is discarded.
    lightness = np.log(.005+albedo @ np.array([.2126, .7152, .0722]))
    low = smooth(smooth(lightness, 13, 1), 10)
    relief = .5+.48*np.tanh((lightness-low)*2.3)
    response = np.dstack((rt, relief))
    if lane >= 12:
        albedo = periodic(albedo)
        detail = normalize(periodic(detail))
        response = periodic(response)
    stats = dict(lane=lane, source_bounds=BOXES[lane], source_y_root_tip=[int(rows[-1]+t), int(rows[0]+t)],
                 tip_median_px=float(np.median(width[:len(width)//6])),
                 root_median_px=float(np.median(width[-len(width)//6:])),
                 source_mixed_correlation=round(direction, 4))
    return albedo, detail, response, stats


def seed_surface(pollen=False):
    """Numerical velvet/achene swatch. Round coordinates are periodic in U."""
    lane = 15 if pollen else 14
    rng = np.random.Generator(np.random.PCG64([61273, lane]))
    # Approximate median barrel circumference and arc length from the
    # authored five GLBs. Circumferential period excludes the duplicate seam.
    mm_u, mm_v = (42., 63.) if pollen else (94., 182.)
    u = np.arange(W-1)[None, :]/(W-1)
    v = np.arange(H)[:, None]/(H-1)

    def noise(nu, nv):
        a = rng.uniform(-1., 1., (nv+2, nu))
        i, j = np.floor(u*nu).astype(int), np.floor(v*nv).astype(int)
        fx, fy = u*nu-i, v*nv-j
        fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
        return ((a[j, i]*(1-fx)+a[j, (i+1)%nu]*fx)*(1-fy)
                + (a[j+1, i]*(1-fx)+a[j+1, (i+1)%nu]*fx)*fy)

    patch = noise(5, 13)
    grain = noise(37, 170)
    fuzz = noise(45, 380)
    nu, nv = (23, 36) if pollen else (35, 77)
    x = (u*nu+.44*noise(4, 7)) % nu
    y = v*nv+.4*noise(5, 14)+2
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    centres = rng.uniform(.08, .92, (nv+5, nu, 3))
    closest = np.full(x.shape, np.inf)
    variation = np.zeros_like(x)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            jitter = centres[iy+dy, (ix+dx) % nu]
            d = ((x-ix-dx-jitter[..., 0])**2+(.86*(y-iy-dy-jitter[..., 1]))**2)
            variation = np.where(d < closest, jitter[..., 2], variation)
            closest = np.minimum(closest, d)
    tuft = np.exp(-3.7*closest)
    relief = np.clip(.13+.66*tuft+.09*patch+.12*grain+.12*fuzz, 0., 1.)
    amplitude = .29 if pollen else .39
    dx = .5*(np.roll(relief, -1, 1)-np.roll(relief, 1, 1))*amplitude*(W-1)/mm_u
    dy = np.gradient(relief, axis=0)*amplitude*(H-1)/mm_v
    normal = normalize(np.dstack((-dx, -.60*dy, np.ones_like(dx))))
    base = [.37, .208, .057] if pollen else [.103, .033, .011]
    tone = .58+.54*relief+.28*variation+.14*grain+.09*fuzz+.24*patch
    rgb = np.array(base)*np.clip(tone[..., None], .18, 1.68)
    rgb[..., 1] *= 1.+.18*patch
    rt = np.dstack((np.clip(.86-.086*relief+.055*fuzz, .73, .94),
                    .018+.063*relief, relief))

    def close(data):
        return np.concatenate((data, data[:, :1]), axis=1)

    stats = dict(lane=lane, source="numerical periodic pollen" if pollen else "numerical periodic achene",
                 calibration_mm=[mm_u, mm_v], microheight_mm=amplitude)
    return close(rgb), close(normal), close(rt), stats


def encode_lane(d, n, rt, lane):
    for data in (encode_srgb(d), .5+.5*n, rt):
        data = byte(data)
        if lane >= 12:
            padded = np.concatenate((data[:, -(PAD+1):-1], data, data[:, 1:PAD+1]), axis=1)
        else:
            padded = np.pad(data, [(0, 0), (PAD, PAD), (0, 0)], mode="edge")
        yield np.pad(padded, [(PAD, PAD), (0, 0), (0, 0)], mode="edge")


def load(source):
    arrays = []
    for key, sha in DIGEST.items():
        path = source / f"T_tefocd1r_4K_{key}.png"
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Unexpected source pixels in {path.name}")
        with Image.open(path) as img:
            arrays.append(np.asarray(img))
    if not np.array_equal(arrays[0][..., 3], arrays[2][..., 0]):
        raise ValueError("ORT R is no longer byte-identical to B-O alpha")
    return arrays


def assemble(source):
    atlas = [np.empty((DIMS, DIMS, 3), dtype="u1") for _ in FILES]
    lanes = []
    for lane in range(16):
        d, n, rt, info = unwrap(source, lane) if lane < 14 else seed_surface(lane == 15)
        info.update(linear_mean=np.round(d.mean(axis=(0, 1)), 5).tolist(),
                    normal_xy_rms=round(float(np.sqrt(np.mean((n[..., :2]**2).sum(axis=-1)))), 5),
                    response_mean=np.round(rt.mean(axis=(0, 1)), 5).tolist())
        for dest, strip in zip(atlas, encode_lane(d, n, rt, lane)):
            dest[:, lane*STRIDE:(lane+1)*STRIDE] = strip
        lanes.append(info)
    return atlas, lanes


def build(source, out):
    images, lanes = assemble(load(source))
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for index, (name, rgb) in enumerate(zip(FILES, images)):
        meta = PngInfo()
        if index == 0:
            meta.add(b"sRGB", bytes([0]))
        path = out / name
        Image.fromarray(rgb).save(path, pnginfo=meta)
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        print(name, path.stat().st_size)
    manifest = dict(source="Megascans swamp_grass_tefocd1r, local tier 1", sha256=DIGEST,
                    size=[DIMS, DIMS], stride=STRIDE, padding=PAD,
                    channels={"D": "sRGB base colour", "N": "linear DX tangent-space normal",
                              "RT": "linear roughness, translucency, derived ridge signal"},
                    files=files, lanes=lanes)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.source, args.out)
