"""Publish the lower roof framing independently of the roof silhouettes."""
import argparse
from hashlib import sha1
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ....unreal.import_kharis_eaves import validate, FOLDER, DOC, SOURCE, SCHEMA
from ..kharis_medina import SIDECARS, MANIFEST
from ..kharis_craft import build as craft,homes
from ..kharis_windworks.build import packed
from . import eave_layout,eaves

OUT=SIDECARS/(SCHEMA+".json")


def compile_kit(directory,parts):
    directory.mkdir(parents=True,exist_ok=True)
    meshes=[eaves.export(p,directory) for p in parts]
    data=dict(schema=SCHEMA,folder=FOLDER,parts=meshes)
    (directory/DOC).write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    prior=json.loads((craft.KIT/craft.DOC).read_bytes())
    inventory={k for p in prior["parts"] for k in p["materials"]}
    return validate(directory,inventory)


def layer(parts,stats):
    names=[p.name for p in parts]
    packages=[FOLDER+"/SM_"+n for n in names]
    blocks=[f"{p}.SM_{n}" for p,n in zip(packages,names,strict=True)]
    site=homes.catalog()[0]
    anchors=[]
    instances=[]
    seen=set()
    for index,trays in enumerate(parts.values()):
        for t in trays:
            row=site["instances"][t.anchor]
            if t.anchor not in seen:
                seen.add(t.anchor)
                anchors.append([t.anchor,site["block_part_ids"][row[0]],*row[2:]])
            instances.append([index,t.ring,*t.pose])
    if not anchors or len(parts)!=24 or len(instances)!=2797:
        raise ValueError("Stale terrace plan")
    return dict(schema=SCHEMA,site="mos_karran_v2",base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=packages,blocks=blocks,block_part_ids=names,
                anchors=sorted(anchors),instances=instances,survey=stats)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,default=SOURCE)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    parts,stats=eave_layout.survey()
    plan=layer(parts,stats)
    content=packed(plan)
    if args.check:
        with TemporaryDirectory() as td:
            meshes=compile_kit(Path(td),parts)
            if meshes!=validate(args.kit) or content!=args.output.read_text():
                raise ValueError("Stale weather deck")
    else:
        meshes=compile_kit(args.kit,parts)
        args.output.parent.mkdir(exist_ok=True,parents=True)
        args.output.write_text(content)
    print(len(plan["anchors"]),"compounds",len(plan["instances"]),"headers",
          sum(p["triangles"]for p in meshes),"triangles",stats)


if __name__=="__main__":
    main()
