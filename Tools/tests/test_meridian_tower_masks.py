"""Only the superseded full-scale twin can leave a pedestrian floor."""
import unittest

from Tools.sites.city_gen_v2.districts.legacy_links import tower_steps as steps


class StreetPose(unittest.TestCase):
    def setUp(self):
        self.raw = [0,8,1776.49,1192.23,41.5,12.]
        self.street = dict(host=0,part='carrier',before=self.raw[2:],after=self.raw[2:]+[0.,0.,.34])
        self.city = dict(instances=[self.raw],block_part_ids=['carrier'])
        self.active = [('carrier',self.raw+[0.,0.,.34])]
        self.protected = {steps._pose('carrier',self.raw)}

    def test_only_discard_original_bound(self):
        skip = steps._scaled_shadows(self.city,self.active,self.protected,[self.street])
        self.assertEqual(skip, self.protected)
        self.assertNotIn(steps._pose(*self.active[0]), skip)

    def test_review_all_poses_and_keep_live_duplicates(self):
        for active in ([*self.active,('carrier',self.raw)], [('carrier',self.raw)],
                       [('carrier',self.raw+[0.,0.,.35])], [('alias',self.active[0][1])]):
            self.assertFalse(steps._scaled_shadows(self.city,active,self.protected,[self.street]))
        for i in [0,3,4,6]:
            pose = self.street['after'][:]
            pose[i] += 1.
            current = [('carrier',self.raw[:2]+pose)]
            self.assertFalse(steps._scaled_shadows(self.city,current,self.protected,[dict(self.street,after=pose)]))
        self.assertFalse(steps._scaled_shadows(self.city,self.active,set(),[self.street]))
