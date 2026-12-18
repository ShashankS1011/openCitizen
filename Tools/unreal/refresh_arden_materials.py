"""Refresh the universal ground and the live Arden ground and forest materials."""
from pathlib import Path
import sys


def refresh():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import unreal as ue
    import refresh_planet_surface as base
    import specialize_ground as arden
    import install_sward as sward
    import install_arden_grove as grove
    import install_arden_crowns as crowns

    base.ground()
    base.arden()

    # Check the installed chain, including the materials selected when
    # the tree residency mask or crown atlas is unavailable.
    _, _, master = arden.graph(ue, arden.UNIVERSAL)
    _, _, living = arden.graph(ue, arden.ARDEN)
    if living != arden.specialize(master) or "float dryRunoff =" not in master:
        raise RuntimeError("Mismatched living-world surface")
    surface = sward.SURFACE
    trees = grove.FAMILY[surface]
    ground = sward.transform(living)
    forest = grove.transform(ground, surface)
    for suffix, code in ((surface, ground), (trees, forest), (crowns.FAMILY[trees], crowns.transform(forest, trees))):
        _, _, installed = arden.graph(ue, arden.ARDEN + suffix)
        if installed != code:
            raise RuntimeError("Ground verification failed for " + suffix)
    ue.log("[ArdenRefresh] Verified full ground, grass and canopy surfaces")


if __name__ == "__main__":
    refresh()
