"""Low sisters of the court houses, for the city's rim: the same lot, arcade, shops, doors and passage with two to four storeys instead of five to eleven.
The street level is the parent's to the last corner, so walks, doors and slots of a finished layout stay valid when one is swapped for the other."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path

from . import catalog


@dataclass(frozen=True)
class Low(catalog.Lot):
    @property
    def id(self):
        return f"cc41_{self.family}_{self.width:02d}_l{self.floors}"


def lots(storeys=(2, 3, 4), widest=22):
    for lot in catalog.lots():
        if lot.width > widest:
            continue
        for n in storeys:
            if n < lot.floors:
                yield Low(lot.ordinal, lot.width, lot.depth, lot.family, n, lot.through), lot


def prepare(low, parent):
    """The parent's lower tiers, cut off at the new height."""
    if low.low:
        return
    from . import cove, crest, forge, ridges

    if not hasattr(ridges, "tall_only"):  # the cooling benches hang at a fixed storey, which a low house does not have
        ridges.tall_only = ridges.industrial_terraces
        ridges.industrial_terraces = lambda p, b: None if isinstance(b, Low) else ridges.tall_only(p, b)
    table = {"cove": cove, "forge": forge, "crest": crest}[low.design].PROFILES
    left, tiers = low.floors - 1, []
    for tier in table[parent.id[5:]]:
        n = min(left, tier[0])
        if n:
            tiers.append((n, *tier[1:]))
        left -= n
    table[low.id[5:]] = tuple(tiers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--storeys", type=int, nargs="*", default=(2, 3, 4))
    args = parser.parse_args()
    from . import kit

    args.out.mkdir(parents=True, exist_ok=True)
    parts, bad = [], []
    for low, parent in lots(tuple(args.storeys)):
        try:
            prepare(low, parent)
            item = kit.export(kit.model(low), args.out)
        except Exception as error:  # one that cannot be cut is left out and named
            bad.append((low.id, f"{type(error).__name__}: {str(error)[:90]}"))
            continue
        old = parent.entry()
        if any(item[k] != old[k] for k in ("doors", "routes", "exits", "width_m", "depth_m", "pavement_z_m")):
            bad.append((low.id, "street level differs"))
            continue
        item["parent"] = parent.id
        parts.append(item)
    (args.out / "court_low.json").write_text(json.dumps(dict(schema=catalog.SCHEMA, folder="/Game/Art/Modular/CourtLow", parts=parts), indent=1) + "\n")
    print(len(parts), "low houses,", sum(p["triangles"] for p in parts), "triangles; left out", len(bad))
    for b in bad:
        print("  ", *b)
    for n in args.storeys:
        h = [p["height_m"] for p in parts if p["floors"] == n]
        if h:
            print(n, "storeys:", len(h), "houses", min(h), "to", max(h), "m")


if __name__ == "__main__":
    main()
