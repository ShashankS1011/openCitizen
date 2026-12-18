# SpaceGame UE 5.8 — Star-Citizen-Grade Diegetic Screen UI, Mechanical Animations, Full Ship Operability & Live Lighting Architecture

> **Engineering Architecture Specification** for the next production phase (**Tracks `UI-SC`, `A1`, `S-FULL`, and `L1`**).
> Grounded directly in SpaceGame's existing UE 5.8 C++ systems (`SpaceShip`, `SpaceShipSystems`, `SpaceShipParts`, `SpaceInstruments`, `SpaceUi`, `SpaceMenu`, `SpacePanels`, `SpaceWorldPanels`, `SpaceHUD`, `SpaceCharacter`, `SpaceSite`, `SpaceGameMode`) and Star Citizen's Building Blocks / Inner Thought / MFD architecture.

---

## Architecture Overview

```mermaid
flowchart LR
    subgraph Input["Unified Player HCI Layer"]
        Reticle["Walk-Up Look Ray\n(ASpaceCharacter::FindFocus)"]
        FocusZoom["Diegetic Focus-Zoom\n(0.28s Smooth Camera Ease)"]
        MFDMode["Cockpit MFD Cursor / Hotkeys\n(Hold F / Alt+1..4)"]
    end

    subgraph UISC["Track UI-SC: Unified Diegetic Screen System"]
        ScreenComp["USpaceDiegeticScreenComponent\n(3D Quad + Cached RT + UV Hit-Test)"]
        CanvasEng["Batched FCanvas + FSpacePaint + SpaceUi\n(Shared Vector Language & Color Tokens)"]
        PageReg["Screen Page Controllers\n(Elevators / Doors / Kiosks / 8 Ship MFDs)"]
    end

    subgraph Runtime["Track A1 + S-FULL: Physicalized World & Ship Runtime"]
        ShipSys["ASpaceShip + FSpaceShipSystems\n(13 ESpaceBay Slots, Power, Heat, Shields)"]
        ShipAnim["ASpaceShip Split Parts & Turrets\n(FSpacePartSpec Gear/Ramp/Canopy/Doors)"]
        SiteAnim["ASpaceSite Sliding Doors & Elevators\n(Bi-Parting Cab+Shaft Doors, S-Curve)"]
    end

    subgraph Light["Track L1: UE 5.8 Live Lighting & QA"]
        Exposure["Roof-Detected Auto-Exposure\n(EV100 12.6 -> 8.8)"]
        ShipLights["4-Channel Ship Lighting\n(Cabin / Nav / Gear Flood / Forward Beam)"]
        QA["compose_live_ue_sheets.py\n(Automated Luma/Std Gate)"]
    end

    Reticle --> ScreenComp
    FocusZoom --> ScreenComp
    MFDMode --> ScreenComp
    ScreenComp <--> CanvasEng
    ScreenComp <--> PageReg
    PageReg --> ShipSys
    PageReg --> ShipAnim
    PageReg --> SiteAnim
    ShipSys --> ShipLights
    ShipLights --> QA
    Exposure --> QA
```

---

## 1. Track `UI-SC` — Unified Star-Citizen-Style Diegetic World-Space Screen UI System

### 1.1 Design Principles (Adapted from Star Citizen Building Blocks + Inner Thought)

1. **Zero Jarring Fullscreen Modal Popups for Physical Interactions:** Every terminal, elevator panel, airlock switch, hangar pad kiosk, ship diagnostic bay, and cockpit MFD is a real emissive display quad mounted in 3D space. If a ship loses `ESpaceBay::PowerPlant` or a breaker is tripped, its screens physically power down.
2. **One Visual Design Language Across All Screens:** Cockpit MFDs, world terminals, elevator panels, and minimal helmet/flight HUD share the exact same chamfered vector frames (`SpaceUi::Panel`, `SpaceUi::Card`), geometric typography, and semantic state palette:
   - **`NOMINAL / ONLINE`** — Crisp Aerospace Cyan-Teal `(0.34, 0.90, 1.00)`
   - **`SELECTED / HOVER / ACTIVE`** — High-Contrast Ice White `(0.95, 0.98, 1.00)`
   - **`STANDBY / CAUTION / CYCLING`** — Industrial Amber `(1.00, 0.72, 0.20)`
   - **`FAULT / LOCKED / CRITICAL`** — Alert Crimson `(1.00, 0.24, 0.22)`
   - **`OFFLINE / UNPOWERED`** — Muted Slate `(0.26, 0.31, 0.38)` (or physical blackout when unpowered)
