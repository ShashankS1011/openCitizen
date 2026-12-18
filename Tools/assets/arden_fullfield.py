"""Shared CPU and editor contract. This module deliberately uses only the standard library."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import random


ROOT = next(p for p in Path(__file__).resolve().parents if (p/"Content/Data/Planets/megascans_catalog.json").is_file())
INPUT = Path("/mnt/ue58/nanite_foliage_batch_out/arden")
OUTPUT = ROOT/"Intermediate/ArdenFullField"
TARGET = "/Game/Planet/GrassPatches/FullField"
VERSION = 1
PITCH = 2.4
SINK = .020
JITTER = .40
# Number of actual, separately positioned plants represented by each static mesh.
COUNTS = (12, 24, 36, 48, 61, 73, 85, 97)
LAYERS = (10, 11, 12)
# Pitch, random scale interval, then short / tall (target height, horizontal span multiplier).
BANDS = {
    10: (.30, (.78,1.18), (.38,1.38), (.78,1.12)),
    11: (.48, (.72,1.12), (.42,1.68), (.84,1.24)),
    12: (.85, (.75,1.15), (.46,2.35), (.90,1.38)),
}
# Source names and dimensions come from the primary, ungrouped, opaque LOD0s.
SCANS = {
    "WildGrassVlkhcbxia":("wild_grass_vlkhcbxia","vlkhcbxia",False,4612,4189,
        "5b7167c28348c469d9bdf7012803be3e5dc9578cf125f8181117ad58411474a4"),
    "RoughMeadowGrassSkfjj":("rough_meadow_grass_skfjj","skFjJ",True,3888,3377,
        "f94012fad70a1adeac0a8e517650d91c3b28818c58345796e3440c69f9475380"),
    "WildGrassVczndjqja":("wild_grass_vczndjqja","vczndjqja",True,22747,16503,
        "8c323e4f5f08c7aed2cabd2c98384182731bddb4ed656d719c3a43fae3d5e8c8"),
}


def counts(d):
    if type(d) is not int or not 1<=d<=8:
        raise ValueError(f"Bad Arden density D{d}")
    return 8*d, COUNTS[d-1]-9*d, d


def routes(key,d):
    folder,suffix,*_=SCANS[key]
    name=f"SM_Field_MS_{key}_D{d}"
    return (Path(folder)/"variants"/f"SM_{suffix}_VarA_OpaqueNanite.glb",
            f"/Game/Art/Megascans/Plants/Arden/{key}/SM_MS_{key}", f"{TARGET}/{name}",name+".glb")


def stream(key,layer):
    # No dependence on level or Python's process-randomized hash function.
    seed=int.from_bytes(hashlib.sha256(f"Arden01/{key}/{layer}".encode()).digest()[:8],"little")
    return random.Random(seed)


def _cells(layer,rng):
    if layer!=12:
        n=8 if layer==10 else 5
        step=PITCH/n
        for y in range(n):
            for x in range(n):
                yield ((x+.5+rng.uniform(-JITTER,JITTER))*step-PITCH/2,
                       (y+.5+rng.uniform(-JITTER,JITTER))*step-PITCH/2)
    else:
        # A diagonal square lattice in the same periodic domain. Eight roots at
        # .848528 m pitch. No missing ninth cell or preferred stripe at a tile edge.
        step=PITCH/4
        for y in range(4):
            for x in range(y%2,4,2):
                a,b=rng.uniform(-JITTER,JITTER),rng.uniform(-JITTER,JITTER)
                yield (((x+.5+a-b)*step)%PITCH-PITCH/2,((y+.5+a+b)*step)%PITCH-PITCH/2)


def _rank(locations,rng):
    # Independent, nested density masks. A permutation, rather than repeated
    # resampling, means plants stay put as a patch gains or loses individual roots.
    # Stratify prefixes by quadrant to avoid obvious holes when a sparse tile repeats.
    bins=[[] for _ in range(4)]
    for loc in locations:
        x,z=loc
        bins[int(x>0)+2*int(z>0)].append(loc)
    for group in bins:rng.shuffle(group)
    while any(bins):
        order=[i for i in range(4) if bins[i]]
        rng.shuffle(order)
        for i in order:yield bins[i].pop()


def placements(key,d,raw_height_m):
    if not .1<raw_height_m<2.:
        raise ValueError("Unexpected source height")
    tall=SCANS[key][2]
    norm=(.35,.65,1.12) if tall else (.30,.75,1.08)
    result=[]
    for layer,count in zip(LAYERS,counts(d)):
        rng=stream(key,layer)
        pitch,scale_bounds,meadow,pasture=BANDS[layer]
        target,boost=pasture if tall else meadow
        norm_y=min(norm[2],max(norm[1],target/max(raw_height_m,norm[0])))
        candidates=list(_cells(layer,rng))
        ranked=list(_rank(candidates,rng))
        assert len(ranked)==round((PITCH/pitch)**2)
        for x,z in ranked[:count]:
            size=rng.uniform(*scale_bounds)
            result.append(dict(layer=layer,anchor_m=[x,-SINK,z],yaw_rad=math.tau*rng.random(),
                               lateral=size*boost,upright=size*norm_y))
    assert len(result)==COUNTS[d-1]
    return result


def plan():
    return dict(pitch_m=PITCH,source_pitch_m=[BANDS[i][0] for i in LAYERS],sink_m=SINK,
                jitter=JITTER,layers=list(LAYERS),roots_by_level=list(COUNTS),
                roots_by_layer=[list(counts(d)) for d in range(1,9)],
                nominal_roots_m2=sum(BANDS[i][0]**-2 for i in LAYERS),
                actual_roots_m2=COUNTS[-1]/PITCH**2)

