# SpaceGame Phase A — 4-Subagent Parallel Execution Map (Zero File Collisions)

> **Operational Blueprint** for executing **Tracks `UI-SC`, `A1`, `S-FULL`, and `L1`** concurrently across **4 strictly non-overlapping subagent lanes** the moment our current live UE 5.8 visual verification blitz locks.
> Companion to [DESIGN_SC_DIEGETIC_SCREEN_UI_AND_SHIP_SYSTEMS.md](./DESIGN_SC_DIEGETIC_SCREEN_UI_AND_SHIP_SYSTEMS.md).

---

## 1. Concurrency Topology & Zero-Overlap Guarantee

```mermaid
flowchart TD
    Freeze["Step 0: Coordinator Contract Freeze\n(Lock Shared Header Signatures — 0 min)"]
    Freeze --> L1["Lane 1: Track UI-SC\nDiegetic Screen + 8 Interactive MFDs"]
    Freeze --> L2["Lane 2: Track A1-Site\nSliding Doors + Synced Elevator Doors"]
    Freeze --> L3["Lane 3: Track A1-Ship + S-FULL\nSplit V7 Parts + Full SC Ship Controls"]
    Freeze --> L4["Lane 4: Track L1\nDay + Dusk/Night Lighting Overhaul"]

    L1 --> Merge["Step 2: Coordinator Thin Glue Commit\n(~75 lines across 4 bridge files)"]
    L2 --> Merge
    L3 --> Merge
    L4 --> Merge

    Merge --> Build["Step 3: Single AWS UE 5.8 Build + All C++ Tests\n+ Live Showcase Blitz & QA Scorecard"]
```

### Strict Ownership Matrix (ZERO Files Touched by More Than One Lane!)