3. **Direct 3D Cursor / Ray Interaction + Seamless Focus-Zoom:**
   - **Quick Walk-Up Interaction (0-latency):** Looking within `3.5 m` of any diegetic panel projects a live virtual pointer directly onto the 3D quad's UV space; buttons highlight under the pointer and trigger immediately on **Left-Click** or **`F`** (e.g., tapping `FLOOR 03` inside an elevator or `CYCLE AIRLOCK` on a bulkhead without locking player movement!).
   - **Smooth Focus-Zoom (Complex Kiosks & Cockpit MFDs):** Right-clicking / tapping `Z` on a Trade Kiosk, Shipyard Terminal, or Engineering Console — or holding `F` / pressing `Alt+1..4` in a cockpit — smoothly eases the camera (`0.28 s` cubic ease) to frame the 3D screen at crisp reading distance while unlocking free mouse cursor movement across the panel's UV plane. Pressing `Esc`, `Tab`, or backing away smoothly releases focus.

### 1.2 Why Hybrid Deferred-`FCanvas` + Optional `UWidgetComponent` Bridge Beats Pure UMG in SpaceGame

Audit of our existing C++ UI codebase reveals a huge strategic advantage:
- `Source/SpaceGame/Private/SpaceShip.cpp` (`L1945–1982`) **already** draws `1024×640` cockpit displays onto `UTextureRenderTarget2D` using **single-batch deferred `FCanvas` (`FCanvas::CDM_DeferDrawing`) + `FSpacePaint` + `SpaceUi`**, avoiding UE's per-primitive `BeginDrawCanvasToRenderTarget` overhead and avoiding `SlateTickTime` spikes from dozens of ticking UMG widgets.
- `Source/SpaceGame/Public/SpaceMenu.h` (`L131–158`) **already** tracks clickable layout rectangles (`RowBoxes`, `TabBoxes` as `TArray<TPair<FBox2D, int32>>`) with `Hover(FVector2D)` and `Press(FVector2D)`!
- `Source/SpaceGame/Private/SpacePanels.cpp` (`1,982` lines) & `SpaceWorldPanels.cpp` (`1,133` lines) already author all trade, shipyard, fleet, faction, mission, and ship-plan pages through `FSpaceMenuPage` + `FSpacePaint`!

**Recommended Core Component: `USpaceDiegeticScreenComponent` (`Source/SpaceGame/Public/SpaceDiegeticScreen.h`)**

| Layer | Implementation Choice | Rationale |
|---|---|---|
| **3D Surface & Bezel** | Planar/gently curved static mesh quad attached to socket/wall/cockpit dash + dynamic emissive glass material (`M_DiegeticScreen`: `ScreenRT` texture, subtle anti-glare roughness `0.18`, scanline/pixel micro-mask, `PowerAlpha` 0→1 boot sweep, `CursorUV` soft reticle glow) | Integrates seamlessly with UE 5.8 Lumen emissive bounce and respects physical occlusion & glass reflections. |
| **Renderer** | **Primary:** Shared pooled `UTextureRenderTarget2D` (`512×512` for small door/elevator pads, `1024×640` for MFDs & kiosks) rendered via batched `FCanvas` + `FSpacePaint` / `SpaceUi`. **Optional Bridge:** `UWidgetComponent` + `UWidgetInteractionComponent` slot supported for future rich-text/input-field Slate widgets (e.g., ship naming or search filters) using identical visual tokens. | Reuses 100% of `SpaceUi`, `SpaceInstruments`, `SpacePanels`, and `SpaceWorldPanels` with zero Slate/UMG Blueprint duplication and `< 0.35 ms` frame budget! |
| **Hit-Testing & Pointer** | Analytic ray-plane intersection in `USpaceDiegeticScreenComponent` local space (returns exact `FVector2D LocalUV ∈ [0,1]²` in `< 2 µs` without requiring per-triangle complex collision UV lookups!) feeding directly into `FSpaceScreenHitMap` (ordered clickable `FBox2D` regions + `TFunction<void()>` / drag-slider callbacks). | Works identically whether driven by `ASpaceCharacter::FindFocus` center-screen ray, Focus-Zoom mouse ray, or Cockpit MFD free-cursor ray! |
| **Performance & RT Pool** | Global `FSpaceScreenPool` caps active live `UTextureRenderTarget2D` allocations (`max 12` concurrent RTs city-wide, recycled by distance!). Event-driven `bDirty` flag + tiered cadence: Focused / Cockpit MFD = `15–30 Hz` (round-robin 1 RT/frame); Nearby world screen `< 15 m` = `2–5 Hz` or state-change only; Distant `> 20 m` = frozen/sleeping (`0 Hz`) with static low-cost emissive standby material. | Guarantees locked `60+ FPS` even inside Port Meridian V11 (`155` elevators + hundreds of terminals) and on Mac Metal SM5. |

