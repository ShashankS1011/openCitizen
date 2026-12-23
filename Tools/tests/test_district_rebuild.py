"""Regeneration must work on a Mac which already has the last district kit."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from Tools.sites.city_gen_v2.districts import assembly, publish


class Rebuild(unittest.TestCase):
    def test_strip_shared_bearings_and_local_kerbs(self):
        station = ['ub49_shuttle_e1', [1., 2., 0., 60.]]
        anchor = ['ub49_foundry', [0., 0., 0., 0.]]
        repairs = [['ub49_lot38_curb', [1., 2., 0., 0.]], ['ub49_span_w1', [1., 3., 4., 21.]]]
        data = dict(assemblies=[dict(block=38,placements=[anchor,repairs[0]])],
                    placements=[anchor,repairs[0],station,repairs[1]],
                    parts=[dict(id=r[0]) for r in [anchor,station,*repairs]])
        source = assembly.packed(data)
        assembly.remove_crossings(data)
        self.assertEqual(data['placements'],[anchor,station])
        self.assertEqual(data['assemblies'][0]['placements'],[anchor])
        self.assertEqual([p['id'] for p in data['parts']], [anchor[0],station[0]])
        clean = assembly.packed(data)
        assembly.remove_crossings(data)
        self.assertEqual(clean,assembly.packed(data))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'kit.json'
            path.write_bytes(source)
            pin = hashlib.sha256(clean).hexdigest()
            self.assertEqual(publish._street_kit(path,pin),data)
            # The allowlist for re-generated parts cannot mask unrelated edits.
            changed = json.loads(source)
            changed['placements'][-2][1][0]+=1.
            path.write_bytes(assembly.packed(changed))
            with self.assertRaisesRegex(ValueError, "staged kit"):
                publish._street_kit(path,pin)
