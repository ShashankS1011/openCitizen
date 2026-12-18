"""CPU bridge for the opaque FullField mesh and scan data."""
from __future__ import annotations
import ctypes as ct
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "Tools/assets/arden_fullfield.py").is_file())
sys.path.insert(0, str(ROOT / "Tools/assets"))
import build_arden_fullfield as build
import numpy as np
from PIL import Image

WORK = ROOT/"Intermediate/Flight/grasscards27/tool"
ASSETS = ROOT/"SourceAssets/generated/arden_cards27"
HEADERS = ROOT/"Source/SpaceGame/Private"
MESHES = ROOT/"Saved/Review/independent23"
if not MESHES.is_dir():
    MESHES = build.contract.INPUT
MANIFEST = ROOT/"Saved/Review/arden_fullfield25.json"
if not MANIFEST.is_file():
    MANIFEST = ROOT/"Saved/arden_fullfield.json"
MAPS = ROOT/"SourceAssets/megascans_downloaded/plants/arden"
COLOURS = (
    "e3fbaf69ba87b088a3b99effcabe345191f1f6717f3e9bbda24b01ea33114d32",
    "c068be608b965d1da8dbdc7a82c801930fa765b1267286818dd2215e95861048",
    "9e693b06a0fee66d9af3d7a4302ed5a79794198701838a1e1b9256455ced77cc",
)
FAMILIES = ("WildGrassVlkhcbxia", "RoughMeadowGrassSkfjj", "WildGrassVczndjqja")
COUNTS = (12,24,36,48,61,73,85,97)
if tuple(build.contract.SCANS)!=FAMILIES or tuple(build.contract.COUNTS)!=COUNTS:
    raise ValueError("Review changes to the FullField species or density mapping")
# x,y,z,cos(yaw),sin(yaw),width,height
IDENTITY = (0.,0.,0.,1.,0.,1.,1.)
AREA_X,AREA_Y = 448,96
TOP,BOTTOM,WIDTH = 1.04,-.12,5.5
PITCH_X,PITCH_Z = WIDTH/AREA_X,(TOP-BOTTOM)/AREA_Y


def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=1)
def abi():
    # Build once per process in Intermediate. POSIX permits unlinking a
    # loaded shared library, leaving no build products in the source tree.
    WORK.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=WORK) as folder:
        subprocess.run(["bash",str(HERE/"build.sh"),folder],check=True)
        lib=ct.CDLL(str(Path(folder)/"cards_native.so"))
    p,i=ct.c_void_p,ct.c_int
    lib.card_dilate.argtypes=[p,i]
    lib.card_dilate.restype=i
    lib.card_row.argtypes=[p,i,p,i,p,p,i,i,i,p,p,i,p,p]
    lib.card_row.restype=i
    return lib


def dilate(rgba):
    if not (rgba.dtype==np.uint8 and rgba.ndim==3 and rgba.shape[0]==rgba.shape[1] and
            rgba.shape[2]==4 and rgba.flags.c_contiguous and rgba.flags.writeable):
        raise ValueError("Dilation requires an editable, contiguous square RGBA8 map")
    result=abi().card_dilate(rgba.ctypes.data,rgba.shape[0])
    if result:raise ValueError(f"Bad source map ({result})")


def project(array,triangles,roots,colour,packed,view,ss=8,counts=COUNTS):
    array=np.require(array,dtype=np.float32,requirements="C")
    if not (array.ndim==2 and 3<=len(array)<2**31 and array.shape[1]==8 and
            np.isfinite(array).all() and np.min(array[:,6:])>=0. and np.max(array[:,6:])<=1.):
        raise ValueError("Native vertices must be finite XYZ, normal XYZ and atlas UV")
    indices=np.require(triangles,dtype=np.uint32,requirements="C")
    roots=np.require(roots,dtype=np.float64,requirements="C")
    counts=np.require(counts,dtype=np.int32,requirements="C")
    if not (counts.ndim==1 and 1<=len(counts)<=8 and np.all(np.diff(counts)>0) and
            0<counts[0]<=counts[-1]<=97 and roots.shape==(counts[-1],7) and np.isfinite(roots).all()):
        raise ValueError("Card root count or transform mismatch")
    if not (indices.size<2**31 and colour.shape==(len(colour),len(colour),4) and
            packed.shape==(*colour.shape[:2],3) and colour.dtype==packed.dtype==np.uint8 and
            colour.flags.c_contiguous and packed.flags.c_contiguous):
        raise ValueError("Expected congruent, contiguous RGBA8 and RGB8 maps")
    output=np.empty((len(counts),AREA_Y,AREA_X,10),dtype=np.float32)
    bounds=np.empty((len(counts),AREA_Y,2),dtype=np.float32)
    result=abi().card_row(array.ctypes.data,len(array),indices.ctypes.data,indices.size,
        roots.ctypes.data,counts.ctypes.data,len(counts),view,ss,colour.ctypes.data,
        packed.ctypes.data,len(colour),output.ctypes.data,bounds.ctypes.data)
    if result:raise ValueError(f"Bad card projection ({result})")
    return output,bounds


