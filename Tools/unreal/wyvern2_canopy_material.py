"""The coat on the second Wyvern's canopy: the first ship's (wyvern_canopy_material.py), measured to the one blown pane she has.

The first was cut to three flat panes: its frame, its bonded joins and its copper contacts would lie across the middle of the new
glass, as two thin lines over the landscape.
"""
from __future__ import annotations

import re

import wyvern_canopy_material as first

NAME = "M_Wyvern2Canopy"


def canopy():
    code = first.CANOPY

    def change(start, end, new):
        nonlocal code
        if code.count(start) != 1 or end not in code[code.index(start):]:
            raise ValueError(f"The first canopy's code has changed at: {start[:50]}")
        a = code.index(start)
        code = code[:a]+new+code[code.index(end, a):]
    change("float front = step(6.42,p.x);", "// The two front blanks", "float front = 1.;\nfloat shell = 1.;\n")
    # The pane ends at two hoops (x) and on the sill, whose height falls towards the bow.
    change("float sl = abs(p.y);", "float2 slope", """float aft = p.x-5.32;
float sill = 1.099-.0555*aft-.0145*aft*aft;
float frame = max(0.,min(min(p.x-5.345,8.915-p.x),p.z-sill));
float edge = frame;
""")
    change("// The 16 mm centre laminate", "float day = Sky.z;", "")
    change("    // A narrow pair of copper contacts", "    float3 colour = lerp(", "")
    change("    float3 bus = ", "    glass = coat/", "")
    # What the pane mirrors is on a skin of its own now (ship_shell_material.py). Left here: rain, frost, the shade and the dark rim.
    change("    alpha = .061+.075*facing", "    alpha = lerp(alpha,.86", "    alpha = .014;\n")
    for name in ("width", "rail", "sl", "bus", "gap"):
        if re.search(rf"\b{name}\b", code):
            raise ValueError(f"{name} is still used in the canopy's code")
    return code


def build(folder):
    """The same graph under a name of its own."""
    import build_content as tools
    asset, code = tools.material_asset, first.CANOPY
    tools.material_asset = lambda where, name, **kw: asset(where, NAME, **kw)
    first.CANOPY = canopy()
    try:
        first.build(folder)
    finally:
        tools.material_asset, first.CANOPY = asset, code


if __name__ == "__main__":
    print(canopy())
