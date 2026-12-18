"""Test the in-game serving and animation clock without launching Unreal."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class TestRefreshment(unittest.TestCase):
    def test_portion(self):
        compiler = os.getenv("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not compiler:
            self.skipTest("requires a C++ compiler")
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "portion")
            source = Path(__file__).with_name("refreshment.cpp")
            subprocess.run([compiler, "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-I", ROOT / "Source/SpaceGame/Public", source, "-o", target], check=True)
            subprocess.run([target], check=True)

