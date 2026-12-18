"""Pin gameplay routes to the measured city paths. Internal tests check drift."""
from . import layout,plan as a,routes

OUTPUT=a.ROOT/"Source/SpaceGame/Private/SpaceArcadeAddresses.h"


def header():
    def point(x,y,z):
        return "{"+",".join(str(t) for t in (x,y,z))+"}"
    def block(name,source):
        yield "\tinline constexpr Point "+name+"[]={"
        seq=list(source)
        for k in range(0,len(seq),3):
            yield "\t\t"+",".join(point(*t) for t in seq[k:k+3])+","
        yield "\t};"
    yield "#pragma once"
    yield ""
    yield "// Generated with python3 -m Tools.sites.city_gen_v2.arcades.checkpoints"
    yield "// Coordinates in Meridian site metres, including all kerbs and tread groups."
    yield "namespace ArcadeRoute"
    yield "{"
    yield "\tstruct Point { double X,Y,Z; };"
    yield "\tinline Point operator+(Point A,Point B) { return {A.X+B.X,A.Y+B.Y,A.Z+B.Z}; }"
    for name,trail in routes.PUBLIC.items():
        yield from block(name.title(),trail)
    for plot in a.PILOTS[1:]:
        yield from block("Gate"+str(plot),reversed(layout.connections()[plot]))
    yield "}"


def contents():
    return "\n".join(header())+"\n"


if __name__=="__main__":
    OUTPUT.write_text(contents())

