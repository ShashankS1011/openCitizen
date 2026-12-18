"""Service furniture and pressure-room casings in station metre coordinates."""
from __future__ import annotations

import json
import math
import struct

import numpy as np

from .deck_survey import BASE, mesh
from . import practicals


# The registry exposes three seats and one kitchen station by leaf name.
# Preserve those four anchors, the pivot and height.
NOODLE = "mku_noodle_bar_counter_4m"
FINISH = {
    "mk_armor_hull":"armour","mk_gunmetal":"tire","mk_chrome":"silver",
    "mk_interior_wall":"wall","mk_accent_red":"red","mk_signage_plate":"black",
    "mku_corrugated_rust":"oxide","mku_grimy_concrete":"stone","mku_aged_brass":"brass",
    "mku_tarp_teal":"blue","mku_reclaimed_wood":"woodgrain","mku_dirty_glass":"steel",
    "mku_neon_magenta_red":"amber","mku_neon_amber":"warm",
}


def noodle_bar(p):
    """Hang the menu above the boiler so the cook can address the customer."""
    name = "micro_kit_underworld_grunge"
    folder = BASE/name
    spec = next(q for q in json.loads((folder/(name+"_manifest.json")).read_text())
                ["parts"] if q["id"]==NOODLE)
    path = folder/spec["glb"]
    with path.open("rb") as f:
        f.seek(12)
        size,kind = struct.unpack("<II",f.read(8))
        if kind!=0x4E4F534A:
            raise ValueError("Expected a GLB JSON chunk")
        doc = json.loads(f.read(size))
    tris = mesh(path)
    # The sign is a pair of welded islands in the original export. Move
    # both intact, including their bevels, away from the cook's face.
    mask = ((tris.min(axis=1)>(.315,.80,1.32))&(tris.max(axis=1)<(1.52,.91,1.92))).all(axis=1)
    # Omit only the unregistered fourth stool at +1.35m. It blocked a
    # standing customer from getting within speaking distance of the cook.
    stool=((tris.min(axis=1)>(1.156,-.971,.053))&(tris.max(axis=1)<(1.544,-.582,.781))).all(axis=1)
    lamps=((tris.min(axis=1)>(-1.28,-.75,1.98))&(tris.max(axis=1)<(1.28,-.485,2.38))).all(axis=1)
    valance=((tris.min(axis=1)>(-1.78,-.452,1.934))&(tris.max(axis=1)<(1.78,-.425,2.38))).all(axis=1)
    omit=lamps|valance|stool
    if len(tris)!=9126 or mask.sum()!=222 or stool.sum()!=752 or omit.sum()!=2688:
        raise ValueError("Re-measure menu and seating after MkU source update")
    index=0
    for material,part in zip(spec["materials"],doc["meshes"][0]["primitives"]):
        n=doc["accessors"][part["indices"]]["count"]//3
        target=slice(index,index+n)
        batch=tris[target].copy()
        batch[mask[target],:,0]-=1.986
        kept=batch[~omit[target]]
        if len(kept):
            p.mesh.faces[getattr(p,FINISH[material]),True].extend(kept)
        index+=n
    if index!=len(tris):
        raise ValueError("Inconsistent primitive list")
    practicals.ramen(p)
    for side in (-1.,1.):
        x=-1.066+side*.449
        p.drum(x,.859,2.151,.012,.012,.588,p.steel,8)
        p.drum(x,.859,1.909,.036,.036,.042,p.brass,10)
        p.drum(x,.859,2.413,.046,.046,.038,p.tire,10)
    p.text("HAND PULLED",-1.066,.826,1.76,.935,.098,p.white)
    p.box(-1.066,.83,1.666,.922,.012,.009,p.brass)
    p.text("GINGER SOBA",-1.066,.823,1.589,.842,.071,p.warm)
    p.text("ROAST MISO",-1.066,.822,1.478,.842,.072,p.warm)
    # Thumb pots and chopstick racks on the clean end of the worktop.
    for j in (-1.,1.):
        x=j*1.597
        p.drum(x,.131,1.088,.055,.055,.138,p.tire,14)
        p.ring(x,.131,1.153,.056,.056,.008,.015,p.brass,14)
        for i in range(9):
            a=i*2.4
            s,c=math.sin(a),math.cos(a)
            z=1.265+.013*(i%4)
            p.beam((x+.016*c,.131+.016*s,1.108),(x+.054*c,.131+.056*s,z),.008,p.timber,n=6)
            p.beam((x+.049*c,.131+.05*s,z-.019),(x+.055*c,.131+.057*s,z),.009,p.red,n=6)