def transforms(record):
    for p in record["placements"]:
        a=p["yaw_rad"]
        yield (*p["anchor_m"],math.cos(a),math.sin(a),p["lateral"],p["upright"])


def cumulative(records):
    # Splitting the D8 recipe at its layer boundaries is essential. The lower
    # tiers are prefixes per stratum, not prefixes of the entire vertex array.
    rows=[]
    for rec,count in zip(records,COUNTS,strict=True):
        subset=list(transforms(rec))
        if len(set(subset))!=count or not set(rows).issubset(set(subset)):
            raise ValueError("Source recipes are no longer nested")
        rows.extend(t for t in subset if t not in rows)
        if len(rows)!=count:raise ValueError("Lost roots during incremental projection")
    return np.asarray(rows,dtype=np.float64)


def read_source(key,mesh_root=MESHES):
    name=build.contract.routes(key,1)[0]
    flat=(mesh_root/name.name).is_file()
    if not flat and not (mesh_root/name).is_file():
        raise FileNotFoundError(f"Expected {name.name} or {name} in {mesh_root}. Set --mesh-root.")
    return build.read_native(key,mesh_root,flat)


def read_species(family,mesh_root=MESHES,manifest=MANIFEST):
    key=FAMILIES[family]
    pack,tag,*_=build.contract.SCANS[key]
    source=read_source(key,mesh_root)
    attrs,faces=source
    array=np.column_stack((attrs["POSITION"],attrs["NORMAL"],attrs["TEXCOORD_0"]))
    recipes=[build.make_records(key,d,source) for d in range(1,9)]
    roots=cumulative(recipes)
    if not manifest.is_file():
        raise FileNotFoundError(f"Missing FullField import report {manifest}. Set --manifest.")
    rows=json.loads(manifest.read_text()).get("meshes",[])
    observed={r["mesh"]:r for r in rows}
    if len(rows)!=24 or len(observed)!=24 or not all(r["target"] in observed for r in recipes):
        raise ValueError("Supply the complete 24-mesh FullField import report with --manifest")
    data=[]
    for rec in recipes:
        old=observed[rec["target"]]
        for prop in ("sources","roots","triangles","layers"):
            if old[prop]!=rec[prop]:raise ValueError(f"{key} D{rec['level']} changed {prop}")
        base=old["bottom_cm"]*.01
        size=[x*.01 for x in old["size_cm"]]
        data.append(dict(level=rec["level"],roots=rec["roots"],layers=rec["layers"],triangles=rec["triangles"],
                         group_sha256=old["sha256"],ue_xyz_m=size,bottom_m=base,top_m=base+size[2]))
    path=MAPS/pack/"Textures"
    albedo=path/f"T_{tag}_4K_B-O.png"
    ort=path/f"T_{tag}_4K_ORT.png"
    normal_table=json.loads((ROOT/"Tools/assets/foliage_normals.json").read_text())
    entry=normal_table["assets"][pack]
    if digest(albedo)!=COLOURS[family] or digest(ort)!=entry["ort_sha256"]:
        raise ValueError(f"Review changed albedo or packed map in {key}")
    with Image.open(albedo) as image:
        if image.mode!="RGBA" or image.size!=(4096,4096):raise ValueError(albedo)
        colour=np.array(image,dtype=np.uint8)
    dilate(colour)
    with Image.open(ort) as image:
        if image.mode!="RGB" or image.size!=(4096,4096):raise ValueError(ort)
        packed=np.asarray(image,dtype=np.uint8)
    profile=dict(type=family,key=key,source=recipes[0]["sources"][0],groups=data,
        albedo=dict(path=str(albedo.relative_to(ROOT)),sha256=COLOURS[family]),
        masks=dict(path=str(ort.relative_to(ROOT)),sha256=entry["ort_sha256"]),
        normal="perspective-independent interpolated GLB NORMAL, inverse-transposed per root")
    return (array,faces,roots,colour,packed),profile