### 1.3 Unified Catalog of Clickable Diegetic Screen Types

#### A. World, Building, Interior & Ship-Side Terminals (`ESpaceScreenKind`)

| Screen Kind | Physical Mounting Location | Resolution | Clickable Controls (Zero Modal Popup!) |
|---|---|---:|---|
| **`ElevatorCabPanel`** | Inside every `ASpaceSite` (`223` city + `62` outpost) and `ASpaceShip` (`Bastion`, `Foundry`) cab wall | `512×640` | Direct clickable floor buttons (`1F LOBBY`, `2F CONCOURSE`, `-8M MINE DRIFT`), current floor & elevation readout, `DOOR OPEN / CLOSE` hold, direction chevrons (`▲/▼`). |
| **`ElevatorCallPad`** | Beside every outer shaft landing door | `256×384` | `CALL CAB` button, live cab altitude/ETA bar, `LOCKED / IN TRANSIT / ARRIVED` status badge. |
| **`DoorAirlockPanel`** | Flanking sliding interior doors, outpost blast vestibules, and ship bulkheads/ramps | `256×384` | `OPEN / CLOSE`, `LOCK / UNLOCK`, `CYCLE AIRLOCK` (pressurization bar on outer hull hatches), transom LED sync. |
| **`PadHangarTerminal`** | Beside every landing pad (`196` pads across Arden & Kharis) & ship hangars | `1024×640` | Ship retrieval / store, pad assignment, quick `REFUEL`, `REARM`, `REPAIR HULL`, live pad clearance & weather telemetry (replaces fullscreen `Services` popup!). |
| **`TradeCivicKiosk`** | Market stalls, starport concourses, guildhalls, cantina bounties | `1024×640` | Directly hosts our existing `FSpaceMenuPage` (`SpacePanels.cpp` & `SpaceWorldPanels.cpp`) right on the 3D glass via Focus-Zoom (`Hover`/`Press` already wired in `FSpaceMenu`!). |
| **`ShipEngineeringPanel`** | Mounted at every `FSpaceBaySpec::PanelM` inside walkable V7 ships | `512×512` | Live bay health/temp/power draw bar, `POWER ON / OFF` breaker, `OVERCLOCK / STEALTH` trim, `DIAGNOSTIC / REPAIR` action, conduit integrity map. |

#### B. Cockpit & Bridge Multi-Function Displays (`8` Switchable MFD Software Pages)

Upgrades `SpaceInstruments::Display()` from `3` static pages (`Nav`, `Situation`, `Systems`) to **`8` interactive, per-slot switchable MFD pages** rendered onto each V7 cockpit/bridge's physical display sockets (`2` MFDs on `Shrike`; `3` on `Wyvern`/`Kestrel`/`Nightjar`; `4–6` on `Halcyon`/`Sovereign`/`Foundry`/`Bastion` multi-crew consoles):

| # | MFD Page (`EMfdPage`) | Interactive On-Screen Controls | Live Telemetry Readouts |
|---:|---|---|---|
| 1 | **`POWER`** *(Power Triangle & Breakers)* | Clickable/draggable **Power Triangle** (`ENG / WEP / SHD` capacitor allocation), individual master switches: `PWR PLANT`, `ENGINES`, `SHIELDS`, `WEAPONS`, `JUMP`, `COOLERS`, `STEALTH MODE` | Total MW output vs demand bar, capacitor charge %, EM/IR signature bars |
| 2 | **`SHIELDS`** | Clickable 4-quadrant shield allocation (`FORE / AFT / PORT / STBD`) + `RESET BALANCED` + `SHIELD ON/OFF` | Per-facing HP %, recharge timer, hardening state, active impact flash |
| 3 | **`WEAPONS`** | Fire-group assignment (`G1 / G2`), gimbal/fixed mode toggle, turret mode (`AI / MANUAL / STAGGER`), weapon group power switches | Capacitor rounds, per-gun heat bar, ammo/reload, convergence range |
| 4 | **`HEAT / COOLERS`** | Cooler power allocation, `EMERGENCY HEAT VENT` button, thermal-alarm mute | Core temp (`K`), per-bay heat contribution (Engines/Weapons/Shields/Jump), cooler dissipation headroom |
| 5 | **`SELF STATUS`** | Clickable deck/zone selector, quick toggles: `GEAR`, `RAMP`, `DOORS LOCK`, `CABIN / NAV / FLOOD / BEAM LIGHTS` | Top-down 2D ship blueprint (`DrawPlan` from `SpacePanels.cpp`!), hull integrity heatmap, 13-bay `ESpaceBay` health list |
| 6 | **`TARGET`** | Sub-target cycle (`ENGINES / SHIELDS / POWER / TURRET`), `SCAN`, `HAIL` | Wireframe target attitude, target shield facings, distance, closure velocity, faction/bounty |
| 7 | **`COMMS / ATC`** | Clickable local frequency list: `REQUEST LANDING PAD`, `REQUEST TAKEOFF`, `HAIL NEAREST SHIP`, `DISTRESS BEACON` | Active channel, assigned pad ID + bearing vector, live subtitle feed |
| 8 | **`NAV / FLIGHT`** | Interactive `System / Local / Surface / Galaxy` map tabs (`SpaceInstruments::MapPoint`), `SET ROUTE`, `SPOOL JUMP`, `COUPLED / DECOUPLED`, `VTOL` | Jump fuel %, route distance, atmosphere pressure/gravity, radar altitude, glideslope |

