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
  <img src="Docs/media/01_wyvern_over_arden.jpg" alt="The Wyvern over a lake on Arden" width="100%" />
  <br />
  <em>The Wyvern over the lakes of Arden. Every picture here was taken in the running game, Unreal Engine 5.8. A few show new work that is still switched off by default.</em>
</p>

---

## Pictures

### Worlds and weather

| | |
| :---: | :---: |
| ![River gorge, Arden](Docs/media/21_arden_river_gorge.jpg)<br/>**River gorge, Arden**: pine woods, limestone walls and clear water from 60 m up. | ![Snow range, Arden](Docs/media/22_arden_snow_range.jpg)<br/>**Snow range, Arden**: the mountains from 4 km, with cloud caught in the valleys. |
| ![A thunderstorm over the sea](Docs/media/11_storm_over_the_sea.jpg)<br/>**A thunderstorm over the sea**: it builds, spreads its anvil and comes ashore with wind, rain and lightning. | ![The same storm at dusk](Docs/media/19_storm_at_dusk.jpg)<br/>**The same storm at dusk**: volumetric cloud, lit by the low sun. |
| ![Canyon wall, Kharis](Docs/media/24_kharis_canyon.jpg)<br/>**Canyon wall, Kharis**: wind-cut layers of red rock above the sand. | ![Evening on the dunes, Kharis](Docs/media/25_kharis_dunes.jpg)<br/>**Evening on the dunes, Kharis**: the sand sea below a broken mesa. |
| ![Under the front, Arden](Docs/media/20_storm_front.jpg)<br/>**Under the front, Arden**: tall grass, and the first rain a few kilometres off. | ![Savanna, Arden](Docs/media/23_arden_savanna.jpg)<br/>**Savanna, Arden**: dry grass and open woods in evening haze. |
| ![Lake shore, Arden](Docs/media/16_arden_shoreline_water.jpg)<br/>**Lake shore, Arden**: clear shallows over pebbles, and rushes. | ![Pelagos](Docs/media/15_pelagos_archipelago.jpg)<br/>**Pelagos**: lagoons and low islands on the ocean world. |

<p align="center">
  <img src="Docs/media/26_sunrise_from_orbit.jpg" alt="Sunrise over Arden seen from orbit, with an aurora" width="100%" />
  <br />
  <em>Sunrise from orbit, with an aurora over the pole. From here down to the grass there is no loading screen.</em>
</p>

### Ships

| | |
| :---: | :---: |
| ![Wyvern](Docs/media/03_wyvern_on_the_pad.jpg)<br/>**Wyvern**: a courier you can walk through: cockpit, bunk, galley, hold and ramp. | ![Lifting off from Valehaven](Docs/media/02_wyvern_liftoff_cockpit.jpg)<br/>**Lifting off from Valehaven**: working displays and switch panels, and an open view. |
| ![Kestrel](Docs/media/04_kestrel_in_flight.jpg)<br/>**Kestrel**: a gunship of flat planes and hard edges. | ![Shrike](Docs/media/05_shrike_on_the_pad.jpg)<br/>**Shrike**: a single-seat interceptor, with ground crew. |
| ![Aboard the Wyvern](Docs/media/08_wyvern_living_deck.jpg)<br/>**Aboard the Wyvern**: the crew eat, sleep, work and stand their watches. | ![Highport](Docs/media/18_highport_orbital_station.jpg)<br/>**Highport**: an orbital station you can walk around. |

### People

| | |
| :---: | :---: |
| ![A street corner in Valehaven](Docs/media/27_valehaven_corner.jpg)<br/>**A street corner in Valehaven**: people keep their own hours: work, meals, errands and talk. | ![In company](Docs/media/30_in_company.jpg)<br/>**In company**: standing about, listening and pointing things out. |
| ![Off duty](Docs/media/28_guards.jpg)<br/>**Off duty**: guards stroll with their rifles down until something happens. | ![In cover](Docs/media/29_in_cover.jpg)<br/>**In cover**: they find cover, lean out to shoot, tend the wounded and give up when it is hopeless. |

### Cities

Port Meridian is being rebuilt at full size; these are from the version in the game now.

