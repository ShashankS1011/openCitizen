"""A late submix, an interrupted phrase and a dropped first image."""
import struct
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

import numpy as np

from Tools.qa.voice_timing import HZ, match, requests, source


class Timing(unittest.TestCase):
    def test_press_and_receiver_across_midnight(self):
        log = """[2026.12.13-23.59.59:990][993]LogTemp: Display: [clip] view=189 24.0Hz dir
[2026.12.14-00.00.00:080][998]LogTemp: Display: [SpaceVoice] voice=3 line=48071fb4 duration=2.70s poses=161 audio=1 detail=161 pitch=1.022000
[2026.12.14-00.00.00:111][999]LogTemp: Display: [SpaceVoice] voice=7 line=04071fb4 duration=2.70s poses=161 audio=0 detail=161 pitch=1.001000
[2026.12.14-00.00.03:470][ 32]LogTemp: Display: [receiver] voice=6 line=ffaaffe4 duration=1.97s audio=1 windows=121 pitch=0.975000"""
        entries = list(requests(log,189,30000))
        self.assertEqual(len(entries),2)
        self.assertAlmostEqual(entries[0][0], .06)
        self.assertEqual(entries[0][1:], (3,'48071fb4',2.7,1.022,'SpaceVoice'))
        self.assertAlmostEqual(entries[1][0], 3.45)
        self.assertEqual(entries[1][-1], 'receiver')

    def test_lag_and_old_take(self):
        rng = np.random.default_rng(1102)
        samples = rng.integers(-28000,28000,HZ,dtype='<i2')
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.svo"
            for magic, channels in ((b"SVO1",3),(b"SVO2",8)):
                take = struct.pack("<II",HZ,61) + bytes(61*channels) + samples.tobytes()
                path.write_bytes(struct.pack("<4sIIII",magic,1,234,20,len(take))+take)
                phrase = source(path,"ea",1.02145)
                with self.assertRaises(KeyError):
                    source(path,"ab",1.)
                actual = rng.normal(0,.022,3*HZ)
                burst = 2*HZ//3
                actual[15000:15000+burst] += .6*phrase[:burst]
                for expected, delay in ((.55,75.),(.65,-25.)):
                    observed, confidence = match(actual, phrase, expected)
                    self.assertGreater(confidence,.75)
                    self.assertAlmostEqual(observed, delay, places=3)
                self.assertLess(match(actual,phrase[::-1],.55)[1],.1)
                self.assertIsNone(match(actual,phrase,4.))
                self.assertEqual(match(actual*0.,phrase,.55)[1],0.)