*Every MFD header strip includes a compact clickable `MENU` tab bar (`PWR | SHD | WEP | HT | STS | TGT | COM | NAV`) so the pilot or co-pilot/engineer can reassign any physical screen on the fly!*

---

## 2. Track `A1` — High-Quality Mechanical Animations for Everything

### 2.1 V7 Hero Ship Articulated Sub-Parts (Splitting Without Breaking Nanite or Collision!)

**Existing C++ Foundation:** `SpaceShipSystems.h` (`L55–85`) and `SpaceShipParts.cpp` (`L205–259`) **already implement** a full hierarchical mechanical rigging solver:
- `FSpacePartSpec`: named drives (`"gear"`, `"ramp"`, `"canopy"`, `"door_*"`, `"hangar"`, `"lift_*"`), sequenced `Window` intervals (`[t0, t1]`), multi-axis `Turns` (`PivotM`, `Axis`, `Deg`), linear `SlideM`, parent-child chains (`Parent`), leveling pads (`bLevel`), and telescoping hydraulic struts (`bAim` from `AimFromM` to `AimToM`)!
- `ASpaceShip::BuildParts()` automatically assigns `BlockAll` collision to walkable ramps, hangar doors, airlock doors, and lift cabs (`L231`), and `NoCollision` to gear struts so physics stays lean!

**What Needs to Change in the V7 Blender Pipeline (`Tools/blender/ships_v7/`):**
Currently, all `8` V7 ships export one monolithic `<ship_id>.glb` + `<ship_id>_c.glb`, leaving `Kind.Parts` mostly empty on V7 hulls. To enable crisp mechanical animation across all `8` ships with **zero Nanite regressions and zero collision holes**:

1. **Collection-Driven Sub-Part Split at Export Time:**
   - Place moving assemblies into dedicated Blender collections (`part_gear_nose`, `part_gear_main_l`, `part_gear_main_r`, `part_gear_door_*`, `part_ramp_main`, `part_door_airlock_*`, `part_canopy`, `part_turret_base_*`, `part_turret_gun_*`).
   - Exclude moving collections from the main static Nanite hull `<ship_id>.glb`, and carve matching recessed wheel-wells / ramp bays in `<ship_id>_c.glb` so the main hull stays watertight around every opening.
   - Export each sub-part centered on its exact mechanical hinge/rail origin (`PivotM`) into `SourceAssets/generated/ships_v7/<ship_id>/parts/SM_<ship>_<part>.glb` (imported to `/Game/Art/Ships/V7/<ship>/Parts/` with **Nanite enabled** and `Coat = 0.0` Polaris PBR!).
   - Emit structured `parts[]` entries into `Content/Ships/V7/<ship_id>_report.json` so `ASpaceShip` loads every ship's articulation directly from JSON with zero hardcoded per-ship C++ coordinates!

