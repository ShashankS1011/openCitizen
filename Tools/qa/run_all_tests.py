#!/usr/bin/env python3
"""Runs every Python test file of the project by itself and lists what fails.

    python3 Tools/qa/run_all_tests.py [--only WORD] [--jobs 3] [--out FOLDER]

Each file gets its own process and time limit, so one that hangs or lacks a package does not hide the others.
The city tests need shapely: where it is not installed, the copy in Intermediate/Flight/city41/lib is used.
Each file's output goes to FOLDER (Saved/Tests), with the results as result.json. Returns 1 if anything fails.
"""
import argparse, importlib.util, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPARE = ROOT / "Intermediate/Flight/city41/lib"


def run(path, out, limit, env):
    name = ".".join(path.relative_to(ROOT).with_suffix("").parts)
    begun = time.time()
    try:
        done = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=ROOT, env=env,
                              capture_output=True, text=True, timeout=limit)
        text, code = done.stdout + done.stderr, done.returncode
    except subprocess.TimeoutExpired as late:
        text = "".join(t.decode("utf8", "replace") if isinstance(t, bytes) else t or "" for t in (late.stdout, late.stderr))
        code = "over time"
    (out / f"{name}.txt").write_text(text)
    ran = re.search(r"Ran (\d+) test", text)
    why = [line for line in text.splitlines() if re.match(r"\w*(Error|Exception|Failure)\b", line)]
    return {"file": str(path.relative_to(ROOT)), "code": code, "ran": int(ran[1]) if ran else 0,
            "bad": re.findall(r"^(?:FAIL|ERROR): (\S+)", text, re.M), "why": why[-1][:200] if why else "",
            "seconds": round(time.time() - begun, 1)}


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--only", default="")
    ask.add_argument("--jobs", type=int, default=3)
    ask.add_argument("--limit", type=int, default=300)
    ask.add_argument("--out", type=Path, default=ROOT / "Saved/Tests")
    told = ask.parse_args()
    told.out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if not importlib.util.find_spec("shapely") and SPARE.is_dir():
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [env.get("PYTHONPATH"), str(SPARE)]))
    files = sorted(p for p in (ROOT / "Tools").rglob("test_*.py") if told.only in p.name)
    if not files:
        sys.exit("no such test file")
    with ThreadPoolExecutor(told.jobs) as pool:
        results = list(pool.map(lambda p: run(p, told.out, told.limit, env), files))
    (told.out / "result.json").write_text(json.dumps(results, indent=1))
    bad = [r for r in results if r["code"] != 0]
    print(f"{len(results)} files, {sum(r['ran'] for r in results)} tests; {len(bad)} files fail")
    for r in bad:
        print(f"  {r['file']} ({r['seconds']} s) {', '.join(r['bad'][:4])}\n      {r['why']}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
