#!/usr/bin/env python3
"""Compile-check SpaceGame sources on a Mac in seconds, without building or starting Unreal.

    python3 Tools/check_syntax.py Source/SpaceGame/Private/SpaceBattle.cpp [...]

Runs clang with -fsyntax-only over the settings and precompiled header left by the last Mac editor build.
Reflected headers may have moved on since then, so their generated headers are copied to a scratch folder
and the line numbers in them brought up to date. A brand new UCLASS gets a stand-in. For an up to date set,
copy Intermediate/Build/<platform>/UnrealEditor/Inc/SpaceGame/UHT/*.generated.h from the build machine and
pass its folder with --generated. This finds errors in C++. It does not run UnrealHeaderTool or link.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (A second checkout may borrow the settings of one that has been built: SPACE_MAC_BUILD=<that checkout>/Intermediate/Build/Mac.)
BUILD = Path(os.environ.get("SPACE_MAC_BUILD") or ROOT / "Intermediate/Build/Mac").resolve()
PLUGINS = ["Animation/PoseSearch", "Animation/MotionTrajectory", "Animation/MotionWarping", "Animation/IKRig", "Animation/RigLogic",
           "Animation/ControlRig", "Chooser", "ChaosCloth", "ChaosClothAsset", "FX/Niagara", "Runtime/HairStrands", "Runtime/RigVM"]
RUNTIME = ["AnimGraphRuntime", "VectorVM"]


def body_lines(text):
    return [i for i, line in enumerate(text.split("\n"), 1) if re.match(r"\s*GENERATED(_UCLASS|_USTRUCT)?_BODY\(\)", line)]


def refresh(header, source, out):
    name, text = header.stem, header.read_text()
    if name + ".generated.h" not in text:
        return
    lines, found = body_lines(text), source / (name + ".generated.h")
    if found.exists():
        code = found.read_text()
        old = sorted(int(n) for n in re.findall(r"#define FID_\w+?_h_(\d+)_GENERATED_BODY", code))
        if len(old) != len(lines):
            print(f"note: {name}.h has a new or removed reflected type; expect false errors about it")
        moved = dict(zip(old, lines))
        code = re.sub(r"(FID_\w+?_h_)(\d+)(_\w+)", lambda m: f"{m[1]}{moved.get(int(m[2]), int(m[2]))}{m[3]}", code)
        code = re.sub(r"#define FID_\w+_PROLOG.*\n", "", code)
        file_id = re.search(r"#define CURRENT_FILE_ID (\w+)", code)[1]
    else:
        file_id = f"FID_{name}_h"
        code = f"#undef CURRENT_FILE_ID\n#define CURRENT_FILE_ID {file_id}\n"
        for line in lines:
            above = "\n".join(text.split("\n")[:line])
            own, base = re.findall(r"class (?:\w+_API )?([UA]\w+)\s*(?:final)?\s*:\s*public (\w+)", above)[-1]
            code += (f"#define {file_id}_{line}_GENERATED_BODY public: typedef {base} Super; typedef {own} ThisClass; static UClass* StaticClass(); "
                     f"{own}(const FObjectInitializer&); static void __DefaultConstructor(const FObjectInitializer& X) "
                     f"{{ new ((EInternal*)X.GetObj()) {own}; }} void* operator new(size_t, EInternal* M) {{ return M; }} private:\n")
    code += "\n" + "".join(f"#define {file_id}_{i}_PROLOG\n" for i, line in enumerate(text.split("\n"), 1) if re.match(r"\s*(UCLASS|UINTERFACE|USTRUCT)\(", line))
    (out / (name + ".generated.h")).write_text(code)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("files", nargs="+")
    ask.add_argument("--generated", type=Path, default=BUILD / "UnrealEditor/Inc/SpaceGame/UHT")
    ask.add_argument("--jobs", type=int, default=3)
    ask.add_argument("--define", action="append", default=[], help="try a switch without touching a header, e.g. SPACE_FULL_SIZE_WORLDS=1")
    args = ask.parse_args()
    saved = BUILD / "arm64/UnrealEditor/Development/SpaceGame/SpaceBattle.cpp.o.rsp"
    if not saved.exists():
        sys.exit("no saved compile settings: the editor has never been built on this Mac")
    # The settings name full paths: this checkout's sources and headers are to be read, not those of the one that was built.
    settings = saved.read_text().replace(f"{BUILD.parents[2]}/Source", f"{ROOT}/Source").split("\n")
    engine = Path(os.environ.get("UNREAL_ENGINE") or "/Users/Shared/Epic Games/UE_5.8") / "Engine"
    if not engine.is_dir():
        sys.exit(f"no engine at {engine}: set UNREAL_ENGINE")
    skip = ("-MD", "-o ", "-c", '"/', "-gdwarf")
    common = [line for line in settings if line and not line.startswith(skip)]
    modules, include = set(RUNTIME), []
    for plugin in PLUGINS:
        base = engine / "Plugins" / plugin
        modules |= {Path(b).name[:-len(".Build.cs")] for b in glob.glob(f"{base}/Source/**/*.Build.cs", recursive=True)}
        for folder in glob.glob(f"{base}/Source/*"):
            include += [p for p in (folder, *(f"{folder}/{s}" for s in ("Public", "Classes", "Internal"))) if os.path.isdir(p)]
        include += glob.glob(f"{base}/Intermediate/Build/Mac/UnrealEditor/Inc/*/UHT")
    include += [f"{engine}/Source/Runtime/{m}/Public" for m in RUNTIME] + glob.glob(f"{engine}/Plugins/Runtime/GeometryCache/Source/GeometryCache/*/")
    include += [p for m in (*RUNTIME, "GeometryCache") for p in glob.glob(f"{engine}/Intermediate/Build/Mac/UnrealEditor/Inc/{m}/UHT")]
    modules |= {"GeometryCache", "NiagaraVertexFactories", "VVM"}
    extra = [f'-I"{p}"' for p in include] + [f"-D{d}" for d in args.define] + [f"-D{m.upper()}{kind}_API=" for m in sorted(modules) for kind in ("", "_NON_ATTRIBUTED")] + [
        "-Wno-shadow",
        # Errors for the Linux build, silent in the Mac settings.
        *("-Werror="+w for w in ("logical-op-parentheses", "parentheses", "bitfield-enum-conversion", "delete-non-virtual-dtor", "enum-conversion",
          "unreachable-code-aggressive", "reorder-ctor", "sometimes-uninitialized", "uninitialized", "return-type", "misleading-indentation", "unused-value", "unused-result")),
        "-Wno-enum-float-conversion", "-Wno-enum-enum-conversion", "-Wno-deprecated-anon-enum-enum-conversion"]
    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        for header in (ROOT / "Source/SpaceGame").rglob("*.h"):
            refresh(header, args.generated, scratch)

        # The engine's own Mac header silences this one for everything after it, whatever the settings say; on Linux it stops the build.
        strict = scratch / "LinuxStrict.h"
        strict.write_text('#pragma once\n#include "HAL/Platform.h"\n#pragma clang diagnostic error "-Wlogical-op-parentheses"\n')

        headers = {h.name for h in (ROOT / "Source/SpaceGame").rglob("*.h")}

        def check(file):
            file = Path(file).resolve()
            listing = scratch / (file.name + ".rsp")
            listing.write_text("\n".join(["-fsyntax-only", "-ferror-limit=40", f'-I"{scratch}"', *common, *extra, f'-include "{strict}"', f'"{file}"']))
            run = subprocess.run(["xcrun", "clang++", f"@{listing}"], cwd=engine / "Source", capture_output=True, text=True)
            code, said = run.returncode, re.sub(r"\x1b\[[0-9;]*[mK]", "", run.stderr)
            # The build tool wants a file's own header first.
            first = re.search(r'^\s*#include\s+"([^"]+)"', file.read_text(), re.M)
            if file.stem + ".h" in headers and first and Path(first[1]).name != file.stem + ".h":
                code, said = code or 1, f"{file.name}: error: {file.stem}.h has to be the first header included\n" + said
            return file.name, code, said

        bad = 0
        with ThreadPoolExecutor(args.jobs) as pool:
            for name, code, said in pool.map(check, args.files):
                print(f"{'ok    ' if code == 0 else 'FAILED'}  {name}")
                if code:
                    bad += 1
                    print("\n".join([line for line in said.split("\n") if "error" in line][:16]) or said[:1500])
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
