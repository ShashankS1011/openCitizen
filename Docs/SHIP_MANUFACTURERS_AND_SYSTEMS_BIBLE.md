# SpaceGame — Master Ship Manufacturers, Star-Citizen Visual Architecture & Physicalized Systems Bible

> **Status:** Track S0 Canonical Specification (Master Reference for Tracks S0, S1, S2, S3 & UE5 Ship Gameplay)  
> **Visual Target:** **Above our Tiered City visual quality (`arden_meridian` / `micro_kit_hangar_armory`) — AAA Star-Citizen-Grade Aerospace Industrial Design**  
> **Engine Alignment:** Direct 1:1 mapping to `Source/SpaceGame/Public/SpaceShipSystems.h`, `SpaceShipSystems.cpp`, and `SpaceItems.h`

---

## 1. Visual Diagnosis: Why Our Current 4 Ships Look "Goofy" & How We Shatter That Ceiling

Before building a single polygon, we audited every existing in-game ship render (`SourceAssets/generated/ship_v4/`, `fighter/`, `halcyon/`, `citadel/`) against iconic **Star Citizen** ship design language (**Aegis Dynamics**, **Anvil Aerospace**, **Crusader Industries**, **RSI**, **Origin Jumpworks**, **Drake Interplanetary**).

### Clinical Post-Mortem of Existing Fleet
| Existing Ship | Current Maker | Specific Visual Defects Diagnosed | Star-Citizen Rebuild Mandate (Track S1+) |
| :--- | :--- | :--- | :--- |
| **Wyvern** (`ship_v4`, Courier / Dropship) | `Tessel Yards` | Bulbous "minivan greenhouse" cockpit sitting awkwardly high atop a narrow duck-beak nose; boxy Lego-crate side engines with flat square vents; thin spindly rectangular stub wings; flat clay/plastic PBR shaders; clunky blocky pilot headrest with two oversized hex bolts; flat rectangular joystick; solid gray wall boxes pretending to be ship systems. | **Sleek Aegis Vanguard × Anvil Valkyrie × Crusader C1 Spirit silhouette:** razor-tapered twin-chine stealth nose with flush, low-profile canted fighter canopy integrated smoothly into the dorsal spine; sculpted vectoring twin-shroud nacelles with articulated exhaust petals & supersonic diverterless cheek intakes; negative-dihedral swept aerodynamic wings; full physicalized interior corridor with open recessed component bays, glowing under-floor power/coolant pipes & interactive engine room manifold. |
| **Shrike** (`fighter`, Interceptor) | `Varda Aerospace` | Oversized soap-bubble glass canopy sticking high above a chunky rectangular slab fuselage; square grid-bevel plates; flat boxy side intakes with zero supersonic boundary-layer shaping; stumpy wings. | **Predatory Aegis Gladius/Sabre × Sukhoi Su-57 / YF-23 stealth interceptor:** razor-thin knife-edge blended fuselage chines, low-slung flush bubble-tapered canopy, S-duct supersonic inlets, aggressive swept gull/delta wings with recessed weapon bays and tucked landing gear wells. |
| **Halcyon** (`halcyon`, Corvette) | `Aurelian Works` | Rounded cylindrical "sausage / space-bus" fuselage with a protruding aquarium fishbowl nose; boxy grey-cube bridge consoles with flat featureless cyan squares; monotonous gridded exterior ribs. | **RSI Zeus Mk II × Perseus × Crusader Hercules sleek armored wedge corvette:** sharp multi-faceted prow chine, recessed armored panoramic bridge integrated cleanly into the upper wedge hull, terraced dorsal armor decks, recessed twin dorsal/ventral turrets, multi-room engineering + engine core deck + crew quarters. |
| **Bastion / Citadel** (`carrier` / `citadel`, Light & Fleet Carrier) | `Concord Naval Yards` | Giant rectangular shoebox/cinderblock slab with repetitive bathroom-tile hull grooves and tiny toy turrets glued on top; flat box hangar jaws. | **Aegis Idris / Javelin × RSI Polaris predatory naval capital carrier:** sloped stealth-faceted split-prow launch jaws, cantilevered armored command island superstructure, layered composite belt armor with glowing recessed thermal radiator banks, massive heavy naval turrets in sunken barbettes, full multi-deck physicalized reactor & drive bays. |

