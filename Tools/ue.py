#!/usr/bin/env python3
"""One entry point for driving Unreal from the terminal.

    python3 Tools/ue.py build                 compile the editor target
    python3 Tools/ue.py content               regenerate materials and imported assets
    python3 Tools/ue.py test                  run the automation tests without a renderer
    python3 Tools/ue.py shots [SPEC]          launch the game and capture screenshots
    python3 Tools/ue.py play                  launch the game: on foot at the outpost, beside the ship on its pad
    python3 Tools/ue.py descent [SECONDS]     fly from 250 km to the ground, with pictures and frame times
    python3 Tools/ue.py walk                  a scripted player walks, runs, jumps, shoots and carries a crate
    python3 Tools/ue.py ship                  a scripted player boards the ship, flies it up and walks about in flight
    python3 Tools/ue.py space                 a scripted pilot fires the guns, climbs to space, uses the map, cruises, and jumps to the station, the giant, the moon and home
    python3 Tools/ue.py trade                 a scripted player buys produce at the outpost, takes a job, flies to the station, sells, fits a mining laser, hires crew
    python3 Tools/ue.py systems               checks items, ship machinery, factions and people, mends an engine by hand, and takes a picture of every panel
    python3 Tools/ue.py city                  checks the port city of Meridian is there and peopled, and takes pictures round it
    python3 Tools/ue.py people                watches a place's people go about their day, a raid on it on foot, and the crew following and fighting
    python3 Tools/ue.py carrier               buys the Bastion carrier at Meridian, stows three fighters, sends them out and calls them home
    python3 Tools/ue.py moon                  sets the ship down on the moon Pale, walks out on to it, and takes off again
    python3 Tools/ue.py cinder                the same on Cinder, the scorched inner world
    python3 Tools/ue.py hale                  the same on Hale, the giant's ice moon
    python3 Tools/ue.py wing                  gives a hired pilot a laid-up fighter, takes off, and lets her fight two raiders on the player's wing
    python3 Tools/ue.py anchorage             checks the Ringers' Guild refinery station is there and peopled, and takes pictures round it
    python3 Tools/ue.py tycho                 checks the Concord base on the moon is there and peopled, stands the ship on its pad, and walks in its hall
    python3 Tools/ue.py kiln                  the same at the Kiln, the Guild's claim on Cinder
    python3 Tools/ue.py fight                 a scripted pilot jumps to the rocks, mines one, fights two raiders, and loses the ship
    python3 Tools/ue.py ground                a scripted player fights the raiders at their camp with the rifle, and is shot down
    python3 Tools/ue.py load                  writes a kept game (landed at the station) and checks that the game starts from it
    python3 Tools/ue.py siege                 the player's host lays siege to Fallow; its garrison comes up over it, is shot down, and Fallow falls
    python3 Tools/ue.py loadaway              a game kept at a port in another system starts there again
    python3 Tools/ue.py port                  a stand-in port of another system: up its ramp on foot, and a pirate raid on it beaten off
    python3 Tools/ue.py fleet                 a fleet battle: the player as fleet captain, orders, carriers, a boarding, fought to its end
    python3 Tools/ue.py fleetworld            a fleet battle from the world: two hosts meeting over Fallow, then the player's host laying siege to it
    python3 Tools/ue.py skirmish              a small fight as an engagement: raiders on a bounty taken in as they are, help by jump, a raider joining
    python3 Tools/ue.py boarders              the ship's company against boarders: holding doors, orders (Y), the wounded tended, prisoners taken and handed over
    python3 Tools/ue.py kit [SITE]            a place laid out from building blocks (Tools/sites/sitegen.py) stood where the outpost is: solid, peopled, photographed
    python3 Tools/ue.py citadel               aboard the Citadel in flight: her hangar's doors worked, her lifts ridden from the hangar deck to deck B and up the tower to the bridge
    python3 Tools/ue.py look                  pictures of the game's look: ships over the planet, gunfire, a ship blowing up, the sun, the limb (no checks; frame times logged)
    python3 Tools/ue.py vista [WORLD[,WORLD...]] [--fast] [--reuse] [--repin]  landscape vista showcase across 6 diverse biomes on Arden (or kharis, vesper, pelagos, cinder, hale, moon; comma-separated batch & --fast/--reuse/--repin supported)
    python3 Tools/ue.py places                a scripted player talks to someone at the outpost, flies to the station, lets the ship land itself and walks into the hall
    python3 Tools/ue.py bike                  a scripted rider takes the speeder bike out, rides it up the ramp into the ship and flies off with it aboard
    python3 Tools/ue.py all [SPEC]            build, content, shots

SPEC is "name:altitude_m:pitch_deg:heading_deg;..." (see SpaceGameMode.h). Every command prints
what matters from the log and exits non-zero on failure, including failures Unreal itself
reports with a zero exit code.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
UPROJECT = PROJECT / "SpaceGame.uproject"
ENGINE = Path(os.environ.get("UNREAL_ENGINE", "/Users/Shared/Epic Games/UE_5.8"))
EDITOR = ENGINE / "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
BUILD = ENGINE / "Engine/Build/BatchFiles/Mac/Build.sh"
LOGS = PROJECT / "Saved/Logs"
# Extra switches for any run of the game, e.g. UE_EXTRA="-NoClouds -PlanetPerf -dpcvars=r.X=1".
EXTRA = os.environ.get("UE_EXTRA", "").split()
DEFAULT_SHOTS = "ground:60:-6:0;low:900:-32:0;high:6000:-25:40;orbit:1600000:0:0"

# Problems Unreal logs without failing the process.
TROUBLE = ("Failed to compile Material", "missing usage flag", "Fatal error", "Assertion failed", "[content] failed",
           "Python script executed with errors")


def run_until(command, log, sentinels, timeout_s, grace_s):
    """Starts the editor and ends it shortly after one of the sentinel lines appears in the log.

    Unreal's own shutdown can hang for minutes on macOS once its work is done.
    """
    log.parent.mkdir(parents=True, exist_ok=True)
    log.unlink(missing_ok=True)
    with open(LOGS / (log.stem + ".stdout.log"), "w") as stdout:
        process = subprocess.Popen([str(part) for part in command], stdout=stdout, stderr=subprocess.STDOUT)
        # With the display asleep macOS stops drawing the game's window and a test run stalls
        # until its timeout, so the display is kept awake for exactly as long as the run lasts.
        subprocess.Popen(["caffeinate", "-d", "-i", "-w", str(process.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    started = time.time()
    seen_at = None
    while process.poll() is None:
        time.sleep(1.0)
        text = log.read_text(errors="replace") if log.exists() else ""
        if seen_at is None and any(s in text for s in sentinels):
            seen_at = time.time()
        if seen_at is not None and time.time() - seen_at > grace_s:
            process.kill()
        elif time.time() - started > timeout_s:
            process.kill()
            print(f"timed out after {timeout_s} s")
    process.wait()
    text = log.read_text(errors="replace") if log.exists() else ""
    return text, time.time() - started


def report(text, prefixes):
    problems = []
    for line in text.splitlines():
        if any(p in line for p in prefixes):
            print("  " + line.split("]", 2)[-1].strip()[:240])
        if any(t in line for t in TROUBLE) or ("Error:" in line and "LogSpaceGame" in line):
            problems.append(line.strip()[:400])
    return problems


def build():
    started = time.time()
    result = subprocess.run([str(BUILD), "SpaceGameEditor", "Mac", "Development", f"-Project={UPROJECT}", "-WaitMutex"],
                            capture_output=True, text=True)
    lines = result.stdout.splitlines()
    errors = [line for line in lines if " error" in line.lower() or "error:" in line.lower()]
    for line in errors[:30]:
        print("  " + line[:300])
    print(f"build {'succeeded' if result.returncode == 0 else 'FAILED'} in {time.time() - started:.0f} s")
    return result.returncode == 0


def script(path):
    """Runs one editor Python script (which must log "[script] done" at its end) and prints its "[script]" lines."""
    log = LOGS / "Script.log"
    text, seconds = run_until(
        [EDITOR, UPROJECT, "-Unattended", "-NullRHI", "-NoSound", "-NoSplash", f"-ExecutePythonScript={Path(path).resolve()}",
         f"-AbsLog={log}"],
        log, ("[script] done", "Python script executed with errors"), 600, 10)
    for line in text.splitlines():
        if "[script]" in line or "Error" in line and "LogPython" in line:
            print("  " + line.split("]", 2)[-1].strip()[:400])
    return "[script] done" in text


def content():
    log = LOGS / "Content.log"
    text, seconds = run_until(
        [EDITOR, UPROJECT, "-Unattended", "-NullRHI", "-NoSound", "-NoSplash",
         f"-ExecutePythonScript={PROJECT / 'Tools/unreal/build_content.py'}", f"-AbsLog={log}",
         # Mesh distance fields are slow to build and the generated content does not use them.
         "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False"],
        log, ("[content] done", "[content] failed", "Python script executed with errors"), 3600, 10)
    problems = report(text, ("[content]",))
    ok = "[content] done" in text and not problems
    for line in problems[:12]:
        print("  PROBLEM " + line)
    print(f"content {'built' if ok else 'FAILED'} in {seconds:.0f} s")
    return ok


def metahumans(probe=False):
    """The game's people as MetaHumans (see Tools/unreal/build_metahumans.py). Needs the editor signed in to an Epic account."""
    log = LOGS / "MetaHumans.log"
    text, seconds = run_until(
        [EDITOR, UPROJECT, "-Unattended", "-NoSound", "-NoSplash", "-EnablePlugins=MetaHumanCharacter",
         f"-ExecutePythonScript={PROJECT / 'Tools/unreal/build_metahumans.py'}", *(["-MetaHumanProbe"] if probe else []), f"-AbsLog={log}"],
        log, ("[metahumans] done", "[metahumans] failed", "Python script executed with errors"), 1800, 10)
    for line in text.splitlines():
        if "[metahumans]" in line or ("MetaHuman" in line and ("Error" in line or "Warning" in line)):
            print("  " + line[-220:])
    ok = "[metahumans] done" in text and "[metahumans] failed" not in text
    print(f"metahumans {'built' if ok else 'FAILED'} in {seconds:.0f} s")
    return ok


