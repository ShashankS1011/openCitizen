"""Small source and address contracts. The --verify pass checks the full generated CTFs."""
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

from . import assembly,carve,layout,publish,repair


class Homes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=json.loads(layout.BASE.read_bytes())
        cls.units=json.loads(layout.UNITS.read_bytes())["full_shells"]
        cls.stock={u["unit_id"]:u for u in cls.units}
        cls.plans={u["unit_id"]:p for u,p in layout.addresses(cls.units)}
        parts=[dict(id=publish.PREFIX+name) for name in assembly.catalogue()]
        parts.extend(dict(id=publish.PREFIX+name+"_glass") for name in layout.COUNT)
        cls.new=publish.sidecar(cls.base,parts)

    def test_original_instances(self):
        self.assertEqual(len(self.new["homes"]),591)
        self.assertEqual(len(self.new["required"]),40)
        self.assertEqual(self.new["interiors_sha1"],hashlib.sha1(layout.UNITS.read_bytes()).hexdigest())
        ids=set()
        for i,home in enumerate(self.new["homes"]):
            key=home["id"]
            self.assertNotIn(key,ids)
            self.assertNotIn(key,layout.SKIP)
            ids.add(key)
            old=self.base["instances"][home["host"]]
            new=self.new["instances"][i]
            self.assertEqual(old[1:],new[1:])
            self.assertEqual(self.base["block_part_ids"][old[0]],self.new["block_part_ids"][new[0]])
            self.assertEqual(self.stock[key]["parent_part_id"],publish.HOSTS[home["style"]])
            self.assertEqual(key in self.plans,home["style"]!="walkin")
        for suffix in ("tern_house","arcades"):
            source=layout.PLACES.with_name("meridian_next_"+suffix+"_v1.json")
            if source.exists():
                other=json.loads(source.read_bytes())
                self.assertFalse(ids.intersection(u["unit_id"] for u in other["full_shells"]))

    def test_layout_variants(self):
        self.assertEqual(len(set(self.plans.values())),484)
        self.assertEqual(len(self.plans),484)
        self.assertEqual(self.plans,{u["unit_id"]:p for u,p in layout.addresses(self.units[::-1])})
        for style in layout.COUNT:
            selected=[floor for floor in self.plans.values() if floor.style==style]
            self.assertEqual(len(selected),layout.COUNT[style])
            self.assertEqual(len({plan for f in selected for plan in f.flats}),32)
        self.assertEqual(len({name for f in self.plans.values() for name in f.public}),9)

    def test_live_doors_and_chairs(self):
        ids=set()
        for unit in self.new["full_shells"]:
            key=unit["unit_id"]
            original=self.stock[key]
            self.assertEqual(original["flush_street_doorway"],unit["flush_street_doorway"])
            self.assertEqual(original["props"],unit["props"][:len(original["props"])])
            room_ids=[r["room_id"] for r in unit["rooms"]]
            self.assertEqual(len(set(room_ids)),len(room_ids))
            chairs=unit["props"][len(original["props"]):]
            self.assertEqual(len(chairs),len(self.plans[key].flats))
            self.assertEqual(len(chairs),len(unit["interior_doors"]))
            for chair,door in zip(chairs,unit["interior_doors"]):
                self.assertEqual(chair["part_id"],layout.CHAIR)
                self.assertEqual(door["frame_style"],"home_pocket")
                self.assertNotIn(door["door_id"],ids)
                ids.add(door["door_id"])
                self.assertIn(chair["room_id"],room_ids)
                self.assertEqual(door["width_m"],1.6)
                self.assertFalse(door["is_open_arch"])
        self.assertEqual(len(ids),1344)

    def test_contact_contract(self):
        for label in assembly.catalogue():
            obj=assembly.piece(label)
            tris=obj.mesh.triangles()
            self.assertLessEqual(len({index for index,_ in tris}),64)
            solid=any(group[1] for group in tris)
            self.assertEqual(solid,not label.startswith("number_"))
            if label=="leaf":
                contact=np.concatenate([t for (_,live),t in tris.items() if live])
                extent=np.ptp(contact.reshape(-1,3),axis=0)
                np.testing.assert_allclose(extent,(1.60,.151,2.4),atol=.001)
            if label in carve.FRONTS:
                self.assertTrue(any(index==obj.glass and not block for index,block in tris))
                self.assertTrue(any(index<0 and block for index,block in tris))

    def test_pinned_sources(self):
        for cb in (repair.transform,*(lambda b,s=s:carve.transform(s,b) for s in carve.FRONTS),
                   *(lambda b,s=s:carve.collider(s,b) for s in carve.FRONTS)):
            with self.assertRaises(ValueError):
                cb(b"outdated local mesh")


if __name__=="__main__":
    unittest.main()
