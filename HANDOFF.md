# SpaceGame — Autonomous Engineering & QA Handoff (`HANDOFF.md`)

**Progress through 2026-12-16 UTC**  
**Workspace Root (local checkout):** `<LOCAL_REPO>`  
**Engine & Target:** Unreal Engine 5.8, Linux Vulkan SM6 (Full Lumen GI/Reflections + Nanite + Virtual Shadow Maps + TSR, `1920×1080`, `>= 30 FPS` on NVIDIA Tesla T4 16 GB, streamed via Sunshine NVENC + Moonlight).

---

## 1. Current development line · v0.4

### Terrain streaming · source changes after playtest 40, 16 December

The owner reported 15–30 second gaps in ground coverage and an intermediate plain surface during flight. **Source review only.** The owner deferred testing. The packaged game and the UE asset library are unchanged. GPU1 and CPU2 were stopped after the Sunshine session.

- `APlanetActor` now publishes complete groups of replacement tiles without waiting on unrelated groups or grass. A patch carries its final normal, erosion and land cover maps on first display. Coarse geometry can still cover a region during refinement. On a change of course, the actor releases tiles outside the new plan while retaining all tiles needed by pending replacements. `PlanetFieldStream` tracks the visible ground that supports each page and filters out obsolete pages when async work finishes.
- Arden uses the full scan shader blended directly with the distant survey. The gameplay path no longer loads the Field, Walk, Plateau, Meadow or flight material banks. The existing `Growth/MI_Sward27_*` assets shade grouped plants and are still needed. Earlier shader comparisons live under `Tools/qa/ground_reference`.
- **Next Linux build** needs the new C++ binary and an editor material refresh before cooking. On GPU1 with its existing imported content and the matching `SourceAssets/generated/arden_crowns` files, run `Tools/unreal/refresh_planet_surface.py` in the UE editor with `SPACEGAME_SURFACE_ONLY=arden`. This builds `M_PlanetGround_Arden_Sward41`, `_Grove41` and `_Crowns41` from the installed master. Cook and stage the updated packages. Reusing the build 40 cook alone will fall back to full ground and native scatter.
- Retain `-ArdenGround -ArdenGrassLOD=1 -FieldCover=3 -GrassFraction=1 -FullGrassM=158 -ForestStreamM=4500 -StrataLOD -StrataCliffs -BiomeShaders` from the play profile. Retire `-ArdenBand`, `-ArdenWalk` and `-ArdenFlight*`. Once testing resumes, `-TraceFlightGround` reports `[terrain-coverage]` intervals over 250 ms, splitting missing coverage from time on coarser ground beneath the eye. Check cold arrival, fast descents, low passes, turns and re-entry on the opposite hemisphere. Compare base pass and frame times at the same resolution. There is no new performance measurement yet.

### Review library and operating notes

Start at the [review library](Saved/Review/index.html). [Flight from orbit](Saved/Review/arden-orbit.html) shows a continuous powered approach in the Wyvern from 150 km with two timed 1080p flights. [Arden in flight](Saved/Review/arden-flight31.html) compares full grass with the streaming field and flight shader over eight views. [Street lighting](Saved/Review/street-light29.html) shows the two cities with people. [Into the valley](Saved/Review/arden-descent.html) replays the native descent and supports jumping to specific heights. [The Wyvern over Arden](Saved/Review/arden-cockpit.html) shows the seated pilot view with instruments. [Ground shading at 100 m](Saved/Review/arden-low30.html) isolates meadow cost. [Pelagos](Saved/Review/pelagos-islands30.html) compares the same island group at three heights. [The Capitol](Saved/Review/meridian-capitol30.html) shows both façades. [Performance review](Saved/Review/performance-review.html) opens the measured GPU passes. The [planets](Saved/Review/planet-review.html), [people and flight](Saved/Review/field-review.html) and [city gallery](Saved/Review/meridian-to-orbit.html) use their own verified captures. [The work log](Saved/Review/PROGRESS.md) has build IDs, exact runs and outstanding failures. These are local review files.

