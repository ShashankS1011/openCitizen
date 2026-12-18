"""Build the Harrier field receiver. Run with python3 Tools/assets/build_receiver.py.

The live page sits on the XY plane at Z=0. Dimensions in mm. The hand IK
targets two 30 mm grip centres, 305 mm apart. Keep the grip and display
origins in sync with SpaceReceiver.cpp when moving either of these parts.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Tools.assets.build_fieldware import Mesh, SURFACES, TARGET, X, Y, Z, pack, turn


def receiver():
    m = Mesh()
    # Powder coated cast case, sealed split line and replaceable front crystal
    for w, h, z, t, paint, cut in [
        (203,137,-25,16,"Gunmetal",16), (213,143,-19,9,"Seal",15),
        (215,145,-11,14,"Jade",15), (196,128,-6,6,"Enamel",11),
        (187,119,-3.2,5,"Ink",9), (177,108,-2.7,5,"Rubber",4),
        (172,104,-1.4,2,"Glass",1)]:
        m.box((0,0,z),(w,h,t),paint,cut,min(t*.4,3.2))
    for sign in (-1,1):
        x = 152.5*sign
        # Moulded rubber sleeves, metal collars and isolated corner bumpers
        m.pipe((x,-71,-14),(x,71,-14),13.8,"Gunmetal",32)
        m.pipe((x,-53,-14),(x,53,-14),15.,"Rubber",32)
        for y in range(-44,45,5):
            m.pipe((x,y,-14),(x,y+1.4,-14),15.45,"Seal",32)
        for s in (-1,1):
            m.pipe((x,49*s,-14),(x,56*s,-14),16.25,"Copper",32)
            m.box((sign*126,s*68,-15),(92,24,39),"Ink",10,4)
            m.box((sign*126,s*68,2.2),(85,20,6),"Jade",8,2.8)
            m.box((sign*159,s*68,3.5),(23,23,8),"Rubber",5,3)
            m.keeper(np.array((x-49*sign,68*s,5.2)),Z,3.5,"Steel",16)
            m.keeper(np.array((sign*159,68*s,7.5)),Z,2.7,"Gunmetal",16)
            m.keeper(np.array((sign*90,58*s,-3)),Z,1.88,"Brass",12)
            m.box((sign*127,60*s,5.3),(11,2,1.4),"Wheat",.6,.4)
        m.box((sign*105,0,-12),(14,92,23),"Ink",4,1.8)
        m.box((sign*103,9,0),(13,51,4),"Gunmetal",4,1.2)
        if sign>0:
            # Knurled rotary encoder under the operator's right thumb
            turn(m,"Seal",[(-2,12),(3,12),(4,11)],40,(x-48.5,-24))
            turn(m,"Steel",[(4,9),(10,9),(11,8)],40,(x-48.5,-24))
            turn(m,"Ink",[(11,7.7),(11.9,7.7)],32,(x-48.5,-24))
            for i in range(22):
                t=np.pi*i/11.
                d=np.array((np.sin(t),np.cos(t),0))
                a=np.array((x-48.5,-24,4))+d*9.
                m.pipe(a,a+Z*6,.43,"Gunmetal",6)
            m.box((x-47.5,-19,11.9),(2,5,.45),"Wheat",.5)
        else:
            for y in range(-38,-9,4):
                m.box((-104,y,.18),(8,1.6,1.6),"Steel",.68,.6)
        for i in range(3):
            y=24-i*15
            m.box((sign*103,y,2.5),(11,13,5),"Saffron" if i==0 else "Seal",2,1)
            for k in range(3-i):
                m.box((sign*103,y+k*2-2+i,5.),(6,.95,.6),"Enamel",.4,.2)
    # Sensor bridge, optics and fins on the underside
    m.box((0,0,-31),(138,112,15),"Ink",18,5)
    for x,r in [(-36.,19.),(11.,14.),(44.,10.)]:
        for z,sc,paint in [(-42,1.12,"Steel"),(-44,1.,"Seal"),(-45,.77,"Jade"),(-46,.69,"Glass")]:
            m.pipe((x,-21,-36),(x,-21,z),r*sc,paint,32)
    for x in range(-60,61,5):
        m.box((x,23,-39),(2,31,6),"Gunmetal",.6,.5)
    for s in (-1,1):
        m.box((0,67*s,-4.5),(76,7,4),"Seal",3,1.)
        for i in range(9):
            m.box((-32.+8*i,67*s,-2.5),(6.5,2,1.),"Steel" if i>4 else "Cyan",.8,.44)
        m.box((-59,67*s,-3.95),(30,5,1.7),"Glaze",1,.6)
        for i in range(14):
            m.box((43+2.4*i,67*s,-4.),(1.2,4. if i%5 else 6.,1.2),"Enamel")
    return m


def build(target=TARGET):
    target.mkdir(parents=True,exist_ok=True)
    record=pack("field_receiver",receiver(),target)
    manifest=dict(surfaces=SURFACES,items=[record])
    (target/"receiver.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    return record


if __name__=="__main__":
    print(build())
