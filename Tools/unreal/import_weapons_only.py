"""Import only the redesigned ergonomic weapons (SM_rifle, SM_pistol) into UE 5.8."""

import os
import sys
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_content


def main():
    unreal.log("[weapons] importing redesigned ergonomic SM_rifle & SM_pistol...")
    build_content.build_weapons()
    unreal.log("[weapons] done")
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
