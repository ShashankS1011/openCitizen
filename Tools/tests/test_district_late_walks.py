"""The audit must refuse damaged street and borough walks, and accept sound ones."""
import copy
import unittest

from Tools.qa import meridian_annexes as audit
from Tools.qa.meridian_arcades import Arcades
from Tools.sites.city_gen_v2.districts.legacy_links.verify import digest


def city():
    walks = [[1, 15, 0.0, 0.0, 0.0, 5.0, 0.0, 0.0], [2, 15, 0.0, 9.0, 0.0, 5.0, 9.0, 0.0],
             # inherited streets: two gates and the link between them
             [1, 15, 1.0, 1.0, 0.0, 5.0, 0.0, 0.0], [2, 15, 1.0, 8.0, 0.0, 5.0, 9.0, 0.0],
             [1, 14, 1.0, 1.0, 0.0, 1.0, 4.0, 0.0, 1.0, 8.0, 0.0],
             # two visits of one place
             [1, 15, 2.0, 2.0, 0.0, 1.0, 1.0, 0.0], [1, 15, 3.0, 2.0, 0.0, 1.0, 1.0, 0.0]]
    place = dict(id="1/kitchen/0", block=1, walk=5, kind="noodle",
                 slots=[dict(approach=[2.0, 2.0, 0.0]), dict(approach=[3.0, 2.0, 0.0])])
    layout = dict(walks=walks, activity=dict(places=[place]),
                  walkways=dict(points=[[0, 0, 1], [1, 0, 1], [2, 0], [3, 0], [4, 1]]))
    traffic = dict(paths=list(range(7)), gates=[2, 3], retained=[], stops=[5, 6])
    old = dict(version=1, first=2, walks=3, proof=digest(walks[2:5]), roles=[[0, "gate"], [1, "gate"], [2, "street"]],
               links=[dict(a=[1, 2], b=[2, 3], route=2)], summary=dict(gate=2, street=1))
    late = dict(version=1, first=5, walks=2, proof=digest(walks[5:]), places=1, proof_places=digest([place]))
    return layout, traffic, old, late


def run(layout, traffic, old, late):
    extra = Arcades(2)
    audit.old_streets(extra, layout, traffic, old)
    audit.borough_walks(extra, layout, traffic, late)
    return extra


class LateWalks(unittest.TestCase):
    def test_sound(self):
        extra = run(*city())
        self.assertEqual(sorted(extra.labels), [2, 3, 4, 5, 6])
        self.assertEqual(extra.labels[6], "borough noodle 2")

    def broken(self, edit, resign=True):
        layout, traffic, old, late = copy.deepcopy(city())
        edit(layout, traffic, old, late)
        if resign:  # a wrong city with correct signatures must fail as well
            w, p = layout["walks"], layout["activity"]["places"]
            old["proof"] = digest(w[2:5])
            late.update(proof=digest(w[5:]), proof_places=digest(p), places=len(p), walks=len(w) - 5)
        with self.assertRaises(ValueError):
            run(layout, traffic, old, late)

    def test_unsigned_change(self):
        self.broken(lambda l, t, o, b: l["walks"][3].__setitem__(5, 5.5), resign=False)
        self.broken(lambda l, t, o, b: l["walks"][6].__setitem__(2, 3.5), resign=False)

    def test_wrong_connection(self):
        self.broken(lambda l, t, o, b: l["walks"][6].__setitem__(5, 1.25))
        self.broken(lambda l, t, o, b: l["walks"][4].__setitem__(-2, 7.5))
        self.broken(lambda l, t, o, b: l["walks"][4].__setitem__(2, 0.5))

    def test_wrong_visit(self):
        self.broken(lambda l, t, o, b: l["activity"]["places"][0]["slots"].pop())
        self.broken(lambda l, t, o, b: l["activity"]["places"][0]["slots"][0].update(approach=[2.0, 2.5, 0.0]))
        self.broken(lambda l, t, o, b: t["stops"].remove(6))
        self.broken(lambda l, t, o, b: t["paths"].remove(3))
        self.broken(lambda l, t, o, b: l["walks"].append([1, 15, 4.0, 2.0, 0.0, 1.0, 1.0, 0.0]))


if __name__ == "__main__":
    unittest.main()
