# OpenCitizen

**An open-source, seamless planet-to-orbit space simulation built with Unreal Engine 5.8, standalone C++20 planetary math, and procedural city & world-building pipelines.**

*(Internal Unreal Engine project / module name: `SpaceGame`.)*

[![Engine: Unreal Engine 5.8](https://img.shields.io/badge/Unreal%20Engine-5.8-0E1128?logo=unrealengine)](https://www.unrealengine.com/)
[![Language: C++20](https://img.shields.io/badge/C%2B%2B-20-00599C?logo=cplusplus)](Makefile)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-green.svg)](LICENSE)
[![Original Assets: CC BY 4.0](https://img.shields.io/badge/Original%20Assets-CC%20BY%204.0-blue.svg)](CREDITS.md)

<p align="center">
  <img src="Docs/media/01_orbital_descent_cockpit.jpg" alt="Wyvern cockpit descending from 148 km orbit toward Arden" width="100%" />
  <br />
  <em>Continuous orbital descent into Arden from 148 km — live diegetic cockpit MFDs, volumetric atmosphere, and seamless full-sphere terrain streaming with zero loading screens.</em>
</p>

---

## Vision

OpenCitizen aims to combine **seamless planet-to-space exploration** (walking out of a city café, boarding a ship on the landing apron, flying through clouds into orbit, and jumping across star systems) with a **living, systemic galaxy** — a manufactured economy, shifting faction influence, voiced daily-routine NPCs, shipboard crew & boarding combat, and fleet engagements.

We are open-sourcing OpenCitizen (`v0.4`) so engine programmers, procedural-generation researchers, technical artists, gameplay designers, and space-sim enthusiasts can build it together.

---

## Visual Showcase (`v0.4` — Live Unreal Engine 5.8 Vulkan SM6)

| | |
| :---: | :---: |
| ![Low-altitude terrain approach over Arden](Docs/media/02_low_altitude_approach.jpg)<br/>**Arden Low-Altitude Approach (101 m)** — `Sward41` terrain streaming, opaque contoured Nanite grass & conifer woodland, live terrain pull-up HUD. | ![Wyvern atmospheric flight over Arden](Docs/media/03_wyvern_arden_flight.jpg)<br/>**Wyvern Atmospheric Flight** — 3rd-person banking over Arden alpine ridges with volumetric circulation clouds. |
| ![Port Meridian East Foundry](Docs/media/07_meridian_foundry.jpg)<br/>**Port Meridian — East Foundry (Block 113)** — 4-level walkable industrial block, canal viaducts, stairs, furnace gallery & 109 shop counters. | ![Port Meridian Calyx Music Hall](Docs/media/04_meridian_calyx_hall.jpg)<br/>**Port Meridian — The Calyx (Block 701)** — Walkable multi-level neon music hall, bar, balconies, and playable roof access. |
| ![Port Meridian Capitol Garden in rain](Docs/media/05_meridian_capitol_rain.jpg)<br/>**Port Meridian — Capitol Garden** — Dynamic rain & wet stonework, elevated skytrain viaduct, Lumen GI & reflections. | ![Mos Karris desert medina alley](Docs/media/06_mos_karris_medina.jpg)<br/>**Mos Karris Medina (Kharis)** — Desert bazaar alleys, windworks, cloth awnings, and voiced MetaHuman residents. |

---

## What's Already Built (`v0.4`)

### 1. Seamless Full-Sphere Planets & Weather (`Source/PlanetCore/`)
- **Zero-dependency C++20 `PlanetCore` library** shared between standalone unit tests and Unreal Engine (`APlanetActor`).
- **Cube-sphere quadtree terrain** with real-world LiDAR elevation stamps, hydrology & river banks, regional relief, dune angle-of-repose physics, woodland floor ecology, and seamless chunk stitching across cube faces.
- **The Helion Star System:**
  - **Arden** — Temperate world with conifer highlands, river meadows, alpine crags, coastal marshes, **Port Meridian**, and **Valehaven** outpost.
  - **Kharis** — Arid desert world with erg dunes, red-rock badlands mesas, and **Mos Karris** medina.
  - **Pelagos** — Ocean archipelago with analytic surface swells and custom `SpaceViewShaders` world-space Lumen precision fixes.
  - **Vesper** — Glaciers, frost basalt, and frozen tundra (**Frosthold** outpost).
  - **Cinder** — Obsidian lava fields and sulfur canyons (**Tycho** outpost).
  - **Brannoch** (ringed gas giant), **Pale** (moon), and orbital stations (**Highport**, **Anchorage**).
- **Atmosphere & Weather:** LWC-precise volumetric clouds (`M_Circulation`), dynamic rain/snow precipitation (`SpacePrecipitation`), and biome-specialized terrain shaders (`-BiomeShaders`, Arden `Sward41`/`Grove41`/`Crowns41`).

### 2. Continuous Orbit-to-Surface Flight & Ship Interiors
- **Wyvern multi-role craft** (`Source/SpaceGame/Private/SpaceFlightModel.cpp`, [`Docs/WYVERN_FLIGHT.md`](Docs/WYVERN_FLIGHT.md)): continuous flight from `150 km` vacuum orbit through atmosphere down to pad touchdown.
- **Diegetic cockpit instrumentation:** rasterized MFDs (altitude, vertical speed, thrust/boost, airframe/gear/hull status, terrain pull-up alerts), automatic landing gear deployment, and clear canopy optics.
- **Local ship & station gravity (`SpaceWalkGravity`):** walk around your ship's interior and orbital stations at `1g` independently of planetary gravity.

### 3. Procedural Multi-Level Cities & Walkable Interiors
- **Port Meridian & Meridian NEXT (`-MeridianNext`):** 1,257 urban terraces across `10.8 km²`, harbour quays with ferry & waterbus, elevated skytrain viaducts, 979 through-arcades, 34 market halls, Capitol Garden, Arden Archive library, and full multi-level blocks (**East Foundry** Block 113 and **The Calyx** Block 701).
- **Mos Karris (`mos_karran`):** Desert medina, roof skyline, trading houses/souk, windworks, and desert caravan gates.
- **Verified Navigation:** Over `22,900` automated walking, stair, door, and counter-approach capsule sweeps verified in-engine.

### 4. Living World, Voiced Residents & Systemic Galaxy
- **Populated Cities & Outposts:** Daily circadian schedules, Smart-Object seating/counter interactions (ordering & serving at cafés/bars), tailored MetaHuman workwear & civilian outfits, and `SpaceWalkNet` A* navigation.
- **Voiced Dialogue with Viseme Lip-Sync:** 8 synthetic voice banks (`Content/Data/Dialogue/local_0.svo`..`local_7.svo`, generated offline via Kokoro-82M) driving 24 kHz mono audio and 60 Hz jaw/lip/tongue articulation (`Tools/audio/README.md`).
- **Galaxy Economy, Diplomacy & Fleet Combat:** 40–60 star systems in a background simulation (`WORLD_DESIGN.md`, `FLEET_DESIGN.md`) — manufactured supply chains, faction influence, hailing, lawful patrols, pirate shakedowns, crew morale & boarding defence, and 3D tactical fleet command.

### 5. Automated Visual & Telemetry QA (`-AutoQA`)
- Built-in in-engine QA harness (`Source/SpaceGame/Private/SpaceAutoQA.cpp` + `Tools/qa/auto_qa_runner.py`) supporting deterministic camera/walk/flight suites, FPS & p95/p99 GPU timing reports, collision sweeps, VSM overflow checks, and labeled contact sheets.

---

## Quick Start

### Option A: Run the Standalone C++20 Simulation Tests (10 Seconds, No Unreal Needed)

Anyone with `clang++` or `g++` and `make` can build and test the planetary math, biome/hydrology engine, and orbital flight dynamics immediately:

```bash
# 144 deterministic PlanetCore tests (5.6M+ checks across biomes, terrain, hydrology, weather & scatter)
make test

# Wyvern 150 km -> touchdown orbital approach verification across 10-60 Hz and crosswinds
make test-orbit
```

### Option B: Play a Packaged Linux Release

Download all `SpaceGame_v0.4_Linux.tar.zst.part-*` files and `SHA256SUMS.txt` from **[GitHub Releases](https://github.com/adamkutak/openCitizen/releases)**, verify checksums, extract, and launch (no Unreal Engine or Megascans downloads required):

```bash
sha256sum -c SHA256SUMS.txt
cat SpaceGame_v0.4_Linux.tar.zst.part-* | tar --zstd -xf -
cd SpaceGame_v0.4_Linux

# Recommended launch (Port Meridian NEXT on Arden, full ground streaming & biome shaders)
./play_spacegame.sh
```

Or invoke `./Linux/SpaceGame.sh` directly with custom flags:

```bash
./Linux/SpaceGame.sh \
  -ResX=1920 -ResY=1080 -Windowed \
  -StartPort=Meridian -MeridianNext \
  -ArdenGround -ArdenGrassLOD=1 -FieldCover=3 -GrassFraction=1 \
  -FullGrassM=158 -ForestStreamM=4500 \
  -StrataLOD -StrataCliffs -BiomeShaders
```

**Useful Launch Flags:**
- `-StartPort=Meridian` | `-StartPort=MosKarris` | `-StartPort=Valehaven` | `-StartPort=Highport` — choose starting location
- `-MeridianNext` — enable the expanded Meridian NEXT city (Foundry, Calyx, Harbour Quays)
- `-NoNpcs` — explore without city/outpost NPCs (faster FPS on lower-end GPUs)
- `-NoVoices` — disable recorded `SVO2` dialogue audio (falls back to subtitles)
- `-rdgasynccompute=0 -norhithread` — recommended stability flags on older NVIDIA Turing / Tesla T4 GPUs

**Requirements (Packaged Linux Build):**
- 64-bit Linux (Ubuntu 22.04/24.04 tested), Vulkan 1.3 SM6 GPU with **>= 12–16 GB VRAM** recommended (NVIDIA RTX 3060 / L4 / T4 or AMD RDNA2+)
- PulseAudio or PipeWire for 24 kHz dialogue & world audio

### Option C: Build From Source (Unreal Engine 5.8)

1. **Clone the repo & install Unreal Engine 5.8:**
   ```bash
   git clone https://github.com/adamkutak/openCitizen.git
   cd openCitizen
   ```
2. **Fetch open-licensed sky, star map, and CC0 PBR assets:**
   ```bash
   python3 Tools/assets/fetch_space.py
   python3 Tools/assets/fetch_polyhaven.py
   python3 Tools/assets/fetch_pbr_library.py
   ```
3. **Sync full Unreal `Content/` assets (Invite-Only Dev S3 Bucket or Fab):**
   Because Unreal `.uasset` binaries, synthetic voice banks, and Epic/Fab ecosystem packs (Quixel Megascans, MetaHumans, Game Animation Sample) exceed GitHub LFS limits and carry separate Epic EULA terms (see [`CREDITS.md`](CREDITS.md)), they are kept out of the lightweight public Git repository:
   - **Invited Collaborators:** Request access to the project's invite-only AWS S3 dev-content bucket and run:
     ```bash
     OPENCITIZEN_CONTENT_BUCKET=s3://<bucket-name> ./Tools/sync_dev_content.sh
     ```
   - **Independent Builders:** Install **Quixel Megascans**, **MetaHuman**, and **Game Animation Sample (GASP)** via Epic Fab / Unreal Engine, or contribute directly to the standalone C++20 `PlanetCore` / flight / procedural Python pipelines with zero Unreal content required.
4. **Run local pre-flight C++ & config checks:**
   ```bash
   python3 Tools/build_v01_linux.py --check-only --strict-cpp
   ```
5. **Stage `SpaceViewShaders` (fixes UE 5.8 Lumen world-space precision on ocean worlds):**
   ```bash
   STAMP=$(python3 -B Tools/qa/stage_view_shaders.py /path/to/UnrealEngine/Engine gather probe reflection weights filter)
   ```
6. **Compile & Cook (Linux example):**
   ```bash
   /path/to/UnrealEngine/Engine/Build/BatchFiles/Linux/Build.sh SpaceGameEditor Linux Development -Project="$PWD/SpaceGame.uproject"
   /path/to/UnrealEngine/Engine/Build/BatchFiles/Linux/Build.sh SpaceGame Linux Development -Project="$PWD/SpaceGame.uproject"
   ```
   When cooking with `RunUAT.sh BuildCookRun`, pass `-AdditionalCookerOptions=-SpaceViewShaders=$STAMP` to enable the view-space precision fix.

---

## Controls

| Context | Input | Action |
| --- | --- | --- |
| **On Foot** | `W A S D` / `Shift` / `Space` | Move / Sprint / Jump |
| | `F` | Interact / Talk / Sit / Board Ship |
| | `V` | Toggle 1st-Person / 3rd-Person Camera |
| | `I` | Ship, Pack, Standing & Galaxy Panels |
| | `5` | Hand Scanner |
| | `1` / `2` / `3` | Hands / Pistol / Rifle |
| **Wyvern Flight** | `W S` / `A D` / `Q E` | Pitch / Yaw / Roll (or Strafe & Rise/Descend in hover) |
| | `Shift` / `Alt` | Boost / Brake |
| | `G` | Landing Gear / Free Flight & Land |
| | `C` | Cruise Mode |
| | `K` / `N` | Boarding Ramp / Exterior Lamps |
| | `V` | Cockpit / 3rd-Person Chase Camera |
| | `M` | System & Exploration Map |
| **Fleet & Space** | `R` / `X` | Lock Target / Hail Locked Ship |
| | `U` | 3D Tactical Fleet Command View |
| | `Y` | Crew & Shipboard Action-Station Orders |

---

## Repository Map

```text
.
├── Source/
│   ├── PlanetCore/        # Standalone C++20 planet math, cube-sphere, biomes, hydrology, weather, scatter
│   ├── SpaceGame/         # Unreal Engine 5.8 runtime: flight, cities, NPCs, dialogue, galaxy sim, AutoQA
│   └── SpaceViewShaders/  # Project-local UE 5.8 PostConfigInit shader patch loader (zero engine edits)
├── Tests/
│   ├── PlanetCore/        # 144 standalone C++20 unit tests (`make test`)
│   ├── Flight/            # Orbital approach & descent tests (`make test-orbit`)
│   └── Characters/        # Character & window lighting meter tests
├── Tools/
│   ├── sites/city_gen_v2/ # Procedural urban blocks, districts, streets, harbour & Meridian NEXT generators
│   ├── blender/           # Modular architecture, ship, interior, and character Blender pipelines
│   ├── unreal/            # Headless UE 5.8 Python import, material graph, and surface refresh scripts
│   ├── qa/                # AutoQA runner, contact sheets, shader staging, Moonlight/Sunshine setup
│   ├── audio/             # Offline Kokoro-82M SVO2 voice + viseme bank builder & verifier
│   ├── assets/            # Deterministic CC0/Public-Domain asset fetchers (Poly Haven, NASA SVS, etc.)
│   └── tests/             # Python unit tests for geometry, ergonomics, and Blender-to-UE parity
├── Content/
│   ├── Data/              # Planet biome manifests, modular kits, world JSONs & SVO2 voice banks
│   ├── Places/            # City, outpost, and station layout descriptors
│   └── ...                # Unreal Engine assets (see CREDITS.md for licensing boundaries)
├── Config/                # Unreal Engine 5.8 Vulkan SM6, Lumen, Nanite & input configuration
├── Docs/                  # Architecture docs, flight bible, procedural design specs & media
├── WORLD_DESIGN.md        # Systemic galaxy economy, factions, diplomacy & missions design
├── FLEET_DESIGN.md        # Tactical fleet battles, command hierarchy & boarding design
├── ROADMAP.md             # Feature status and long-term direction
├── CONTRIBUTING.md        # How to contribute (with or without Unreal Engine)
├── CREDITS.md             # Full third-party attributions & Epic/Fab EULA boundaries
└── LICENSE                # MIT License (+ CC BY 4.0 note for original art)
```

---

## Where Contributors Can Help Most Right Now

OpenCitizen `v0.4` is playable and deeply tested, with several exciting open frontiers for contributors:

1. **Dense City Performance (Target: Stable 30+ FPS @ 1080p Native):** Open Arden flight reaches ~30 FPS on a Tesla T4, while dense populated Port Meridian & Mos Karris streets currently run ~18–26 FPS with full Lumen, Nanite, VSM, NPCs, and audio. BasePass, Nanite draw batching, and Lumen/shadow budgets in cities are high-leverage wins.
2. **Scalable Procedural Urban Districts (`Tools/sites/city_gen_v2/districts/`):** Expanding the multi-level architecture proven on East Foundry (Block 113) and The Calyx (Block 701) into one unified rule set across all 1,257 lots in Meridian NEXT.
3. **Cross-Platform Builds & CI:** Adding Windows (DX12/Vulkan) and macOS packaging workflows plus GitHub Actions CI running `make test`, `make test-orbit`, and `--check-only --strict-cpp` on every PR.
4. **Gameplay Loops & Economy UI:** Connecting more of the underlying `SpaceWorld` supply-chain simulation, missions, contracts, ship upgrades, and multi-system jump art.
5. **Open-Source Asset Replacements:** Creating CC0/CC-BY replacements for any optional Epic/Fab/Megascans/MetaHuman assets so contributors can eventually compile a 100% self-contained FOSS build straight from `git clone`.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`ROADMAP.md`](ROADMAP.md) to get started!

---

## Licensing & Third-Party Content

- **Source Code, Tools & Documentation:** [MIT License](LICENSE)
- **Original Project Art, Procedural Data & Dialogue Scripts:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Third-Party Assets:** Public-domain / CC0 / CC BY 4.0 sources (NASA SVS, Solar System Scope, Poly Haven, AmbientCG, Blender Studio, Kokoro-82M) and separate Epic Games / Fab EULA boundaries (Unreal Engine 5.8, Quixel Megascans, MetaHumans, GASP) are documented in full in [`CREDITS.md`](CREDITS.md).
