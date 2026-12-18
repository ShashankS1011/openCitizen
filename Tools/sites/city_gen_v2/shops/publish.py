"""Build an isolated Meridian street kit and a deterministic placement layer.

Run python3 -m Tools.sites.city_gen_v2.shops.publish --verify on the machine
holding the two original surveyed GLBs. The input kits are always read-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from Tools.sites.city_gen_v2.guesthouse.layout import at

from . import assembly,carve,fountain,layout,marks


def modules(source,output):
    records=[carve.build(source,output)]
    for key in assembly.catalogue():
        records.extend(assembly.piece(key).export(layout.PREFIX+key,output))
    records.extend(fountain.water(output,sheet) for sheet in (False,True))
    ids=set()
    for entry in records:
        key=entry["id"]
        if key in ids:
            raise ValueError(f"Repeated mesh {key}")
        ids.add(key)
        digest=hashlib.sha256((output/(key+".glb")).read_bytes())
        if entry.get("collision_triangles"):
            digest.update((output/(key+"_c.glb")).read_bytes())
        entry["signature"]=digest.hexdigest()
    if len(records)!=45 or sum(bool(row.get("collision_triangles")) for row in records)!=6:
        raise ValueError("Unexpected shop or contact inventory")
    return records


def sidecar(base,parts):
    keys=[p["id"] for p in parts]
    index={key:i for i,key in enumerate(keys)}
    schedule=list(layout.assign(base))
    instances=[]
    shops=[]
    markets=[]
    for row in schedule:
        old=base["instances"][row.host]
        instances.append([index[carve.ROOT_NAME],*old[1:]])
        shops.append(dict(host=row.host,run="shut" if row.closed else layout.RUNS[row.run],
                          trades=[layout.TRADE[j] for j in row.trades]))
    for row in schedule:
        for label,x,y,z,angle in row.pieces():
            instances.append([index[layout.PREFIX+label],0,*at(row.frame,(x,y,z)),
                              round((row.frame[3]+angle)%360.,5)])
    for host,frame,style in layout.halls(base):
        markets.append(dict(host=host,hall=style))
        for key in ("hall_"+style,"basin","pool","pool_glass"):
            instances.append([index[layout.PREFIX+key],0,*frame])
    required=[f"{layout.FOLDER}/SM_{key}" for key in keys]
    blocks=[f"{pkg}.SM_{key}" for pkg,key in zip(required,keys)]
    return dict(schema=layout.SCHEMA,site=layout.SITE,blocks=blocks,block_part_ids=keys,
                required=required,instances=instances,shops=shops,markets=markets)


def compact(data):
    return json.dumps(data,separators=(",",":"),allow_nan=False)+"\n"


def export(source,output,places,market_source=None):
    market=market_source or source
    for folder in (source,market):
        if folder.resolve()==output.resolve() or folder.resolve() in output.resolve().parents:
            raise ValueError("Author into a fresh kit outside loc_kit")
    if places.name!=layout.PLACES.name:
        raise ValueError("Publish only into the separate street-shop manifest")
    # Check the exact surveyed silhouettes, including the installed regional
    # letterplate locations, before writing anything. Never republish these.
    from .verify import check_hall
    check_hall(carve.load(market,True))
    carve.load(source)
    base=json.loads(layout.BASE.read_bytes())
    output.mkdir(parents=True,exist_ok=True)
    parts=modules(source,output)
    plan=sidecar(base,parts)
    manifest=dict(schema=layout.SCHEMA,folder=layout.FOLDER,parts=parts,
                  sources={layout.ARCADE:carve.DIGEST,layout.BAZAAR:carve.MARKET})
    places.parent.mkdir(parents=True,exist_ok=True)
    (output/layout.MANIFEST).write_text(compact(manifest))
    places.write_text(compact(plan))
    print(f"{len(parts)} parts ({sum(p['triangles'] for p in parts):,} faces), "
          f"{len(plan['shops'])} fitted arcades, {len(plan['markets'])} markets, "
          f"{len(plan['instances'])} transforms")
    return manifest


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source",type=Path,default=layout.SOURCE)
    cli.add_argument("--market-source",type=Path,help="Optional separate source root for the installed bazaar")
    cli.add_argument("--output",type=Path,default=layout.KIT)
    cli.add_argument("--places",type=Path,default=layout.PLACES)
    cli.add_argument("--verify",action="store_true",help="Reopen exported proxies and survey portals, aisles and plates")
    args=cli.parse_args()
    manifest=export(args.source,args.output,args.places,args.market_source)
    if args.verify:
        from .verify import verify
        verify(args.output,args.places,manifest)


if __name__=="__main__":
    main()
