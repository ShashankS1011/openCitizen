"""Authored placement rules tied to the approved layout reports, in site metres."""

from __future__ import annotations

from hashlib import sha1
import json
from pathlib import Path

from .stock import bake

ROOT = Path(__file__).resolve().parents[3]
KIT = ROOT / "SourceAssets/generated/loc_kit/frontier_works"
SOURCES = ROOT / "Content/Places"
PLAN = SOURCES / "frontier_works_v1.json"
FOLDER = "/Game/Art/Modular/FrontierWorks"
DOC = "frontier_works_manifest.json"
SCHEMA = "frontier_works_v1"
# Pin the approved source layouts. Re-measure paths and anchors before adopting edits.
PARENTS = {
    "world_frosthold": "d4d599a670a34dd70943f7c3f0aab0f45e168b8e",
    "world_tidewatch": "5f81ca49d6ca9d539d64c1722a47cfc8dfffbe88",
    "tycho": "e0ffb2fa32a56a7cdb0815897bd04b7a7747edd3",
}
NAMES = tuple(PARENTS)


class Yard:
    def __init__(self, name, places=SOURCES):
        if name not in PARENTS:
            raise ValueError(f"Unknown frontier site {name}")
        self.name = name
        data = (places / (name + ".json")).read_bytes()
        self.signature = sha1(data).hexdigest()
        if self.signature != PARENTS[name]:
            raise ValueError(f"{name} has changed. Review the site anchors and passages.")
        self.d = json.loads(data)
        if self.d["name"] != name:
            raise ValueError(name)
        self.remove = []
        self.parts = {}
        self.recipes = {}

    def rows(self, name):
        return [r[2:6] for r in self.d["instances"] if self.d["blocks"][r[0]] == name]

    def exchange(self, name):
        if name not in ("plaza_canopy", "hab_canopy", "planter") or name in self.remove:
            raise ValueError(f"Unsafe substitution {name}")
        self.remove.append(name)
        return self.rows(name)

    def put(self, name, xyz, yaw, maker, *args):
        key = "fw01_" + name
        if key in self.recipes and self.recipes[key] != (maker, args):
            raise ValueError(f"Conflicting recipe {key}")
        self.recipes[key] = maker, args
        row = [round(float(x), 5) for x in (*xyz, yaw)]
        if row in self.parts.setdefault(key, []):
            raise ValueError(f"Overlaid {name} {row}")
        self.parts[key].append(row)

    def record(self, solid):
        return dict(
            sha1=self.signature,
            remove=self.remove,
            solid=sorted(k for k in self.parts if k in solid),
            parts=self.parts,
            removed_count=sum(len(self.rows(k)) for k in self.remove),
        )


def prepare(places=SOURCES):
    from . import hale, pelagos, pale

    sites = [Yard(k, places) for k in NAMES]
    for site, recipe in zip(sites, (hale, pelagos, pale), strict=True):
        recipe.place(site)
    return sites


def generate(kit=KIT, target=PLAN, places=SOURCES):
    sites = prepare(places)
    jobs = {}
    for site in sites:
        for k, job in site.recipes.items():
            if jobs.setdefault(k, job) != job:
                raise ValueError(k)
    parts = [bake(k, kit, fn, *args) for k, (fn, args) in sorted(jobs.items())]
    solid = {p["id"] for p in parts if p.get("collision_triangles")}
    plan = dict(schema=SCHEMA, sites={s.name: s.record(solid) for s in sites})
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, indent=2) + "\n")
    (kit / DOC).write_text(json.dumps(dict(schema=SCHEMA, folder=FOLDER, parts=parts), indent=2) + "\n")
    return parts, plan
