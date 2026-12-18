"""Validate recording transfer with additions, revisions and removals."""
import struct
import unittest

from Tools.audio import build_dialogue as studio, dialogue_delta as delta


class TestBankTransfer(unittest.TestCase):
    def setUp(self):
        n = studio.RATE // 4
        frames = n // studio.SAMPLE_STEP + 1
        self.a = struct.pack("<II",n,frames) + bytes(frames*8+n*2)
        self.b = self.a[:-1] + b"\x24"
        self.base = studio.pack({5:self.a,6:self.a,10:self.a},b"SVO2")

    def test_edits(self):
        updated = studio.pack({1:self.b,5:self.a,10:self.b},b"SVO2")
        spec, data = delta.diff(delta.inventory(self.base),updated)
        self.assertEqual(spec["changed"],2)
        self.assertEqual(list(dict(delta.tracks(data))),[1,10])
        self.assertEqual(updated,delta.apply(self.base,spec,data))
        with self.assertRaises(ValueError):
            delta.apply(self.base,spec,data[:-1]+b"\xff")
        with self.assertRaises(ValueError):
            delta.apply(studio.pack({5:self.b},b"SVO2"),spec,data)

    def test_repeat_and_delete_only(self):
        for master in (self.base,studio.pack({5:self.a},b"SVO2")):
            spec, data = delta.diff(delta.inventory(self.base),master)
            self.assertEqual(data,b"")
            self.assertEqual(master,delta.apply(self.base,spec,data))