2. **Multi-Stage Sequencing (Signature Star-Citizen Mechanical Feel):**
   - **Landing Gear (`~2.8 s` total):** Gear bay doors hinge open (`Window [0.00, 0.32]`) → main oleo struts swing down & extend (`[0.24, 0.88]`) → telescopic hydraulic braces (`bAim`) track strut brackets continuously → articulated footpads (`bLevel`) self-level onto tarmac + suspension compression (`RampSagDeg` / oleo spring compression on touchdown!).
   - **Boarding Ramps (`~2.4 s` total):** Hydraulic latches release + amber warning strobe flashes → inner ramp door lowers (`[0.00, 0.85]`) → articulated toe-plate (`Parent = ramp_main`) unfolds flush onto planet terrain (`[0.65, 1.00]`, dynamic ground-trace `RampSagDeg` stops cleanly on uneven slopes!).
   - **Airlock & Bulkhead Doors (`~0.85 s`):** Bi-parting pocket leaves slide apart along local `±Y` with cubic S-curve damping + pressure-hiss audio + animated red/amber/green threshold strip.
   - **Turret Entry & Seating Transitions (`ASpaceCharacter` + `ASpaceShip::TakeTurret` / `StartRiding`):**
     - Replace instant teleport snap with a smooth 3-phase cinematic blend (`0.90 s` total):
       1. *Approach Align (`0.25 s`):* Gently align character onto `FSpacePostSpec::AtM` (`StandM`) facing seat/turret ring.
       2. *Mount / Seat Transition (`0.45 s`):* Smoothly interpolate camera & skeletal mesh (`USpaceAnimInstance`) from standing eye to seated `SeatM` / turret gimbal eye while rotating swivel pilot chairs (`Wyvern`, `Halcyon`, `Sovereign`, `Foundry`, `Bastion`) or closing `Shrike`'s hinged canopy!
       3. *System Handoff (`0.20 s`):* MFD boot sweep / turret HUD reticle lock-on + gimbal rotation unlocked (`TurretBases` yaw + `TurretGuns` pitch).

### 2.2 Smooth Sliding Sci-Fi Building & Interior Doors (`ASpaceSite`)

**Current State (`Source/SpaceGame/Private/SpaceSite.cpp:1918–1944`):** Streamed city interior doors currently spawn a static box leaf propped open at a fixed `±58°` swing angle with no runtime movement or trigger.

**Target Architecture — `FSiteSlidingDoorRuntime` in `ASpaceSite`:**
- **Door Styles:**
  - *Single-Leaf Pocket Door* (`WidthM <= 1.4 m` — apartments, offices, clinics, outpost quarters): slides cleanly into the adjacent wall pocket along local `TangentLocal`.
  - *Bi-Parting Blast / Commercial Door* (`WidthM > 1.4 m` — megacity lobbies, Fort Halcyon flush blast vestibule, cargo dock thresholds, refinery airlocks): symmetric left/right leaves slide into opposing wall pockets (`±HalfW * 0.92 * OpenAlpha`).
- **Kinematics & Collision:** Smooth cubic S-curve (`OpenAlpha` smoothed via `3t² - 2t³` over `0.65 s` for residential/commercial, `1.15 s` for heavy blast doors) with collision physically attached to each leaf component and safely disabled once `OpenAlpha > 0.72` (zero NPC or player snagging!).
- **Dual Trigger Policy:**
  - *Unlocked Commercial / Residential / Interior Doors:* Automatic proximity sensor (`< 2.6 m` for player OR walking NPCs on `walk_paths`!), auto-closes after `3.0 s` idle once clearance box is empty.
  - *Restricted / Airlock / Hangar Doors:* Triggered via wall-mounted `USpaceDiegeticScreenComponent` (`DoorAirlockPanel`) with synchronized overhead LED status bar.
- **LOD & Budget:** Only doors within `35 m` of the player tick kinematics; distant streamed interiors freeze doors in their resting state (`0 CPU`).

### 2.3 Elevated Elevator Animation (`ASpaceSite` & `ASpaceShip`)

Our smooth trapezoidal S-curve motion solver (`ComputeElevatorProfile` / `EvaluateElevatorDistance`) already works across `223` city elevators, `62` outpost elevators, and `2` capital ship elevators (`Bastion`, `Foundry`). Track `A1` elevates physical realism with 4 upgrades:

1. **Synchronized Inner Cab + Outer Shaft Bi-Parting Doors:**
   - Every shaft stop (`FElevatorStop`) owns an outer landing door pair that stays **physically closed and colliding** whenever the cab is not docked at that floor (eliminating open vertical pits!).
   - Cab owns a matching inner door pair. Both slide open synchronously (`0.65 s` S-curve) on arrival and slide fully shut (`0.65 s`) *before* cab motion begins (`EElevatorPhase`: `IdleOpen` → `ClosingDoors` → `Moving` → `OpeningDoors`).
2. **In-Cab Diegetic Floor-Selector Panel (`ElevatorCabPanel`):** Mounted on the cab sidewall so players click their exact target floor (`1F`, `4F`, `12F ROOF`, `-8M MINE DRIFT`) directly on the 3D screen instead of single-button cycling.
3. **Above-Door Illuminated Floor Transom:** Crisp emissive readout above every shaft door & inside the cab showing current floor number/name and live animated direction arrows (`▲` / `▼`).
4. **Audio-Visual Arrival Feedback:** Subtle hydraulic hum scaled by cab speed (`EvaluateElevatorDistance` velocity derivative), smooth deceleration cue, and warm arrival chime synced with door-open trigger.