def reception(p):
    """A curved brass pass desk on the Sky Club mezzanine."""
    p.taper(0.,0.,0.,1.679,.643,.116,[(.0,.019),(.066,.0),(.109,.036)],p.brass,True,4)
    p.box(0.,0.,.563,1.549,.562,.943,p.wood,True,cut=.115,segments=5)
    p.rim(.0,.0,.124,1.571,.594,.015,.129,.048,p.bronze,3)
    p.rim(.0,.0,.971,1.571,.594,.015,.129,.052,p.brass,3)
    p.rim(.0,.0,.932,1.564,.581,.008,.124,.021,p.warm,3)
    for i in range(-11,12):
        p.box(i*.054,-.281,.566,.03,.053,.755,p.timber,cut=.009)
    p.taper(0.,.0,1.015,1.784,.718,.166,[(0.,.018),(.021,.0),(.079,.004),(.091,.017)],p.stone,True,5)
    p.elevation().box(.0,.568,.319,1.187,.444,.041,p.black,cut=.057,segments=3)
    p.elevation().rim(.0,.568,.341,1.144,.401,.011,.046,.007,p.brass)
    p.text("SKY  CLUB",0.,-.351,.613,.94,.102,p.white)
    p.text("DAY PASSES",.0,-.351,.471,.641,.057,p.warm)
    # Pass lightbox. The ceiling is the original arched V4 shell, with
    # the bottom edge of the box clear of a standing passenger's view.
    for side in (-1.,1.):
        x=side*.603
        p.beam((x,.0,2.729),(x,.0,4.907),.049,p.steel,n=8)
        p.drum(x,.0,2.794,.082,.082,.086,p.bronze,16)
    p.elevation().box(.0,2.529,.0,2.04,.551,.23,p.bronze,cut=.078,segments=3)
    for q in (p,p.moved(yaw=180.)):
        q.elevation().box(.0,2.529,.121,1.965,.48,.047,p.black,cut=.059,segments=3)
        q.text("SKY  CLUB",.0,-.148,2.589,1.689,.173,p.warm)
        q.text("GUEST SERVICES",.0,-.148,2.384,1.417,.084,p.white)
    p.box(.0,.0,2.246,1.68,.151,.041,p.white,cut=.052)
    # Recessed counter tap, key fobs and a tilted ledger on a sprung arm.
    x,y=.524,-.113
    p.box(x,y,1.12,.221,.226,.029,p.black,cut=.042,segments=3)
    p.ring(x,y,1.136,.072,.072,.01,.006,p.cyan,24)
    p.drum(x,y,1.137,.039,.039,.005,p.slate,16)
    for j in range(5):
        q=p.moved(.23,.186,1.106+j*.006,j*4.)
        q.box(.0,.0,.003,.099,.058,.006,p.hull,cut=.007)
        q.box(.018,.0,.006,.016,.054,.002,p.bronze)
    p.drum(-.556,.03,1.12,.118,.114,.027,p.slate,20)
    p.beam((-.556,.03,1.128),(-.569,.053,1.276),.051,p.steel,n=10)
    q=p.moved(-.597,.052,1.331,-18.)
    q.elevation().box(0.,0.,0.,.367,.245,.032,p.graphite,cut=.02)
    q.elevation().box(0.,0.,-.017,.335,.216,.009,p.black,cut=.012)
    q.box(0.,-.018,.016,.131,.008,.018,p.amber)
    for i in range(5):
        q.box(.0,.022,.071-i*.025,.216 if i==0 else .16,.007,.007,p.cyan if i==0 else p.steel)


