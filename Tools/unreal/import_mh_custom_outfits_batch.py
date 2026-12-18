#!/usr/bin/env python3
"""UE 5.8.4 Batch Importer: Imports both Custom MetaHuman Outfits in one single Editor session.

Imports:
  1. `/Game/MetaHumans/CustomOutfits/NavalOfficer/SKM_MH_NavalOfficer_Uniform` (Pass 4)
  2. `/Game/MetaHumans/CustomOutfits/Smuggler/SKM_MH_Smuggler_Outfit` (Han Solo Smuggler)
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import import_mh_naval_officer_uniform as officer_imp
import import_mh_smuggler_outfit as smuggler_imp


def main() -> int:
    rc1, rep1 = officer_imp.run_import(overwrite=True, dry_run=False)
    print(f"[CustomOutfitsBatch] NavalOfficer rc={rc1} imported={rep1.get('imported')} errors={rep1.get('errors')}")
    rc2, rep2 = smuggler_imp.run_import(overwrite=True, dry_run=False)
    print(f"[CustomOutfitsBatch] Smuggler rc={rc2} imported={rep2.get('imported')} errors={rep2.get('errors')}")
    print("[script] done")
    return 0 if (rc1 == 0 and rc2 == 0) else 1


if __name__ == "__main__":
    code = main()
    if code != 0:
        raise RuntimeError(f"import_mh_custom_outfits_batch failed (rc={code})")
