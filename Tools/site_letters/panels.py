"""Fixed artwork for three perennial alley signs. All units in metres.

Each placement is referenced to the front of its existing metalwork.
The projection direction follows the builder's local coordinate system.
"""
from __future__ import annotations

from . import outline, relief


def panel(title, center, width, height, face, style):
    """Closed enamel inlays, 1 mm purchase in the plate, 6 mm proud."""
    forward = {"+X":(1,0), "-X":(-1,0), "-Y":(0,-1), "+Y":(0,1)}[face]
    dx,dy = forward
    xc,yc,zc = center
    letters,triangles = outline(title,width,height,style)
    cast,shell = relief(letters,triangles,-.001,.006)
    return [(xc - dy*x + dx*d, yc + dx*x + dy*d, zc+y) for x,y,d in cast],shell


def _loose(sheet):
    for (slot,_),faces in sheet.faces.items():
        yield sheet.materials[slot][0],[p for tri in faces for p in tri],[(i,i+1,i+2) for i in range(0,3*len(faces),3)]


def _quiet():
    """The city's drawn marks. Blender's kit scripts load this package from inside Tools, without the repository root."""
    if (__package__ or "").startswith("Tools."):
        from ..sites.city_gen_v2 import quiet_signs as quiet
    else:
        from pathlib import Path
        import sys
        root = str(Path(__file__).resolve().parents[2])
        if root not in sys.path:
            sys.path.append(root)
        from Tools.sites.city_gen_v2 import quiet_signs as quiet
    return quiet


def _marks(cells, ink):
    """One line mark in each cell of the blade, on both of its faces."""
    quiet = _quiet()
    for (key,h),slot in zip(cells,ink):
        sheet=quiet.Loose(slot,gap=.006)
        for side in (-1,1):
            f=quiet.Face(sheet,lambda u,v:(side*.116,-.2+side*u,h+v))
            f.back=-.007
            for path,d in quiet.mark(key):
                f.strip([(.35*a,.35*b) for a,b in path],.35*d,.0,0)
        yield from _loose(sheet)


def alley_signs(name):
    """Yield (material, vertices, shell) on the original hardpoints."""
    if name == "mku_vertical_neon_blade_sign_3m":
        # Lamp, bowl and star: a bed, a meal and an open door at night.
        yield from _marks((("lamp",2.42),("broth",1.74),("star",1.06)),
                          ("mku_neon_amber","mku_neon_cyan","mku_neon_amber"))
    elif name == "mku_flicker_noodle_sign_2m":
        # The bowl on the left of the board already is the trade mark.
        quiet = _quiet()
        sheet=quiet.Loose("mku_neon_amber","mku_neon_cyan",gap=.006)
        for title,h,w,slot in (("NOODLE LANE",1.0,.708,0),):
            quiet.draw(sheet,lambda u,v:(.44+u,-.183,h+v),title,w,.26,slot,full=True,mark=None,look="ink")
        line=quiet.Face(sheet,lambda u,v:(.44+u,-.183,.81+v))
        line.back=-.007
        line.rule(-.33,.33,.0,.0085,-.003,1)
        yield from _loose(sheet)
    elif name == "mkf_neon_blade_sign_unit":
        for sx,f in ((-.10,"-X"),(.10,"+X")):
            yield "mk_emissive_cyan", *panel("SUN",(sx,-.16,1.42),1.153,.41,f,"copper")
            yield "mkf_brass_copper", *panel("HOUSE",(sx,-.16,.778),1.21,.364,f,"copper")
    else:
        raise ValueError(f"Unrecognised shop sign {name}")


def applied_letters(builder, name):
    """Attach the inlay to the existing raw mesh without any UV cards."""
    from mathutils import Vector
    bm = builder._bm("raw")
    for material,points,faces in alley_signs(name):
        vertices = [bm.verts.new(builder.xform @ Vector(p)) for p in points]
        builder._tag([bm.faces.new([vertices[i] for i in face]) for face in faces],material)
