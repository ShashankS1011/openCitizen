# OpenCitizen

**An open-source, UE5.8 single-player (for now!) space sim, that looks as good as Star Citizen, but with the goal of deeper gameplay, a more alive universe, and future mid-late game progression mechanics akin to mount and blade where you can manage fleets, properties, and industries!**

While AI made game demos have blown up, they are often just a tiny vertical slice/demo as its still solo development. If we truly want to create a massive scale space-sim that rivals Star Citizen (and we can!) we need dozens or even HUNDREDS of people working together on this, paired with their AI subscriptions (GPT Astra 6.3 is fantastic for graphics/game dev). I have loved projects like Star Citizen for a decade now with very slow results. It has become clear to me that with the current capabilities of the latest AI models (and the amazing high quality free assets available such as Quixels), and have a high attention to detail, we can build a complete game at the level of Star Citizen 1.0 in the next 6 months!

To contribute, please send me a message (I need to give you the S3 bucket holding all the current game assets, which can't be in a public github repo for licensing reasons!)

This is a massive undertaking, as the project grows managing PRs and keeping a unified visual theme are the most important things to keep in mind. 

There are many areas a contributor can pick up on:

planets: terrain, textures, atmosphere, clouds, weather, rendering at variable distances (grass, trees, foliage, rocks at all distances). Arden and Kharis are the two planets that have had a lot of work, but even then there's still tons of visual improvements that can be iterated on to reach star citizen Nyx 1 quality. For now, we want to focus on getting the current solar system of planets to that high visual bar (essentially building our own gorgeous procedural planet tech!) before we start using it to rapidly expand the number of star systems! For assets we use Quixel megascans/textures/megaplants which look gorgeous. We use 4k textures generally. We have a method for converting them to nanite when necessary (in blender, very automated) for UE5.8 for easier LOD rendering.

Locations: Cities in the game are actual cities, that you can fully explore, with hundreds (or thousands) of enterable interiors. We achieve this with a mix of procedural and handcrafted locations, with a procedural interior system and city building system that is still WIP (the AI calls it Meridian NEXT, which is V2 of the hero city meridian). This still has a long way to go for large cities like Meridian (which have 1k-10k buildings!) but already look good for smaller/simpler cities such as mos karris on kharis. Each planet also has a bunch of outposts of varying types. Again, we want to focus on these initial cities/outposts, designing a city system and outpost system with a visual and gameplay bar we are happy with, then taking it to other planets/star systems to rapidly build these things out there. One of the dream goals is to even be able to procedurally generate a city planet (a ecumenopolis)!

NPCs and character animations: This has a long way to go... We use Epic's metahumans, plus some free animation sets. This part I have struggled with, more experienced people are welcome to take this section of the game over. Right now the player character and NPC's do have most standard animations, but a lot of them look wonky, clipping issues, they are often holding things very unnaturally (weird shoulder/elbow/wrist angles). The clothing is a mess too, that is a whole other thing we have to figure out!

Ships: right now the Wyvern is the only top-tier quality ship, though even it is not at the level we are aiming for, I just have not had the time to work on it. There are a set of ships from earlier that can be upgraded (i.e they are pre Astra 6.3). For ships, we need to have ship companies and a unified aesthetic per company. this will also make sure the visual quality/style of each ship remains consistent. The flight model (atmo and in space) can be worked on. Flight combat, flight first person view does not look great (though the MFD's look decent!), there are plenty of contribution areas for ships right now!

FPS and space combat: barely exists right now! This includes all the NPC work, animations, weapons, damage, effects, etc.

NPC interactions: talking to NPCs (sort of exists right now, note the AI voices are a placeholder. We can probably do without NPC voices for a while), getting missions, friendly NPC's (crewmembers), the surface has barely been scratched!

Lore, writing: if anyone is interested in writing world lore, dialogue, missions, and in the future story campaigns (I think the goal down the line will be to add different campaigns). This would be preferable WITHOUT AI, or only assisted by AI but ideally not sounding like AI slop.

Plenty of other things I am forgetting!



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

## Visual Showcase (`v0.4` — Live Unreal Engine 5.8 Vulkan SM6)

### Seamless Orbit-to-Surface Flight & Ships

| | |
| :---: | :---: |
| ![Atmospheric descent through volumetric clouds at 4,464 m](Docs/media/02_cloud_descent_4500m.jpg)<br/>**Cloud Entry Descent (4,464 m / 1,359 m/s)** — Continuous supersonic plunge through volumetric clouds toward Arden's coastline & alpine peaks. | ![Low-altitude terrain approach over Arden at 101 m](Docs/media/03_low_altitude_approach.jpg)<br/>**Low-Altitude Pull-Up (101 m)** — Seamless `Sward41` meadow & conifer woodland streaming with live cockpit terrain-closure alerts. |
| ![Wyvern 3rd-person liftoff over Valehaven](Docs/media/04_wyvern_liftoff_3p.jpg)<br/>**Wyvern Atmospheric Flight (3rd Person)** — Lifting off from Valehaven toward Arden's alpine ridges with live flight HUD, gear & ramp telemetry. | ![Wyvern parked on Valehaven Pad 01](Docs/media/05_wyvern_valehaven_pad.jpg)<br/>**Wyvern on Valehaven Pad 01** — Walkable multi-role ship with lowered boarding ramp, hoverbike, and frontier starport town. |

### Port Meridian NEXT — Multi-Level Living City

| | |
| :---: | :---: |
| ![Port Meridian NEXT rainy skyline and harbour](Docs/media/06_meridian_skyline_harbour.jpg)<br/>**Port Meridian Skyline & Harbour** — Rain-swept downtown towers, clock tower, Capitol dome, skytrain viaducts, and harbour quays. | ![Crown Quay Starport Landing Pad 01](Docs/media/07_meridian_crown_quay_pad.jpg)<br/>**Crown Quay Starport (Pad 01)** — Canal-front landing apron flanked by cafés, Tern House, glass-vaulted terminals & service craft. |
| ![Port Meridian covered promenade with voiced NPCs](Docs/media/08_meridian_promenade_npcs.jpg)<br/>**Meridian Promenade & Voiced Residents** — Covered commercial avenues with Bakery, Bazaar, Hotel & Tern House signage and daily-routine MetaHumans. | ![Port Meridian East Foundry furnace core](Docs/media/09_meridian_foundry_core.jpg)<br/>**East Foundry (Block 113)** — 4-level walkable industrial block, molten furnace core, brass conduits, stairs & 109 shop counters. |
| ![Port Meridian The Calyx neon music hall](Docs/media/10_meridian_calyx_hall.jpg)<br/>**The Calyx (Block 701)** — Walkable multi-level neon music hall, stage, bar, balconies, and playable roof access. | ![Port Meridian Capitol Garden in rain](Docs/media/11_meridian_capitol_rain.jpg)<br/>**Capitol Garden** — Dynamic precipitation, wet stonework, planted courts, and elevated skytrain transit under Lumen GI. |

### Mos Karris, Natural Worlds & Orbital Stations

| | |
| :---: | :---: |
| ![Mos Karris desert medina alley](Docs/media/12_mos_karris_medina_alley.jpg)<br/>**Mos Karris Medina (Kharis)** — Desert bazaar alleys with woven awnings, windworks, and voiced residents. | ![Ornate walkable Mos Karris interior](Docs/media/13_mos_karris_interior.jpg)<br/>**Mos Karris Walkable Interior** — Hand-dressed desert trading room with patterned rugs, brass tea tables, lanterns, and freight lift. |
| ![Walled desert city of Mos Karris from the air](Docs/media/14_mos_karris_aerial.jpg)<br/>**Mos Karris Aerial** — Full walled desert metropolis surrounded by Kharis's wind-carved erg dunes. | ![Pelagos turquoise ocean archipelago](Docs/media/15_pelagos_archipelago.jpg)<br/>**Pelagos Ocean Archipelago** — Turquoise lagoons, sandy islets, and volumetric clouds rendered with `SpaceViewShaders` Lumen precision fixes. |
| ![Arden shoreline water, reeds and mountain peak](Docs/media/16_arden_shoreline_water.jpg)<br/>**Arden Lakeside Shoreline** — Clear shallow water over river pebbles, cattail rushes, deciduous shoreline, and distant alpine peak. | ![Arden conifer forest floor](Docs/media/17_arden_conifer_forest.jpg)<br/>**Arden Conifer Woodland** — Opaque contoured Nanite ferns, mossy woodland floor, deadfall, and tall conifer stands. |

<p align="center">
  <img src="Docs/media/18_highport_orbital_station.jpg" alt="Highport orbital station in space over the Milky Way starfield" width="85%" />
  <br />
  <em><strong>Highport Orbital Station</strong> — Walkable 1g orbital hub suspended above Arden against the NASA SVS Milky Way starfield.</em>
</p>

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

### Option B: Play a Packaged Release — Windows & Linux (Single-File Downloads)

Download a complete packaged `v0.4.0` build directly from **[Hugging Face](https://huggingface.co/datasets/adamstecklov/openCitizen-releases)** (**no Unreal Engine, Fab, or Megascans downloads required**):

| Platform | Renderer | Size | Single-File Download | Checksums |
| --- | --- | --- | --- | --- |
| **Windows 64-bit** | DirectX 12 SM6 | 18.38 GiB | **[OpenCitizen_v0.4.0_Windows.zip](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.4.0/OpenCitizen_v0.4.0_Windows.zip)** | [SHA256SUMS_WINDOWS.txt](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.4.0/SHA256SUMS_WINDOWS.txt) |
| **Linux 64-bit** | Vulkan 1.3 SM6 | 18.4 GiB | **[OpenCitizen_v0.4.0_Linux.tar.zst](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.4.0/OpenCitizen_v0.4.0_Linux.tar.zst)** | [SHA256SUMS.txt](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.4.0/SHA256SUMS.txt) |

**Windows 64-bit Quick Start:**
1. Extract `OpenCitizen_v0.4.0_Windows.zip` completely (Windows Explorer or 7-Zip).
2. Double-click **`Play_OpenCitizen.bat`** to start in Port Meridian NEXT on Arden (or `Play_OpenCitizen_NoNPCs.bat` / `Play_OpenCitizen_MosKarris.bat`).
3. *(If prompted for DirectX/VC++ DLLs on first run, run `Windows\Engine\Extras\Redist\en-us\UEPrereqSetup_x64.exe`.)*

**Linux 64-bit Quick Start:**
```bash
curl -L -o OpenCitizen_v0.4.0_Linux.tar.zst \
  https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.4.0/OpenCitizen_v0.4.0_Linux.tar.zst
tar --zstd -xf OpenCitizen_v0.4.0_Linux.tar.zst
cd SpaceGame_v0.4_Linux

# Recommended launch (Port Meridian NEXT on Arden, full ground streaming & biome shaders)
./play_spacegame.sh
```

*(Prefer GitHub Releases? Release notes and Linux split `< 2 GiB` mirror parts are also on **[GitHub Releases](https://github.com/adamkutak/openCitizen/releases/tag/v0.4.0)**.)*

Or invoke `./Linux/SpaceGame.sh` (or `Windows\SpaceGame.exe`) directly with custom flags:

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
- `-rdgasynccompute=0 -norhithread` — recommended stability flags on older NVIDIA Turing / Tesla T4 GPUs (Linux Vulkan)

**Requirements (Packaged Builds):**
- **Windows:** 64-bit Windows 10/11, DirectX 12 SM6 GPU with **>= 12–16 GB VRAM** recommended
- **Linux:** 64-bit Linux (Ubuntu 22.04/24.04 tested), Vulkan 1.3 SM6 GPU with **>= 12–16 GB VRAM** recommended, PulseAudio or PipeWire audio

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
