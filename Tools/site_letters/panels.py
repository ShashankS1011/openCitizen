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


def alley_signs(name):
    """Yield (material, vertices, shell) on the original hardpoints."""
    if name == "mku_vertical_neon_blade_sign_3m":
        for sx,f in ((-.11,"-X"),(.11,"+X")):
            # A vertical wordmark reads on both faces from level or below.
            for glyph,h,ink in (("L",2.42,"mku_neon_amber"),("U",1.74,"mku_neon_cyan"),
                                ("X",1.06,"mku_neon_amber")):
                yield ink, *panel(glyph,(sx,-.2,h),.446,.405,f,"civic")
    elif name == "mku_flicker_noodle_sign_2m":
        yield "mku_neon_amber", *panel("NOODLE",(.44,-.177,1.045),.708,.139,"-Y","civic")
        yield "mku_neon_cyan", *panel("BAR",(.44,-.177,.855),.555,.144,"-Y","civic")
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
