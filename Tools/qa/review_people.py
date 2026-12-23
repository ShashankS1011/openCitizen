#!/usr/bin/env python3
"""The people, weapons, ships and flight gallery of the local review library.

    review_people.py add <round> <folder of captures>...   file a round's pictures and films
    review_people.py render <group> <title> <picture>...   file model renders
    review_people.py caption <section> <stage> <title> <text> <good|work> <note>
    review_people.py headline <round> <stream> <title> <text>   what is new in this set, in a line
    review_people.py retire <round, stage, view or preview title>...   take outdated pictures off
    review_people.py retire <round>/<stage or view>...   only that take: a newer one of the same scene will show
    review_people.py build                                 write index.html, the front page

The front page is a feed: sets of pictures, newest first. A scene shows only in its newest take,
so an older one leaves by itself. A stream keeps its two newest sets, and sets older than 12 hours
go. Rounds and views whose names match "aside" in review_people.json (settings compared, crash
tests, the old form) never show: name such runs so. Files stay on disk.

Pictures are sorted by the stage number in their names (740_living_deck.png, crew_740_03.png,
film_760.mp4). Pictures in a round's "views" folder (880_03_valley.jpg) each get a card of their
own; caption one with 880_valley as its stage. Words are in review_people.json beside this file.
"""
import argparse
import fcntl
import html
import json
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "Saved/Review"
STORE = "people-ships"
WINDOW = 75*60  # seconds: takes this close together are one set
KEEP_SETS = 2  # of each stream
KEEP_HOURS = 12  # older sets go, but a stream keeps its newest
STAGE = re.compile(r"(?:^|[_-])(56[4-9]|57\d|[789]\d\d|(?:5[6-9]|6[0-7])(?=_wyvern))(?=[_.-]|$)")


def _shrink(source, target, width=1920, quality=88):
    from PIL import Image
    with Image.open(source) as picture:
        picture = picture.convert("RGB")
        if picture.width > width:
            picture = picture.resize((width, round(picture.height*width/picture.width)), Image.LANCZOS)
        target.parent.mkdir(parents=True, exist_ok=True)
        picture.save(target, quality=quality, optimize=True, progressive=True)


def _index(root):
    path = root/STORE/"index.json"
    return json.loads(path.read_text()) if path.is_file() else {"rounds": {}, "renders": []}


def _keep(root, index):
    path = root/STORE/"index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".tmp")
    fresh.write_text(json.dumps(index, indent=1))
    fresh.replace(path)


def _clone(source, target):
    # On the Mac both paths share one copy on disk.
    if subprocess.run(["cp", "-c", str(source), str(target)], capture_output=True).returncode:
        shutil.copyfile(source, target)


def add(root, name, folders):
    index = _index(root)
    entry = index["rounds"].setdefault(name, {"when": 0, "stages": {}})
    jobs = []
    for folder in map(Path, folders):
        views = folder/"views"
        for source in sorted(folder.iterdir())+(sorted(views.iterdir()) if views.is_dir() else []):
            stage = STAGE.search(source.stem)
            if not stage or source.suffix.lower() not in (".png", ".jpg", ".mp4") or not source.stat().st_size:
                continue
            film = source.suffix.lower() == ".mp4"
            target = root/STORE/name/(source.stem+(".mp4" if film else ".jpg"))
            if not target.is_file() or target.stat().st_mtime < source.stat().st_mtime:
                target.parent.mkdir(parents=True, exist_ok=True)
                jobs.append((_clone if film else _shrink, source, target))
            shots = entry["stages"].setdefault(stage[1], {"stills": [], "films": []})
            where = shots["films"] if film else shots.setdefault("views", []) if source.parent == views else shots["stills"]
            path = f"{STORE}/{name}/{target.name}"
            if path not in where:
                where.append(path)
                # The take in order, the stage's own closing still after it.
                where.sort(key=lambda p: (Path(p).name[:3].isdigit(), [int(n) for n in re.findall(r"\d+", Path(p).name)]))
            entry["when"] = max(entry["when"], source.stat().st_mtime)
    with ThreadPoolExecutor(4) as pool:
        for done in [pool.submit(*job) for job in jobs]:
            done.result()
    _keep(root, index)
    print(name, len(jobs), "new files,", len(entry["stages"]), "stages")


