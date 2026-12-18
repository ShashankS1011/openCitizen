"""Station entrances and shuttle instruments. Axes follow the departure survey."""

from __future__ import annotations

import math

from .casting import Foundry, rim
from .stations import ribbon


def flank(signs, kiosk):
    """Which side of a transfer hall? The two columns lean over the kiosks.
    The six freestanding kiosks at the pier have no column on either side.
    """
    if kiosk["name"]!="CROWN QUAY":
        return 0
    angle=math.radians(kiosk["yaw_deg"])
    c,s=math.cos(angle),math.sin(angle)
    for board in signs:
        if board["mount"]!="tram" or board["yaw_deg"]!=kiosk["yaw_deg"]:
            continue
        dx,dy,dz=(a-b for a,b in zip(kiosk["base"],board["base"]))
        if math.hypot(dy*c-dx*s+.19,dz)<.002:
            distance=dx*c+dy*s
            if abs(distance+1.64)<.002:
                return -1
            if abs(distance-20.44)<.002:
                return 1
    raise ValueError("Shuttle column moved")


def shuttle(p: Foundry, item, side: int):
    """A narrow cantilever over the ticket machine with an inlaid route seal."""
    x=side*.328
    z=2.633
    # The illuminated hoop on the booth reaches 2.308 m at its tallest.
    # Preserve that opening across the top of the roof. The feet start
    # inside the lower titanium moulding rather than on the hoop.
    for s in (-1.,1.):
        u=.456*s+.153*side
        v=x+.368*s
        p.bar((u,2.041),(v,2.404),.083,.113,.231,p.dark)
        p.bar((u,2.066),(v,2.411),.039,.098,.141,p.brass)
        p.plate(u,2.104,.170,.073,p.nickel,.077,.264,.015)
    ribbon(p,x,z,1.409,.573)
    p.text(item["name"],x,z+.061,1.012,.101,p.blue,-.035)
    p.text(item["service"].split(None,1)[1],x,z-.09,.644,.066,p.porcelain,-.035)
    for s in (-1.,1.):
        p.line((x+s*.385,z-.09),(x+s*.487,z-.09),.006,p.brass,-.036)

    # At the booth itself the number is the only repeated information.
    # Keep the two screens below this short brass surround unobscured.
    a=side*.104
    p.coin(a,1.822,0.,[(.104,.159,p.dark),(.114,-.057,p.nickel),(.114,-.081,p.brass),
                          (.097,-.081,p.brass),(.094,-.070,p.dark)],p.slate)
    p.text(item["service"][:2],a,1.823,.118,.072,p.orange,-.078)
    for s in (-1.,1.):
        p.line((a+s*.048,1.77),(a+s*.057,1.782),.003,p.brass,-.079)
        p.bar((a+s*.087,1.822),(a+s*.254,1.822),.024,-.022,.144,p.brass)


def sunburst(p,x,z,code):
    """The coast insignia, engraved on the brow facing the square."""
    for s in (-1.,1.):
        for n in range(3):
            a=x+s*(.508+.118*n)
            b=x+s*(1.462+.361*n)
            h=.082*n
            p.line((a,z+h),(b,z+.14+h*.47),.013,p.brass,-.275)
            p.line((a,z-h),(b,z-.14-h*.47),.013,p.brass,-.275)
        p.arc(x,z,.393,.028,-70 if s>0 else 110,70 if s>0 else 250,-.282,p.brass,18)
    # Tidal line and star vary by station, derived from the physical code.
    p.arc(x,z,.276,.031,12.,168.,-.289,p.orange,24)
    p.arc(x,z,.215,.013,18.,162.,-.29,p.brass,21)
    p.coin(x,z+.046,-.277,[(.138,.024,p.brass),(.128,-.026,p.brass),(.11,-.028,p.orange)],p.orange)
    for i in range(3):
        h=z-.073-i*.061
        for s in (-1.,1.):
            p.line((x,h),(x+s*.238,h-.065+.026*(i%2)),.012,p.blue,-.325)
    a=math.radians(94.+int(code)*9.)
    p.coin(x+math.cos(a)*.335,z+math.sin(a)*.335,-.291,[(.029,.042,p.brass),(.026,-.007,p.blue)],p.blue,n=10)


def portal(p: Foundry,item):
    # Seat the crest directly over the blank enamel on the station's
    # existing brow. Its 5.2 x 0.82 m front panel is 22.5 cm proud.
    p.cast([(rim(0.,4.86,5.568,1.008,.157),-.131,p.nickel),
            (rim(0.,4.86,5.497,.996,.153),-.251,p.brass),
            (rim(0.,4.86,5.436,.934,.133),-.251,p.brass),
            (rim(0.,4.86,5.411,.915,.127),-.242,p.dark)],p.slate)
    # Roll the square corners into two feathered returns along the
    # canopy. Each stud and strap has an anchor on the existing lintel.
    for s in (-1.,1.):
        for j in range(3):
            a=(2.36*s,5.265-.162*j)
            b=((4.812-.606*j)*s,4.491)
            p.bar(a,b,.238,-.157,.147,p.dark)
            p.bar(a,b,.134,-.177,-.126,p.nickel)
            p.bar(a,b,.038,-.192,-.156,p.brass if j else p.blue)
        for j in range(4):
            v=2.232+j*.114
            p.bar((s*(v-.127),4.507),(s*(v+.106),5.195),.039,-.284,-.16,p.brass if j==2 else p.nickel)
        p.arc(0.,4.86,.483,.031,136 if s<0 else -44,224 if s<0 else 44,-.299,p.brass)
    p.coin(0.,4.86,-.281,[(.476,.074,p.dark),(.527,.039,p.dark),
                            (.527,.023,p.brass),(.511,.023,p.brass),(.491,.04,p.dark)],p.slate,n=48)
    sunburst(p,0.,4.86,item["code"])
    # Catenary hangers anchored into the 4.35 m canopy. The opening
    # below the letters is 3.397 m clear even at the centre.
    for s in (-1.,1.):
        for j in range(3):
            x=s*(3.28+j*.194)
            p.bar((x,4.486),(x-s*.139,3.878),.063,.007,.217,p.brass if j==1 else p.steel)
        p.plate(3.48*s,4.316,.674,.103,p.dark,-.016,.234,.042)
        p.plate(3.48*s,4.302,.533,.025,p.orange,-.024,-.01,.01)
    level=3.824
    ribbon(p,0.,level,8.12,.854)
    p.text(item["name"],.411,level,5.994,.342,p.porcelain,-.036)
    p.coin(-3.402,level,-.044,[(.326,.068,p.dark),(.326,-.007,p.brass),
                                (.302,-.012,p.brass),(.283,-.003,p.dark)],p.dark,n=40)
    p.text(item["code"],-3.402,level,.423,.227,p.blue,-.061)
    for j in range(3):
        p.arc(-3.402,level,.208+.022*j,.009,234.,306.,-.059,p.brass,11)
    for s in (-1.,1.):
        p.line((-2.873,level+s*.056),(-2.873,level+s*.226),.01,p.brass,-.038)
    p.face([(-2.918,level),(-2.873,level-.051),(-2.828,level),(-2.873,level+.051)],p.orange,-.043)