---

## 3. Track `S-FULL` — Full Star-Citizen Ship Operability Matrix

Mapping every Star-Citizen flight/engineering capability directly onto SpaceGame's existing C++ classes (`ASpaceShip`, `FSpaceShipSystems`, `SpaceShipParts.cpp`, `ESpaceBay` 13-slot catalog):

| Ship Capability | Existing C++ Anchor | Current Gap | Track `S-FULL` Implementation |
|---|---|---|---|
| **Power Plant On/Off & Flight-Ready Startup** | `ESpaceBay::PowerPlant`, `Systems.Rating()` | Always implicitly powered; no startup state | Add `bPowerPlantOnline`, `PowerBootAlpha (0→1 over 1.8 s)`; powers all MFDs, cabin lights, shields, and subsystems. Off = dark cold ship with emergency red exit strips only! |
| **Engines On/Off & Hover/VTOL** | `ESpaceBay::Engine`, `EnginePower()` | Thrusters always armed while piloted | Add `bEnginesOnline`, `EngineSpoolAlpha (0→1 over 1.5 s)`; `0` thrust while offline (safe parked idle with power & MFDs running!). MFD switch + `I` hotkey. |
| **Power Distribution Triangle** | `ASpaceShip::Power[3]` (`Engines/Weapons/Shields`), `TickPower()` | Fixed integer pips (`0..4`), keyboard-only | Expose continuous/stepped triangle on `POWER` MFD (click/drag + `F5/F6/F7/F8` reset), plus per-bay power breakers and low-EM stealth profile. |
| **4-Channel Ship Lighting** | `Lights (0..2)`, `CabinLamps`, `LightGlows`, `LandingLamps` | Single 3-state scalar; no forward searchlight beam | Split into 4 independent diegetic toggles (`SELF STATUS` MFD + cabin wall switches + `L` cycle): **1) Interior Cabin** (`Normal / Tactical Red / Off`), **2) Exterior Nav & Anti-Collision Strobes** (`LightGlows`), **3) Gear Landing Floods** (`LandingLamps`, `60,000 cd`), **4) Forward High-Power Searchlight Beam** (`ForwardBeamLight` `USpotLightComponent`, `180,000 cd`, `180 m` reach, subtle dust cone!). |
| **Landing Gear** | `SetGear()`, `GearNow/Want`, `bAutoGear` | V7 hulls monolithic (no animated struts yet) | Split V7 gear sub-parts (`part_gear_*`, `part_gear_door_*`, `bAim` braces, `bLevel` pads) + `SELF STATUS` MFD toggle + `N` hotkey + auto-deploy assist. |
| **Ramps & Interior / Airlock Doors** | `SetRamp()`, `RampNow/Want`, `RampBlocked()`, `DriveNow/Want` | V7 ramps/doors static inside monolithic GLB | Split V7 ramp & bulkhead sub-parts + wire exterior/interior `DoorAirlockPanel` diegetic switches + cockpit `OPEN/CLOSE ALL EXTERIOR` & `LOCK DOORS` MFD controls. |
| **Shields & Facings** | `ESpaceBay::Shield`, `ShieldLevel`, `TickPower()` | Single scalar pool; no directional faces | Upgrade to 4-quadrant (Large/Capital) or Fore/Aft (Small/Med) facing pools (`ShieldFace[4]`), directional transfer on `SHIELDS` MFD, and hit-direction shield shimmer VFX. |
| **Pilot Weapons & Firing Turrets** | `BuildGuns()`, `TickTurrets()`, `TakeTurret()`, `ESpaceBay::Gun`/`Turret` | Instant turret snap; no fire-group MFD | Smooth turret entry transition (`Track A1`), `WEAPONS` MFD fire-group & turret AI/Manual selector, physicalized animated `TurretBases` + `TurretGuns` across all `8` V7 ships (`1–7` turrets each!). |
| **Repairable Component Bays** | `FSpaceBaySpec` (`AtM`, `StandM`, `PanelM`), `FSpaceBay` (`13` kinds) | `StandM`/`PanelM` data exists, not yet physicalized on all V7 decks | Populate exact `bays[]` coordinates in V7 reports, mount clickable `ShipEngineeringPanel` at each bay hatch, enable physical hatch open + interior/EVA repair beam restoring bay `Health` & clearing fault sparks! |
| **Jump Drive** | `ESpaceBay::JumpDrive`, `TickJump()`, `JumpFuel()`, `JumpProgress()` | Route target via legacy map screen | Wire `NAV` MFD route selector, `SPOOL JUMP` switch, spooling capacitor/heat draw, alignment indicator, and full cockpit tunnel VFX. |
| **Coolers & Thermal System** | `ESpaceBay::Cooler`, `GunHeat` | Only cools `GunHeat`; engines/shields don't generate heat | Unify into `ShipCoreHeat` (fed by thrust boost, weapons, shield recharge, jump spool; dissipated by `Cooler` bay rating + `EMERGENCY VENT` on `HEAT` MFD) with subtle thruster/vent heat-shimmer feedback. |