def render(root, group, title, pictures):
    index = _index(root)
    index["renders"] = [r for r in index["renders"] if (r["group"], r["title"]) != (group, title)]
    files = []
    for number, source in enumerate(map(Path, pictures)):
        slug = re.sub(r"\W+", "-", f"{group}-{title}").strip("-").lower()
        target = root/STORE/"renders"/f"{slug}-{number:02d}.jpg"
        _shrink(source, target, 2400, 90)
        files.append(f"{STORE}/renders/{target.name}")
    index["renders"].append({"group": group, "title": title, "files": files, "when": time.time()})
    _keep(root, index)
    print(group, "/", title, len(files), "pictures")


def caption(section, stage, title, text, state, note):
    path = HERE/"review_people.json"
    words = json.loads(path.read_text(encoding="utf-8"))
    if state not in ("good", "work"):
        raise SystemExit("state is good or work")
    if "_" in stage:
        # One view of a round, 880_valley for views/880_03_valley.jpg.
        words.setdefault("views", {})[stage] = [title, text, state, note]
        section = words["sections"][0]["title"]
    home = next((s for s in words["sections"] if s["title"] == section), None)
    if home is None:
        raise SystemExit("sections: "+", ".join(s["title"] for s in words["sections"]))
    if "_" not in stage:
        home["stages"][stage] = [title, text, state, note]
    fresh = path.with_suffix(".tmp")
    fresh.write_text(json.dumps(words, indent=1, ensure_ascii=False), encoding="utf-8")
    fresh.replace(path)


def _plain(name):
    said = re.sub(r"^\d+_(?:\d+_)?", "", name).replace("_", " ").strip()
    return said[:1].upper()+said[1:]


def _view(path):
    return re.sub(r"^(\d+)_\d+_", r"\1_", Path(path).stem)