def workshop(p):
    """Exposed coolant regulator, a service case and an open hinged panel.

    The slotted bezel faces -Y. The circular access hatch below the valve
    leaves a clear kneeling area in front of the hinge.
    """
    p.taper(.0,.0,.0,1.157,.548,.104,[(0.,.02),(.069,.0),(.096,.029)],p.slate,True)
    p.box(.0,.0,.463,1.042,.392,.769,p.graphite,True,cut=.049,segments=2)
    p.box(.0,.0,.841,1.113,.487,.057,p.orange,True,cut=.067)
    p.box(.0,-.197,.474,.934,.039,.635,p.black)
    p.elevation().rim(.0,.474,.206,.977,.675,.029,.023,.049,p.steel)
    # Raised shutter with hand latch and a row of fins.
    p.box(.0,.196,.941,.971,.052,.331,p.slate,True)
    p.box(.0,.16,1.052,.442,.035,.041,p.brass,cut=.009)
    for j in range(6):
        p.box(.0,.155,.913+j*.018,.735,.047,.008,p.tire)
    for x in (-.468,.468):
        p.drum(x,.182,.866,.063,.063,.046,p.graphite,12)
        p.beam((x,-.218,.827),(x,.127,1.087),.025,p.steel,n=8)
    # Gimbal ring and captive bolts. The gauge sits at the eye level of a
    # kneeling operator.
    q=p.elevation(-.184,-.204,.483)
    q.drum(0.,.0,.031,.209,.209,.055,p.tire,32)
    q.ring(0.,.0,.065,.206,.206,.036,.024,p.steel,32)
    q.ring(0.,.0,.079,.17,.17,.014,.013,p.cyan,32)
    for i in range(8):
        a=i*math.pi*.25
        u,v=.19*math.cos(a),.19*math.sin(a)
        q.drum(u,v,.081,.012,.012,.018,p.tire,6)
        q.beam((.0,.0,.104),(.125*math.cos(a),.125*math.sin(a),.095),.019,p.brass,n=8)
    q.ring(.0,.0,.104,.137,.137,.023,.027,p.red,24)
    q.drum(.0,.0,.099,.037,.037,.048,p.orange,12)
    p.elevation().box(.236,.628,.242,.346,.161,.047,p.steel,cut=.021)
    p.elevation().box(.236,.628,.268,.314,.135,.022,p.black,cut=.013)
    p.text("FLOW  72",.236,-.284,.652,.258,.036,p.white)
    for j in range(10):
        p.box(.118+j*.027,-.282,.591,.023,.008,.019,p.amber if j<7 else p.graphite)
    for i in range(4):
        x=.11+i*.081
        p.drum(x,-.252,.376,.026,.026,.235,p.brass if i%2 else p.steel,10)
        for z in (.264,.488):
            p.drum(x,-.253,z,.039,.039,.041,p.orange if i==1 else p.tire,10)
        p.drum(x,-.253,.434,.028,.028,.036,p.silver,10)
    p.elevation().box(-.108,.938,.262,.234,.117,.031,p.tire,cut=.018)
    p.text("07",-.108,-.283,.935,.136,.061,p.warm)
    p.box(-.107,-.021,.947,.02,.409,.017,p.steel)
    # Heavy rolling supply line and the coupling clipped into the floor.
    for i in range(2):
        x=.457+i*.092
        pts=[(x-.104,.159,.137),(x+.104,.188,.191),(x+.195,.198,.12),(x+.239,.171,.04)]
        for a,b in zip(pts,pts[1:]):
            p.beam(a,b,.053,p.tire,n=8)
        p.drum(x+.239,.171,.025,.043,.043,.054,p.orange,10)


def insulation(p):
    """Nanite sheathing over exposed, unshadowed legacy pressure rooms.

    The open front and the original floor, roof and doorway stay exactly
    where the V6 visitor expects them. A service plenum fits under the
    legacy deck, including the deeper communications room.
    """
    p.box(0.,.0,-.639,12.412,8.207,.36,p.graphite,True,cut=.139)
    p.box(0.,.0,4.171,12.411,8.207,.303,p.slate,True,cut=.139)
    p.box(0.,4.137,1.78,12.262,.243,4.615,p.slate,True,cut=.091)
    for side in (-1.,1.):
        p.box(side*6.121,.0,1.787,.211,8.146,4.598,p.graphite,True)
    for i in range(-2,3):
        x=i*2.391
        p.box(x,4.292,1.914,2.341,.117,4.081,p.armour,cut=.041)
        p.box(x,.0,4.423,2.327,7.742,.232,p.hull if i else p.oxide,cut=.142)
        for j in range(6):
            y=(j-2.5)*1.201
            p.box(x,y,-.879,2.214,1.15,.153,p.slate,cut=.114)
            p.box(x,y,-.976,1.318,.896,.087,p.trim,cut=.068)
        p.box(x,4.351,3.61,1.942,.066,.142,p.trim)
        if i%2:
            p.box(x,4.383,3.611,1.751,.016,.068,p.white)
        for j in range(7):
            p.box(x,4.398,.611+j*.239,1.885,.103,.156,p.trim,cut=.05)
    for side in (-1.,1.):
        for j in range(2):
            y=side*(3.093+j*.446)
            p.beam((-6.11,y,-.985),(6.11,y,-.985),.242,p.bronze if j else p.tire,n=12)
            for i in range(-3,4):
                p.beam((i*1.888-.054,y,-.985),(i*1.888+.054,y,-.985),.321,p.graphite,n=12)
        p.box(.0,side*4.064,4.376,11.973,.111,.114,p.graphite)

