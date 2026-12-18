#!/usr/bin/env python3
"""Transfer changed recordings between the studio and packaged game workers.

The studio keeps full SVO banks. A JSON inventory contains hashes of the
individual audio + expression tracks installed on the destination. Only
the tracks that differ need to cross the network, even when the sorted
offsets of every entry change. The complete new file must hash byte for
byte like the studio master. Always write into a temporary staging folder.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

if __package__:
    from .build_dialogue import check, pack
else:
    from build_dialogue import check, pack


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tracks(blob):
    check(blob)
    count = struct.unpack_from("<I", blob, 4)[0]
    for i in range(count):
        k, ofs, size = struct.unpack_from("<III", blob, 8 + 12*i)
        yield k, memoryview(blob)[ofs:ofs+size]


def inventory(blob):
    return {str(k): sha(t) for k, t in tracks(blob)}


def diff(before, new):
    table = dict(tracks(new))
    payload = {k: t for k, t in table.items() if sha(t) != before.get(str(k))}
    return {"keys": list(table), "sha256": sha(new), "changed": len(payload),
            "format": new[:4].decode("ascii")}, pack(payload, bytes(new[:4])) if payload else b""


def apply(before, index, update):
    base = dict(tracks(before))
    if update:
        base.update(tracks(update))
    combined = pack({key: base[key] for key in index["keys"]}, index["format"].encode("ascii"))
    if sha(combined) != index["sha256"]:
        raise ValueError("Reconstructed SVO does not match the studio master")
    check(combined, index["keys"])
    return combined


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("inventory","diff","apply"))
    parser.add_argument("banks", type=Path, help="Installed banks for inventory/apply, master banks for diff")
    parser.add_argument("delta", type=Path, help="Temporary folder on both ends")
    parser.add_argument("--out", type=Path, help="For apply only, path to a new bank staging folder")
    args = parser.parse_args()
    if args.operation == "apply":
        if not args.out or args.banks.resolve() == args.out.resolve():
            parser.error("Specify a separate --out directory to stage rebuilt banks")
        args.out.mkdir(parents=True,exist_ok=True)
    folder = args.delta
    folder.mkdir(exist_ok=True,parents=True)
    manifest = folder / "source.json"
    content = {} if args.operation=="inventory" else json.loads(manifest.read_text())
    for i in range(8):
        name = f"local_{i}.svo"
        blob = (args.banks/name).read_bytes()
        spec = folder/f"local_{i}.json"
        changed = folder/f"local_{i}.patch"
        if args.operation=="inventory":
            content[name] = inventory(blob)
        elif args.operation=="diff":
            index, data = diff(content[name],blob)
            spec.write_text(json.dumps(index))
            changed.write_bytes(data)
            print(name, index["changed"], "new or revised takes", len(data), "bytes")
        else:
            rebuilt = apply(blob,json.loads(spec.read_text()),changed.read_bytes())
            stage = args.out/name
            stage.with_suffix(".tmp").write_bytes(rebuilt)
            stage.with_suffix(".tmp").replace(stage)
            print(name, sha(rebuilt))
    if args.operation=="inventory":
        manifest.write_text(json.dumps(content))


if __name__=="__main__":
    main()
