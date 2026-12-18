"""The Wyvern's instrument engravings and matching monochrome display ink.

A glyph is a set of tool paths in a 100-unit em, positive Y down. Coordinates
are centre-line points, with optional corner setback. Following both edges of
a bend as a single stroke keeps the counters open on the globe. These are
original drawings. The UI reuses the drawings without loading a system font.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np


# The digits are tabular for a stable readout. Additional cells 48..55 are
# pictograms in ESpaceMfdPage order. Leave open space around each cell for
# filtering in the flight displays.
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-+/%"
PICTOGRAMS = "⚡♢◎♨△⌖⋊➤"
PITCH = 64
PER_ROW = 8
SHEET_NAME = "T_WyvernInk.png"
THICKNESS = 14.
WIDE = 80.
CAP = 100.
OFFSET = (12.,12.)
FIELD = (104.,124.)
PATHS = {
    "0": [[(7,50),(7,7,19),(73,7,19),(73,93,19),(7,93,19),(7,50)]],
    "1": [[(12,29),(45,7,1),(50,7),(50,100)]],
    "2": [[(7,28),(7,7,18),(73,7,18),(73,40,8),(7,71,9),(7,93),(80,93)]],
    "3": [[(2,7),(71,7,18),(71,49,17),(29,49)],[(30,49),(73,49,17),(73,93,17),(2,93)]],
    "4": [[(56,4),(7,64,2),(7,69),(80,69)],[(59,31),(59,100)]],
    "5": [[(78,7),(9,7),(9,46),(73,46,19),(73,93,18),(1,93)]],
    "6": [[(71,7),(7,7,29),(7,93,18),(73,93,18),(73,45,18),(7,45)]],
    "7": [[(0,7),(72,7),(72,15,2),(28,97)]],
    "8": [[(40,49),(9,49,16),(9,7,17),(71,7,17),(71,49,16),(40,49)],
          [(40,49),(7,49,18),(7,93,18),(73,93,18),(73,49,18),(40,49)]],
    "9": [[(9,93),(73,93,29),(73,7,18),(7,7,18),(7,55,18),(73,55)]],
    "A": [[(6,98),(37,7),(43,7),(74,98)],[(17,68),(63,68)]],
    "B": [[(7,50),(7,7),(69,7,18),(69,49,16),(7,49)],[(7,49),(73,49,18),(73,93,18),(7,93),(7,49)]],
    "C": [[(78,7),(7,7,25),(7,93,25),(78,93)]],
    "D": [[(7,50),(7,7),(73,7,27),(73,93,27),(7,93),(7,50)]],
    "E": [[(78,7),(7,7),(7,93),(78,93)],[(7,49),(68,49)]],
    "F": [[(78,7),(7,7),(7,100)],[(7,53),(68,53)]],
    "G": [[(76,7),(7,7,24),(7,93,24),(73,93,7),(73,53),(43,53)]],
    "H": [[(7,0),(7,100)],[(73,0),(73,100)],[(7,49),(73,49)]],
    "I": [[(40,0),(40,100)]],
    "J": [[(2,93),(61,93,23),(61,0)]],
    "K": [[(7,0),(7,100)],[(76,5),(9,58)],[(32,40),(76,96)]],
    "L": [[(7,0),(7,93),(78,93)]],
    "M": [[(7,100),(7,7),(11,7),(40,63),(69,7),(73,7),(73,100)]],
    "N": [[(7,100),(7,7),(11,7),(69,93),(73,93),(73,0)]],
    "O": [[(7,50),(7,7,25),(73,7,25),(73,93,25),(7,93,25),(7,50)]],
    "P": [[(7,100),(7,7),(73,7,21),(73,56,21),(7,56)]],
    "Q": [[(7,48),(7,7,24),(70,7,24),(70,90,24),(7,90,24),(7,48)],[(44,64),(75,96)]],
    "R": [[(7,100),(7,7),(73,7,19),(73,53,19),(7,53)],[(39,53),(75,96)]],
    "S": [[(78,7),(7,7,17),(7,49,17),(73,49,17),(73,93,17),(2,93)]],
    "T": [[(0,7),(80,7)],[(40,7),(40,100)]],
    "U": [[(7,0),(7,93,23),(73,93,23),(73,0)]],
    "V": [[(6,2),(37,93),(43,93),(74,2)]],
    "W": [[(6,0),(13,93),(17,93),(40,42),(63,93),(67,93),(74,0)]],
    "X": [[(6,4),(74,96)],[(6,96),(74,4)]],
    "Y": [[(6,3),(40,54),(74,3)],[(40,54),(40,100)]],
    "Z": [[(2,7),(72,7),(72,14),(8,86),(8,93),(78,93)]],
    ".": [[(40,85),(40,100)]],
    "-": [[(9,51),(71,51)]],
    "+": [[(7,51),(73,51)],[(40,17),(40,85)]],
    "/": [[(65,0),(15,100)]],
    "%": [[(75,3),(5,97)],[(15,8),(28,8,8),(28,34,8),(5,34,8),(5,8,8),(15,8)],
          [(61,66),(75,66,8),(75,92,8),(52,92,8),(52,66,8),(61,66)]],
    # Page index. Each symbol has a distinct silhouette at 18 screen pixels.
    "⚡": [[(56,4),(14,54),(66,46),(24,96)]],
    "♢": [[(40,94),(6,66,13),(6,18),(40,6),(74,18),(74,66,13),(40,94)],[(40,33),(40,66)]],
    "◎": [[(7,30),(7,14),(24,14)],[(56,14),(73,14),(73,30)],[(73,70),(73,86),(56,86)],
          [(24,86),(7,86),(7,70)],[(39,37),(39,63)],[(26,50),(52,50)]],
    "♨": [[(x,91),(x+9,60,7),(x-5,39,7),(x+4,8)] for x in (9,36,63)],
    "△": [[(40,13),(74,80),(40,63),(6,80),(40,13)],[(28,91),(52,91)]],
    "⌖": [[(8,50),(8,14,27),(72,14,27),(72,86,27),(8,86,27),(8,50)],[(40,0),(40,37)],
          [(40,65),(40,100)],[(0,50),(24,50)],[(56,50),(80,50)]],
    "⋊": [[(4,10),(4,90)],[(28,29),(28,71)],[(52,2),(52,98)],[(76,35),(76,65)]],
    "➤": [[(10,86),(66,12),(48,89),(35,68),(10,86)]],
}


def _offsets(anchors, detail):
    """Tangent points of the cutter at square and curved corners."""
    coords = np.array([a[:2] for a in anchors], dtype=float)
    points = [coords[0]]
    for i in range(1, len(coords)-1):
        p = coords[i]
        if len(anchors[i]) == 2:
            points.append(p)
            continue
        start, end = coords[i-1] - p, coords[i+1] - p
        setback = anchors[i][2]
        a = p + start*min(.99, setback/np.linalg.norm(start))
        b = p + end*min(.99, setback/np.linalg.norm(end))
        # Quadratic corner with a little more radius on the broad shoulders.
        for t in np.linspace(0.,1.,detail+1):
            points.append(a*(1.-t)**2 + 2.*t*(1.-t)*p + b*t*t)
    points.append(coords[-1])
    return np.asarray(points)


def cuts(ch, weight=THICKNESS, detail=3):
    """A list of cut faces in cap-height space. Tangents are shared.

    Tiny overlaps between the crossbars are intentional. On the screen
    they give full coverage and on the metalwork both use the same enamel.
    """
    for run in PATHS[ch]:
        path = _offsets(run,detail)
        v = np.diff(path,axis=0)
        v /= np.linalg.norm(v,axis=1)[:,None]
        perp = np.stack([-v[:,1],v[:,0]],axis=-1)
        prior = np.concatenate([perp[:1],perp])
        following = np.concatenate([perp,perp[-1:]])
        join = prior + following
        denominator = np.maximum(np.sum(join*following,axis=1),.001)
        if np.array_equal(path[0],path[-1]):
            join[0]=join[-1]=perp[0]+perp[-1]
            denominator[0]=denominator[-1]=max(.001,float(np.dot(join[0],perp[0])))
        delta=join * (.5*weight/denominator[:,None])
        # Limit a very sharp corner to a short bevel. This is only used
        # by the very small page symbols on the screen.
        offset = np.linalg.norm(delta,axis=1)
        delta *= np.minimum(1.,weight*1.01/offset[:,None])
        left,right = path + delta, path - delta
        for j in range(1,len(path)):
            yield np.array([left[j-1],right[j-1],right[j],left[j]])


def width(ch):
    return {"I":.19,"M":.94,"W":1.01,"J":.64}.get(ch,.8)


def engrave(mesh, label, centre, right, up, height, paint, weight=THICKNESS, tracking=.19, detail=3):
    """Apply a legend centred on its baseline grid. Input units follow mesh."""
    cursor = -.5 * (sum(width(c) for c in label) + tracking*(len(label)-1))
    normal = np.cross(right,up)
    for c in label:
        advance=width(c)
        if c != " ":
            scale=1. if c=="I" else advance/.8
            for face in cuts(c,weight,detail):
                u=(face[:,0]-40.)*scale*.01 + cursor + .5*advance
                v=.5-face[:,1]*.01
                points=centre+height*(u[:,None]*right+v[:,None]*up)
                # A short segment at an acute junction, e.g. the apex
                # of A, can lie within its own cutter radius. Orient its
                # two halves independently just as for a curved face.
                for tri in ((0,1,2),(0,2,3)):
                    mesh.face(points[list(tri)],paint,normal)
        cursor += advance+tracking


def stamp(output):
    """Bake the same paths as white RGBA ink with unassociated coverage.

    Only the texture build needs Pillow. Import and mesh generation carry
    no dependency on it. Each independent cell is supersampled in isolation.
    """
    from PIL import Image, ImageDraw

    scale = 8
    image = Image.new("RGBA",(PITCH*PER_ROW,)*2,(255,255,255,0))
    size = PITCH*scale
    for slot,ch in enumerate(ALPHABET.ljust(48)+PICTOGRAMS):
        if ch==" ":
            continue
        cell=Image.new("L",(size,size))
        canvas=ImageDraw.Draw(cell)
        glyph=cuts(ch,12. if ch in PICTOGRAMS or ch=="%" else 15.,8)
        for face in glyph:
            pixel=(face+OFFSET)*size/FIELD
            canvas.polygon([tuple(xy) for xy in pixel],fill=255)
        sample=cell.resize((PITCH,PITCH),Image.Resampling.LANCZOS)
        image.paste((255,255,255,255),
                    ((slot%PER_ROW)*PITCH,(slot//PER_ROW)*PITCH,
                     (slot%PER_ROW+1)*PITCH,(slot//PER_ROW+1)*PITCH),sample)
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    image.save(output)
    return output


if __name__=="__main__":
    from build_wyvern_faceplate import OUTPUT
    print(stamp(OUTPUT/SHEET_NAME))