def build(root):
    """The front page: sets of pictures, newest first, each scene only in its newest take."""
    index, words = _index(root), json.loads((HERE/"review_people.json").read_text(encoding="utf-8"))
    aside = re.compile(words["aside"])
    gone, views_said, heads = set(words.get("retired", [])), words.get("views", {}), words.get("headlines", {})
    said = {stage: text for s in words["sections"] for stage, text in s["stages"].items()}
    part = {stage: s["title"] for s in words["sections"] for stage in s["stages"]}
    home = {t: s["title"] for s in words["streams"] for t in s.get("sections", [])}

    def stream_of(stage):
        if stage in part and part[stage] in home:
            return home[part[stage]]
        return next((s["title"] for s in words["streams"] if any(a <= int(stage) <= b for a, b in s.get("stages", []))), "Everything else")

    seen, shown = set(), []
    for name, entry in sorted(index["rounds"].items(), key=lambda r: -r[1]["when"]):
        if aside.match(name) or name in gone:
            continue
        for stage, shots in sorted(entry["stages"].items(), key=lambda s: int(s[0])):
            takes = {_view(p): ([p], []) for p in shots.get("views", []) if not aside.search(_view(p))}
            if shots["films"] or (shots["stills"] and not shots.get("views")):
                takes[stage] = ([] if shots.get("views") else shots["stills"], shots["films"])
            for key, (stills, films) in takes.items():
                if key in seen or key in gone or f"{name}/{key}" in gone:
                    continue
                seen.add(key)
                words_ = views_said.get(key) if key != stage else said.get(stage)
                plain = _plain(key) if key != stage else _plain(next((Path(p).stem for p in stills+films if Path(p).stem[:3].isdigit()), "Scene "+stage))
                title, text, state, note = (list(words_ or [plain])+["", "", ""])[:4]
                shown.append({"stream": stream_of(stage), "round": name, "when": entry["when"], "part": part.get(stage, ""), "preview": False,
                              "card": {"id": key, "title": title, "text": text, "state": state, "note": note, "stills": stills, "films": films}})
    groups = {g: s["title"] for s in words["streams"] for g in [s["title"], *s.get("groups", [])]}
    for item in sorted(index["renders"], key=lambda r: -r["when"]):
        if item["title"] not in gone:
            shown.append({"stream": groups.get(item["group"], "Everything else"), "round": "", "when": item["when"], "part": "", "preview": True,
                          "card": {"id": "", "title": item["title"], "text": "", "state": "", "note": "", "stills": item["files"], "films": []}})

    # Takes of one stream from about the same time are one set.
    sets = []
    for one in sorted(shown, key=lambda s: -s["when"]):
        kin = [s for s in sets if (s["stream"], s["preview"]) == (one["stream"], one["preview"])]
        if kin and kin[-1]["when"]-one["when"] < WINDOW:
            kin[-1]["takes"].append(one)
            continue
        older = one["when"] < time.time()-KEEP_HOURS*3600
        if len(kin) >= KEEP_SETS or (older and kin):
            continue
        sets.append({"stream": one["stream"], "preview": one["preview"], "when": one["when"], "takes": [one]})
    data, pictures, films = [], 0, 0
    for s in sets:
        head = next((heads[t["round"]] for t in s["takes"] if t["round"] in heads and heads[t["round"]][0] == s["stream"]), None)
        parts = list(dict.fromkeys(t["part"] for t in s["takes"] if t["part"]))
        title = head[1] if head else "Previews of parts being built" if s["preview"] else ", ".join(parts[:2]) or s["stream"]
        text = head[2] if head else "Made outside the game, so this is not how it looks in play." if s["preview"] else ""
        cards = [t["card"] for t in s["takes"]]
        for path in [p for c in cards for p in c["stills"]+c["films"]]:
            if not (root/path).is_file():
                raise SystemExit("missing "+path)
        pictures += sum(len(c["stills"]) for c in cards)
        films += sum(len(c["films"]) for c in cards)
        data.append({"stream": s["stream"], "preview": s["preview"], "when": s["when"], "title": title, "text": text, "cards": cards})
    page = (HERE/"review_people.html.in").read_text(encoding="utf-8")
    summary = f"Updated {time.strftime('%b %-d, %H:%M')}"
    page = page.replace("@@SUMMARY@@", html.escape(summary))
    page = page.replace("@@DATA@@", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    for name in ("index.html", "people-and-ships.html"):
        fresh = root/(name+".tmp")
        fresh.write_text(page, encoding="utf-8")
        fresh.replace(root/name)
    print("Saved", root/"index.html", len(data), "sets,", sum(len(d["cards"]) for d in data), "scenes,", pictures, "pictures,", films, "films")


def headline(name, stream, title, text):
    path = HERE/"review_people.json"
    words = json.loads(path.read_text(encoding="utf-8"))
    if stream not in [s["title"] for s in words["streams"]]:
        raise SystemExit("no such stream: "+stream)
    words.setdefault("headlines", {})[name] = [stream, title, text]
    path.write_text(json.dumps(words, indent=1, ensure_ascii=False)+"\n", encoding="utf-8")


def retire(names):
    path = HERE/"review_people.json"
    words = json.loads(path.read_text(encoding="utf-8"))
    words["retired"] = sorted(set(words.get("retired", [])) | set(names))
    path.write_text(json.dumps(words, indent=1, ensure_ascii=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--root", type=Path, default=ROOT)
    jobs = cli.add_subparsers(dest="job", required=True)
    one = jobs.add_parser("add")
    one.add_argument("round")
    one.add_argument("folders", nargs="+")
    two = jobs.add_parser("render")
    two.add_argument("group")
    two.add_argument("title")
    two.add_argument("pictures", nargs="+")
    six = jobs.add_parser("caption")
    for name in ("section", "stage", "title", "text", "state", "note"):
        six.add_argument(name)
    seven = jobs.add_parser("headline")
    for name in ("round", "stream", "title", "text"):
        seven.add_argument(name)
    eight = jobs.add_parser("retire")
    eight.add_argument("names", nargs="+")
    jobs.add_parser("build")
    args = cli.parse_args()
    # Several workers file pictures here: one at a time.
    gate = open(args.root/STORE/".lock", "w")
    fcntl.flock(gate, fcntl.LOCK_EX)
    if args.job == "add":
        add(args.root, args.round, args.folders)
    elif args.job == "render":
        render(args.root, args.group, args.title, args.pictures)
    elif args.job == "caption":
        caption(args.section, args.stage, args.title, args.text, args.state, args.note)
    elif args.job == "headline":
        headline(args.round, args.stream, args.title, args.text)
    elif args.job == "retire":
        retire(args.names)
    else:
        build(args.root)