### The 7 Rules of Authentic Star-Citizen Ship Design (NEVER Violate!)
1. **Continuous Compound Chine Lines:** Every sleek ship is governed by 2–3 sweeping primary chine lines running unbroken from nose sensor apex to engine nacelle tail. Never glue a bulbous dome onto a cylinder or stick flat rectangular engine boxes onto slab sides.
2. **Flush, Integrated Canopy & Spine Flow:** Cockpit glass flows directly from the forward nose slope into the dorsal spine fairing with canted, reinforced composite canopy ribs — never a tall rounded greenhouse protruding above the hull line.
3. **Stepped Layered Composite Armor (Macro → Meso → Micro):**
   - *Macro:* Predatory silhouette, swept negative-dihedral or forward-swept wings, recessed intake cowls, canted twin stabilizers.
   - *Meso:* Overlapping chamfered armor plates, recessed ventral weapon bays, tucked landing gear wells, sunken radiator louver trenches, heat-blued vectoring exhaust petals.
   - *Micro:* Recessed torx/hex fasteners, hydraulic scissor links, chrome piston rods, braided hoses, stenciled aerospace warnings (`NO STEP`, `RESCUE`, `DANGER EXHAUST`), subtle edge-wear bare titanium & panel-line cavity AO.
4. **Real Scanned Aerospace PBR (Zero Clay/Plastic, Zero Diamond-Plate Hulls):**
   - All smooth painted hull & interior panels use real CC0 scanned PBR maps (`brushed_titanium`, `painted_steel`, `interior_plaster`) with authentic satin-matte aerospace roughness (`0.38–0.58`), subtle convex edge chipping (`Pointiness`), and crevice AO grime.
   - Bare machined titanium (`metallic 0.92`, `roughness 0.24`), mirror chrome actuator rods, anodized heat-blued exhaust shrouds, wound copper induction coils, quilted ballistic fabric (`canvas_tarp`), and true 3D perforated metal floor grates (`rusty_grate` strictly limited to deck grates!).
   - **Strict Material Hygiene:** NEVER apply corrugated or diamond-plate (`dark_metal`) textures to smooth hull armor, interior wall cladding, or seats.
5. **Architectural Interior Pressure Engineering:** Starship interiors are NOT flat boxes with wallpaper. They feature chamfered octagonal pressure bulkheads, sloping inward-ribbed wall bays, recessed overhead light diffusers & insulated air/coolant ducting, perforated floor grates exposing color-coded glowing power & coolant trunk lines underneath, and tactile grab rails, stowage lockers, and stenciled bulkhead signage.
6. **Physicalized Interactive Systems Everywhere:** Every ship component defined in `ESpaceBay` is a visible, recessed, pull-out or walk-up physical machine behind removable grilles or sliding access doors, connected by visible color-coded conduit runs (`Amber = Power`, `Cyan = Cryo Coolant`, `Red = Fuel/Plasma`, `Slate/Green = Data/Life Support`) and wall relay/fuse junction boxes.
7. **Ergonomic Fighter-Jet Cockpits:** Sculpted zero-G bolstered flight seats (never blocky cubes), angled wrap-around glass MFD consoles with real 2K crisp tactical displays, ergonomic HOTAS flight stick + split twin-engine throttle quadrant, overhead guarded circuit-breaker switchbanks, and defrost vents inside sleek canted canopy arches.

---

## 2. Three-Company Ship Manufacturer Universe Architecture

Mirroring SpaceGame's tiered modular location architecture, ships are organized by **3 distinct aerospace manufacturers** with strict visual identity, shared metric snap contracts, and deliberate cross-company part reuse where appropriate (edited/re-trimmed to each maker's design DNA).

### Company #1 (BUILDING COMPLETE 40-PART KIT NOW): `Tessel Yards`
* **Design DNA:** **Aegis Dynamics × Anvil Aerospace × Crusader C1 Spirit Fusion** — *Rugged Aerospace-Military Utility, Dropships & Multi-Role Couriers.*
* **Canonical Ships:** **Wyvern Mk-II** (`wyvern` — twin-chine multi-role courier/dropship), plus future utility haulers, medivac shuttles, and heavy gunships.
* **Exterior Design Philosophy:**
  * Sharp stealth-chamfered twin-chine fuselages with compound tapered noses and recessed ventral sensor/weapon bays.
  * Swept negative-dihedral aerodynamic wings with sculpted wingtip thruster fairings & underslung stealth ordnance pylons.
  * Sculpted hexagonal/twin-shroud vectoring main thruster nacelles with articulated exhaust petals, chrome hydraulic vector actuators, and heat-blued titanium inner throats.
  * Diverterless supersonic cheek/dorsal intake scoops with internal splitter vanes and compressor blades.
  * **Signature Livery Palette:** Matte Ceramic-White (`#C8CDD4`) primary plates + Deep Gunmetal Titanium (`#2B303A`) structural chassis + Cool Slate (`#505866`) mid-armor + Bold **Burnt-Amber (`#D95218`)** & **Tactical Crimson (`#B8221A`)** manufacturer stripes + crisp stenciled aerospace markings (`TESSEL YARDS // MK-IV`, `NO STEP`, `RESCUE`).
