# Contributing to OpenCitizen

Thanks for your interest in contributing to **OpenCitizen** (`SpaceGame`)! Because this project spans a standalone C++20 planet/flight simulation library, an Unreal Engine 5.8 runtime, procedural Blender/Python world builders, and an automated visual/telemetry QA suite, there are many ways to contribute — **including workflows that don't require Unreal Engine, private assets, or a heavy GPU at all.**

---

## How we work: one branch and one pull request per piece of work

Set up your machine with [Docs/SETUP.md](Docs/SETUP.md) first.

1. **Say what you take.** All work is listed under [Issues](https://github.com/adamkutak/openCitizen/issues). Write `/take` under a free
   one and it is assigned to you; `/drop` gives it back. If your idea is not there, open an issue first, so that two people do not build
   the same thing. Put "Closes #12" (its number) in your pull request, and the issue closes when that is merged.
2. **Branch from the newest `main`**, named after the area: `planets/river-width`, `cities/market-lamps`, `ships/kestrel-glass`,
   `people/walks`, `combat/cover`, `ui/map`, `gameplay/trade`, `tools/…`, `docs/…`.
   ```bash
   git switch main && git pull
   git switch -c planets/river-width
   ```
3. **Keep it to one subject** and as small as it can be. Large pieces go in as several pull requests that each leave the game working.
   Something unfinished may go in if it is off by default.
4. **Open the pull request early as a draft**, with pictures from the same view before and after for anything one can see.
5. **`main` always builds.** Nobody pushes to it directly. A pull request is merged when the checks are green, it has been built in
   Unreal by its author, and the owner has approved it. We squash on merging.
6. Take in the newest `main` before asking for the review: `git fetch && git merge origin/main`.

**Files that many people touch** (`SpaceGameMode.cpp`, `SpaceSite.cpp`, `SpaceAutoQA.cpp`, `PlanetActor.cpp`): put new things into files
of their own and add only the call there. Do not reformat or move code you do not change.

### Assets

Unreal assets are not in Git, so a pull request cannot carry them. If your work needs new or changed ones, list them in the pull request
(path, source, licence) and send the files to the owner privately. They are added to the private asset set first, then the pull request is
merged, so that nobody gets code without its assets. Whatever scripts under `Tools/unreal` can build should be built by them.

---

## Ways to Contribute (Pick Your Track)

### 1. Standalone C++20 Simulation & Planet Math (No Unreal Required!)
The fastest entry point. `Source/PlanetCore/` and `Source/SpaceGame/Private/SpaceFlightModel.cpp` compile with any standard C++20 compiler (`clang++` or `g++`) in seconds:

```bash
# Run all 165 PlanetCore tests (5.3M+ deterministic checks: biomes, hydrology, terrain, weather, scatter, pavements)
make test

# Run the orbital-to-surface Wyvern flight model tests (10-60 Hz & crosswinds)
make test-orbit
```

Great areas here:
- Planetary hydrology, river banks, woodland floor ecology, and biome transitions (`Source/PlanetCore/`)
- Orbital and atmospheric flight dynamics (`Source/SpaceGame/Private/SpaceFlightModel.cpp`, `Tests/Flight/OrbitalApproach.cpp`)
- Background galaxy economy, diplomacy, faction influence, and fleet AI (`Source/SpaceGame/Private/SpaceWorld*.cpp`, `SpaceFleet*.cpp`)

### 2. Procedural Cities, Interiors & Blender Asset Pipelines
Most of Port Meridian, Meridian NEXT, Mos Karris, planetary outposts, orbital stations, and ship interiors are generated deterministically from Python/Blender tooling under `Tools/`:

- City planning, multi-level urban blocks & district grammars: `Tools/sites/city_gen_v2/`
- Blender modular kits & PBR assets: `Tools/blender/`
- Unit tests for Python geometry, ergonomics, and parity: `Tools/tests/` (run with `pytest Tools/tests/` or `python3 -m unittest`)
- Synthetic dialogue packs (Kokoro-82M `SVO2` pipeline): `Tools/audio/`

### 3. Unreal Engine 5.8 Runtime, Rendering & Gameplay
Requires **Unreal Engine 5.8** (Linux Vulkan SM6 is the primary build target; Windows & macOS Editor builds are also supported for development) plus the private assets ([Docs/SETUP.md](Docs/SETUP.md)):

- Gameplay, ship controls, NPC daily routines, dialogue & interactions: `Source/SpaceGame/`
- Project-local UE 5.8 view-space precision shader patches: `Source/SpaceViewShaders/` and `Tools/qa/stage_view_shaders.py`
- Editor import & material-graph scripts: `Tools/unreal/`

Always run the pre-flight static check before opening a PR touching `Source/` or `Config/`:

```bash
python3 Tools/build_v01_linux.py --check-only --strict-cpp
```

### 4. Automated QA, Bug Fixes & Performance Optimization
SpaceGame ships with an automated in-engine QA harness (`-AutoQA` in `Source/SpaceGame/Private/SpaceAutoQA.cpp` + `Tools/qa/auto_qa_runner.py`) that teleports through cities, interiors, stations, planets, and flight sequences while recording FPS, p95/p99 frame times, collision sweeps, VSM overflows, and labeled contact sheets.

**High-impact performance goal:** Bringing dense populated city scenes (Port Meridian / Mos Karris with full Lumen, Nanite, VSM, NPCs, and audio) consistently above **30+ FPS at native 1080p** on mid-range GPUs (NVIDIA Tesla T4 / RTX 3060 class) without degrading visual fidelity.

---

## Asset & Licensing Rules for Pull Requests

Please respect the licensing boundaries documented in [`CREDITS.md`](CREDITS.md):

1. **Code & docs** are contributed under the **MIT License** (`LICENSE`).
2. **Original art, world JSONs & audio** are contributed under **CC BY 4.0**.
3. **Never commit proprietary third-party assets** (Quixel Megascans / Fab packs, Epic MetaHuman DNA/crowds, or Epic GASP animation packs) that you do not hold redistribution rights for.
4. **Never commit secrets, personal paths, private IP addresses, SSH keys, or cloud instance IDs.** Use environment variables (`SPACEGAME_GPU_HOST`, `SPACEGAME_SSH_KEY`, etc.) in tooling scripts.
5. **Avoid committing large generated caches** (`/Binaries/`, `/Intermediate/`, `/Saved/`, `/DerivedDataCache/`, `/SourceAssets/generated/`).

---

## Pull Request Checklist

- [ ] `make test` passes with 0 failures (`PlanetCore` C++20 suite)
- [ ] `make test-orbit` passes (if touching flight, atmosphere, or terrain sampling)
- [ ] `python3 Tools/build_v01_linux.py --check-only --strict-cpp` passes with 0 warnings (if touching `Source/` or `Config/`)
- [ ] New Python tooling passes syntax & unit checks without hardcoded local paths
- [ ] Visual changes include before/after screenshots or `-AutoQA` contact sheets in the PR description
- [ ] Any new third-party CC0/CC-BY assets are documented in `CREDITS.md` with source URL and license
