"""Exercise the same cue clock as Unreal against every packed line of dialogue."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

from Tools.audio import build_dialogue as studio


class TestSpeechDelivery(unittest.TestCase):
    def test_delivery(self):
        compiler = os.getenv("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not compiler:
            self.skipTest("requires a C++ compiler")
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "delivery")
            source = Path(__file__).with_name("speech_delivery.cpp")
            subprocess.run([compiler, "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-I", studio.ROOT / "Source/SpaceGame/Public", source, "-o", target], check=True)
            subprocess.run([target, *sorted(studio.DATA.glob("local_*.svo"))], check=True)