- The Linux v0.4 candidate is under `/mnt/ue58/Builds/SpaceGame_v0.4_Linux`. Leave the v0.3 campaign and launcher intact. The GPU workspace has imported content that the Mac does not have. The paths `Content`, `SourceAssets` and `Saved` under `/home/ubuntu/work` are symlinks. Check `readlink -f` on the host and sync only the specific new source assets or data files into their physical destination. A relative-path transfer with a symlink as the first component can replace that link.
- The durable v0.4 package is build 22. Subsequent comparisons use separate stages on GPU1 instance storage. Do not assume a scratch build will persist across an instance stop. The source tarball and input manifest in `Saved/Review` identify each build. Check the work log before syncing.
- Keep the natural assets at full density. Use the full real-geometry field as the reference for a smooth transition through grouped plants, low-angle camera-facing clumps and projected coverage. Check from walking height, 28, 100, 345 and 400 metres and 1 km, and during a continuous descent. Preserve the density and coverage of the original plants. Retain native resolution and Unreal lighting. The [measurement export](Saved/Review/arden-flight27.csv) includes QA timings, Unreal Insights scopes, loaded tuft and instance counts and sampled device memory.
- For a capture, use the renderer and full-quality settings recorded by that trial. Build 29 measured 10–19 FPS for the full reference and 21–31 FPS with the streaming field and flight shader at 100% resolution. The moving descent averaged 24.3 FPS. Those field surveys omit people and sound. For the clip recording, add `--remote-ffmpeg /home/ubuntu/work/Saved/Review/codec/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2` to `--jpeg-review`. See [flight analysis](Tools/qa/meadow_motion.md) for the stage and camera flags.
- Keep city work on Meridian NEXT and Mos Karris (file IDs include `mos_karran`). Reserve Vesper and Cinder for outposts and wilderness.
- Run one UE process at a time on GPU1. Heavy Blender work goes to CPU2. Verify instance addresses before a new session. Keep the Linux rendering features enabled. On the T4, use `-rdgasynccompute=0` while investigating intermittent Vulkan device loss. For a repeatedly failing flight add `-norhithread` as a diagnostic. Record any performance change and the active passes in the Vulkan log. This has helped stability in sampled runs. The underlying issue remains open.
- Use a new wave name for each run. For an existing package, this example checks the populated Mos Karris walk without changing its binary or copying source.

```bash
python3 Tools/qa/auto_qa_runner.py --skip-sync --skip-build --with-npcs --with-sound \
  --suite city_walks --stage 189 --wave "karris_$(date -u +%Y%m%dT%H%M%S)" \
  --jpeg-review --extra-arg=-MeridianNext --extra-arg=-rdgasynccompute=0 --extra-arg=-AsyncReviewShots
```

The runner writes full-size JPEGs, contact sheets, timing data and a scorecard under `Saved/Review/qa_<wave>`. Original PNGs stay on GPU1. Use `--download-only` with the original wave if a copy is interrupted. Functional results, minimum average frame rate and the 99th percentile frame budget are separate checks. Review the actual images, including intermediate states.

### Archived Wave 4 starting point · 12 December

The command and machine state below describe the earlier handoff. See the v0.4 instructions above for current tests.

Wave 4 C++ fixes are **already written locally** and pass `python3 Tools/build_v01_linux.py --check-only --strict-cpp` (`0` errors, `0` warnings). Compiling/running Wave 4 was intentionally paused right before handoff so you can run it as your first action to verify a **`0 / 34 FAIL`** clean sweep:

```bash
# GPU Machine #1 is currently RUNNING and WARM at <GPU1_IP> (no orphaned UE processes)
python3 Tools/qa/auto_qa_runner.py --host <GPU1_IP> --suite all --wave wave4
```