def test():
    log = LOGS / "Automation.log"
    reports = PROJECT / "Saved/TestReports"
    index = reports / "index.json"
    # (A report left from an earlier run must not be read as this one's.)
    index.unlink(missing_ok=True)
    # (The end is Unreal's own "TEST COMPLETE. EXIT CODE" line: the queue's name is echoed in the command line the log
    # starts with, and would end the run before a test had been run.)
    text, seconds = run_until(
        [EDITOR, UPROJECT, "-Unattended", "-NullRHI", "-NoSound", "-NoSplash", "-ExecCmds=Automation RunTests SpaceGame",
         "-TestExit=Automation Test Queue Empty", f"-ReportExportPath={reports}", f"-AbsLog={log}"],
        log, ("TEST COMPLETE. EXIT CODE", "**** TestExit: Automation Test Queue Empty ****"), 900, 15)
    passed = failed = 0
    if index.exists():
        data = json.loads(index.read_text(encoding="utf-8-sig"))
        passed, failed = data.get("succeeded", 0), data.get("failed", 0) + data.get("notRun", 0)
    ok = passed > 0 and failed == 0
    print(f"tests: {passed} passed, {failed} failed or not run, in {seconds:.0f} s")
    return ok


def shots(spec):
    log = LOGS / "Shots.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    names = [entry.split(":")[0] for entry in spec.split(";") if entry]
    for name in names:
        (out / f"{name}.png").unlink(missing_ok=True)
    text, seconds = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         f"-PlanetShots={spec}", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[shots] done", "[shots] gave up"), 3600, 3)
    problems = report(text, ("[shots]", "[perf]"))
    missing = [name for name in names if not (out / f"{name}.png").exists()]
    for line in problems[:12]:
        print("  PROBLEM " + line)
    if missing:
        print("  missing screenshots: " + ", ".join(missing))
    ok = not missing and not problems
    print(f"shots {'captured' if ok else 'FAILED'} in {seconds:.0f} s -> {out}")
    return ok


