"""Original adobe coping, a low plaster vault and exchangeable tops.

The curved dome, its metal cap, decorative ribs and inner lining were
built separately from the four perimeter walls, the corner pendentives
and the ends of the tie beams. Reuse the latter with their original UVs
and normals. The mount plane lies below every replacement, so the lower
edge stays in the building even when the original scale varies.
"""
from functools import lru_cache
from hashlib import sha256
import json
from math import pi
import numpy as np

from ..kharis_skyline.details import ring
from ..kharis_windows import shell
from ..kharis_windworks.clay import Kiln, point
from ..publish_plating import _Files

HOST = "fs_roof_dome_4m"
SOURCE = "58fdad024b5f68118d649d93d4eee4f892942670945141c56a04e641f0ba304a"
SEAT = .689


def _clip(data, count):
    name, fields, indices = data
    used, ids = np.unique(indices[:count*3], return_inverse=True)
    return name, {k:v[used] for k,v in fields.items()}, ids.reshape(-1).astype("<u4")


@lru_cache(None)
def original():
    data = (shell.SOURCE/(HOST+".glb")).read_bytes()
    if sha256(data).hexdigest() != SOURCE:
        raise ValueError("Resurvey the original roof and its coping")
    info = json.loads((shell.SOURCE/"shanty_components.json").read_text())["components"][HOST]
    materials = [shell.resolve_material_instance_path(s,"shanty_modular").rsplit("/",1)[-1]
                 for s in info["material_slots"]]
    pieces = list(shell._read(data, materials))
    bottom = _clip(pieces[0], 14592)
    timber = _clip(pieces[3], 144)
    if (bottom[0]!="MI_PBR_WarmPlaster" or timber[0]!="MI_PBR_WarmWood"
            or max(bottom[1]["POSITION"][:,1]) > .695):
        raise ValueError("Parapet sections changed")
    return [bottom, timber]


def ceiling(p, panel):
    """Continuous lime soffit, a compression ring and a shallow round boss."""
    # Section runs from the boss out to the spring. Counterclockwise
    # columns give inward, downward normals here. Close the central hole.
    arc = np.linspace(0., 1., 10)
    angle = np.linspace(0., 2.*pi, 33)
    r, t = np.meshgrid(angle, arc)
    # Lame interpolation carries the last course into all four walls.
    spring = 1.68/(np.cos(r)**8+np.sin(r)**8)**.125
    width = .28+1.386*t+(spring-1.666)*t**3.4
    q = point(width*np.cos(r), width*np.sin(r), .477-.368*t**2.45)
    p.skin(q, "chalk", wrap=True)
    p.disc((0.,0.,.489),.319,.082,"chalk",32,.014)
    ring(p,.455,.345,.031,panel,32,7)
    # Hidden cap covers all four corners. It slices through the existing
    # parapet only, below the old coping. Avoid coplanar floor faces.
    p.tile((0.,0.,.609),(3.28,3.28,.18),"lime",.185,.031,5)
    # Close the outside return where the shell is buried in the wall.
    top = q[-1].copy()
    top[:,2] = .586
    p.skin([q[-1],top],"chalk",wrap=True)


class Bay:
    """Origins for the roof equipment are on the weather side of the deck."""
    def __init__(self, name):
        self.name = "krf_roof_"+name
        self.draw = Kiln()
        self.solid = Kiln()
        self.p = self.draw.place((0.,0.,SEAT))
        self.c = self.solid.place((0.,0.,SEAT))

    def export(self, dest, trim="clay"):
        # Only the new volume above the common parapet needs a new seating
        # test. Save its actual triangle envelopes before fitting the base.
        files = _Files()
        key = self.name
        self.draw.export(key, files)
        self.solid.export(key+"_c", files)
        envelopes = [shell.read_triangles(files.data[k+".glb"]) for k in (key, key+"_c")]
        ceiling(self.draw, trim)
        self.solid.tile((0.,0.,.35),(4.,4.,.70),"lime",0.,0.,1)
        self.draw.export(key, files)
        self.solid.export(key+"_c", files)
        record = shell.assemble(dest, key, original(), files.data[key+".glb"], files.data[key+"_c.glb"])
        return record, np.concatenate(envelopes)