| | |
| :---: | :---: |
| ![Port Meridian in the rain](Docs/media/06_meridian_skyline_harbour.jpg)<br/>**Port Meridian in the rain**: downtown and the harbour. | ![Crown Quay](Docs/media/07_meridian_crown_quay_pad.jpg)<br/>**Crown Quay**: the landing pad on the canal. |
| ![East Foundry](Docs/media/09_meridian_foundry_core.jpg)<br/>**East Foundry**: a working furnace hall on four levels. | ![The Calyx](Docs/media/10_meridian_calyx_hall.jpg)<br/>**The Calyx**: a music hall with a stage, bar and balconies. |
| ![Mos Karris](Docs/media/12_mos_karris_medina_alley.jpg)<br/>**Mos Karris**: a covered market lane in the desert city of Kharis. | ![A trading room in Mos Karris](Docs/media/13_mos_karris_interior.jpg)<br/>**A trading room in Mos Karris**: one of the rooms you can walk into. |

### Menus and map

| | |
| :---: | :---: |
| ![Your ship](Docs/media/31_menu_ship.jpg)<br/>**Your ship**: every part has its own condition, heat and power. | ![The map](Docs/media/32_map_arden.jpg)<br/>**The map**: places on Arden, and how far off they are. |

---

## What's Already Built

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
- **Atmosphere & Weather:** volumetric clouds, thunderstorms with lightning, dust storms on Kharis, rain and snow that arrive with the front (`SpacePrecipitation`), and biome-specialized terrain shaders (`-BiomeShaders`, Arden `Sward41`/`Grove41`/`Crowns41`).

### 2. Continuous Orbit-to-Surface Flight & Ship Interiors
- **Wyvern multi-role craft** (`Source/SpaceGame/Private/SpaceFlightModel.cpp`, [`Docs/WYVERN_FLIGHT.md`](Docs/WYVERN_FLIGHT.md)): continuous flight from `150 km` vacuum orbit through atmosphere down to pad touchdown.
- **Three current ships:** the Wyvern (courier), the Kestrel (gunship) and the Shrike (interceptor), each with its own character. Older ships are still in the game and waiting to be remade.
- **Diegetic cockpit instrumentation:** rasterized MFDs (altitude, vertical speed, thrust/boost, airframe/gear/hull status, terrain pull-up alerts), automatic landing gear deployment, and clear canopy optics.
- **Local ship & station gravity (`SpaceWalkGravity`):** walk around your ship's interior and orbital stations at `1g` independently of planetary gravity.

### 3. Procedural Multi-Level Cities & Walkable Interiors
- **Port Meridian & Meridian NEXT (`-MeridianNext`):** 1,257 urban terraces across `10.8 km²`, harbour quays with ferry & waterbus, elevated skytrain viaducts, 979 through-arcades, 34 market halls, Capitol Garden, Arden Archive library, and full multi-level blocks (**East Foundry** Block 113 and **The Calyx** Block 701).
- **Mos Karris (`mos_karran`):** Desert medina, roof skyline, trading houses/souk, windworks, and desert caravan gates.
- **Verified Navigation:** Over `22,900` automated walking, stair, door, and counter-approach capsule sweeps verified in-engine.

### 4. Living World, Voiced Residents & Systemic Galaxy
- **Populated Cities & Outposts:** Daily circadian schedules, Smart-Object seating/counter interactions (ordering & serving at cafés/bars), tailored MetaHuman workwear & civilian outfits, and `SpaceWalkNet` A* navigation.
- **Everyday actions and fights:** carrying, eating, serving, repairing and strolling, plus fighting from cover, wounds, first aid and surrender, all chosen by each person. An automatic check measures limbs that pass through bodies (`Tools/qa`).
- **Voiced Dialogue with Viseme Lip-Sync:** 8 synthetic voice banks (`Content/Data/Dialogue/local_0.svo`..`local_7.svo`, generated offline via Kokoro-82M) driving 24 kHz mono audio and 60 Hz jaw/lip/tongue articulation (`Tools/audio/README.md`).
- **Galaxy Economy, Diplomacy & Fleet Combat:** 40–60 star systems in a background simulation (`WORLD_DESIGN.md`, `FLEET_DESIGN.md`) — manufactured supply chains, faction influence, hailing, lawful patrols, pirate shakedowns, crew morale & boarding defence, and 3D tactical fleet command.