---

## 4. Track `L1` — Live UE 5.8 Lighting Standards & Automated Verification Criteria

Building directly on our newly landed **roof-detected indoor auto-exposure (`EV100 12.6` outdoors → `8.8` indoors, `SpeedUp = 3.0`, `SpeedDown = 1.8`, instant teleport snap in `SpaceGameMode.cpp`)** and **`Tools/unreal/compose_live_ue_sheets.py`**, every live UE 5.8 environment must pass strict lookdev and automated luminance gates:

### 4.1 Three Location-Distinct Lighting Grammars

| Domain | Aesthetic & Physical Light Grammar | UE 5.8 Technical Rules | Automated Luma Gate (`compose_live_ue_sheets.py`) |
|---|---|---|---|
| **1. Procedural City Interiors** *(Port Meridian V11 & Mos Karran V4)* | **Distinct per wealth & planet:**<br>• *Meridian Luxury Tower:* Warm `3000K` recessed architectural coves + cool daylight curtain-wall bounce.<br>• *Meridian Market / Civic:* Crisp `4200K` recessed strips + accented display spots.<br>• *Meridian Underworld Tenement:* Gritty `5200K` fluorescent tubes + warm `2600K` sodium corridor pools.<br>• *Mos Karran Adobe Cantina / Bazaar / Homestead:* Warm `2400K` hanging brass lanterns + sun-baked oculus daylight shafts. | • Realistic fixture lumens (`6,000–45,000 lm`, no 500k stadium blowouts needed now that indoor EV adapts to `8.8`!).<br>• Hero key fixtures `CastShadows = false` for soft Lumen room bounce + 1 shadow-casting directional sunshaft where windows/oculi exist.<br>• Strict zero-overlap with ceiling/walls (`SourceRadius = 25–45 cm`). | `mean_luma ∈ [42, 135]`<br>`luma_std >= 22`<br>`p05 >= 4` *(zero crushed black corners)*<br>`p95 <= 245` *(zero clipped plaster)* |
| **2. City Street, Alley, Plaza & Outpost Exteriors** *(Day, Golden-Hour & Night)* | • **Arden (Port Meridian & 50 Outposts):** Crisp alpine blue sky (`RayleighTint = 0.24, 0.56, 1.0`), golden-hour sun `(1.0, 0.95, 0.87)`, warm `3200K` boulevard streetlamps, cool `5000K` industrial catwalk worklamps, amber pad perimeter lights.<br>• **Kharis (Mos Karran & 15 Outposts):** Golden desert sun `(1.0, 0.91, 0.76)`, warm sand-bounce SkyLight `(1.0, 0.92, 0.78)` (`1.85`), `220 m` golden horizon dust haze, `0` cool-blue orbital fill, warm `2500K` souk lanterns & canyon floodlights. | • Exterior street/alley lights auto-scale smoothly with solar elevation (`NightFactor` at dusk/night, subtle practical glow by day).<br>• Zero `BLEND_Translucent` on Nanite meshes (`MI_PBR_ArchGlass_CurtainWall` / `WarmDesert` / `WaterBasin` only!).<br>• Matte stone/concrete/adobe (`RoughMin >= 0.72`, `Wetness = 0.0`). | `mean_luma ∈ [55, 165]` *(day)*<br>`mean_luma ∈ [26, 85]` *(dusk/night)*<br>`luma_std >= 28`<br>`0` `TOO_DARK` / `BLOWN_OUT` / `FLAT` flags |
| **3. V7 Ship Interiors, Exteriors & Searchlight Beams** | • **Cockpit / Bridge:** Low-glare cool instrument ambient (`2,500–5,000 lm`) + emissive MFD bounce so exterior planet/star contrast stays dramatic.<br>• **Crew Quarters & Mess:** Warm residential `3100K` recessed panels.<br>• **Engineering & Cargo Decks:** Crisp `4500K` overhead bays + localized cyan/amber reactor core accents.<br>• **Exterior:** Port red / Stbd green nav beacons, dorsal white strobe, `60,000 cd` gear landing floods, `180,000 cd` forward searchlight beam (`180 m`). | • Dynamic active-lamp pool (`MaxActiveCabinLamps = 24`) sorted by proximity to player eye.<br>• All ship interior/exterior lights toggle physically with `bPowerPlantOnline` & 4-channel lighting breakers.<br>• Polaris dead-matte hull (`Coat = 0.0`, `DustAmount = 0.0`) catches cockpit & pad floodlights cleanly without plastic sheen. | **Cockpit POV:** `mean_luma ∈ [45, 145]`, `luma_std >= 30`<br>**Walk-In Cabins:** `mean_luma ∈ [38, 125]`, `luma_std >= 22`<br>**Night Beam Test:** visible ground illumination pool at `>= 100 m` ahead |

