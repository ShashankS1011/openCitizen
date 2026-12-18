#!/usr/bin/env python3
"""Compatibility shim re-exporting `Tools/sites/city_gen/interior_variant_multiplier.py`.

All reusable SpaceGame procedural city engines live under `Tools/sites/city_gen/`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from city_gen.interior_variant_multiplier import *  # noqa: F401, F403, E402
from city_gen.interior_variant_multiplier import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
