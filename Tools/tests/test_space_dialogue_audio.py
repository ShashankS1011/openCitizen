"""Check packaged spoken lines and the small binary/pose contract without a model."""
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import wave

from Tools.audio import build_dialogue as studio


class TestResidentDialogueAudio(unittest.TestCase):
    def setUp(self):
        samples = studio.RATE
        frames = samples // studio.SAMPLE_STEP + 1
        self.take = struct.pack("<II", samples, frames) + bytes(frames*3 + samples*2)
        self.blob = studio.pack({4:self.take, 6:self.take})

    def test_catalog(self):
        lines = studio.script()
        self.assertEqual(len(set(lines.values())), len(lines))
        self.assertGreaterEqual(len(lines), 466)
        self.assertIn("Stay right there. I'll come to you.", lines.values())
        self.assertIn("Oh, hey. Can you hear me all right?", lines.values())
        self.assertNotIn("Could we exchange call signs?", lines.values())
        self.assertIn("Sure. Come on, I'll introduce you.", lines.values())
        self.assertIn("Over here! I'll wait for you.", lines.values())
        self.assertIn("She waved from the street this morning. First day at the flower market.", lines.values())
        self.assertIn("I sell an awful lot of white flowers just before the night ferry comes in.", lines.values())
        self.assertNotIn("Who gets up that early?", lines.values())
        self.assertIn("Same yellow buckle. Other foot.", lines.values())
        self.assertIn("You'd get on with the people upstairs.", lines.values())
        self.assertNotIn("Who lost those boots?", lines.values())
        self.assertNotIn("Give them to the school.", lines.values())
        self.assertNotIn("Leave the pair on the fence.", lines.values())
        self.assertIn("He came past in the rain yesterday. Still saw me.", lines.values())
        self.assertNotIn("How fast was she?", lines.values())
        for code, words in lines.items():
            self.assertEqual(studio.key(words), code)
        for i in range(len(studio.CAST)):
            path = studio.DATA / f"local_{i}.svo"
            with self.subTest(cast=i):
                self.assertGreater(studio.check(path.read_bytes(), lines), 300.)

    def test_timing(self):
        self.assertEqual(studio.check(self.blob), 2.)
        with TemporaryDirectory() as folder:
            dst = Path(folder) / "one.wav"
            studio.audition(self.blob, 4, dst)
            with wave.open(str(dst)) as sample:
                self.assertEqual(sample.getnframes(), studio.RATE)
                self.assertEqual(sample.getnchannels(), 1)
                self.assertEqual(sample.getframerate(), 24000)
                self.assertEqual(sample.getsampwidth(), 2)
            with self.assertRaises(ValueError):
                studio.audition(self.blob, 24, dst)

    def test_lip_targets(self):
        for token in "mpb":
            jaw, rounding, press = studio.shape(token)
            self.assertGreater(press, .9)
            self.assertEqual(jaw + rounding, 0.)
        self.assertEqual(studio.shape(" "), (0., 0., 0.))
        self.assertGreater(studio.shape("a")[0], studio.shape("u")[0])
        self.assertGreater(studio.shape("u")[1], studio.shape("e")[1])

    def test_aligned_phonemes(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("requires NumPy for the offline speech performance baker")
        phones = "θabiefslou"
        ticks = np.full(len(phones)+2, 5)
        samples = np.arange(ticks.sum()*600)
        waveform = .24*np.sin(2*np.pi*140*samples/studio.RATE)
        piece = SimpleNamespace(phonemes=phones, pred_dur=SimpleNamespace(numpy=lambda: ticks),
                                audio=SimpleNamespace(numpy=lambda: waveform))
        take = studio.performance(piece, {c:i for i,c in enumerate(phones)})
        size, count = struct.unpack_from("<II", take)
        self.assertEqual(size, len(samples))
        poses = np.frombuffer(take, dtype="uint8", count=count*8, offset=8).reshape(-1, 8)
        self.assertFalse(poses[[0, -1]].any())
        self.assertTrue((poses.max(axis=0) > 155).all())
        def centre(c):
            return poses[round(((1.5+phones.index(c))*3000-1080)/studio.SAMPLE_STEP)]
        self.assertEqual(centre("b")[:7].tolist(), [0,0,245,0,0,0,0])
        self.assertGreater(centre("θ")[5], 200)
        self.assertGreater(centre("f")[6], 200)
        self.assertGreater(centre("s")[3], centre("a")[3])
        self.assertGreater(centre("l")[4], centre("i")[4])
        self.assertGreater(centre("i")[3], centre("u")[3])
        blob = studio.pack({3:take}, b"SVO2")
        self.assertEqual(studio.check(blob), size/studio.RATE)
        with TemporaryDirectory() as folder:
            dst = Path(folder) / "voice.wav"
            studio.audition(blob, 3, dst)
            with wave.open(str(dst)) as source:
                self.assertEqual(source.readframes(size), take[8+8*count:])
        with self.assertRaises(ValueError):
            studio.check(b"SVO1"+blob[4:])
        with self.assertRaises(ValueError):
            studio.check(b"SVO3"+blob[4:])
        waveform[:] = 0.
        with self.assertRaises(ValueError):
            studio.performance(piece, {c:i for i,c in enumerate(phones)})

    def test_prominence(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("requires NumPy for the offline speech performance baker")
        seconds = np.arange(studio.RATE) / studio.RATE
        x = .1 * np.sin(2*np.pi*np.where(seconds < .7, 130, 208)*seconds)
        level = np.sqrt(np.mean(x.reshape(-1, studio.SAMPLE_STEP)**2, axis=1))
        emphasis = studio.prominence(x, level)
        self.assertGreater(emphasis[-9], emphasis[15]+.14)
        self.assertFalse(studio.prominence(x*0, level*0).any())

    def test_incomplete_and_corrupt(self):
        for offset in (0,4,12,20,24,28,32,36,40):
            corrupted = bytearray(self.blob)
            corrupted[offset] ^= 2
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                studio.check(corrupted, {4,6})
        for count in (0,4,8,12,24,32,len(self.blob)-1):
            with self.subTest(count=count), self.assertRaises(ValueError):
                studio.check(self.blob[:count])
        with self.assertRaises(ValueError):
            studio.check(self.blob, {4,7})


if __name__ == "__main__":
    unittest.main()
