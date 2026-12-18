# Contributing to OpenCitizen

Thanks for your interest in contributing to **OpenCitizen** (`SpaceGame`)! Because this project spans a standalone C++20 planet/flight simulation library, an Unreal Engine 5.8 runtime, procedural Blender/Python world builders, and an automated visual/telemetry QA suite, there are many ways to contribute — **including workflows that don't require Unreal Engine, S3 content access, or a heavy GPU at all.**

---

## Ways to Contribute (Pick Your Track)

### 1. Standalone C++20 Simulation & Planet Math (No Unreal Required!)
The fastest entry point. `Source/PlanetCore/` and `Source/SpaceGame/Private/SpaceFlightModel.cpp` compile with any standard C++20 compiler (`clang++` or `g++`) in seconds:

```bash
# Run all 144 PlanetCore tests (5.6M+ deterministic checks: biomes, hydrology, terrain, weather, scatter, pavements)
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
Requires **Unreal Engine 5.8** (Linux Vulkan SM6 is the primary build target; Windows & macOS Editor builds are also supported for development) plus full `Content/` assets (invited collaborators can sync from the private S3 dev-content bucket using `./Tools/sync_dev_content.sh`):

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
