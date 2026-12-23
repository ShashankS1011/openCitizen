"""Install the signs without writing of Mos Karris, beside the lettered ones.

Same hosts, finishes, collision and checks as import_kharis_type, another folder.
Nothing that is installed today is changed. Outside Unreal this only checks the GLBs.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import import_kharis_type as kit  # noqa: E402

kit.SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/kharis_quiet"
kit.FOLDER = "/Game/Art/Modular/KharisQuiet"
kit.DOC = "kharis_quiet_manifest.json"
kit.SCHEMA = "mos_karran_quiet_v1"
kit.VERSION = "kharis-quiet-v1"


def hosts(source):
    """The hosts are the same. The number of finishes and of triangles cut away differ from the lettered set."""
    parts = json.loads((source / kit.DOC).read_text())["parts"]
    known = {p["id"].removeprefix("ky01_"): (len(p["slots"]), sum(p.get("removed", []))) for p in parts}
    return tuple((*row[:4], *known[row[0]]) for row in kit.HOSTS)


if __name__ == "__main__":
    if "--source" in sys.argv:
        kit.SOURCE = Path(sys.argv[sys.argv.index("--source") + 1])
    kit.HOSTS = hosts(kit.SOURCE)
    kit.main()