### 5. Automated Visual & Telemetry QA (`-AutoQA`)
- Built-in in-engine QA harness (`Source/SpaceGame/Private/SpaceAutoQA.cpp` + `Tools/qa/auto_qa_runner.py`) supporting deterministic camera/walk/flight suites, FPS & p95/p99 GPU timing reports, collision sweeps, VSM overflow checks, and labeled contact sheets.

---

## Quick Start

### Option A: Run the Standalone C++20 Simulation Tests (10 Seconds, No Unreal Needed)

Anyone with `clang++` or `g++` and `make` can build and test the planetary math, biome/hydrology engine, and orbital flight dynamics immediately:

```bash
# 165 deterministic PlanetCore tests (5.3M+ checks across biomes, terrain, hydrology, weather & scatter)
make test

# Wyvern 150 km -> touchdown orbital approach verification across 10-60 Hz and crosswinds
make test-orbit
```

### Option B: Play a Packaged Release — Windows & Linux (Single-File Downloads)

Download a complete packaged build directly from **[Hugging Face](https://huggingface.co/datasets/adamstecklov/openCitizen-releases)** (**no Unreal Engine, Fab, or Megascans downloads required**):

| Platform | Renderer | Size | Single-File Download | Checksums |
| --- | --- | --- | --- | --- |
| **Windows 64-bit, `v0.5.0`** | DirectX 12 SM6 | 29 GB | **[OpenCitizen_v0.5.0_Windows.zip](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.5.0/OpenCitizen_v0.5.0_Windows.zip)** | [SHA256SUMS_WINDOWS.txt](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.5.0/SHA256SUMS_WINDOWS.txt) |
| **Linux 64-bit, `v0.5.0`** | Vulkan 1.3 SM6 | 29 GB | **[OpenCitizen_v0.5.0_Linux.tar.zst](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.5.0/OpenCitizen_v0.5.0_Linux.tar.zst)** | [SHA256SUMS.txt](https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.5.0/SHA256SUMS.txt) |

`v0.5.0` is the newest version: Arden and Kharis at 1,000 km radius, the full Port Meridian, and new Wyvern, Kestrel and Shrike. The Windows build of `v0.5.0` starts and loads, but nobody has played it on a graphics card yet. If it gives you trouble, please [tell us](https://github.com/adamkutak/openCitizen/issues) and use [`v0.4.0`](https://github.com/adamkutak/openCitizen/releases/tag/v0.4.0) meanwhile.

**Windows 64-bit Quick Start (`v0.5.0`):**
1. Extract `OpenCitizen_v0.5.0_Windows.zip` completely (Windows Explorer or 7-Zip).
2. Double-click **`Play_OpenCitizen.bat`** to start in Port Meridian on Arden (or `Play_OpenCitizen_Valehaven.bat` / `Play_OpenCitizen_MosKarris.bat` / `Play_OpenCitizen_NoNPCs.bat`).
3. *(If prompted for DirectX/VC++ DLLs on first run, run `Windows\Engine\Extras\Redist\en-us\vc_redist.x64.exe`.)*

**Linux 64-bit Quick Start (`v0.5.0`):**
```bash
curl -L -o OpenCitizen_v0.5.0_Linux.tar.zst \
  https://huggingface.co/datasets/adamstecklov/openCitizen-releases/resolve/main/v0.5.0/OpenCitizen_v0.5.0_Linux.tar.zst
tar --zstd -xf OpenCitizen_v0.5.0_Linux.tar.zst
cd OpenCitizen_v0.5_Linux

./play_opencitizen.sh       # Port Meridian on Arden; a saved game goes on where you left it
./play_valehaven.sh         # meadows and woods on Arden
./play_mos_karris.sh        # the desert town on Kharis
./play_no_people.sh         # Port Meridian without people, faster
```

The screen stays dark for one to two minutes while the game loads. Esc opens the menu, where all keys are listed.

*(Release notes and known faults are on **[GitHub Releases](https://github.com/adamkutak/openCitizen/releases/tag/v0.5.0)**.)*

All start scripts pass further flags on to the game, for example `./play_opencitizen.sh -ResX=1920 -ResY=1080 -Windowed`.

**Useful Launch Flags:**
- `-StartPort=Meridian` | `-StartPort=MosKarris` — choose the starting place of a new game (without it: Valehaven)
- `-NoNpcs` — explore without city/outpost NPCs (faster FPS on lower-end GPUs)
- `-NoVoices` — disable recorded `SVO2` dialogue audio (falls back to subtitles)
- `-rdgasynccompute=0 -norhithread` — recommended stability flags on older NVIDIA Turing / Tesla T4 GPUs (Linux Vulkan)

**Requirements (Packaged Builds):**
- **Windows:** 64-bit Windows 10/11, DirectX 12 SM6 GPU with **>= 12–16 GB VRAM** recommended
- **Linux:** 64-bit Linux (Ubuntu 22.04/24.04 tested), Vulkan 1.3 SM6 GPU with **>= 12–16 GB VRAM** recommended, PulseAudio or PipeWire audio

### Option C: Work on the Game (Unreal Engine 5.8)

The full steps for Windows and Linux are in **[Docs/SETUP.md](Docs/SETUP.md)**. In short:

```bash
git clone https://github.com/adamkutak/openCitizen.git && cd openCitizen
python Tools/get_dev_content.py "<private link>"      # Unreal assets, about 45 GB
```

The assets include packs under the licences of Epic Games and Quixel, so they are not public. **Ask for a private link** by
sending a message (see the top of this page). Then read [CONTRIBUTING.md](CONTRIBUTING.md): every piece of work gets its own branch and pull request.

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
| | Left / Right Mouse, `R`, `Q` | Fire / Aim, Reload, Strike |
| | `C` / `Ctrl` | Take Cover / Crouch |
| | `H` | Swap Shoulder |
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
│   └── SpaceViewShaders/  # Project-local UE 5.8 PostConfigInit shader patch loader
├── Tests/
│   ├── PlanetCore/        # 165 standalone C++20 unit tests (`make test`)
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

`v0.5.0` is built from `main` as of 25 December 2026. It is playable, and there is plenty to do:

1. **Dense City Performance (Target: Stable 30+ FPS @ 1080p Native):** Open Arden flight reaches ~30 FPS on a Tesla T4, while dense populated Port Meridian & Mos Karris streets currently run ~18–26 FPS with full Lumen, Nanite, VSM, NPCs, and audio. BasePass, Nanite draw batching, and Lumen/shadow budgets in cities are high-leverage wins.
2. **Planets up close and far away:** Arden and Kharis first. Trees, grass and rocks that hold up at every distance, better ground cover, water and coasts.
3. **Scalable Procedural Urban Districts (`Tools/sites/city_gen_v2/districts/`):** Expanding the multi-level architecture proven on East Foundry (Block 113) and The Calyx (Block 701) into one unified rule set across all 1,257 lots in Meridian NEXT.
4. **Windows:** development happens on Linux at the moment. Building, playing and profiling the current `main` on Windows (DX12) is a great first contribution. CI runs the standalone tests on every pull request; it does not build the Unreal project yet.
5. **Gameplay Loops & Economy UI:** Connecting more of the underlying `SpaceWorld` supply-chain simulation, missions, contracts, ship upgrades, and multi-system jump art.
6. **Open-Source Asset Replacements:** Creating CC0/CC-BY replacements for any optional Epic/Fab/Megascans/MetaHuman assets so contributors can eventually compile a 100% self-contained FOSS build straight from `git clone`.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`ROADMAP.md`](ROADMAP.md) to get started!

---

## Licensing & Third-Party Content

- **Source Code, Tools & Documentation:** [MIT License](LICENSE)
- **Original Project Art, Procedural Data & Dialogue Scripts:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Third-Party Assets:** Public-domain / CC0 / CC BY 4.0 sources (NASA SVS, Solar System Scope, Poly Haven, AmbientCG, Blender Studio, Kokoro-82M) and separate Epic Games / Fab EULA boundaries (Unreal Engine 5.8, Quixel Megascans, MetaHumans, GASP) are documented in full in [`CREDITS.md`](CREDITS.md).