* **Interior Design Philosophy:**
  * Crisp utilitarian aerospace engineering: chamfered octagonal pressure bulkhead archways with twin sliding hydraulic pocket blast doors.
  * Sloped, structurally ribbed wall panels combining warm-grey composite cladding, anodized dark charcoal rib frames, recessed maintenance hatches, grab bars, and warm-white linear cove lighting.
  * Perforated central floor grates revealing live illuminated **Amber Power** and **Cyan Coolant** conduit trunks running cleanly along the sub-floor spine.
  * Exposed overhead insulated air/coolant ducts framed by curved structural pressure ribs and fire-suppression nozzles.
  * Recessed open-front / service-door **physicalized component bays** lining engineering alcoves and the dedicated **Engine Room Manifold** with physical manual throttle/coolant override wheels.
  * Fighter-jet wrap-around 4-MFD glass cockpit with tactile HOTAS + split throttle, overhead guarded breaker switches, and zero-G bolstered pilot seat on slide rails.

---

### Company #2 (Planned Next — Track S2): `Varda Aerospace`
* **Design DNA:** **Aegis Gladius/Sabre × Origin Jumpworks × Sukhoi Su-57 / YF-23 Fusion** — *Predatory High-Performance Interceptors, Stealth Fighters & Fast Couriers.*
* **Canonical Ships:** **Shrike Mk-II** (`shrike` — single-seat stealth interceptor), plus future twin-seat heavy interceptors and recon scouts.
* **Exterior Design Philosophy:**
  * Knife-edge blended wing-body silhouettes with continuous razor chines, sweeping forward-strake LERX roots, and ultra-low-drag flush bubble canopies with minimal thin titanium bracing.
  * Variable-geometry twin 2D-vectoring stealth exhaust nozzles (F-22/YF-23 flat chevron shrouds) and S-duct radar-baffled intakes.
  * Fully recessed internal belly weapon bays & sleek folding tri-gear.
  * **Signature Livery Palette:** Stealth Carbon-Graphite (`#1E222A`) + Brushed Titanium Silver (`#98A0AC`) leading edges + Electric Cobalt/Ice-Cyan (`#1898D8`) or High-Vis Gold (`#E09C24`) squadron trim.