What this single command does (~8–9 min total):
1. `rsync`s local `Source/`, `Config/`, and `Tools/` to `ubuntu@<GPU1_IP>:/home/ubuntu/work/`.
2. Runs a fast incremental C++ compile (`SpaceGame Linux Development`, `-NoUBA -NoUBALocal`, ~60–90 s) and drops the fresh binary directly into `/mnt/ue58/Builds/SpaceGame_v0.3_Linux/Linux/SpaceGame/Binaries/Linux/SpaceGame` (no 13 GB pak recook needed for C++-only changes!).
3. Runs all **34 real in-game `-AutoQA` scenarios** across 6 suites offscreen on the Tesla T4, pulls `auto_qa_metrics.json`, `scorecard.md`, `auto_qa.log`, and raw `1920×1080` PNGs, and generates 6 labeled contact sheets under:
   `Saved/Review/qa_wave4/`

> **CRITICAL:** Always visually inspect all 6 generated contact sheets (`sheet_01_motion_cam.jpg` .. `sheet_06_planets.jpg`) with image reading before accepting any pass!

---

## 2. CRITICAL Source-of-Truth Split (Read Before Running Any `rsync`!)

| Directory / Asset Type | Authoritative Source of Truth | Notes |
| :--- | :--- | :--- |
| **`Source/`, `Config/`, `Tools/`, `Content/Places/`, `Content/Data/`** | **Local git checkout** | All edits live in the local git working tree. Always sync `Source/`, `Config/`, `Tools/` (and `Content/Places/*.json` when changed) **from local checkout -> GPU build host**. |
| **UE 5.8 `.uasset` / `.umap` binary assets (`Content/Art/`, `Content/Materials/`, `Content/Planet/`, `Content/BlackAlder/`, `Content/MSPresets/`)** | **AWS GPU Machine #1** (`/home/ubuntu/work/Content/` on persistent EBS `/mnt/ue58`) | **NEVER `rsync` local Mac `Content/Art/` or `Content/Materials/` over Machine #1!** Machine #1 holds all latest cooked/imported UE 5.8 assets: `375/375` 100% Opaque Contoured Nanite Megascans (`M_MS_FoliageOpaque`, `PreserveArea`), `155` Nanite `/Game/Planet/{Trees,Cover}` meshes (`lods=1`), `1,001` fixed `CTF_USE_COMPLEX_AS_SIMPLE` modular/city meshes, `SM_InteriorUnitCube` / `SM_InteriorGlassCube`, `27` `SM_meridian_seam_chunk_*`, and `MI_Glass_CanopyClear`. |
| **Packaged Linux Build** | **Machine #1** (`/mnt/ue58/Builds/SpaceGame_v0.3_Linux`) | `13 GB` cooked build (`8,246` packages). C++-only changes just replace `Linux/SpaceGame/Binaries/Linux/SpaceGame`. Whenever `.uasset`s or `Content/Places/*.json` change, run an incremental `-iterate` `BuildCookRun` (~6 min on `g4dn.2xlarge`). |
| **Offline Blender Batch Assets** | **Machine #2** (`/mnt/ue58/nanite_foliage_batch/`, etc.) | CPU-only Blender 5.2.1 LTS worker (currently `stopped`). |

---

## 3. AWS Infrastructure, SSH & Sunshine/Moonlight Streaming

- **AWS CLI Profile & Region:** `--profile claude --region us-east-1`
- **SSH Key:** `~/.ssh/<YOUR_KEY>.pem` (user `ubuntu`)
- **Security Group:** `<YOUR_SG_ID>` — **strict `/32` IP rules only (NEVER `0.0.0.0/0`)** for SSH (`22`) and Sunshine/Moonlight (`47984, 47989, 47990, 47998-48000, 48002, 48010`).

