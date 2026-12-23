"""Cross-check the final serialized district against surviving tower addresses."""

from collections import defaultdict

from ..uppers import profiles
from . import PREFIX, REBUILT, ROOFS, is_top


def check(plan, hosts):
    """Every joint must carry the right glazing, risers, upper shell and collision.

    Use the installed positions, including shared placements outside renewed
    blocks. The fit ledger alone cannot catch a misplaced tail or a dropped
    package after the survey.
    """
    frames = {}
    finishes = set()
    for host in hosts:
        if host.key not in ROOFS:
            continue
        pose = tuple(host.pose)
        if pose in frames:
            raise ValueError(f"Duplicate shaft at {pose}")
        frames[pose] = host
        style = profiles.RECIPES[host.key][0]
        finishes.update(
            p + style + suffix
            for p in (profiles.UPPER, profiles.RISER)
            for suffix in ("", "_low")
        )
    if not frames:
        raise ValueError("Missing tower survey")

    tracked = {
        i: k for i, k in enumerate(plan["block_part_ids"]) if is_top(k) or k in finishes
    }
    packages = set(plan["required"])
    for i, key in tracked.items():
        package = "/Game/Art/Modular/MeridianWorks/SM_" + key
        if plan["blocks"][i] != package + ".SM_" + key or package not in packages:
            raise ValueError("Changed upper mesh " + key)
        if is_top(key) and package + "_c" not in packages:
            raise ValueError("Missing upper collision " + key)
    attached = defaultdict(list)
    for i, _, *pose in plan["instances"]:
        if i in tracked:
            if tuple(pose) not in frames:
                raise ValueError(f"Detached {tracked[i]} at {pose}")
            attached[tuple(pose)].append(tracked[i])
    for pose, host in frames.items():
        keys = attached[pose]
        stem = PREFIX + ROOFS[host.key].tag + "_"
        tops = [k for k in keys if is_top(k) and k.startswith(stem)]
        if len(tops) != 1:
            raise ValueError(
                f"Expected one upper frame for tower {host.address}, got {keys}"
            )
        design = tops[0][len(stem) :]
        style = profiles.RECIPES[host.key][0]
        if design in REBUILT:
            style += "_low"
        elif design != "stock":
            raise ValueError(f"Unknown frame {design}")
        expected = [tops[0], profiles.UPPER + style, profiles.RISER + style]
        if sorted(expected) != sorted(keys):
            raise ValueError(f"Mismatched floors on tower {host.address}, got {keys}")
    return len(frames)