* **Interior / Cockpit & Reuse Strategy:**
  * Ultra-tight fighter cockpit with reclined 30° G-tolerance ejection seat, compact side-stick HOTAS, wraparound curved holographic HUD combiner glass, and exterior fold-down service hatches housing compact S1 physicalized components (reusing & re-housing Tessel Yards' `ty_sys_*` internal cores in sleek Varda exterior service bays!).

---

### Company #3 (Planned Next — Track S3): `Aurelian Works` & `Concord Naval Yards`
* **Design DNA:** **RSI Zeus/Perseus/Polaris × Crusader Hercules × Aegis Idris/UNSC Naval Fusion** — *Heavy Armored Corvettes, Exploration Cruisers & Capital Fleet Carriers.*
* **Canonical Ships:** **Halcyon Mk-II** (`halcyon` — `Aurelian Works` armored multi-deck corvette) and **Bastion / Citadel Mk-II** (`bastion`, `citadel` — `Concord Naval Yards` light & capital fleet carriers).
* **Exterior Design Philosophy:**
  * Sloped armored naval wedge hulls with recessed bridge superstructures, heavy overlapping ceramic-titanium belt plating, sunken multi-barrel turret barbettes, large glowing recessed thermal radiator banks, and massive twin-prow through-deck flight hangar jaws on carriers.
  * **Signature Livery Palette:**
    * *Aurelian Works (Corvette / Exploration):* Warm Pearl-Titanium (`#D4D2CC`) + Deep Naval Slate (`#2A3442`) + Brushed Champagne-Bronze (`#B48A46`) & Deep Teal accents.
    * *Concord Naval Yards (Carriers / Warships):* Heavy Battleship Titanium-Grey (`#4A525E`) + Dark Tactical Charcoal (`#1E2228`) + Naval Warning Ochre (`#D88A1C`) flight-deck markings.
* **Interior & Reuse Strategy:**
  * Wide multi-deck naval corridors (`3.2 m–4.0 m`), commanding tiered CIC bridges with central `ty_bridge_holo_nav_table` (upgraded with Aurelian/Concord naval trim), two-deck vertical fusion reactor & jump-drive engine halls, armored crew mess & quarters, and heavy S2/S3 scaled variants of Tessel Yards' physicalized component cores, bulkheads, stairs, railings, piping, and mag-lock cargo grids!

---

## 3. Physicalized Ship Systems & Gameplay Interaction Architecture

Every single mechanical asset in `Tools/blender/ship_kits/tessel_yards_kit.py` is engineered around **real gameplay interaction**, directly mirroring `Source/SpaceGame/Public/SpaceShipSystems.h` (`FSpaceShipSystems`, `FSpaceBaySpec`, `FSpaceConduitSpec`, `FSpacePostSpec`) and `SpaceItems.h` (`ESpaceBay`).

### 3.1 Canonical 1:1 Mapping: `ESpaceBay` → Physicalized Tessel Yards Asset
| `ESpaceBay` Enum (`SpaceItems.h`) | Tessel Yards 3D Kit Asset | Gameplay Function & Crew Interaction | Visible Damage / Health Feedback (`FSpaceBay::Health`, `Heat`, `Fed`) |
| :--- | :--- | :--- | :--- |
| `ESpaceBay::PowerPlant` | `ty_sys_power_plant_bay` | Generates master ship electrical pool (`PowerOutput()`). Pull-out rack + breaker switch + fusion core cylinder + live power-bar LEDs. Engineer can mend, toggle `bOn`, or hot-swap S1/S2 reactor units. | Nominal: warm amber reactor core + green bar. Overheated: pulsing orange-red coils. Damaged/Failed: dark core, red warning beacon, spark/arc VFX socket at core center. |
| `ESpaceBay::Shield` | `ty_sys_shield_generator_bay` | Projects hull energy barrier (`ShieldPoints`). Dual toroidal emitter coils behind removable protective grille + cyan plasma capacitors + pull-handle. | Nominal: vivid cyan toroidal glow. Low/Damaged: flickering dim cyan, red fault LED, exposed charred capacitor cell. |
| `ESpaceBay::Cooler` | `ty_sys_cooler_unit_bay` | Removes thermal load from engines, shields, weapons & jump drive. Finned cryogenic heat-exchanger core + twin ducted fans + manual coolant shutoff valve + pressure dial. | Nominal: frosted cryo-white fins + cyan flow indicator. Overheated/Damaged: cherry-orange fin glow, steam vent VFX socket, red pressure needle. |
| `ESpaceBay::JumpDrive` | `ty_sys_jump_drive_core` | Charges & executes interstellar jumps (`bCharging`). Spinning gravimetric spool rings + heavy copper shielded busbars + caution chevrons. | Nominal: slow-pulsing cyan/violet spool rings. Charging: bright cyan-white core. Damaged: dark staggered rings + amber fault strobe. |
| `ESpaceBay::Avionics` | `ty_sys_avionics_blade_rack` | Flight computer, radar targeting & autopilot stability. Open optical-server rack with individually pullable glowing flight-computer blade cartridges + top diagnostic screen. | Nominal: steady green/cyan blade activity LEDs + crisp diagnostic screen. Damaged: red error blades, darkened display. |
| `ESpaceBay::Capacitor` | `ty_sys_capacitor_bank_bay` | Buffers high-voltage bursts for weapons & boost thrusters. Stacked insulated ceramic capacitor cells + heavy copper busbars + charge level LEDs. | Nominal: full amber/cyan charge bar. Discharged/Damaged: depleted bar, red breaker trip flag. |
| `ESpaceBay::LifeSupport` | `ty_sys_life_support_unit` | Maintains cabin pressure & breathable O2. Twin pressurized O2 scrubber cylinders, replaceable filter cartridges, analog pressure gauges & emerald status display. | Nominal: emerald green indicator + steady needle. Damaged: amber/red depressurization warning LED. |
| `ESpaceBay::Engine` (Interior Core) | `ty_sys_engine_room_manifold` | **Interactive Engine Room centerpiece:** twin intake turbine housings, glowing plasma injector chamber, physical manual **throttle & coolant override handwheels**, analog pressure gauges, and engineer diagnostic terminal (`Post.Role = "engineer"`). Lets crew actively work, tune, cool, or repair the engines mid-flight! | Nominal: crisp cyan-blue plasma chamber + balanced pressure needles. Overdrive: intense blue-white pulse. Damaged: sputtering amber/red injector + manual override warning beacon. |
| `ESpaceBay::Engine` (Exterior Thruster) | `ty_ext_main_thruster_pod` | Exterior vectoring propulsion nacelle with articulated exhaust petals, chrome hydraulic vectoring actuators, heat-blued inner throat & glowing ion core (`NozzlesM`). | Thrust modulates `ty_emi_ion_blue` intensity & vector petal angle; exterior hull hits damage linked `Engine` bay. |
| `ESpaceBay::FuelTank` | Integrated w/ `ty_sys_engine_room_manifold` + `ty_sys_conduit_coolant_run_2m` (Red Fuel Feed trim) | Stores jump & thruster propellant; pressurized manifold feed lines visibly route into the engine injector chamber. | Pressure gauge drops on fuel depletion or hull leak. |
| `ESpaceBay::Gun` | `ty_ext_gimbal_autocannon` + `ty_ext_wing_weapon_pylon` | Fixed/gimballed forward energy & ballistic ordnance (`Muzzles`). Cowled twin-barrel aerospace cannon with perforated cooling shroud & gimbal yoke mounted on low-drag stealth pylons. | Barrel heat glow under sustained fire (`bFiring`); recoil/damage state. |
| `ESpaceBay::Turret` | `ty_ext_dorsal_turret_housing` | Low-profile recessed manned/remote dual-barrel dorsal defense turret (`FSpaceTurretSpec`). | Tracks gunner station aim vector (`TurretPivotM`, `TurretMuzzlesM`). |
| `ESpaceBay::Utility` | `ty_ext_sensor_nose_array` / under-chin utility mount | Modular chin sensor / lidar / mining-laser aperture mount. | Optical emitter glow active during scan/mining. |
| `ESpaceBay::CargoRack` | `ty_sys_cargo_mag_grid_2m` | Physicalized magnetic floor cargo lock grid (`ExtraHoldKg()`). Recessed floor mag-lock plate with corner guide bollards & live lock status strips (`Green = Locked`, `Amber = Standby`). | Crates physically snap to grid bollards; power loss drops mag-lock status to amber/red. |

### 3.2 Physicalized Conduit & Relay Network (`FSpaceConduit` / `FSpaceConduitSpec`)
Power and coolant **visibly travel through the ship** rather than teleporting via hidden stats:
1. **Sub-Floor Spine (`ty_int_floor_grate_conduit_2m`):** Looking down through the true 3D perforated center floor grate reveals illuminated **Amber High-Voltage Power Trunks**, **Cyan Cryogenic Coolant Twin-Pipes**, and braided auxiliary bundles running continuously from the aft Engine Room & Power Plant forward to the Cockpit & Weapons Capacitors.
2. **Wall-Mounted Conduit Runs (`ty_sys_conduit_power_run_2m`, `ty_sys_conduit_coolant_run_2m`):** Standardized `2.0 m` wall conduit modules clip onto wall ribs at `Z = 0.22 m` (lower service channel) and `Z = 1.88 m` (upper service header), featuring inline mechanical flow-meters, pressure gauges, and red/cyan manual shutoff valve wheels.
3. **Interactive Relay & Fuse Junction Boxes (`ty_sys_conduit_junction_box`):** Placed directly at `FSpaceConduitSpec::JunctionM` along corridors (`StandM` 0.75 m clear in front). Features a hinged armored access cover, 3 physical pull-out glowing circuit fuse cartridges, relay busbars, and tripped-circuit status LEDs so engineers can physically walk up, pull a blown fuse, and repair a broken `FSpaceConduit` (`Health < 0.3`).

### 3.3 Standardized Metric Snap Grid & Cross-Company Socket Contract
All modular ship parts obey one ironclad metric standard so Track S1 (4-ship rebuild) and Tracks S2/S3 (Companies #2 & #3) snap together with **0.000 m millimeter precision**:
* **Blender / Ship-Kit Local Space:** Right-handed metric meters, `+Z` up.
  * **Interior Floor Walkable Plane:** `Z = 0.000 m` (sub-floor conduit trench extends cleanly down to `Z = -0.24 m`).
  * **Longitudinal Bay Module Pitch:** `2.000 m` along `X` (`x ∈ [-1.00, +1.00]`).
  * **Standard Corridor Clear Width:** `2.400 m` along `Y` (`y ∈ [-1.20, +1.20]`); wall inner datum plane sits at local `Y = 0.000 m` facing `-Y` (thickness extends into `+Y` to `+0.36 m`), so port/starboard walls snap directly at `Y = ±1.20 m` (with port wall rotated `180°` around Z).
  * **Standard Deck Clear Height:** `2.600 m` (`Z = 0.00 m` floor to `Z = 2.60 m` ceiling crown; rib haunch meets wall top cleanly at `Z = 2.05–2.60 m`).
  * **Standard Physicalized Component Bay Socket:** `1.12 m (W) × 0.68 m (D) × 1.88 m (H)`, sitting on `Z = 0.00 m`, operational face facing `-Y`, with standardized rear/side conduit port heights at `Z = 0.22 m` (power/coolant lower bus) and `Z = 1.72 m` (overhead distribution header).
  * **UE5 Import Pipeline Compliance:** Every GLB exports with exact named multi-material slots (`ty_*`), clean box/planar UVs (`1 m = 0.5 UV` on tiled PBR, pixel-accurate UV rects on `ty_ui_mfd` and `ty_decal_stencil`), weighted normals, and `Wear` vertex color attribute (`R = convex edge wear`, `G = crevice AO`, `B = accent mask`).

---

## 4. Ship Company #1 (`Tessel Yards`) Complete 40-Part Modular Asset Library Manifest

Built in `Tools/blender/ship_kits/tessel_yards_kit.py` and exported to `SourceAssets/generated/ship_kits/tessel_yards/`:

### Group A — Interior Structural Shell (10 Parts)
1. `ty_int_wall_ribbed_2m` — Sculpted sloped aerospace corridor wall panel (`2.0 × 0.36 × 2.60 m`) w/ angled structural ribs, recessed maintenance hatch, brushed grab rail, upper warm LED cove diffuser, warning stencil plate & lower conduit baseboard.
2. `ty_int_wall_window_2m` — Armored corridor viewport bulkhead (`2.0 × 0.40 × 2.60 m`) w/ chamfered triple-pane tinted armored glass bay, external blast-shutter louver ribs, recessed sill handrail & cabin pressure gauge.
3. `ty_int_bulkhead_door_frame_2m` — Chamfered octagonal pressure bulkhead arch (`0.48 × 2.84 × 2.68 m`) w/ twin recessed sliding pocket blast door leaves, heavy mechanical locking dog bars, illuminated keypad panel, overhead status beacon & `PRESSURIZED AIRLOCK` signage.
4. `ty_int_floor_grate_conduit_2m` — Perforated diamond-bar metal deck grate (`2.0 × 2.40 × 0.24 m`) flush at `Z = 0`, revealing glowing color-coded Amber Power & Cyan Coolant sub-floor trunk pipes, cable harnesses, cross-rib joists & glowing recessed trench strips underneath.
5. `ty_int_floor_corridor_solid_2m` — Chamfered anti-slip aerospace deck tile (`2.0 × 2.40 × 0.14 m`) w/ recessed flush stainless cargo tie-down D-rings, bolted inspection plates, amber safety trim rails & recessed floor courtesy lights.
6. `ty_int_ceiling_rib_duct_2m` — Sculpted curved octagonal ceiling pressure rib cage (`2.0 × 2.84 × 0.72 m`) w/ recessed warm-white architectural light troughs, insulated overhead air/coolant duct manifolds, fire-suppression nozzles & overhead grab handholds.
7. `ty_int_stairs_deck_flight_3m` — Compact angled starship multi-deck staircase (`3.0 × 1.32 × 2.60 m`) w/ perforated anti-slip metal treads, glowing amber step-nose guide strips, twin structural stringer beams, perforated side skirts & brushed-titanium tubular handrails.
8. `ty_int_railing_safety_2m` — Canted starship mezzanine & engine-room safety guardrail (`2.0 × 0.16 × 1.06 m`) w/ bolted floor stanchion shoes, angled structural posts, mid-kickplate, top ergonomic titanium rail & amber caution band.
9. `ty_int_bunk_module_2m` — Star-Citizen-style recessed crew sleep pod (`2.10 × 0.98 × 2.20 m`) w/ contoured quilted mattress & thermal pillow, sliding privacy shutter track, recessed warm reading lamp, personal armor/gear locker, under-bunk stowage drawers & fold-down crew desk w/ status display.
10. `ty_int_airlock_ramp_bay_4m` — Rear hydraulic boarding ramp bay (`4.0 × 3.20 × 2.68 m`) w/ twin heavy chrome hydraulic ramp-actuating pistons, inclined ribbed non-slip boarding ramp with amber hazard chevrons, recessed dual EVA pressure-suit lockers, airlock pressure-cycle control terminal & flood beacons.

### Group B — Physicalized Ship Systems, Piping & Engine Room (12 Parts)
11. `ty_sys_power_plant_bay` — Pull-out armored reactor rack housing a glowing fusion core cylinder, layered wound copper induction coils, protective blast grille, heavy disconnect breaker lever, status LED bar & `REACTOR CORE` diagnostic panel.
12. `ty_sys_shield_generator_bay` — Dual stacked toroidal electromagnetic shield emitter coils behind hinged protective wire-mesh cage, twin cyan plasma capacitor cylinders, pull-out drawer handle & shield telemetry readout.
13. `ty_sys_cooler_unit_bay` — Densely finned cryogenic heat-exchanger radiator core w/ frosted manifold headers, twin ducted axial fans behind safety grilles, analog pressure gauge, manual cyan shutoff valve wheel & cryo temperature display.
14. `ty_sys_jump_drive_core` — Multi-ring gravimetric/jump drive spool assembly w/ tilted magnetic containment rings, glowing central quantum core, heavy copper shielded busbars, caution chevron housing & charge calibration screen.
15. `ty_sys_avionics_blade_rack` — Open optical flight-computer server rack w/ 8 individually sculpted pull-out glowing blade cartridges (thumb latches + optical ports), fiber-optic jumper harnesses & top diagnostic telemetry MFD.
16. `ty_sys_capacitor_bank_bay` — High-voltage weapons/thruster capacitor cabinet housing 6 tall insulated ceramic capacitor cells, heavy copper cross-busbars, glass charge-level bar meters & red emergency discharge breaker.
17. `ty_sys_life_support_unit` — Atmospheric processor housing twin pressurized O2/N2 scrubber cylinders, replaceable pleated filter cartridges, dual brass pressure gauges, flow regulator valve & emerald status readout.
18. `ty_sys_engine_room_manifold` — **Hero Interactive Engine Room Core (`2.80 × 1.85 × 2.52 m`):** twin sculpted intake turbine housings with internal compressor blades, central glowing cyan-blue plasma injector chamber behind armored glass viewports, dual physical **manual throttle & coolant override valve wheels**, analog manifold pressure gauges, ribbed overhead/floor fuel & power hoses, and an angled **Chief Engineer diagnostic terminal** with 3 live screens.
19. `ty_sys_conduit_power_run_2m` — Wall-mounted `2.0 m` high-voltage amber-sheathed armored power trunk twin-pipes + braided black data cable bundle held in bolted titanium clamp brackets with caution tags and splice collars.
20. `ty_sys_conduit_coolant_run_2m` — Wall-mounted `2.0 m` insulated cyan-banded cryogenic coolant twin-pipes w/ inline transparent flow-meter sight glass, brass pressure sensor & manual red/cyan shutoff valve wheel.
21. `ty_sys_conduit_junction_box` — Interactive wall relay & fuse junction box (`0.78 × 0.28 × 0.92 m`) mapped directly to `FSpaceConduitSpec`: partially opened hinged armored cover revealing 4 pull-out glowing fuse cartridges, copper busbar terminals, braided wire pigtails & circuit status LEDs.
22. `ty_sys_cargo_mag_grid_2m` — Recessed floor magnetic cargo lock plate (`2.0 × 2.0 × 0.14 m`) w/ heavy chamfered titanium deck grid, 4 retractable corner guide bollards, glowing emerald/amber mag-lock engagement strips & stenciled `MAG-LOCK DECK` warning badge.

### Group C — Cockpit & Bridge Elements (6 Parts)
23. `ty_cockpit_pilot_seat` — Ergonomic zero-G fighter/aerospace flight chair mounted on articulating heavy slide-rail shock pedestal: contoured quilted seat pan & reclined lumbar spine bolsters, sculpted wrap-around headrest wings (ZERO blocky cubes!), 5-point shoulder harness with titanium quick-release chest buckle, and twin armored armrest consoles.
24. `ty_cockpit_hotas_and_throttle` — Fighter-jet ergonomic contoured flight stick (rubber dust boot, sculpted grip, dual triggers, 4-way hat switch, red weapon pickle button) + split twin-engine throttle quadrant on curved detent rail with friction knob, thruster-vector toggle & guarded afterburner switch.
25. `ty_cockpit_mfd_console_wrap` — Curved wrap-around fighter/dropship instrument binnacle featuring 4 angled high-contrast holographic glass MFD displays (`Flight HUD`, `Hull/Shields`, `Power/Thermal`, `Tactical Radar`), central holo radar projection bowl, tactile backlit push-button bezel keys, rotary knobs, master caution annunciator bar & recessed glare-shield hood.
26. `ty_cockpit_overhead_breakers` — Angled overhead cockpit circuit-breaker & startup panel w/ 3 banks of guarded flip-toggle switches, wire safety cages, pull-out thermal circuit breaker pins, master arm guard & backlit status annunciator strip.
27. `ty_cockpit_canopy_rib_arch` — Razor-sleek canted composite fighter canopy structural frame arch (`1.90 × 1.65 × 1.18 m`) w/ stepped aerospace fairing ribs, tinted gold-cyan dichroic canopy glass panes, interior brushed grab handles, overhead defrost louver vents & canopy-seal weatherstrips.
28. `ty_bridge_holo_nav_table` — Octagonal command bridge holographic star-chart table (`1.85 × 1.85 × 1.06 m`) w/ angled operator keypad stations around the rim, central projector lens emitter, floating glowing cyan orbital star-system & ship vector hologram rings!

### Group D — Exterior Manufacturer Design Philosophy Kit (12 Parts)
29. `ty_ext_main_thruster_pod` — Sculpted Star-Citizen Tessel Yards vectoring main engine nacelle (`3.40 × 1.48 × 1.18 m`): sleek faceted aerodynamic cowling with burnt-amber stripe, forward diverterless intake collar, 8 articulated converging exhaust petals with chrome hydraulic vectoring actuators, heat-blued titanium throat liner & vivid glowing blue-white ion core!
30. `ty_ext_rcs_thruster_quad` — Flush recessed 4-axis maneuvering RCS thruster housing (`0.64 × 0.56 × 0.24 m`) w/ chamfered titanium trim ring, blackened thermal scorch surround, 4 angled conical vernier burn nozzles & recessed service bolts.
31. `ty_ext_intake_scoop_cowl` — Sharp supersonic diverterless dorsal/cheek intake cowl (`2.10 × 1.16 × 0.88 m`) w/ swept knife-edge lip, boundary-layer splitter ramp, angled titanium stator vanes & visible multi-blade internal compressor rotor!
32. `ty_ext_hull_armor_plate_panel` — Layered stepped composite exterior hull armor panel (`2.20 × 1.45 × 0.18 m`) showcasing Tessel Yards surface language: chamfered ceramic-white & gunmetal overlapping tiles, recessed micro panel seams, flush quick-release dzus latches, service port cover & crisp `TESSEL YARDS // NO STEP` aerospace stencil!
33. `ty_ext_radiator_fin_bank` — Recessed fold-out thermal heat-sink radiator assembly (`1.90 × 1.05 × 0.26 m`) w/ armored beveled recess frame, twin hydraulic deployment hinges & densely stacked dark-titanium louver fins glowing faint cherry-amber inside the deep thermal cavity!
34. `ty_ext_landing_gear_strut` — Heavy articulating oleo-pneumatic aerospace landing gear leg (`1.10 × 0.96 × 1.65 m`) w/ forged titanium upper trunnion, gleaming chrome shock piston, exposed helical shock absorber spring, articulated scissor torque link, diagonal retract hydraulic ram, rubber hydraulic lines, LED landing spotlight & wide articulated non-slip ski pad!
35. `ty_ext_wing_weapon_pylon` — Low-drag stealth underwing ordnance hardpoint pylon (`1.75 × 0.34 × 0.52 m`) w/ aerodynamic knife-edge leading fairing, forged sway braces, umbilical power/data cable connector, ammo feed chute & quick-release shackle latches!
36. `ty_ext_gimbal_autocannon` — Sleek cowled twin-barrel aerospace nose/wing autocannon (`2.35 × 0.52 × 0.48 m`) w/ articulated gimbal yoke, faceted armored breech receiver, twin rifled dark-titanium barrels inside perforated cooling shrouds, muzzle flash brakes & recoil dampener cylinders!
37. `ty_ext_dorsal_turret_housing` — Low-profile recessed dual-barrel remote/manned dorsal defense turret (`1.95 × 1.72 × 0.94 m`) w/ sunken armored barbette ring, faceted stealth turret dome, optical targeting sensor blister, dual heavy barrels on armored elevation mantlet & exterior ammo drum cheeks!
38. `ty_ext_sensor_nose_array` — Razor-tapered aerodynamic chin/nose radar & lidar sensor pod (`1.85 × 0.72 × 0.48 m`) w/ faceted stealth radome nose, recessed multi-spectrum sapphire optical aperture lenses, laser rangefinder emitter, twin swept titanium pitot probes & cooling gills!
39. `ty_ext_airlock_docking_collar` — Standardized circular ship-to-ship & station docking ring (`2.20 × 2.20 × 0.58 m`) w/ 4 heavy mechanical alignment guide petals, rubberized pneumatic pressure-seal gasket, 12 radial locking clamps, recessed docking floodlights & inner pressure hatch!
40. `ty_ext_nav_strobe_and_antenna` — Aerodynamic swept dorsal communications blade antenna + wingtip navigation strobe fairing assembly (`1.25 × 0.46 × 0.62 m`) w/ machined base flange, twin swept dielectric blades, anti-collision red/green/white navigation lenses & Pitot-static sensor mast!
