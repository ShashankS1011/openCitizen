#!/usr/bin/env python3
"""Download the project's Unreal assets with the private link you were sent.

    python Tools/get_dev_content.py "<private link>"             everything needed to build and play
    python Tools/get_dev_content.py "<private link>" --sources   also the source models for the Blender tools
    python Tools/get_dev_content.py "<private link>" --check     only say what is missing or different

Works on Windows, Linux and macOS with plain Python 3.9 or newer. Run it again after an interruption or when a new link
arrives: it fetches only what is missing or has changed. Files of your own are never deleted; if you have changed a file
yourself, it is kept and named at the end (--overwrite takes the project's version instead).

The link is personal and works for up to seven days. The files behind it are under the licences of Epic Games and others
(see CREDITS.md): do not pass on the link or the files, and do not commit them.
"""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "Saved" / "dev_content_state.json"
GAME = ("Content/", "Plugins/MetaHumanCrowdContent/", "Tools/engine/")
SOURCES = ("SourceAssets/",)


def safe(path):
    """Only plain relative paths inside the asset folders: a list from the net must not write anywhere else."""
    parts = PurePosixPath(path).parts
    if not parts or path.startswith("/") or "\\" in path or ":" in path or any(p in ("..", ".") for p in parts):
        raise ValueError(f"The list names a path outside the project: {path!r}")
    if not path.startswith(GAME + SOURCES):
        raise ValueError(f"The list names a path outside the asset folders: {path!r}")
    return ROOT.joinpath(*parts)


def open_url(url, start=0):
    if not url.startswith("https://") and not url.startswith("http://127.0.0.1"):
        raise ValueError("Only https links are accepted")
    request = urllib.request.Request(url, headers={"User-Agent": "dev-content", **({"Range": f"bytes={start}-"} if start else {})})
    return urllib.request.urlopen(request, timeout=60)


def md5(path):
    digest = hashlib.md5()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class Expired(Exception):
    pass


def fetch(item, target, progress):
    part = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(5):
        have = part.stat().st_size if part.exists() else 0
        if have > item["size"]:
            part.unlink()
            have = 0
        try:
            if have < item["size"] or not part.exists():
                with open_url(item["url"], have) as reply, open(part, "ab" if have and reply.status == 206 else "wb") as out:
                    for block in iter(lambda: reply.read(1 << 20), b""):
                        out.write(block)
                        progress(len(block))
            if part.stat().st_size == item["size"] and md5(part) == item["md5"]:
                os.replace(part, target)
                return
            part.unlink()
        except urllib.error.HTTPError as problem:
            if problem.code == 403:
                raise Expired from problem
            if problem.code == 416 and part.exists():
                part.unlink()
        except OSError:
            pass
        time.sleep(2 ** attempt)
    raise OSError(f"could not be downloaded: {item['path']}")


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("link", help="the private link, in quotation marks")
    ask.add_argument("--sources", action="store_true", help="also the source models for the Blender tools")
    ask.add_argument("--check", action="store_true", help="only say what is missing or different")
    ask.add_argument("--overwrite", action="store_true", help="replace files that you have changed yourself")
    ask.add_argument("--jobs", type=int, default=8)
    args = ask.parse_args()

    try:
        with open_url(args.link) as reply:
            listing = json.loads(gzip.decompress(reply.read()))
    except urllib.error.HTTPError as problem:
        sys.exit("The link has expired or is incomplete (keep it in quotation marks). Ask for a new one." if problem.code in (400, 403)
                 else f"The link does not answer: {problem}")
    except (OSError, ValueError) as problem:
        sys.exit(f"The link could not be read: {problem}")

    known = json.loads(STATE.read_text()) if STATE.exists() else {}
    wanted = [i for i in listing["files"] if i["path"].startswith(GAME + (SOURCES if args.sources else ()))]
    todo, mine = [], []
    for item in wanted:
        target = safe(item["path"])
        if not target.exists():
            todo.append((item, target))
            continue
        stat = target.stat()
        before = known.get(item["path"])
        now = before[2] if before and before[:2] == [stat.st_size, stat.st_mtime_ns] else md5(target)
        known[item["path"]] = [stat.st_size, stat.st_mtime_ns, now, before[3] if before else None]
        if now == item["md5"]:
            known[item["path"]][3] = now
        elif args.overwrite or (before and before[3] == now):      # (as it was last fetched: the project has a newer one)
            todo.append((item, target))
        else:
            mine.append(item["path"])

    size = sum(i["size"] for i, _ in todo)
    print(f"Assets of {listing['version']}: {len(wanted)} files, {len(todo)} to fetch ({size / 1e9:.1f} GB)")
    if mine:
        print(f"{len(mine)} files differ from the project's and are kept (--overwrite replaces them), for example:")
        for path in mine[:10]:
            print("   ", path)
    if args.check:
        return 0
    free = shutil.disk_usage(ROOT).free
    if size > free - 5e9:
        sys.exit(f"Not enough room: {size / 1e9:.0f} GB to fetch, {free / 1e9:.0f} GB free on this disk")

    lock, done, began = threading.Lock(), [0, 0.0], time.time()

    def progress(count):
        with lock:
            done[0] += count
            if time.time() - done[1] > 2:
                done[1] = time.time()
                print(f"\r{done[0] / 1e9:7.2f} of {size / 1e9:.2f} GB   {done[0] / 1e6 / max(1, time.time() - began):5.0f} MB/s", end="", flush=True)

    failed, expired = [], False
    with ThreadPoolExecutor(max(1, min(args.jobs, 32))) as pool:
        jobs = {pool.submit(fetch, item, target, progress): (item, target) for item, target in todo}
        for job in as_completed(jobs):
            item, target = jobs[job]
            try:
                job.result()
                stat = target.stat()
                known[item["path"]] = [stat.st_size, stat.st_mtime_ns, item["md5"], item["md5"]]
            except Expired:
                expired = True
                for other in jobs:
                    other.cancel()
            except Exception as problem:      # (each is named below; the rest goes on)
                if not job.cancelled():
                    failed.append(str(problem))
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(known))
    print()
    if expired:
        sys.exit("The link expired on the way. Ask for a new one and run this again: what is here stays.")
    if failed:
        print("\n".join(failed[:20]))
        sys.exit(f"{len(failed)} files are missing. Run the same command again.")
    print("Complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