| File / Directory | Owner | Reason / Isolation Rule |
|---|---|---|
| `Source/SpaceGame/Public/SpaceDiegeticScreen.h`, `Private/SpaceDiegeticScreen.cpp`, `Private/SpaceDiegeticShowcase.cpp`, `Private/Tests/SpaceDiegeticScreenTest.cpp` | **Lane 1 (`UI-SC`)** | Brand-new self-contained diegetic UI + showcase TU |
| `SpaceInstruments.{h,cpp}`, `SpaceMenu.{h,cpp}`, `SpaceUi.{h,cpp}`, `SpacePanels.cpp`, `SpaceWorldPanels.cpp` | **Lane 1 (`UI-SC`)** | Exclusive UI renderer & MFD page owner (`Build.cs` already has `RenderCore/RHI/Slate`) |
| `Source/SpaceGame/Public/SpaceSite.h`, `Private/SpaceSite.cpp`, `Private/Tests/SpaceElevatorTest.cpp` | **Lane 2 (`A1-Site`)** | Exclusive site doors & synchronized elevator doors owner |
| `SpaceShip.{h,cpp}`, `SpaceShipParts.cpp`, `SpaceShipSystems.{h,cpp}`, `SpaceAboard.cpp`, `Private/Tests/SpaceShipV6Test.cpp` | **Lane 3 (`A1-Ship + S-FULL`)** | Exclusive ship runtime, articulation & operability owner |
| `Tools/blender/ships_v7/v7_kit_parts_helper.py`, `build_wyvern_v7.py`, `build_halcyon_v7.py`, `Tools/tests/test_ships_v7_cockpit_and_interiors.py` | **Lane 3 (`A1-Ship + S-FULL`)** | Prototype V7 sub-part splitting (`Wyvern` + `Halcyon`) |
| `Source/SpaceGame/Private/SpaceLightingShowcase.cpp`, `Private/Tests/SpaceLightingStandardsTest.cpp`, `Tools/tests/test_live_lighting_standards.py` | **Lane 4 (`L1`)** | Brand-new standalone lighting showcase TU + unit tests |
| `Tools/sites/city_gen/interior_floorplan_grammar.py`, `Tools/sites/outpost_interiors_composer.py`, `Tools/blender/ships_v7/build_sovereign_v7.py`, `build_foundry_v7.py` | **Lane 4 (`L1`)** | Wealth/planet interior fixture palettes + `Sovereign`/`Foundry` beam/cabin lights (disjoint from Lane 3's `Wyvern`/`Halcyon`!) |
| `SpaceKitTest.cpp`, `SpaceCharacter.cpp`, `SpaceGameMode.cpp`, `Tools/cloud_ue.py` | **Coordinator ONLY** *(Step 2 Glue)* | Frozen during Step 1; Coordinator wires thin ~75-line dispatch & focus glue after all 4 lanes finish |

> **Important `SpaceGame.Build.cs` Note:** `RenderCore`, `RHI`, `Slate`, `SlateCore`, `InputCore`, and `Json` are **already** listed in `PublicDependencyModuleNames`, so **none** of the 4 lanes need to edit `SpaceGame.Build.cs`!

---

## 2. Pre-Sprint Merge-Seam Contracts (First-Try Clean Compile!)

Every lane codes against these exact lightweight C++ interfaces so Lanes 1–4 compile cleanly together with zero type mismatches at Step 2:

### Seam A — Lane 1 (`UI-SC`) ↔ Lane 3 (`S-FULL`): Interactive Ship MFD Snapshot & Command Interface
Defined in `SpaceDiegeticScreen.h` (pure POD structs + `TFunction` callbacks, so Lane 1 NEVER needs to include modified `SpaceShip.h` headers while Lane 3 is editing them!):

```cpp
enum class ESpaceMfdPage : uint8
{
    Power = 0, Shields, Weapons, Heat, SelfStatus, Target, Comms, Nav, Count
};

enum class ESpaceShipLightChannel : uint8
{
    Cabin = 0, NavStrobes, GearFloods, ForwardBeam
};

struct FSpaceMfdTelemetry
{
    bool bPowerPlantOnline = true;
    bool bEnginesOnline = true;
    bool bShieldsOnline = true;
    bool bWeaponsOnline = true;
    bool bGearDown = true;
    bool bRampOpen = false;
    bool bDoorsLocked = false;
    int32 CabinLightMode = 1;       // 0=Off, 1=Normal, 2=TacticalRed
    bool bNavLightsOn = true;
    bool bGearFloodsOn = false;
    bool bForwardBeamOn = false;
    int32 PowerPips[3] = {2, 2, 2}; // Engines, Weapons, Shields
    float ShieldFaces[4] = {1.f, 1.f, 1.f, 1.f}; // Fore, Aft, Port, Stbd
    float CoreHeat01 = 0.f;
    float GunHeat01 = 0.f;
    float JumpFuel01 = 1.f;
    float JumpCharge01 = 0.f;
    float SpeedMps = 0.f;
    float AltitudeM = 0.f;
};

struct FSpaceMfdCommands
{
    TFunction<void(bool)> SetPowerPlant;
    TFunction<void(bool)> SetEngines;
    TFunction<void(int32 /*Eng*/, int32 /*Wep*/, int32 /*Shd*/)> SetPowerTriangle;
    TFunction<void(int32 /*Face0..3 or -1 Reset*/)> BoostShieldFace;
    TFunction<void(bool)> SetGear;
    TFunction<void(bool)> SetRamp;
    TFunction<void(ESpaceShipLightChannel, int32)> SetLightChannel;
    TFunction<void()> EmergencyVentHeat;
    TFunction<void()> RequestLandingPad;
};
```
- **Lane 1** renders all `8` interactive MFD pages purely from `FSpaceMfdTelemetry` and fires callbacks in `FSpaceMfdCommands`.
- **Lane 3** implements the exact corresponding methods on `ASpaceShip` (`BuildMfdTelemetry()`, `SetPowerPlantOnline(bool)`, `SetEnginesOnline(bool)`, `SetPowerTriangle(int32,int32,int32)`, `BoostShieldFace(int32)`, `SetLightChannel(ESpaceShipLightChannel, int32)`, `TriggerEmergencyHeatVent()`).
- **Coordinator Glue (Step 2):** Binds `ASpaceShip` methods into `FSpaceMfdCommands` in 12 lines inside `SpaceShip.cpp` / `SpaceGameMode.cpp`.

### Seam B — Lane 1 (`UI-SC`) ↔ Lane 2 (`A1-Site`): World Elevator & Sliding Door Screen Mounts
Defined in `SpaceSite.h` (pure transform/metadata struct, ZERO dependency on `SpaceDiegeticScreen.h` during Step 1!):

```cpp
struct FSpaceSiteScreenMount
{
    enum class EKind : uint8 { ElevatorCab, ElevatorCall, SlidingDoor, PadTerminal };
    EKind Kind = EKind::SlidingDoor;
    int32 TargetIndex = INDEX_NONE; // ElevatorIdx, DoorIdx, or PadIdx
    int32 StopIndex = INDEX_NONE;   // Elevator stop index for Call pads
    FTransform LocalTransformCm = FTransform::Identity;
    FVector2D SizeCm = FVector2D(42.0, 56.0);
    FString Label;
};
```
- **Lane 2** populates `TArray<FSpaceSiteScreenMount> SiteScreenMounts` on `ASpaceSite` and exposes `CommandSlidingDoor(int32 DoorIdx, bool bWantOpen, bool bLock)` + `CommandElevatorToStop(int32 ElevIdx, int32 StopIdx)` + `GetElevatorTelemetry(int32 ElevIdx, ...)`.
- **Lane 1** implements `USpaceDiegeticScreenComponent::ConfigureElevatorCab(...)`, `ConfigureElevatorCall(...)`, `ConfigureDoorPanel(...)`, `ConfigurePadTerminal(...)`.
- **Coordinator Glue (Step 2):** Iterates `Site->ScreenMounts()` on spawn and attaches `USpaceDiegeticScreenComponent` bound to `Site`'s command methods in ~18 lines!

### Seam C — Lane 1 & Lane 4 ↔ Coordinator (`SpaceKitTest.cpp`): Standalone Showcase TUs
- **Lane 1** writes `namespace SpaceDiegeticShowcaseDetail { void Tick(FContext& Ctx, float Dt); }` in `Source/SpaceGame/Private/SpaceDiegeticShowcase.cpp` (sentinel `[diegetic_ui_live] done`, shots `diegetic_ui_live_1..6.png`).
- **Lane 4** writes `namespace SpaceLightingShowcaseDetail { void Tick(FContext& Ctx, float Dt); }` in `Source/SpaceGame/Private/SpaceLightingShowcase.cpp` (sentinel `[lighting_live] done`, shots `lighting_live_1..8.png` covering Day + Dusk/Night across Meridian, Mos Karran, Outposts, and V7 Ship beams!).
- **Coordinator Glue (Step 2):** Adds two 8-line dispatch branches in `SpaceKitTest.cpp` (`-PlanetDiegeticScreenShowcase`, `-PlanetLightingShowcase`) + two subcommands in `Tools/cloud_ue.py`.

---

## 3. Detailed Lane Assignments & Deliverables

### Lane 1 — `Track UI-SC`: Unified Diegetic Screen System & 8 Interactive Cockpit MFDs
- **Scope:**
  1. Create `USpaceDiegeticScreenComponent` (`SpaceDiegeticScreen.{h,cpp}`):
     - Planar glass-bezel display quad + emissive `UMaterialInstanceDynamic`, pooled `UTextureRenderTarget2D` manager (`FSpaceScreenPool`, hard cap `<= 12` active RTs), batched `FCanvas` + `FSpacePaint` rendering, dirty-flag + distance-tiered update cadence (`15–30 Hz` focused/MFD, `2–5 Hz` `< 15 m`, `0 Hz` `> 20 m`).
     - Analytic ray-plane UV hit-tester (`RayHitUV(const FVector& OriginCm, const FVector& Dir, FVector2D& OutUV, double& OutDistCm)`), virtual pointer cursor drawn onto the 3D glass, `FSpaceScreenHitMap` button/slider hitboxes, and physical power-off blackout when `bPowered == false`.
     - Reusable page controllers: `ElevatorCab`, `ElevatorCall`, `DoorAirlock`, `PadHangar`, `TradeCivicKiosk` (hosting `FSpaceMenuPage` via `Hover`/`Press`!), `ShipEngineeringBay`, and all **`8` Interactive Cockpit MFDs** (`Power`, `Shields`, `Weapons`, `Heat`, `SelfStatus`, `Target`, `Comms`, `Nav`) with clickable top page-switcher tab bar.
  2. Upgrade `SpaceInstruments.{h,cpp}`, `SpaceUi.{h,cpp}`, and `SpaceMenu.{h,cpp}` with unified Star-Citizen color tokens (`NOMINAL` cyan-teal, `ACTIVE` ice-white, `STANDBY` amber, `FAULT` crimson, `OFFLINE` slate) and clickable MFD widgets (interactive Power Triangle, 4-quadrant shield diamond, breaker toggles).
  3. Create `Source/SpaceGame/Private/Tests/SpaceDiegeticScreenTest.cpp` (verifies UV ray-plane accuracy, hit-box dispatch, RT pool cap `<= 12`, unpowered blackout, and all `8` MFD page renders) + `SpaceDiegeticShowcase.cpp` (`-PlanetDiegeticScreenShowcase`, 6 live shots!).
- **Done Gate:** Zero Clang warnings/shadowing, balanced delimiters, `SpaceDiegeticScreenTest` compiles & passes on AWS UE 5.8, and `-PlanetDiegeticScreenShowcase` renders `6` sharp, legible diegetic screens.

### Lane 2 — `Track A1-Site`: Sliding Sci-Fi Building Doors & Synchronized Elevator Doors
- **Scope:**
  1. **Sliding Building & Interior Doors (`FSiteSlidingDoorRuntime` in `SpaceSite.{h,cpp}`):**
     - Replace static `±58°` propped doors (`SpaceSite.cpp:1934–1942`) with runtime pocket doors (`WidthM <= 1.4 m`) and bi-parting sci-fi blast/airlock doors (`WidthM > 1.4 m`).
     - Smooth cubic S-curve easing (`0.65 s` interior / `1.15 s` blast), synchronized leaf collision (disables cleanly once `OpenAlpha > 0.72` so NPCs and players never snag), dual triggers (automatic `< 2.6 m` proximity sensor for unlocked doors with `3.0 s` auto-close when clear; locked/airlock manual command via `CommandSlidingDoor`), overhead LED status tint (green/amber/red), and `35 m` distance tick culling.
  2. **Synchronized Elevator Cab & Shaft Doors (`SpaceSite.{h,cpp}`):**
     - Upgrade `FElevatorRuntime` state machine to `EElevatorPhase`: `IdleOpen` → `ClosingDoors (0.65 s)` → `Moving (trapezoidal S-curve)` → `OpeningDoors (0.65 s)`.
     - Spawn colliding bi-parting **outer shaft landing doors** at every `FElevatorStop` (stay locked shut whenever cab is absent — zero open shafts!) + matching **inner cab doors**, illuminated floor transom strip above every portal, and arrival audio chime trigger.
     - Populate `SiteScreenMounts` (`ElevatorCab`, `ElevatorCall`, `SlidingDoor`, `PadTerminal`) per Seam B.
  3. Extend `Source/SpaceGame/Private/Tests/SpaceElevatorTest.cpp` to assert: doors never open while cab is moving, outer shaft doors block absent floors, sliding door S-curve monotonic `[0..1]` + collision handoff at `0.72`, and `SiteScreenMounts` count matches elevators/doors/pads.
- **Done Gate:** `SpaceElevatorTest` + `test_playable_city_wiring.py` `100%` PASS; zero regression on Port Meridian V11 (`155` elevators) or Mos Karran V4 (`68` elevators).

### Lane 3 — `Track A1-Ship` + `Track S-FULL`: Articulated V7 Ship Parts & Full Star-Citizen Controls
- **Scope:**
  1. **V7 Ship Sub-Part Splitting Prototype (`Tools/blender/ships_v7/`):**
     - Create `v7_kit_parts_helper.py` providing clean collection-based sub-part separation (`part_gear_*`, `part_gear_door_*`, `part_ramp_*`, `part_door_*`, `part_turret_base_*`, `part_turret_gun_*`), watertight bay-recess preservation on `<ship>_c.glb`, Nanite-preserving individual part `.glb` export centered at `PivotM`, and automatic `parts[]` + `bays[]` emission into `Content/Ships/V7/<ship>_report.json`.
     - Prototype on **`wyvern_v7`** (gear doors + 3 oleo legs + boarding ramp + dorsal turret + 2 interior doors) and **`halcyon_v7`** (heavy gear + cargo ramp + 2 turrets + bulkhead doors); update `test_ships_v7_cockpit_and_interiors.py` to validate split part exports + `100.0%` sightline + `_c.glb` walk-graph clearance!
  2. **Full Star-Citizen Ship Systems (`SpaceShip.{h,cpp}`, `SpaceShipParts.cpp`, `SpaceShipSystems.{h,cpp}`, `SpaceAboard.cpp`):**
     - Load JSON `parts[]` & `bays[]` directly in `ASpaceShip::BuildParts()` / `BuildSystemsFromReport()` so every V7 ship animates gear (`[0.0..0.32]` doors → `[0.24..0.88]` struts + `bAim` braces + `bLevel` pads), ramps (`RampSagDeg` ground-flush), airlock doors, and `TurretBases`/`TurretGuns`.
     - Add explicit startup & control state: `bPowerPlantOnline` (`1.8 s` boot sweep), `bEnginesOnline` (`1.5 s` spool, `0` thrust while parked offline), 4-quadrant `ShieldFace[4]` with directional transfer (`BoostShieldFace`), unified `ShipCoreHeat` cooled by `ESpaceBay::Cooler` + `TriggerEmergencyHeatVent()`, active turret firing (`ESpaceBay::Turret`) with AI/Manual toggle, and physicalized repairable `FSpaceBaySpec` bays.
     - Upgrade `Lights` to **4 independent channels** (`Cabin` normal/red-alert/off, `NavStrobes`, `GearFloods` `60,000 cd`, and **`ForwardBeamLight` `180,000 cd` `USpotLightComponent`** reaching `180 m`!).
     - Expose Seam A `BuildMfdTelemetry()` & command setters on `ASpaceShip`.
  3. Extend `Source/SpaceGame/Private/Tests/SpaceShipV6Test.cpp` covering power-plant/engine startup interlocks, 4-quadrant shields, unified cooling, 4-channel lights, turret firing, and JSON `parts[]` kinematic poses.
- **Done Gate:** `SpaceShipV6Test` + `test_ships_v7_cockpit_and_interiors.py` `100%` PASS; `wyvern_v7` & `halcyon_v7` gear/ramp/turret/beam live-verified.

### Lane 4 — `Track L1`: Comprehensive Live UE 5.8 Day + Dusk/Night Lighting Overhaul
- **Scope:**
  1. **Procedural City Interior Lighting Palettes (`Tools/sites/city_gen/interior_floorplan_grammar.py`):**
     - Tune realistic fixture lumens (`6,000–45,000 lm`, calibrated to our newly landed `8.8 EV100` indoor auto-exposure!) with strict wealth/planet color differentiation: Meridian Luxury (`3000K` warm coves + daylight bounce), Market/Civic (`4200K`), Underworld (`5200K` fluorescent + `2600K` sodium corridor pools), and Mos Karran (`2400K` hanging brass lanterns + warm oculus bounce).
  2. **Outpost Interior Lighting Balance (`Tools/sites/outpost_interiors_composer.py`):**
     - Calibrate Military Hangars/HQ Bridges, Refineries, Cargo Loading Bays, and `-8 m` Subsurface Mine Drifts so both daytime and nighttime visits hit `mean_luma ∈ [42, 135]`, `luma_std >= 22`, zero blown highlights and zero black corners.
  3. **V7 Ship Zoned Cabin & Exterior Beam Coordinates (`Tools/blender/ships_v7/build_sovereign_v7.py`, `build_foundry_v7.py`):**
     - Emit zoned `lights[]` (low-glare cockpit, warm `3100K` mess/quarters, crisp `4500K` engineering/cargo) plus exact `landing_lights_m[]` and `forward_beam_m` emitter coordinates into `sovereign_v7_report.json` & `foundry_v7_report.json` (zero overlap with Lane 3's `wyvern_v7`/`halcyon_v7`!).
  4. **Live Day + Dusk/Night Lighting Verification Suite (`SpaceLightingShowcase.cpp`, `SpaceLightingStandardsTest.cpp`, `test_live_lighting_standards.py`):**
     - Implement `-PlanetLightingShowcase` (`8` live shots: Meridian Day + Dusk Plaza/Alley/Interior, Mos Karran Day + Dusk Souk/Cantina, Outpost `-8 m` Mine Drift, and V7 Ship Night Cockpit + `180 m` Searchlight Beam!).
     - Automate threshold validation via `compose_live_ue_sheets.py` (`0` `TOO_DARK` / `BLOWN_OUT` / `FLAT` flags).
- **Done Gate:** `SpaceLightingStandardsTest` + `test_live_lighting_standards.py` + `test_outpost_interiors_audit.py` `100%` PASS; live Day + Dusk/Night lighting sheet `8/8 OK`.

---

## 4. Coordinator Integration Checklist (Step 2 — Post-Parallel Merge)

Once all 4 lanes report GREEN on offline checks:
1. **Wire 4 Thin Glue Files (`~75` lines total, single pass):**
   - `Source/SpaceGame/Private/SpaceKitTest.cpp`: Dispatch `-PlanetDiegeticScreenShowcase` & `-PlanetLightingShowcase`.
   - `Source/SpaceGame/Private/SpaceCharacter.cpp`: Route `FindFocus` center-ray + click/Focus-Zoom to `USpaceDiegeticScreenComponent` and add `0.90 s` smooth 3-stage seat/turret entry interpolation.
   - `Source/SpaceGame/Private/SpaceGameMode.cpp`: Manage `FSpaceScreenPool` lifecycle, Focus-Zoom camera ease, and `NightFactor` exterior streetlamp modulation.
   - `Tools/cloud_ue.py`: Register `diegetic_screen_showcase` and `lighting_showcase` subcommands.
2. **Single Incremental AWS UE 5.8 Build & Automated Test Sweep:**
   - Compile Linux Editor target + run all C++ automation tests (`SpaceDiegeticScreenTest`, `SpaceElevatorTest`, `SpaceShipV6Test`, `SpaceLightingStandardsTest`, `SpaceCityInteriorsTest`, `SpaceSystemsTest`).
3. **Live Visual Proof Blitz:**
   - Capture `-PlanetDiegeticScreenShowcase`, `-PlanetLightingShowcase`, updated `-PlanetShipInteriorShowcase`, and `-PlanetMeridianLiveShowcase` / `-PlanetMosKarranLiveShowcase`; run `compose_live_ue_sheets.py` + `generate_showcase_gallery_md.py` verifying **0 flagged shots**!