### 4.2 Live UE 5.8 Verification Protocol
Every lighting/UI/animation milestone is verified on AWS Vulkan SM6 via `Tools/cloud_ue.py` + `Tools/unreal/compose_live_ue_sheets.py` + `Tools/unreal/generate_showcase_gallery_md.py`:
- **Day & Night Pairings:** Run both daylight and dusk/night passes on Port Meridian V11, Mos Karran V4, Arden/Kharis outposts, and V7 ships (`ship_interior_showcase` + `v6_fleet_showcase`) verifying zero `TOO_DARK` / `BLOWN_OUT` / `FLAT_WALL_OR_BLANK_SUSPECT` flags and `< 460 KB` proof sheets.

---

## 5. Phased Implementation Roadmap & Acceptance Gates

| Phase | Milestone | Primary Files Touched | Automated & Live UE 5.8 Acceptance Gate |
|---|---|---|---|
| **Phase 1 (`UI-SC-1`)** | Build `USpaceDiegeticScreenComponent` + pooled RT manager + analytic UV ray hit-test + Focus-Zoom controller | `SpaceDiegeticScreen.h/.cpp`, `SpaceCharacter.cpp`, `SpaceUi.cpp` | Unit test UV hit-test & RT pool cap (`<= 12`); live click on 3D test panel without modal popup |
| **Phase 2 (`UI-SC-2`)** | Wire World/Interior Terminals (`ElevatorCabPanel`, `ElevatorCallPad`, `DoorAirlockPanel`, `PadHangarTerminal`, `TradeCivicKiosk`) | `SpaceSite.cpp`, `SpacePanels.cpp`, `SpaceWorldPanels.cpp`, `SpaceGameMode.cpp` | Live UE 5.8 shot of clickable 3D elevator floor pad & pad kiosk in Meridian & Mos Karran |
| **Phase 3 (`UI-SC-3` + `S-FULL-1`)** | Upgrade cockpit displays to 8 interactive MFD pages (`PWR/SHD/WEP/HT/STS/TGT/COM/NAV`) + `bPowerPlantOnline`, `bEnginesOnline`, 4-channel ship lights & forward searchlight beam | `SpaceInstruments.h/.cpp`, `SpaceShip.h/.cpp`, `SpaceShipParts.cpp`, `SpaceShipSystems.h/.cpp` | Live UE 5.8 `ship_interior_showcase` showing readable interactive MFDs + night searchlight beam shot + `SpaceSystemsTest` PASS |
| **Phase 4 (`A1-1`)** | Upgrade `ASpaceSite` sliding interior/blast doors + synchronized cab/shaft elevator doors + floor chimes | `SpaceSite.h/.cpp` | `SpaceCityTest` door clearance + live UE 5.8 open/closed door & elevator cab capture |
| **Phase 5 (`A1-2` + `S-FULL-2`)** | Split V7 ship articulated sub-parts (`gear`, `ramp`, `doors`, `canopy`, `turrets`) in Blender pipeline + JSON `parts[]`/`bays[]` + smooth turret/seat transitions & component bay repair | `Tools/blender/ships_v7/*.py`, `SpaceShipParts.cpp`, `SpaceAboard.cpp`, `SpaceCharacter.cpp` | `test_ships_v7_cockpit_and_interiors.py` (`8/8` sightline + `_c.glb` PASS) + live UE 5.8 gear-up/down, ramp-open & turret-aim shots |
| **Phase 6 (`L1-1`)** | Full day + dusk/night live UE 5.8 lighting audit across Port Meridian V11, Mos Karran V4, 4 outpost interior archetypes, and all 8 V7 ships | `SpaceSite.cpp`, `SpaceShip.cpp`, `SpaceKitTest.cpp` | `compose_live_ue_sheets.py --suite all` + `generate_showcase_gallery_md.py`: **0 flagged shots**, 100% `< 460 KB` sheets |
