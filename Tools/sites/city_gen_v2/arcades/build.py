"""Publish the opt-in gallery arcades and recheck their approaches.

python3 -m Tools.sites.city_gen_v2.arcades.build
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from ....unreal import import_meridian_arcades as importer
from . import access,kit,layout,plan as a,survey


def build(directory=a.KIT,output=a.OUT,existing=False,retrace=False):
    if not existing:
        kit.compile_kit(directory)
    modules=importer.validate(directory)
    base,extras=layout.inputs()
    links=layout.connections()
    if retrace:
        shell=layout.generate(base,extras,directory,{})
        city=access.City(base,extras,shell,directory)
        links=access.external(city,shell,True)
        missing={i["plot"] for i in shell["arcades"] if i["plot"]!=a.POINT}-set(links)
        links.update(access.detours(city,shell,missing,True))
        del city
    layer=layout.generate(base,extras,directory,links)
    city=access.City(base,extras,layer,directory)
    print("Checking",len(modules),"modules and",len(layer["required"]),"packages",flush=True)
    print(survey.audit(city,layer,directory),flush=True)
    print(survey.gates(city,layer,links),flush=True)
    if retrace:
        text='{\n'+',\n'.join(f'  "{k}":'+json.dumps(links[k],separators=(',',':')) for k in sorted(links))+'\n}\n'
        output.with_name("arcade_connections.json").write_text(text)
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps(layer,separators=(",",":"),allow_nan=False)+"\n")
    print({k:len(layer[k]) for k in ("arcades","instances","walk_paths","npc_spots","fixtures")},flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit",type=Path,default=a.KIT)
    cli.add_argument("--layer",type=Path,default=a.OUT)
    cli.add_argument("--existing",action="store_true",help="Reuse the exported kit")
    cli.add_argument("--retrace",action="store_true",help="Export regenerated access paths for review")
    args=cli.parse_args()
    build(args.kit,args.layer,args.existing,args.retrace)