def descent(seconds):
    log = LOGS / "Descent.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("descent_*.png"):
        old.unlink()
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         f"-PlanetDescent={seconds}", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[descent] done",), 1800, 3)
    problems = report(text, ("[descent]", "[perf]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    pictures = len(list(out.glob("descent_*.png")))
    ok = pictures == 10 and not problems
    print(f"descent {'flown' if ok else 'FAILED'} in {took:.0f} s, {pictures} pictures -> {out}")
    return ok


def walk():
    log = LOGS / "Walk.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         "-PlanetWalk=32", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[walk] done",), 1800, 3)
    problems = report(text, ("[walk]", "[perf]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = "[walk] done" in text and "FAILED" not in "".join(l for l in text.splitlines() if "[walk]" in l) and not problems
    print(f"walk {'passed' if ok else 'FAILED'} in {took:.0f} s")
    return ok


def ship():
    log = LOGS / "Ship.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("ship_*.png"):
        old.unlink()
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         "-PlanetShipTest", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[ship] done",), 1800, 3)
    problems = report(text, ("[ship]", "[perf]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = "[ship] done" in text and "FAILED" not in "".join(l for l in text.splitlines() if "[ship]" in l) and not problems
    print(f"ship test {'passed' if ok else 'FAILED'} in {took:.0f} s")
    return ok


def space():
    log = LOGS / "Space.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("space_*.png"):
        old.unlink()
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         "-PlanetSpaceTest", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[space] done",), 1800, 3)
    problems = report(text, ("[space]",))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = "[space] done" in text and "FAILED" not in "".join(l for l in text.splitlines() if "[space]" in l) and not problems
    print(f"space test {'passed' if ok else 'FAILED'} in {took:.0f} s")
    return ok


def bike():
    log = LOGS / "Bike.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("bike_*.png"):
        old.unlink()
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         "-PlanetBikeTest", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[bike] done",), 1800, 3)
    problems = report(text, ("[bike]",))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = "[bike] done" in text and "FAILED" not in "".join(l for l in text.splitlines() if "[bike]" in l) and not problems
    print(f"bike test {'passed' if ok else 'FAILED'} in {took:.0f} s")
    return ok


def places():
    log = LOGS / "Places.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("places_*.png"):
        old.unlink()
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         "-PlanetPlacesTest", f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[places] done",), 1800, 3)
    problems = report(text, ("[places]", "[site]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = "[places] done" in text and "FAILED" not in "".join(l for l in text.splitlines() if "[places]" in l) and not problems
    print(f"places test {'passed' if ok else 'FAILED'} in {took:.0f} s")
    return ok


def remap(cultures=None):
    """Restores multi-material GLB slots & remaps all /Game/Art/Modular/ meshes + Meridian/Groundworks."""
    log = LOGS / "Remap.log"
    env = os.environ.copy()
    env["SPACEGAME_REMAP_ONLY"] = "1"
    if cultures:
        env["SPACEGAME_REMAP_CULTURES"] = cultures
    log.parent.mkdir(parents=True, exist_ok=True)
    log.unlink(missing_ok=True)
    cmd = [
        EDITOR, UPROJECT, "-Unattended", "-NullRHI", "-NoSound", "-NoSplash",
        f"-ExecutePythonScript={PROJECT / 'Tools/unreal/import_modular_kits.py'}",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        f"-AbsLog={log}",
    ]
    with open(LOGS / (log.stem + ".stdout.log"), "w") as stdout:
        process = subprocess.Popen([str(part) for part in cmd], stdout=stdout, stderr=subprocess.STDOUT, env=env)
        subprocess.Popen(["caffeinate", "-d", "-i", "-w", str(process.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    started = time.time()
    seen_at = None
    sentinels = ("[script] done", "Python script executed with errors")
    while process.poll() is None:
        time.sleep(1.0)
        text = log.read_text(errors="replace") if log.exists() else ""
        if seen_at is None and any(s in text for s in sentinels):
            seen_at = time.time()
        if seen_at is not None and time.time() - seen_at > 10:
            process.kill()
        elif time.time() - started > 1800:
            process.kill()
            print("timed out after 1800 s")
    process.wait()
    text = log.read_text(errors="replace") if log.exists() else ""
    problems = report(text, ("[SpaceGame Importer]", "[script]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = "[script] done" in text and not problems
    print(f"remap {'succeeded' if ok else 'FAILED'} in {time.time() - started:.0f} s")
    return ok


def arden_showcase(sites=None):
    """Captures high-res 1600x900 live UE 5.8 screenshots of biome-placed Arden locations on full-alive Arden."""
    log = LOGS / "ArdenShowcase.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("arden_live_*.png"):
        old.unlink()
    flags = ["-PlanetArdenShowcase"]
    if sites:
        flags.append(f"-ShowcaseSites={sites}")
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-RenderOffScreen", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         *flags, f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, ("[arden_showcase] done",), 2400, 3)
    problems = report(text, ("[arden_showcase]", "[site]", "[arden-manifest]", "[perf]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    shots_found = sorted(p.name for p in out.glob("arden_live_*.png"))
    ok = (
        "[arden_showcase] done" in text
        and "FAILED" not in "".join(l for l in text.splitlines() if "[arden_showcase]" in l)
        and len(shots_found) > 0
        and not problems
    )
    print(f"arden_showcase {'passed' if ok else 'FAILED'} in {took:.0f} s ({len(shots_found)} shots -> {out})")
    return ok


def scripted(name, flag):
    log = LOGS / f"{name.capitalize()}.log"
    out = PROJECT / "Saved/Shots"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob(f"{name}_*.png"):
        old.unlink()
    text, took = run_until(
        [EDITOR, UPROJECT, "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-Unattended", "-NoSound", "-NoSplash", *EXTRA,
         *flag.split(), f"-PlanetShotDir={out}", f"-AbsLog={log}"],
        log, (f"[{name}] done",), 1800, 3)
    problems = report(text, (f"[{name}]", "[books]", "[perf]"))
    for line in problems[:12]:
        print("  PROBLEM " + line)
    ok = f"[{name}] done" in text and "FAILED" not in "".join(l for l in text.splitlines() if f"[{name}]" in l) and not problems
    print(f"{name} test {'passed' if ok else 'FAILED'} in {took:.0f} s")
    return ok


def vista_flags(args):
    flags = ["-PlanetVistaTest"]
    worlds = None
    for arg in args:
        if arg == "--fast":
            flags.append("-VistaFast")
        elif arg == "--reuse":
            flags.append("-VistaReusePins")
        elif arg == "--repin":
            flags.append("-VistaRepin")
        elif arg.startswith("-"):
            flags.append(arg)
        elif worlds is None:
            worlds = arg
    if worlds:
        if "," in worlds:
            flags.append(f"-VistaWorlds={worlds}")
        else:
            flags.append(f"-VistaWorld={worlds}")
    return " ".join(flags)


def play():
    subprocess.Popen([str(EDITOR), str(UPROJECT), "-game", "-Windowed", "-ResX=1600", "-ResY=900", "-NoSplash",
                      f"-AbsLog={LOGS / 'Play.log'}"])
    print("game started. A new game starts at the Fallow outpost; later ones where the ship last landed (-NewGame starts afresh). "
          "On foot: mouse to look, W A S D to move, Space jump, left button fire, 1 2 3 hands pistol rifle, F use or talk "
          "(traders, dock masters, mechanics and barkeeps open their port's market, jobs, shipyard and crew), I your books, V view. "
          "The ship: up the ramp, F at the pilot's seat; W A S D Space Ctrl fly, Shift burn, Q E roll, right mouse look round, "
          "M the map (1 2 3 or Tab for system, local space, surface; click a place), T next place, J jump, C cruise, L land "
          "itself on a pad, Z flight computer, arrow keys reactor power, left button guns, R lock a hostile, B mining laser, "
          "Enter port services when landed, F leave the seat. Y the ship's company (orders to the crew, the helm, the guns, "
          "damage control, the brig), U the command view in a battle (F1-F10 orders, F11 rallies a group), X hails the locked enemy to strike (out of a fight, X hails the locked ship: news, or a hauler's cargo), F at a gunner's post takes the turret. "
          "In menus: arrows and Enter, Tab back. "
          "The bike: F beside it, W A S D, Shift boost, V view, F off. G takes off as a free camera and lands again. Cmd+Q to quit")
    return True


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "help"
    spec = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_SHOTS
    steps = {
        "build": [build],
        "content": [content],
        "test": [test],
        "shots": [lambda: shots(spec)],
        "play": [play],
        "script": [lambda: script(sys.argv[2])],
        "walk": [walk],
        "ship": [ship],
        "space": [space],
        "bike": [bike],
        "places": [places],
        "trade": [lambda: scripted("trade", "-PlanetTradeTest")],
        "fight": [lambda: scripted("fight", "-PlanetFightTest")],
        "systems": [lambda: scripted("systems", "-PlanetSystemsTest")],
        "city": [lambda: scripted("city", "-PlanetCityTest" + (" -CityPerf" if len(sys.argv) > 2 and sys.argv[2] == "perf" else ""))],
        "people": [lambda: scripted("people", "-PlanetPeopleTest")],
        "carrier": [lambda: scripted("carrier", "-PlanetCarrierTest")],
        "moon": [lambda: scripted("moon", "-PlanetMoonTest")],
        "cinder": [lambda: scripted("cinder", "-PlanetMoonTest -OnCinder")],
        "hale": [lambda: scripted("hale", "-PlanetMoonTest -OnHale")],
        "kharis": [lambda: scripted("kharis", "-PlanetMoonTest -OnKharis")],
        "vesper": [lambda: scripted("vesper", "-PlanetMoonTest -OnVesper")],
        "pelagos": [lambda: scripted("pelagos", "-PlanetMoonTest -OnPelagos")],
        "wing": [lambda: scripted("wing", "-PlanetWingTest")],
        "escort": [lambda: scripted("escort", "-PlanetEscortTest -LivingWorld -EscortShort")],
        "gear": [lambda: scripted("gear", "-PlanetGearTest")],
        "galaxy": [lambda: scripted("galaxy", "-PlanetGalaxyTest -LivingWorld")],
        "siege": [lambda: scripted("siege", "-PlanetSiegeTest -LivingWorld")],
        "port": [lambda: scripted("port", "-PlanetPortTest -LivingWorld")],
        "fleet": [lambda: scripted("fleet", "-PlanetFleetTest")],
        "fleetworld": [lambda: scripted("fleetworld", "-PlanetFleetWorldTest -LivingWorld")],
        "skirmish": [lambda: scripted("skirmish", "-PlanetSkirmishTest -LivingWorld")],
        "boarders": [lambda: scripted("boarders", "-PlanetBoardersTest")],
        "look": [lambda: scripted("look", "-PlanetLookTest")],
        "vista": [lambda: scripted("vista", vista_flags(sys.argv[2:]))],
        "arden_showcase": [lambda: arden_showcase(sys.argv[2] if len(sys.argv) > 2 else None)],
        "remap": [lambda: remap(sys.argv[2] if len(sys.argv) > 2 else None)],
        "citadel": [lambda: scripted("citadel", "-PlanetCitadelTest")],
        "kit": [lambda: scripted("kit", "-PlanetKitTest -OutpostAs=" + (sys.argv[2] if len(sys.argv) > 2 else "trial_refinery"))],
        "anchorage": [lambda: scripted("anchorage", "-PlanetAnchorageTest")],
        "tycho": [lambda: scripted("tycho", "-PlanetTychoTest")],
        "kiln": [lambda: scripted("kiln", "-PlanetTychoTest -AtKiln")],
        "metahumans": [lambda: metahumans(len(sys.argv) > 2 and sys.argv[2] == "probe")],
        "ground": [lambda: scripted("ground", "-PlanetGroundTest")],
        "load": [lambda: scripted("load", "-PlanetLoadTest -SaveName=loadcheck")],
        "loadaway": [lambda: scripted("loadaway", "-PlanetLoadTest -LivingWorld -LoadElsewhere -SaveName=loadcheck2")],
        "descent": [lambda: descent(sys.argv[2] if len(sys.argv) > 2 else "40")],
        "all": [build, content, lambda: shots(spec)],
    }.get(action)
    if steps is None:
        print(__doc__)
        return 2
    for step in steps:
        if not step():
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
