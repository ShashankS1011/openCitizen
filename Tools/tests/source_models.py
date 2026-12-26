"""Tests that measure built models say so. The models are made by the city's generator and are not in the repository.

    @needs_models("loc_kit/urban_street_kit")        on a test or on a whole class; folders or files below SourceAssets/generated

Where one of them was never built the test is skipped, and the line names it. A folder that is there but lacks a file is a fault as before.
"""
from __future__ import annotations

from pathlib import Path
import unittest

MODELS = Path(__file__).resolve().parents[2]/"SourceAssets/generated"


def needs_models(*names: str, root: Path = MODELS):
    gone = [n for n in names if not (root/n).exists()]
    return unittest.skipIf(gone, "needs source models that are not built here: "+", ".join(gone))
