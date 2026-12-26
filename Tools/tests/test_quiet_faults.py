import importlib.util, pathlib, unittest

SPEC = importlib.util.spec_from_file_location('quiet_faults', pathlib.Path(__file__).resolve().parents[1] / 'qa' / 'quiet_faults.py')
faults = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(faults)
T = '[2026.12.24-14.24.06:667][  0]'


class QuietFaults(unittest.TestCase):
    def test_outdated_sky_is_a_warning(self):
        found = faults.read([T + 'LogTemp: Warning: [Weather] THE SKY IS NOT COMPLETE, materials missing or out of date: M_Cloudscape(old)'])
        self.assertEqual([k[0] for k in found], [True])

    def test_numbers_fold_together(self):
        found = faults.read([T + f'LogTemp: Warning: [topiary] missing Graft{i}/SM_bed, retaining SM_bed' for i in range(5)])
        self.assertEqual([v[0] for v in found.values()], [5])

    def test_nothing_missing_is_no_fault(self):
        self.assertFalse(faults.read([T + 'LogTemp: Display: [caravan] 4 gates, slope=3 missing=0 12ms']))
        self.assertTrue(faults.read([T + 'LogTemp: Display: [caravan] 4 gates, slope=3 missing=2 12ms']))

    def test_engine_chatter_is_left_out(self):
        self.assertFalse(faults.read([T + 'LogStreaming: Warning: file not found: x.uasset']))

    def test_default_material_counts_from_any_category(self):
        self.assertTrue(faults.read([T + 'LogMaterial: Warning: MI_Glass missing usage flag Nanite! Default Material will be used in game.']))


if __name__ == '__main__':
    unittest.main()