### Instances
| Role | Instance ID | Type | AZ | Current State | Current IP | Disk |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Machine #1 (GPU UE 5.8 + Sunshine)** | `<GPU1_INSTANCE_ID>` | `g4dn.2xlarge` (Tesla T4 16 GB, 8 vCPU, 32 GB RAM) | `us-east-1a` | `stopped` (start on demand) | `<GPU1_IP>` | `/` & `/mnt/ue58` EBS + `/opt/dlami/nvme` |
| **Machine #2 (CPU Blender 5.2.1)** | `<CPU2_INSTANCE_ID>` | `c7i.4xlarge` (16 vCPU) | `us-east-1d` | `stopped` | — | `/mnt/ue58` |

> **Important AWS Rules:**
> - `spacegame-idle-shutdown.timer` is **disabled** on Machine #1 (Adam prefers we do NOT prematurely auto-stop instances while actively working — only stop instances when explicitly asked or truly idle overnight).
> - Whenever Machine #1 stops/starts and gets a new public IP, update `~/.config/sunshine/sunshine.conf` with `csrf_allowed_origins = https://<NEW_IP>:47990` and restart `XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user restart spacegame-session.service`.
> - Xorg (`spacegame-xorg.service`) is locked to **`DVI-D-0 connected primary 1920x1080+0+0 @ 60 Hz`** with `ForceFullCompositionPipeline=On` & `TripleBuffer=True` (zero bottom-to-top tearing, zero `1024×768` square crop).

---

## 4. Automated `-AutoQA` Harness & Wave 1 → Wave 3 Verified Progress

### Key Harness Files
- C++ Harness: `Source/SpaceGame/Private/SpaceAutoQA.cpp` (hooked into `SpaceGameMode.h/.cpp`; existing `-PlaytestVerify` in `SpacePlaytestVerify.cpp` remains intact).
- Python Orchestrator: `Tools/qa/auto_qa_runner.py`
  - Flags: `--host <IP>`, `--suite all|motion_cam|meridian_deep|mos_karran|outposts|stations|planets`, `--wave <name>`, `--skip-build`
