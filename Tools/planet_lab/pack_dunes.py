"""The four simulated dune fields (SourceAssets/Dunes) as one loose file the terrain reads: Content/Terrain/Stamps/Dunes/dunes.pdune."""
import json, os, struct
from pathlib import Path

root = Path(__file__).resolve().parents[2]
source, out = root / "SourceAssets/Dunes", root / "Content/Terrain/Stamps/Dunes/dunes.pdune"
facts = json.loads((source / "dunes.json").read_text())
order = ("barchan", "linear", "transverse", "star")  # as DuneKind in PlanetDunes.h
size, cell = facts[order[0]]["size"], facts[order[0]]["cellM"]
assert all(facts[k]["size"] == size and facts[k]["cellM"] == cell and facts[k]["wind"] == "+x" for k in order)
out.parent.mkdir(parents=True, exist_ok=True)
with open(str(out) + ".tmp", "wb") as f:
    f.write(struct.pack("<8sIIf4f", b"PDUNES01", len(order), size, cell, *(facts[k]["topM"] for k in order)))
    for k in order:
        data = (source / f"{k}.r16").read_bytes()
        assert len(data) == 2 * size * size, k
        f.write(data)
os.replace(str(out) + ".tmp", out)
print(out, out.stat().st_size)
