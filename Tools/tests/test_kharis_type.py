"""Offline regression checks for the market and Guild letter foundry.

Set KHARIS_TYPE_FULL=1 for the slower whole-city source and old fitting replay.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import os
import unittest

import numpy as np

from ..sites.city_gen_v2.kharis_type import (
    build,
    caravan,
    drawings,
    foundry,
    guild,
    measure,
    metalwork as metal,
    offcuts,
)
from ..sites.city_gen_v2.kharis_facades.clearance import contact
from ..sites.city_gen_v2.kharis_windworks.clay import Kiln
from ..sites.city_gen_v2.mesh_contacts import groups
from ..unreal import import_kharis_type as installer
from .test_kharis_facades import _closed_volumes

ROOT = metal.ROOT
KIT = ROOT / metal.SOURCE / "kharis_type"
PRIVATE = ROOT / "Source/SpaceGame/Private"
FULL = os.getenv("KHARIS_TYPE_FULL") == "1"


def artwork(g):
    return np.concatenate([v[t, :3] for stream in g.groups.values() for v, t in stream]).astype(float)


@lru_cache(4)
def support(key):
    if key in offcuts.CUTS:
        h = offcuts.bare(ROOT, key)
    elif key in guild.SURVEY:
        h = guild.house(ROOT, key)
    else:
        h = metal.load(ROOT, key)
    return np.concatenate([metal.site_xyz(v)[t] for _, v, t in h.without()]).astype(float)


# The clock and the exchange span carry two of the door timbers.
# Scales are an overlay on a separate, original market stall.
ADJACENT = {
    "ink": ("rh01_clock",),
    "register": ("rh01_span",),
    "diverter": ("rh01_stair",),
    "press": ("rh01_wash",),
    "dates": (offcuts.STAND,),
}


class _Object:
    """Only the read-only properties used to resolve a finish or a collision provider."""

    def __init__(self, name="", **data):
        self.name, self.data = name, data

    def get_editor_property(self, key):
        return self.data[key]

    def get_name(self):
        return self.name

    def get_path_name(self):
        return self.name + "." + self.name.rsplit("/", 1)[-1]


class Foundry(unittest.TestCase):
    def test_exact_host_inventory(self):
        build.originals(ROOT)
        parts = installer.validate(KIT)
        self.assertEqual(len(parts), 25)
        self.assertEqual(sum(sum(p.get("removed", [])) for p in parts), 50127)
        self.assertEqual(sum(p["collision"] == "native" for p in parts), 3)
        self.assertEqual(sum(p["collision"] == "paired" for p in parts), 18)
        self.assertEqual(sum(p["collision"] == "decor" for p in parts), 4)
        self.assertEqual(sum(p["art"] for p in parts), 230710)
        self.assertEqual(sum(p["triangles"] for p in parts), 747704)
        self.assertEqual(sum(map(len, guild.SURVEY.values())), 41)
        self.assertEqual([p[1] for p in caravan.SERVICE], ["KARRAN TEA", "SALT OVEN", "OASIS CAFE"])
        self.assertEqual(caravan.SERVICE[2][4], (("COFFEE", "4"), ("MILK", "2")))
        self.assertTrue(all(0 < len(r["slots"]) <= 29 for r in parts))
        # A truncated plate mask must fail the initial CPU/editor check.
        with TemporaryDirectory() as tmp:
            bad = Path(tmp)
            doc = json.loads((KIT / metal.DOC).read_text())
            doc["parts"][0]["removed"][0] += 1
            (bad / metal.DOC).write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, "topology"):
                installer.validate(bad)
        with TemporaryDirectory() as tmp:
            path, _ = metal.signatures()[offcuts.CART]
            raw = Path(tmp) / path
            raw.parent.mkdir(parents=True)
            raw.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "unchanged"):
                metal.pinned(Path(tmp), offcuts.CART)

    def test_drawings_have_valid_casts(self):
        self.assertEqual(set(drawings.CAPS), set(foundry.PATTERNS))
        self.assertTrue(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ23456") <= set(foundry.PATTERNS))
        for name in foundry.PATTERNS:
            with self.subTest(die=name):
                p = Kiln()
                foundry.letter(p, name, 0.064, 0.076, 0.016)
                g = artwork(p)
                self.assertGreater(_closed_volumes(g).min(), 0.0)
                self.assertAlmostEqual(np.ptp(g[:, :, 2]), 0.016, places=6)
                v, _, order, edge = foundry.die(name)
                self.assertFalse(foundry.curves_intersect(v + edge, order))
                self.assertFalse(foundry.curves_intersect(v, order))

    def test_every_cast_is_closed_and_attached_to_retained_surfaces(self):
        # Geometric coincidence with a removed panel does not count.
        for entry in installer.validate(KIT):
            if not entry["art"]:
                continue
            key = entry["id"][5:]
            with self.subTest(visual=key):
                _, arrays = metal.unpack((KIT / (entry["id"] + ".glb")).read_bytes())
                pieces = []
                for slot, (v, t) in zip(entry["slots"], arrays):
                    if "paint" not in slot:
                        continue
                    normal = np.linalg.norm(v["NORMAL"], axis=1)
                    np.testing.assert_allclose(normal, 1.0, atol=2.0e-6)
                    self.assertTrue(np.isfinite(v["TEXCOORD_0"]).all())
                    pieces.append(metal.site_xyz(v)[t])
                tri = np.concatenate(pieces).astype(float)
                self.assertEqual(len(tri), entry["art"])
                self.assertGreater(_closed_volumes(tri).min(), 0.0)
                code = groups(tri, gap=0.00004)
                checks = (entry.get("host", offcuts.CART), *ADJACENT.get(key, ()))
                for label in np.unique(code):
                    part = tri[code == label]
                    self.assertTrue(
                        any(contact(part, support(q)) for q in checks), f"{key} near {part.mean((0, 1))}"
                    )
                # Restore or improve walk-through headroom under the old placards.
                lower = {"crossing": 3.19, "salvage": 2.21, "kiosk": 2.17, "dates": 2.04, "pylon": 2.63}
                if key in lower:
                    self.assertGreater(tri[:, :, 2].min(), lower[key])
                if key in ("tea", "oven", "oasis"):
                    self.assertEqual(len(np.unique(code)), 2)
                    self.assertGreater(tri[:, :, 2].min(), 1.35)
                    self.assertLess(tri[:, :, 0].max(), 1.535)
                if key == "rates":
                    self.assertLess(np.abs(tri[:, :, 1]).max(), 0.13)

    def test_retained_faces_have_identical_data(self):
        # A direct comparison of the oriented corners checks UVs, shading,
        # normalized 16-bit shanty colour and every original material index.
        for entry in installer.validate(KIT):
            if "host" not in entry:
                continue
            key = entry["host"]
            with self.subTest(donor=key):
                h = guild.house(ROOT, key) if key in guild.SURVEY else offcuts.bare(ROOT, key)
                self.assertEqual(h.counts, entry["removed"])
                self.assertEqual(h.names, entry["expected"])
                self.assertEqual(h.package, entry["package"])
                self.assertEqual(h.collision, entry["collision"])
                _, arrays = metal.unpack((KIT / (entry["id"] + ".glb")).read_bytes())
                active = [i for i, m in enumerate(h.cuts) if not m.all()]
                self.assertEqual([s["donor"] for s in entry["slots"] if "donor" in s], active)
                for index, (v, t) in zip(active, arrays):
                    original, tri = h.arrays[index]
                    retained = tri[~h.cuts[index]]
                    self.assertEqual(v.keys(), original.keys())
                    for attr in v:
                        self.assertEqual(v[attr].dtype, original[attr].dtype)
                        np.testing.assert_array_equal(v[attr][t], original[attr][retained])

    def test_import_uses_names_and_original_body(self):
        cart = installer.validate(KIT)[0]
        old = cart["expected"]
        colours = {name: _Object(f"MI_donor_{n}") for n, name in enumerate(old)}
        # The installed legacy cart has two additional library finishes and
        # no named display-case glass. It cannot be mapped by ordinal.
        del colours["MKST_arden_civic_90_clear_glass"]
        for extra in ("MK_interior_clean_none_90_upholstery", "MKST_arden_civic_90_emi_status_green"):
            colours[extra] = _Object("MI_other")
        sections = [
            _Object(material_slot_name=label, material_interface=mi)
            for label, mi in reversed(list(colours.items()))
        ]
        obj = _Object(
            cart["package"],
            static_materials=sections,
            body_setup=_Object(collision_trace_flag=3),
            complex_collision_mesh=None,
        )
        selected = installer.materials(None, cart, obj, _Object)
        self.assertEqual(len(selected), 16)
        for s in cart["slots"]:
            key = old[s["donor"]]
            if key in colours:
                self.assertIs(selected[s["label"]], colours[key])
            else:
                self.assertEqual(selected[s["label"]].get_name(), installer.GLASS)
        # Accept only an unambiguous Interchange suffix, even on a shuffled mesh.
        raw = [_Object(material_slot_name=k + "_2") for k in reversed(list(selected))]
        target = _Object("market", static_materials=raw)
        resolved = installer.resolved(target, selected)
        self.assertEqual([mi for _, mi in resolved], list(reversed(list(selected.values()))))
        raw[0] = raw[-1]
        with self.assertRaisesRegex(RuntimeError, "resolve"):
            installer.resolved(target, selected)
        ue = SimpleNamespace(CollisionTraceFlag=SimpleNamespace(CTF_USE_COMPLEX_AS_SIMPLE=3))
        self.assertIs(installer.provider(ue, obj, cart), obj)
        obj.data["complex_collision_mesh"] = proxy = _Object(cart["package"] + "_c")
        self.assertIs(installer.provider(ue, obj, cart), proxy)
        obj.data["complex_collision_mesh"] = _Object("unrelated")
        with self.assertRaisesRegex(RuntimeError, "partner"):
            installer.provider(ue, obj, cart)
        self.assertIsNone(installer.provider(ue, None, {"collision": "decor"}))

    def test_binding_and_review_inventory(self):
        code = (PRIVATE / "SpaceKharisType.h").read_text()
        self.assertIn('Name != TEXT("mos_karran_v2")', code)
        self.assertIn('TEXT("KharisType")', code)
        quiet = json.loads((KIT.with_name("kharis_quiet") / "kharis_quiet_manifest.json").read_text())["parts"]
        quiet = {p["id"].removeprefix("ky01_"): len(p["slots"]) for p in quiet}
        for i, (key, folder, pid, mode, count, _) in enumerate(installer.HOSTS):
            if pid:
                solid = "false" if mode == "decor" else "true"
                self.assertIn(f'TEXT("{folder}"), TEXT("{pid}"), TEXT("{key}"), {count}, {quiet[key]}, {solid}', code)
            else:
                self.assertIn(f'Resolve(TEXT("{i - 1}"), TEXT("{key}"), {count}, false)', code)
        for qa in ("SpaceTypeSurvey.h",):
            test = (PRIVATE / qa).read_text()
            for key, *_ in installer.HOSTS:
                self.assertIn(f'TEXT("SM_ky01_{key}")', test)

    @unittest.skipUnless(FULL, "Set KHARIS_TYPE_FULL=1 to remeasure the originals")
    def test_replay_and_old_fittings(self):
        self.assertEqual(measure.layout(ROOT), guild.SURVEY)
        self.assertEqual(build.build(KIT, base=ROOT, check=True), installer.validate(KIT))
        # Every previously connected fitting must retain a load path. This
        # catches the 4 legacy keystones and the original panel tray lamps.
        for key, art, h in build.records(ROOT):
            if h is None:
                continue
            with self.subTest(host=key):
                t = np.concatenate([metal.site_xyz(v)[q] for v, q in h.arrays]).astype(float)
                keep = ~np.concatenate(h.cuts)
                before = groups(t, gap=0.00014)
                remaining = t[keep]
                if art:
                    remaining = np.concatenate((remaining, artwork(art)))
                after = groups(remaining, gap=0.00014)[: keep.sum()]
                for label in np.intersect1d(before[keep], before[~keep]):
                    self.assertEqual(len(np.unique(after[before[keep] == label])), 1)


if __name__ == "__main__":
    unittest.main()
