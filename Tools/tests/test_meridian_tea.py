"""Third Bell. Sight lines through the arcade and fit against the fixed tea room."""
from __future__ import annotations

import unittest

import numpy as np

from ..sites.city_gen_v2.conservation import bell, detail, teaware
from ..sites.city_gen_v2.streets import plan, routes, survey
from ..world.orbital_decks.clearance import intersects
from ..world.orbital_decks.deck_survey import mesh


def geometry(make, slots=None):
    model = detail.piece()
    make(model)
    groups = model.mesh.triangles()
    if any(collision for _,collision in groups):
        raise ValueError(f"Unexpected collision in {make.__name__}")
    return np.concatenate([t for (slot,_),t in groups.items()
                           if slots is None or slot in slots(model)])


class TeaRoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = geometry(bell.interior)
        cls.street = geometry(bell.garden)
        cls.host = mesh(plan.KIT/"sl01_exchange.glb")
        cls.assembly = np.concatenate([cls.room, cls.street, cls.host])

    def test_approach(self):
        # Exact existing buyer and visitor posts. Leave both the merchant's
        # work surface and the full area under the hanging valance open.
        self.assertFalse(intersects(self.room,[-1.22,-1.21,.14],[1.22,1.17,2.4]))
        self.assertFalse(intersects(self.room,[1.33,5.33,1.043],[2.226,6.303,1.813]))
        for post in (routes.TEA_BUYER,routes.TEA[-1]):
            p = np.subtract(post,plan.TEA[:3])
            self.assertFalse(intersects(self.room,p-[.39,.39,-.065],p+[.39,.39,2.17]))
        # The pier now has four pleated and stitched pennants with a
        # two-sided crest. Keep their measured cost separate from the room.
        from ..sites.city_gen_v2.crossroads import pennants
        from ..sites.city_gen_v2.conservation import teafront
        cloth=sum(len(geometry(lambda g:pennants.hang(g,i,teafront.badge))) for i in range(4))
        self.assertLess(cloth,11000)
        self.assertLess(len(self.room)+len(self.street)-cloth,93000)
        self.assertLess(len(self.room)+len(self.street),101000)

    def test_window_stock(self):
        t = geometry(teaware.windows)
        # Account for the collision glass and intermediate metal mullions
        # in both glazed sections. Exclude the shelf fascia at its joint.
        for side in (-1.,1.):
            start,end = sorted([1.594*side,8.731*side])
            for lo,hi in ((.901,1.397),(1.498,2.581)):
                self.assertFalse(intersects(t,[start,-.1,lo],[end,.028,hi]))
                for x in np.linspace(start,end,6)[1:-1]:
                    self.assertFalse(intersects(t,[x-.041,-.1,lo],[x+.041,.085,hi]))

    def test_paper_lantern(self):
        lights = geometry(bell.pergola,lambda q:(q.warm,q.amber,q.wine))
        # The east suspended lamp used to run through the TEA blade. Both
        # the paper and its ribs need to clear the bracket and the lane.
        east = lights[(lights.min(1)[:,0]>7.71)&(lights.max(1)[:,1]>-3.29)]
        self.assertGreater(len(east),1000)
        self.assertLess(east[:,:,1].max(),-2.6925-.10)
        self.assertGreater(lights[:,:,2].min(),2.4)
        self.assertFalse(intersects(lights,[7.76,-2.75,.62],[8.14,-1.492,4.02]))
        # Both lamp posts are 122 mm across at head height. Check an
        # additional 40 mm each way for the ends of the garlands.
        for x,y in ((-3.652,-7.291),(1.99,-7.234)):
            self.assertFalse(intersects(lights,[x-.101,y-.101,2.2],[x+.101,y+.101,3.8]))

    def expect_visible(self, eye, targets):
        triangles=self.assembly
        targets=np.asarray(targets)
        low=np.minimum(eye,targets.min(0))
        high=np.maximum(eye,targets.max(0))
        group=triangles[((triangles.min(1)<high)&(triangles.max(1)>low)).all(1)]
        for target in targets:
            self.assertEqual(len(survey.rays(group,eye,target)),0,(eye,target))

    def test_lettering(self):
        # At the measured 'shutters' and 'lane' approach marks, include
        # the existing eaves, the lanterns and the sign supports. End the
        # rays just in front of the enamel letters on the two shop signs.
        for start in (routes.TEA[2],routes.TEA[0]):
            foot = np.subtract(start,plan.TEA[:3])
            for h in (1.56,1.71):
                eye = foot+[.0,.0,h]
                if start==routes.TEA[2]:
                    targets = [(x,-.391,z) for x in np.linspace(-1.954,1.954,17)
                               for z in (3.184,3.35,3.516)]
                else:
                    targets = [(8.095,y,z) for y in (-2.372,-2.118,-1.864)
                               for z in np.linspace(1.26,3.535,13)]
                self.expect_visible(eye,targets)


if __name__=="__main__":
    unittest.main()

