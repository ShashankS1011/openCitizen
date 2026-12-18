#!/usr/bin/env python3
"""Stage project-local alternatives to known UE 5.8 view-space shader calculations.

    stamp=$(python3 -B Tools/qa/stage_view_shaders.py ~/UnrealEngine/Engine gather)
    # Add "-AdditionalCookerOptions=-SpaceViewShaders=$stamp" to BuildCookRun.

Omit AdditionalCookerOptions for the stock engine. Use a distinct staging directory
for each package. The hashed trees are scratch data under project Intermediate.
Never check these engine sources into the project or transfer between hosts.
"""
import argparse
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

if __package__:
    from . import view_shader_edits as edits
else:
    import view_shader_edits as edits

PROJECT = Path(__file__).resolve().parents[2]
MODES = {"gather": edits.GATHER, "probe": edits.TRACE, "reflection": edits.REFLECT,
         "velocity": edits.VELOCITY, "weights": edits.BRDF, "filter": edits.FILTER}


def patch(source, raw, revision, replacements):
    if hashlib.sha256(raw).hexdigest() != revision:
        raise ValueError(f"{source} differs from the verified engine revision")
    for original, replacement in replacements:
        previous = original.encode()
        if not previous or raw.count(previous) != 1 or original == replacement:
            raise ValueError(f"{source} has an invalid or ambiguous substitution")
        raw = raw.replace(previous, replacement.encode())
    return raw


def stage(engine, modes, project=PROJECT):
    """Return the content ID only after all inputs and substitutions pass."""
    if not modes or any(mode not in MODES for mode in modes):
        raise ValueError("Select at least one known shader correction")
    known = {**edits.world_position_edits(), **edits.companion_gather_edits()}
    targets = {MODES[key]: known[MODES[key]] for key in modes}
    private = engine.resolve() / "Shaders/Private"
    dest = project.resolve() / "Intermediate/SpaceViewShaders"
    if dest.resolve().is_relative_to(engine.resolve()):
        raise ValueError("The shader staging directory must be outside the installed engine")
    groups = sorted({path.split("/", 1)[0] for path in targets})
    for rel in targets:
        if not (private / rel).is_file():
            raise FileNotFoundError(private / rel)

    dest.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="view-", dir=dest))
    changed = set()
    entries = {}
    try:
        for group in groups:
            for source in sorted((private / group).rglob("*")):
                if source.is_symlink():
                    raise ValueError(f"Unexpected symbolic link in shader source tree {source}")
                if not source.is_file() or source.name.startswith("."):
                    continue
                rel = source.relative_to(private).as_posix()
                if any(c.isspace() for c in rel) or "Generated" in source.relative_to(private).parts:
                    raise ValueError(f"Unsupported source path {source}")
                raw = source.read_bytes()
                out = raw
                if rel in targets:
                    out = patch(rel, raw, *targets[rel])
                    if out == raw:
                        raise ValueError(f"No change to {rel}")
                    changed.add(rel)
                target = staging / rel
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(out)
                entries[rel] = (hashlib.sha1(raw).hexdigest(), hashlib.sha1(out).hexdigest())

        if changed != targets.keys():
            raise ValueError(f"Missing substitutions {targets.keys() - changed}")
        rows = "".join(f"{before} {after} {rel}\n" for rel, (before, after) in entries.items()).encode()
        stamp = hashlib.sha1(rows).hexdigest()
        (staging / "sources.txt").write_bytes(rows)
        result = dest / stamp
        if result.exists():
            # Repeating the same setup verifies any previous staged data.
            if result.is_symlink() or any(p.is_symlink() for p in result.rglob("*")):
                raise ValueError(f"Unexpected link under {result}")
            files = {p.relative_to(result).as_posix() for p in result.rglob("*") if p.is_file()}
            if files != set(entries) | {"sources.txt"} or any(
                    (result / rel).read_bytes() != (staging / rel).read_bytes() for rel in files):
                raise ValueError(f"Existing shader trial {result} was modified")
        else:
            staging.rename(result)
        print(f"Staged {len(entries)} sources with {len(changed)} changes in {result}", file=sys.stderr)
        return stamp
    finally:
        if staging.exists():
            shutil.rmtree(staging)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    parser.add_argument("modes", nargs="+", choices=MODES)
    args = parser.parse_args()
    print(stage(args.engine, args.modes))