- Pre-flight C++ & Packaging Validator: `python3 Tools/build_v01_linux.py --check-only --strict-cpp`
- Asset Collision/Interior Audit Script (headless UE 5.8 on Machine #1): `Tools/unreal/fix_v04_qa_assets.py`
- Port Meridian `20 m` Terrace Field Generator: `Tools/sites/upgrade_meridian_terrace_field.py`

### Verified Progression Across Waves 1 → 3 (`1920×1080`, Tesla T4, `-NoNpcs`)

| Metric | Wave 1 (Baseline) | Wave 2 | **Wave 3** |
| :--- | :---: | :---: | :---: |
| **PASS / WARN / FAIL (34 total)** | `11 / 8 / 15` | `14 / 8 / 12` | **`16 / 15 / 3`** |
| **Min FPS / Avg FPS** | `21.5 / 45.3` | `12.8 / 44.2` | **`29.1 / 46.6`** |
| **Worst P99 Frame Spike** | `306.4 ms` | `120.0 ms` | **`96.3 ms`** |
| **`LegacySurfaces`** | `300` | `300` | **`0` (100% PBR)** |
| **`MissingPackages`** | `28` | `0` | **`0`** |
| **`VSM` / `InvalidNanite` / `MissingBlocks` / `Ensures` / `Errors`** | `0 / 0 / 0 / 0 / 0` | `0 / 0 / 0 / 0 / 0` | **`0 / 0 / 0 / 0 / 0`** |

### Major Bugs Already Crushed (Waves 1–3)
- **3P On-Foot Stutter (`#03`) & Ship 3P Chase Violent Oscillation (`#06`):** Fixed the `1.0f > 1.0f == false` sawtooth bug in `ASpaceCharacter::StepViewBlendAlpha()` and `ASpaceShip::Tick()`, implemented post-movement `CalcCamera()` + `Movement->AddTickPrerequisiteActor(this)` + real `dt` ship integration -> `#03` jerk **`11.16 -> 0.14 cm` (80× smoother, `119 -> 0` stutters, `49.0 FPS`)**; `#06` jerk **`184.1 -> 0.89 cm` (200× smoother, `110 -> 0` stutters, `34.0 FPS`)**; `#02` 1P **`0` stutters (`51.4 FPS`)**.
- **Valehaven Pad Ramp Float & Ship Boarding (`#01`):** Converted 64 landing pads/aprons/ramps/stairs + 1,001 modular/city meshes to `CTF_USE_COMPLEX_AS_SIMPLE` with convex hulls stripped -> `FootErr = +2.1 cm`, `SimpleVsComplex = 0.0 cm`, `ramp_open = 1`, `ship_board = 1`.
- **Valehaven Grass Cutoff Halo (`#04`):** Tightened pad/building grass clearings (`SpaceSite.cpp`) + added noise-warped `145 cm` stochastic edge feathering + `0.35× -> 1.0×` tuft scale taper (`APlanetActor::HideIn`) -> `padMin` **`5.00 m -> 0.67 m`**.
- **100% Opaque Contoured Nanite Megascans & Natural Foliage:** Converted all 9 Quixel plant packs (`65/65` variants, `1.59×` tris, `M_MS_FoliageOpaque`, `0%` alpha-cutout overdraw, `375/375` Megascans Nanite) + all `155` remaining `/Game/Planet/{Trees,Cover}` meshes (`PreserveArea`, `lods=1`), assigned native short green `wild_grass_vlkhcbxia` to Arden meadows/highlands and tall wheatfield `rough_meadow_grass_skfjj`/`wild_grass_vczndjqja` to `arden_foothill_farmland`.
- **Port Meridian Ground, Harbour Bay & Capitol Dome (`#07–#14` — `0/8` FAILs):**
  - Fixed `PlanetActor` starving `Nanite::FStreamingManager` (`BackgroundLow` + bounded queues -> Nanite pages stream in `~1.8 s`, zero giant triangles).
  - Upgraded `Content/Places/meridian_v2.json` `terrace_field` from `80 m` (`121×61`) to **`20 m` (`481×241`)** -> buried `SM_meridian_seam_chunk_*` faces dropped **`5,559 -> 0 / 158,369 (0.000%)`**, stairs **`75 -> 0`**, buildings **`886 -> 0`**.
  - Added `FindCoastalMeridianSite()` (`SpaceGameMode.cpp`) placing Port Meridian at Arden's sea-level coastline (`~0.35 m` datum) with carved `-12..-24 m` Harbour Bay seabed so real animated `M_Sea` ocean fills the curved Harbour Bay (`#14`).
  - Restored Capitol Dome & Spire native Gold+Glass PBR (`bKeepNativePbr` widened to `/Game/Art/`), added cool granite/limestone contrast on seam chunks + continuous bollard-free civic waterfront sub-deck + city-wide road/plaza HISM culling.
  - Replaced non-Nanite `/Engine/BasicShapes/Cube` in streamed interiors with Nanite `SM_InteriorUnitCube` (`CTF_USE_COMPLEX_AS_SIMPLE`, light-tight VSM walls/ceilings -> zero wall shadow bleed in `#13`, `SC 330 -> 0 cm` in `#17`).
- **Tidewatch CPU Stall (`#24`), Kharis Checkerboard (`#19`), Crushed Shadows, Vesper Horizon (`#34`) & Water (`#33`):**
  - Added 24 m 3D spatial hash grid for foliage clearings (`PlanetActor.cpp`) -> Tidewatch jumped **`12.8 -> 46.9 FPS` (`P99 120 -> 30.1 ms`)**; Arden Meadow jumped **`25.2 -> 43.9 FPS` (`P99 306 -> 40.4 ms`)**.
  - Fixed LWC Vulkan occlusion checkerboard (`bTreatAsBackgroundForOcclusion = true` + atomic `PromoteReadyTerrainChunks`) -> Kharis redrock `41.8 FPS / P99 26.3 ms`.
  - Fixed world-space `SkyComponent->bLowerHemisphereIsBlack = false` -> eliminated crushed pitch-black urban/outpost shadows everywhere.
  - Fixed Vesper `BottomRadius`/`TracingMaxDistance` black horizon (`64.3 FPS`) & switched SingleLayerWater to smooth SkyLight cubemap reflections (`#33` `45.2 FPS` PASS).
  - Fixed Obsidian Forge (`#21`, `58.9 FPS`) & Frostveil Spire (`#22`, `61.6 FPS`) floor fall-through via synthesized 3-tier amphitheater terrace fields + permanent civic plaza decks.

### Wave 4 Edits Already Staged Locally (Awaiting First Run)
The killed Wave 4 subagent already applied clean, strict-cpp-passing fixes locally for the remaining 3 Wave 3 FAILs + post-teleport P99 spikes:
1. `#17_mos_karran_interior` (`FootErr -26.3 cm` -> `+2.1 cm`): offset spawn clear of low floor cushion props.
2. `#18_mos_karran_aerial` (`29.1 -> 30.2+ FPS`) & `#14_meridian_aerial_east_west` (`30.1 -> 32.8+ FPS`): trimmed small clutter cull distance (`Size < 240 cm`) while keeping all roads/plazas/buildings city-wide.
3. `#31_arden_conifer_forest` (`P99 96.3 -> 30.0 ms`, `45.4 FPS`) + `#19`/`#34` RenderThread spikes: bounded `PromoteReadyTerrainChunks()` `Case B` / level-4 swaps strictly within `MaxSwaps` + capped per-frame tree cell uploads.
4. `#29_orbit_atmosphere_view`: orbital ocean Blue-Marble albedo & cloud tuning.

---

## 5. Prioritized Next Tasks (Direct From Adam's Latest Feedback)

1. **Task 1 — Complete Wave 4 Verification (`0 / 34 FAILs`):**
   - Run `python3 Tools/qa/auto_qa_runner.py --host <GPU1_IP> --suite all --wave wave4`, visually inspect all 6 contact sheets, and confirm `0 / 34 FAILs`, `>= 30 FPS` across all 34 views, `0` VSM/errors/legacy surfaces.
2. **Task 2 — Volumetric Cloud Overhaul (High Priority — Adam Flagged Clouds Look Grainy & Blocky!):**
   - **Root causes already diagnosed** (`SpaceGameMode.cpp:1552-1590`, `SpaceOptions.cpp:145-148`, `Tools/unreal/build_content.py:3035-3159`):
     - `r.VolumetricRenderTarget.Mode = 0` on surface at `68%` TSR traces clouds at **`326 × 183` pixels** (giant `~6×6` screen-pixel blocks + 16-frame checkerboard grain).
     - Starved step budget (`ViewRaySampleMaxCount = 20` ground / `10` orbit, `ViewSampleCountScale = 0.50` / `0.18`, `Shadow.ViewRaySampleMaxCount = 8`, `SkyAO = 0`).
     - `M_Clouds` evaluates 7 octaves of slow procedural HLSL 3D trilinear hash value-noise (`Tone.Noise`, which has visible cubic grid blockiness) with a harsh `edge = 0.065` cutoff.
   - **Recommended Fix:** Replace procedural hash loops in `M_Clouds` with **two pre-baked tileable 3D Perlin-Worley volume textures** (`128³` billowing cumulus shape + `32³` wispy curl/Worley edge erosion, ~2 MB VRAM, ~3× faster per step via hardware trilinear fetch) -> reinvest GPU savings into **`r.VolumetricRenderTarget.Mode = 1` (half-res)**, **`ViewRaySampleMaxCount = 48–64`**, **`ViewSampleCountScale = 0.85–1.0`**, softer wispy edge taper, and smooth multi-scattering — verify both surface (`#01`, `#04`, `#30`, `#34`) and orbit (`#29`) shots stay `>= 30 FPS` on Tesla T4! *(Requires running `build_content.py` clouds step + incremental `-iterate` cook on Machine #1.)*
3. **Task 3 — Ongoing Iterative Port Meridian 1:1 Blender Parity Polish (High Priority — Adam's Core Focus):**
   - Compare live Port Meridian against our Blender/UE5 parity targets:
     - `Saved/Review/` (city layout & UE parity review galleries)
   - Expand `-AutoQA` Suite 2 (`meridian_deep`) with additional district views (East Foundry terraces, West Ridge steps, Midtown alleys, Harbor Promenade Quay waterline close-up) to catch any remaining micro-glitches.
   - Polish `#10`/`#14` Capitol Plaza foreground (the open stone plaza currently has a sparse uniform pin-grid of small planter/bench blocks — group into bespoke boulevard medians / tree groves / landscaped plaza islands).
   - Keep polishing Mos Karran (`#15–#18`, e.g., softening the circular outer wall terrain transition in `#18`).
4. **Task 4 — Cold Startup Load-Time Optimization:**
   - Currently cold launch takes ~2 min (~75 s world init + ~45 s Frame-1 `FlushAsyncLoading` stall loading MetaHuman + 160 GASP clips + 11 PoseSearch databases). Async-preloading or deferring non-player animation databases will make launch snappy for Moonlight playtesting.
5. **Task 5 — NPC Re-Enablement & Animation Polish (After Core World/Visuals Are Locked):**
   - Currently playable builds default to `-NoNpcs`. Single slim MetaHuman archetype (`crowd_average_male_01`, `space.NpcSingleArchetype=1`, `85/85` furniture slots calibrated) and fixed ankle-ribbon custom uniform FBXs (`Tools/blender/build_mh_naval_officer_uniform.py`, `build_mh_smuggler_outfit.py`) are ready to re-verify in a dedicated `-AutoQA` NPC suite once core world polish is done.
6. **Task 6 (Strictly Isolated / Future) — Meridian Next (`Tools/sites/city_gen_v2/`):**
   - Separate clean-sheet procedural multi-city generator (V7 complete, `20/20` tests PASS, `100%` asset parity with Current Meridian). **NEVER overwrite Current Port Meridian (`meridian_v2.json`, `arden_meridian_city_builder.py`)** unless Adam explicitly approves swapping it in.

---

## 6. Hard Guardrails & User Preferences

- **Vesper & Cinder Scope:** Do **NOT** build or focus on cities on Vesper or Cinder — keep them strictly to great outposts (`Obsidian Forge` and `Frostveil Spire`). Focus city perfection on **Port Meridian (Arden)** and **Mos Karran (Kharis)**.
- **Avoid running heavy Blender or GUI Unreal Editor batches on low-RAM laptops** — run UE 5.8 builds/cooks/captures on the GPU build host, and heavy Blender CPU batches on a Linux CPU worker.
- **Never run `git commit` or `git push`** without explicit user approval.
- **Never drop visual quality for M1 Mac** — target full Desktop Linux Vulkan SM6 (`>= 30 FPS` on Tesla T4 1080p with full Lumen + Nanite + VSM).
- **Never use `0.0.0.0/0` in AWS Security Groups** — strict `/32` client IPs only.
- **Always visually inspect rendered images** before reporting a visual fix complete, and save compact `< 900 KB` JPEG contact sheets.

---

## 7. Key Reference Artifacts (From Previous Session)
- Local review galleries & build progression: `Saved/Review/PROGRESS.md` and `Saved/Review/index.html`
- Cloud streaming guide: `Tools/STREAMING_V01_MAC_GUIDE.md`
