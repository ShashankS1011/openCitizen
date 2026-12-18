# SpaceGame — Master Quality Bar, Star-Citizen Exterior Granularity, Functional Outpost Interiors, Multi-Tier City Gradients & Planetary Integration Bible

> **Status:** Canonical User Master Directives (Captured 2026-12-05 — Permanent Reference Across All Future Tracks)  
> **Reference Visual Anchor:** `(internal design reference image)` (Star Citizen hard-surface exterior paneling, irregular beveled seams, micro-lines, recessed truss cutouts, slit lights & realistic matte-satin military metallic finish)

---

## 1. Ships — Star-Citizen Exterior Granularity, Realistic Materials & Per-Ship Fixes (`Tracks S5–S6`)

### 1.1 Confirmed Strengths to Preserve
- **Walkable ship interiors are fantastic!** Preserve our interior engineering quality, physicalized pull-out component bays (`ESpaceBay`), live grated floor/wall power & coolant conduits (`FSpaceConduitSpec`), and manufacturer diversity across all 3 ship companies (`Tessel Yards`, `Varda Aerospace`, `Aurelian Works / Concord Naval Yards`).
- **Pilot Cockpit Visibility Law (HARD GATE):** Never occlude the pilot's forward or downward sightline with oversized MFD frames, thick canopy struts, HUD bezels, or high nose cowls. Every ship cockpit MUST pass an eye-position unobstructed visibility audit.

### 1.2 The Secret to Star-Citizen Exterior Quality (`Track S5`)
Inspecting the uploaded Star Citizen reference image reveals why AAA ship exteriors look extraordinarily detailed and real:
1. **4K Non-Repeating Aerospace Hull Paneling & Trim-Sheet Texture Suite (`4096×4096`):**
   - Asymmetric, interlocking chamfered/beveled armor panel lines (NEVER a repetitive square bathroom-tile grid!).
   - Crisp normal-mapped & POM-ready recessed panel seams, micro-fasteners, hinged maintenance hatches, recessed micro-louver vents, airflow grime streaks, panel-to-panel subtle tonal & roughness shifts, and tiny crisp aerospace warning stencils.
   - **Strict Material Realism:** Dead-matte to satin-matte weathered aerospace metal (`Coat Weight = 0.0`, `Roughness 0.54–0.78`, `Specular 0.24–0.36`) — ZERO glossy toy plastic shine, ZERO bright Nerf-orange highlights, ZERO muddy olive/cream camouflage patchwork.
2. **Reusable 3D Exterior Ship Surface-Greeble & Paneling Sub-Kit (`~24` Flush-Snap Parts):**
   - **PERMANENT FLUSH & RECESSED RELIEF LAW (USER DIRECTIVE 2026-12-05):** On average, ship greebling MUST NOT protrude high off the hull surface like raised bricks stuck on top! Keep exterior greebles **low-profile / nearly flush (`2–8 cm` proud)** AND **genuinely RECESSED BELOW the hull armor surface (`-10 .. -25 cm` carved pockets & recessed mechanical trenches framed by flush beveled coamings)** to achieve a true layered 3D spacecraft look — aligned purposefully along structural bulkheads, spine channels, wing roots, and chine seams rather than scattered randomly!
   - Recessed mechanical truss bays & armor cutouts revealing exposed internal structural framing below the hull plane,
   - Dorsal & flank hydraulic/coolant pipe chases tucked down into recessed hull channels under removable cowlings,
   - Razor-low-profile layered stepped overlapping bevel armor plates (`2–8 cm` step relief),
   - Recessed multi-axis micro-RCS thruster pockets & flush louver heat-exchanger bays,
   - Thin comms aerial needles, ECM whip arrays, armored optical blisters, and tiny hooded recessed slit running/nav lights (jewel-like restrained accents, never giant neon bars).
3. **Iterative Exterior Craftsmanship Mandate:** Great ships require repeated modeling passes and dense exterior surface layering using our 4K paneling suite + 3D exterior greeble kit — keep iterating on exteriors until every ship matches the uploaded Star Citizen reference bar.

### 1.3 Ship-by-Ship Redesign & Polish Directives (`Track S6`)
| Ship | Current Feedback | Required V6 Fix |
| :--- | :--- | :--- |
| **`Halcyon`** (Corvette) | Body/silhouette & interior look good, **BUT the head/bridge is too big and windowed — looks like a "big turtle head"!** Halcyon is NOT a capital ship. | **Replace oversized bridge with a sleek, tightly integrated 3–5 seater armored corvette cockpit** flowing cleanly from the curved vaulted upper carapace (NO giant turtle-head aquarium dome!), keep the cool larger curved upper hull / smaller tucked underbelly silhouette, and layer 4K Star-Citizen paneling + 3D greeble trenches across the carapace. |
| **`Wyvern`** (Dropship / Courier) | **Does NOT look good — user hated the olive-green/cream colors** (almost looked better before!). | **Kill the olive-green & cream camo palette completely!** Move to serious, cohesive Star-Citizen aerospace colors (weathered cool gunship charcoal, matte dark titanium-slate, crisp satin chalk-grey primary armor, subtle muted steel-blue/dark-steel tactical markings — ZERO olive camo, ZERO toy orange!). Re-iterate deeply on sleek cohesive exterior hard-surface modeling, 4K panel lines, and 3D recessed mechanical greebles while keeping its compact walkable cabin. |
| **`Shrike`** (Interceptor) | Looks decent, **a bit simplistic** on exterior detail. | Keep the aggressive stealth interceptor stance and massively raise exterior granularity: overlapping chamfered stealth plates, recessed dorsal radiator vents, exposed intake louvers, micro-RCS pockets, comms aerials, hinged bay seams & 4K panel lines. |
| **`Bastion`** (Fleet Carrier) | Looks good! | Layer our new 4K Star-Citizen paneling maps + 3D recessed truss cutouts, dorsal mechanical trenches & restrained slit lighting across the 155 m hull to push it directly to Polaris/Idris film fidelity. |
| **`Kestrel` & `Sovereign`** (Company #2 & #3 Showcases) | Strong creative asymmetric foundations. | Upgrade both onto the 4K Star-Citizen paneling maps + 3D surface greeble kit and audit pilot/cockpit sightlines. |

---

## 2. Architecturally Authentic Outpost Interiors & Universal Elevator System (`Track M4`)

### 2.1 Specific Bug Fix: Flush Interior Doorways (NO Pop-Out Mid-Room Hallways!)
- **Bug Caught in `oi_m3_2_fort_halcyon_threshold_walkin.jpg`:** Walking through the exterior blast doors showed a standalone interior hallway frame jutting/popping out into the middle of the vestibule room instead of sitting flush with the room's back wall.
- **Permanent Architectural Law:** Every interior doorway, airlock threshold, and hallway transition MUST sit **100% flush with its parent room's real perimeter wall** — zero floating or protruding inner door boxes inside rooms!

### 2.2 Universal Physicalized Elevator System (Buildings AND Multi-Deck Ships!)
- Design & implement a reusable **Physicalized Elevator Shaft + Floor Call-Panels + Animated Lift Cab** architecture that works cleanly in BOTH:
  - **Multi-story Outpost & City Buildings** (connecting Ground Concourses ↔ Control Tower HQ Bridges, Deep Mine Surface Headhouses ↔ Subsurface Drifts, Tall City Towers ↔ Skywalk Decks), and
  - **Multi-deck Starships** (connecting Hangar/Cargo Decks ↔ Crew Decks ↔ Engineering ↔ Bridge).

### 2.3 Location-Specific Functional Whole-Building Interiors (NO Generic Random Small Rooms!)
Every outpost interior MUST match the real purpose, scale, and exterior landmarks of that specific building:
1. **Military Bases (`Fort Halcyon`, `Citadel Vanguard`, `Fort Dust-7`, `Citadel Red-Bastion`):**
   - **Hangars Physically Wired to Interior:** Ship hangars open directly into ground-level crew airlocks, briefing/armory corridors, and elevated 2F Hangar Control Galleries overlooking the landing deck (land your ship → walk off ramp → straight through real hangar doors into the base!).
   - **Control Tower Physically Wired to Interior via Elevator:** The tall exterior control tower (`m45_garrison_control_tower_32m` / `m45_command_monolith_56m`) connects via an interior elevator shaft directly to the top panoramic **Base Command Bridge / HQ** overlooking the entire outpost!
2. **Refineries (`Red-Slag Smelter`, `Tideforge`):**
   - **Monumental Cavern-Scale Smelter Hall:** Instead of dividing the huge 96 m exterior shell into tiny unrelated rooms, carve a **colossal, soaring multi-story Smelter Hall** that truly fills the vastness of the exterior bastion (towering molten crucibles, overhead ladle cranes, pouring troughs, multi-level perimeter catwalks, elevated foundry control room), with real blast doors connecting to flanking assay labs, turbine rooms, and elevator shafts.
3. **Cargo Ports (`Osprey Freight`, Starport Cargo Hubs):**
   - **Integrated Cargo Hangar & Automated Loading Dock:** Real interior loading bay directly connected to customs offices, manifest control desks, crane catwalks, and crew dorms.
4. **Mining Complexes (`Deepvein Gorge`, `Crimson Maw`):**
   - **Surface Headhouse → Deep Mine Elevator Shaft → Ore Crusher Gallery & Subsurface Drift Tunnels.**

---

## 3. Multi-Tier Procedural City Engine — Micro-Neighborhood Gradient Fields & City-Unique Procedurals (`Tracks C1–C2`)

### 3.1 Diagnosis: Eliminating Urban Monotony Through Layered Procedural Tiers
What is missing from current cities (both large metropolis `Port Meridian` and frontier `Mos Karran`) and how layered procedural tiers fix it:
1. **Continuous Micro-Neighborhood Gradient Field (`Tools/sites/city_gen/micro_neighborhood_field.py` — `Track C1`):**
   - Current cities vary mainly at coarse macro district scale (`downtown`, `industrial`, `residential`), making wide areas feel too uniform.
   - **Upgrade:** Generate **dozens to hundreds of distinct micro-neighborhood cells** (purely procedural OR seeded by designer/handcrafted region markers that feed smoothly into the solver) with **seamless continuous gradient blending** across neighborhood boundaries (zero hard Lego seams!).
   - Every `(x, y)` point in any city queries continuous knobs:
     - **`macro_role`:** `downtown_core`, `shopping_arcade`, `high_rise_living`, `low_rise_living`, `industrial_cargo`, `starport_apron`, `bazaar_market`, `civic_plaza`, `slum_warren`
     - **`wealth` (`0.0 → 1.0`):** Drives building architectural tier, material cleanliness/wear, stone vs. cracked pavement, glass skybridges vs. welded steel catwalks, lighting quality, signage polish, interior furnishing wealth.
     - **`seediness` (`0.0 → 1.0`):** Concentrates sketchy narrow winding alleys, patched utility walkways, rusted exterior pipes, flickering back-alley lanterns, black-market shops, and scrap clutter authentically in poorer/underworld pockets — NEVER placing luxury towers in slums or sketchy rusted catwalks in rich civic plazas!
     - **`industrial_density` (`0.0 → 1.0`):** Generates sparser heavy infrastructure yards, hidden elevated service catwalks, pipe bridges, empty freight aprons, loading bays.
     - **`foot_traffic` / `civic_openness` (`0.0 → 1.0`):** Drives bright sunlit plazas, transit stops, terraced greenery, open glass lifts, dense storefront density.
   - **Every Generation Layer Consumes This Field:** Building silhouettes & heights, material weathering/color, street & alley network branching density, elevated skybridge/catwalk style, transit stop placement, micro-prop storytelling, AND **procedural interior generation matched 1-to-1 to EVERY exterior building's footprint, role, wealth, and seediness!**
   - **Universal Scale:** Works identically from massive metropolises (`Port Meridian`, 100+ micro-neighborhoods) down to frontier towns (`Mos Karran`, 25–40 micro-neighborhoods) so every new city can be built rapidly with deep non-monotone realism.
2. **Additional Missing City Realism Layers to Layer In Over Time:**
   - **Civic Storytelling Landmarks & Visual Anchors:** Unique public squares, transit concourses, local street markets, repair yards, vertical stair neighborhoods adapting cleanly to terrain slope, and clear district sightlines so players orient naturally without a minimap.
   - **Universal Exterior↔Interior Procedural Shell Matching:** Every city block facade doorway opens into a footprint-matched procedural interior (shopfront → backroom/storage, apartment lobby → elevator/stairs → units, cantina → cellar) instead of sealed dummy doors.

### 3.2 City-Unique Custom Procedurals (`Track C2` — Starting With `Mos Karran V3` on Kharis)
Beyond universal city procedurals, major cities should have bespoke planet-specific / city-specific procedural architecture (like Arden's hero megatowers):
- **Mos Karran Fortified Desert Perimeter Wall & Multi-Gate Ring (`Track C2`):**
  - A detailed, weathered plastered-adobe, sandstone & salvaged-iron **fortified perimeter wall** completely encircling Mos Karran.
  - **Outskirt buildings, adobe domes, watch-bastions & market stalls physically built RIGHT INTO / ATTACHED TO the wall** (organic living wall, never a lonely blank fence floating in empty desert!).
  - **Multiple distinct named city gates / road entrances** (`5–6` gates: Grand Caravan Gate, Freight Convoy Gate, Smuggler's Postern, North Ridge Gate, South Oasis Gate) cleanly stitched into the interior medina street grid (`100%` outside-desert → gate → street → docking bay BFS).

---

## 4. Seamless Planetary Terrain ↔ Outpost / City Integration & Arden Material Polish (`Track P1`)

### 4.1 Remove Goofy Wooden Outpost Textures on Arden IMMEDIATELY!
- **User Directive:** Wooden outpost exteriors on Arden look goofy — replace them immediately!
- **Action:** Audit `arden_outpost_v1`, `homestead_v2`/`v3`, and `MI_PBR_WarmWood` assignments on outpost exterior walls/buildings; replace wooden exterior cladding with grounded **weathered sci-fi titanium composite, brushed dark-slate armor, architectural precast concrete, and matte insulated frontier panels**.

### 4.2 Perfection Pass: Seamless Outpost ↔ Real-Lidar Planetary Integration (Start on 3–4 Hero Arden Outposts in Live UE 5.8 SM6!)
- **PERMANENT ZERO-BALD-CIRCLE LAW (USER DIRECTIVE 2026-12-05):** NEVER clear-cut a circular plot of trees/grass or paint a giant flat brown dirt disc around an outpost (`siteAt()` MUST NEVER wipe out forest cover or meadow turf!). Native forest, redwoods, shrubs, boulders, and wild grass MUST grow organically all the way up to and between buildings — cutting down ONLY the specific individual trees occupying physical buildings, walkways, and tight landing-pad margins via per-footprint `AddClearing()`!
- Refine `3–4` hero Arden outposts first (`Timberline Cross`, `Fort Halcyon`, `Deepvein Gorge`, `Citadel Vanguard`) live in AWS UE 5.8 Vulkan SM6 until every outpost feels genuinely nestled inside the real living landscape:
  - Natural graded terrain skirts, retaining walls, and cut-rock banks ONLY on genuine steep hillside cuts (`slopeDeg > 11°`) — ZERO giant flat circular dirt/gravel plots!
  - Tight per-footprint foliage & trunk clearing (`clear_boxes` + `+1.8 m` trunk margin + `+5.5 m` pad wingtip margin) so wild grass and living forest wrap organically right around and between buildings with zero clipping trunks and zero bald rings!
  - Crisp non-wood sci-fi limestone/concrete/forged-steel materials + auto-illuminated high-bay hangar cavities legible in midday sun.

---

## 5. Deep Core-Pipeline Quality Refinement Pivot & Mandatory Multi-Pass Iteration Law (USER DIRECTIVES 2026-12-05 PM)

### 5.1 STOP Expanding to New Planets (`Vesper` / `Cinder` Cities PAUSED / ARCHIVED!)
- **User Directive:** Pause all work on Vesper and Cinder cities (Cinder may not even have cities). Do NOT expand the city/location pipeline to additional planets until the core pipeline on **Arden (`Port Meridian` + hero outposts)** and **Kharis (`Mos Karran`)** reaches truly production-grade visual quality with all structural defects resolved.

### 5.2 True Dense City-Block Packing + Continuous Transit + Wall-Anchored Skybridges + Continuous Uncurated Street Audits (`Track Q1`)
- **Eliminate the "Potemkin Street Facade + Giant Empty Flat Grey Swaths" Defect:** Real cities are NOT isolated curated streets surrounded by huge empty flat grey paved expanses! A real city is composed of **densely packed multi-building city blocks** separated by streets, pierced by winding interior alleys, courtyards, stairwells, skyways, and continuous transit corridors. Occasional intentional open spaces (landscaped parks with real trees/water/seating, transit plazas, busy freight yards) are fine ONLY when purposefully designed — NEVER giant inexplicable empty grey slabs! Applies across the general city pipeline (**Port Meridian** AND **Mos Karran**).
- **ZERO Bridges to Nowhere:** Every single skybridge / elevated walkway MUST physically anchor BOTH endpoints into solid upper-floor building wall portals (`dist_to_building_wall <= 0.15 m`, verified programmatically by geometry intersection).
- **ZERO Disconnected Tram Stubs:** Every tram / mag-rail / subway transit line MUST form a **continuous unbroken closed loop or continuous end-to-end transit network** with continuous rails, elevated piers/viaducts, and proper stations — NEVER a tram sitting on an orphaned rail stub in mid-plaza!
- **Mandatory Multi-Angle Random Human-Eye Street Walk Audits:** Continuously inspect cities from **12–20 random uncurated human-level street & alley locations** across every neighborhood (plus high aerials), NOT just cherry-picked hero shots!

### 5.3 Bespoke, Ship-Specific Exterior Architecture (`Track Q3` — V7 Hero Quality!)
- **STOP Procedural Stamping of Identical Greebles Across Every Ship:** Reusing the exact same `sc_ext_*` parts randomly across every ship makes ship exteriors look visibly procedural.
- **Bespoke Ship-Engineered Exteriors + Organic Library Expansion:** Use the asset/greeble library as a starting vocabulary, **edit and custom-sculpt exterior components specifically for each ship's hull curvature, silhouette, and manufacturer language** (custom engine cowlings, integrated intake ducts, ship-tailored gun wells, conformed multi-plate armor panels, bespoke cooling manifolds, landing gear housings), and save newly sculpted assemblies back to expand the library for the future!

### 5.4 Meaningful Multi-Room Furnished Procedural Interiors — Cities & Non-Copy-Paste Outposts (`Track Q2`)
- **NO Empty Floor Slabs With 1 Floating Couch:** Keep our existing handcrafted hero city & outpost interiors, AND upgrade procedural interiors from empty shells into **genuine, meaningful, furnished architectural floor plans**:
  - **Hybrid Room-Plan Grammar + Per-Building-Archetype Floor Plans:** Subdivide every building floor into real partitioned rooms (walls, interior framed doorways, hallways, elevator lobbies, glass conference rooms, executive offices, partitioned apartments w/ living/bedroom/kitchenette/bath cores, stocked retail aisles & backrooms, cramped subdivided tenement rooms & back-room workshops, vaulted adobe cantina alcoves & spice cellars), with authentic ceilings, structural columns, flooring transitions, lighting fixtures, and dense storytelling furnishings!
  - **Parametric Outpost Interior Variation:** Extend procedural floor-plan & wing variation into outposts too so military bases, refineries, mines, and cargo ports vary naturally in room arrangement & wing topology instead of copy-pasting the exact same base interior everywhere.

### 5.5 Large Military Base Natural Placement & Forward Capital-Ship Apron (`Track Q4`)
- **Fix Giant Empty Front Apron on Large Military Bases (`Citadel Vanguard`, `Fort Halcyon`, `Aegis Skybase`):** Keep pads safely clear for ship wings, **AND** make large military forward aprons purposeful & naturally integrated:
  - Fill oversized forward military aprons with a purposeful **XL Capital-Ship / Frigate Landing Pad** (heavy blast deflectors, fueling gantries, perimeter watchtowers, ground support vehicles, armored cargo & approach beacons),
  - Bring native Arden forest trees closer around the base flanks, AND preserve **living native meadow grass, wild shrubs & ground debris** right up to the concrete pad edges (`bTreesAndRocksOnly = true` on pad approach corridors so tall trees are felled for wings without scalping the grass into a sterile barren desert!).

### 5.6 MANDATORY MULTI-PASS SELF-CRITIQUE ITERATION LOOP (NEVER ONE-AND-DONE!)
- **PERMANENT LAW:** NEVER do a single pass, report it, and move on! For EVERY ship exterior overhaul, city block-packing overhaul, furnished procedural interior pass, and natural military base polish, execute **at least 3 explicit render → brutal self-critique via `read_file` → targeted rebuild passes** (`Pass 1 → Critique → Pass 2 → Critique → Pass 3`) until every single visual flaw is hunted down and eliminated!

---

## 6. Verified UE 5.8 Live Production Laws & Runtime Contracts (`Tracks Q6–Q8`)

Every rule below is proven against live UE 5.8 Vulkan SM6 renders and enforced by automated C++ (`SpaceGame.Site.*`) and CPU Python regression gates (`Tools/tests/run_all_quality_gates.py`):

### 6.1 Preserve Native Multi-Slot PBR on Modular V2 Cities (`bKeepNativePbr`)
- **`ASpaceSite::BuildBlocks()` (`SpaceSite.cpp`)**: Whenever a site uses `schema: spacegame_modular_site_v2` and a mesh path starts with `/Game/Art/Modular/` (or uses a `native_*` / `keep` palette), **NEVER** overwrite its imported multi-slot `MI_PBR_*` / `tiered_materials.py` materials with flat legacy clay. Every exterior block renders in full calibrated PBR (`RoughMin >= 0.72..0.80`, `Wetness = 0.0` on stone/concrete/limestone/adobe, zero moss & warm ochre `R/B >= 1.95` on Kharis desert sandstone/adobe).

### 6.2 Millimeter-Exact Streamed Interior Origin Lock (`LocalOriginM` → `0.07 mm`)
- **`FSpaceCityBuildingInterior::BuildingLocalToSiteM()` (`SpaceCityInteriors.{h,cpp}` & `SpaceSite.cpp`)**: Tier-2 city building shells store BOTH `WorldCenterM` (footprint centroid for the 64 m spatial grid & streaming hysteresis) AND `LocalOriginM` (parsed directly from JSON `"origin"` with exact `StreetDoorway` fallback).
- ALL building-local geometry — `Rooms[].LocalBoundsM` floor slabs, ceiling soffits, perimeter interior liner walls, punched street entrance cutouts, room luminaires, and showcase cameras — MUST transform via `Bldg.BuildingLocalToSiteM(...)`. Using `WorldCenterM` shifts `294 / 350` (`84%`) off-center multi-unit shells by up to `18.44 m`; `LocalOriginM` locks all `350` shells across Port Meridian V11 (`200`) and Mos Karran V4 (`150`) to **`0.07 mm`** max error against `InteriorWalls`, `InteriorDoors`, and `Props`.

### 6.3 Nanite Architectural Glazing vs. Transparent Interiors & VSM Queue Protection
- **Zero Translucent-on-Nanite Warnings (`Tools/unreal/polish_city_pbr_materials.py`)**: Exterior curtain-wall skyscrapers, streetscape glazing, and water pools use opaque Nanite-native `M_SpaceGame_ArchGlass_Opaque` (`MI_PBR_ArchGlass_CurtainWall`, `MI_PBR_ArchGlass_WarmDesert`, `MI_PBR_WaterBasin_Opaque`), keeping **`96.77%`** of Port Meridian V11 (`51,510` active instances) and **`99.70%`** of Mos Karran V4 (`51,782` active instances) on Nanite.
- Only walkable see-through sightline meshes (`_interior_`, `glass_balustrade`, `glass_elevator`, `conservatory`, `transit_shelter_glass`, `rain_shelter`) disable Nanite to preserve clear translucent `MI_Glass_Clear` / `MI_PBR_Glass_Tinted`.
- **VSM Non-Nanite Marking Job Queue Hygiene**: Small non-Nanite transparent props (`!Shapes->HasValidNaniteData() && Size <= 250.0`, e.g. `649` glass balustrades) disable dynamic shadow casting in `SpaceSite.cpp`; opaque `Content/Planet/Cliffs/SM_*` rock meshes enable Nanite (`used_with_nanite = True` on `M_CliffRock`); and `Config/DefaultEngine.ini` enforces `r.Shadow.Virtual.NonNanite.IncludeInCoarsePages=0`, `r.Shadow.Virtual.MaxPhysicalPages=8192`, and `r.Streaming.PoolSize=3072` while keeping Nanite, VSM, Lumen GI/Reflections, TSR, and EarlyZPass=2 enabled.

### 6.4 Living Ground Cover on Flight Lanes & Walkways (`bTreesAndRocksOnly = true`)
- Landing-pad safety margins (`+5.5 m` beyond concrete apron), 2-point flight lanes, NPC standing spots, and pedestrian walkways MUST register clearings with `bTreesAndRocksOnly = true` so towering trunks and boulders never clip ship wingtips or doorways while native meadow grass, ferns, and wildflowers grow naturally right up to pad curbs and streets.

### 6.5 Near-Field City Interior Streaming (`28 m / 45 m`) & Canonical Physicalized Elevators
- `ASpaceSite::Build()` automatically arms near-field interior streaming (`LoadRadiusM = 28.0`, `UnloadRadiusM = 45.0`, `MaxActiveBuildings = 10`) ONLY on explicit modular V2 city slugs (`meridian_v2`/`meridian_v11`, `mos_karran_v2`/`mos_karran_v4` — never legacy monolithic `"meridian"`), keeping `Tick()` alive across `SetShown(true)` whenever `bHasCityInteriorManifest` is true.
- `LoadCityInteriorManifest()` hydrates all **`223`** canonical sidecar building elevators (`155` Port Meridian V11 + `68` Mos Karran V4 with zero Arden glass on Kharis `SM_oii_heavy_mine_elevator_cage_6m`), while `ASpaceSite::Populate()` caps megacity stroller NPCs so multi-thousand-path metropolises stay smooth and playable.

### 6.6 Strict 2° Möller-Trumbore `.glb` + `_c.glb` V7 Hero Ship Raycast Gates
- Every V7 fleet ship (`Bastion`, `Foundry`, `Halcyon`, `Kestrel`, `Nightjar`, `Shrike`, `Sovereign`, `Wyvern`) must pass deterministic 2-degree Möller-Trumbore triangle raycast audits on BOTH visual `.glb` AND `_c.glb` collision meshes verifying unobstructed cockpit canopy sightlines, walkable ramp/airlock/corridor headroom, and zero hull/interior clipping (`Tools/tests/run_all_quality_gates.py`).

---

## 7. Next Major Star-Citizen-Quality & MetaHuman AAA Roadmap (User Mandate 2026-12-06)

> **Execution Order:** Lock and visually verify the current Arden/Kharis + V7 Ships + Multi-Room Streamed Interiors + Outposts live in UE 5.8 first, THEN execute **Phase A (Tracks A1 → L1 → UI-SC → S-FULL)** to true Star-Citizen quality, THEN execute **Phase B (Track MH-NPC)** starting with an AAA vertical-slice pipeline before scaling to hundreds of animations!

### 7.1 Track A1 — High-Quality Mechanical & Traversal Animations for Everything
- **Articulated Ship Kinematics (All 8 V7 Ships):** Smooth, weighty mechanical animations for landing gear extend/retract, cargo/boarding ramps, airlock/interior sliding doors, and entering/exiting turrets & seats (cleanly splitting moving sub-parts off V7 meshes without breaking Nanite or walkable `_c.glb` collision).
- **Building & Interior Sliding Sci-Fi Doors:** Smooth animated pocket/blast/airlock doors across cities and outposts (approach or screen/button triggered, crisp audio/light state cues).
- **Refined Elevator Animations:** Animated sliding inner cab & outer shaft doors, smooth S-curve acceleration/deceleration, illuminated floor indicators, and call-panel feedback across all 285 building/outpost elevators & ship lifts.

### 7.2 Track L1 — Comprehensive Live UE 5.8 Lighting Audit (Procedural Interiors + Exteriors + Ships)
- **Procedural Interior & Exterior Street Lighting:** Visually verify EVERY location class live inside UE 5.8 Vulkan SM6 — ensuring both procedural interiors AND exterior street/alley/plaza/catwalk lighting look natural, atmospheric, and distinct per biome/wealth/function (warm civic architecture in rich Port Meridian vs moody sodium-amber/neon in Cinderhook slums vs golden desert lanterns in Mos Karran vs molten forge glow in refineries vs clinical lighting in medbays).
- **Ship Lighting Suite:** Visually verify ship interior deck/cockpit/engineering lighting AND exterior navigation, strobe, flood, and forward beam spotlights live in UE 5.8 (day & dusk/night).

### 7.3 Track UI-SC — Unified Star-Citizen-Style Diegetic World-Space Screen UI System
- **Building-Blocks-Style Clickable 3D Screens:** Build one unified diegetic world-space screen framework (`UWidgetComponent` + interaction ray/cursor) mirroring Star Citizen's Building Blocks architecture so screens across the entire game are genuinely clickable mini-UIs directly through the interaction system:
  - **World & Building Interaction Screens:** Elevator floor selectors, airlock/sliding door panels, landing-pad/hangar control terminals, trade/refuel/shipyard kiosks, security & refinery/engineering diagnostic consoles.
  - **Ship Cockpit & Bridge MFDs:** Fully interactive 3D MFDs on pilot/copilot/engineering seats (Power Triangle & Capacitors, Shields, Weapons, Heat/Cooling, Self-Status, Target, Comms, Flight/Nav Systems).

### 7.4 Track S-FULL — Full Star-Citizen-Grade Ship Capabilities & Controls Integration
- Hook up EVERY ship system and physical control so all 8 V7 ships operate with full depth: engines on/off, power plant & power distribution, interior/exterior/beam lights, articulated landing gear, ramps & interior/airlock doors, directional shields, firing turrets, repairable component bays, jump drive, coolers, and life support.

### 7.5 Track MH-NPC (After A1 / L1 / UI-SC / S-FULL Hit Star-Citizen Quality!) — MetaHuman Characters + AAA Civilian NPC & Smart-Object Prop-Animation Overhaul
- **Replace All Current Animations Completely:** Discard the existing low-quality animation setup and build a genuine AAA UE 5.8 MetaHuman animation pipeline (e.g., Motion Matching / Game Animation Sample / IK Rig + IK Retargeter / Control Rig + Smart Objects + Contextual Animation — skip clothing variety for now).
- **Prop-Defined Reusable Smart-Object Animation System:** Define interaction slots & animation bindings **ONCE per prop class** (bar stool, diner booth/table, tram/train seat, ship pilot seat, copilot/engineering console seat, elevator/door panel, cargo crate, market stall) so that animation works automatically across **every single instance in the entire game world**.
- **Pipeline-First Vertical-Slice Strategy (AAA Subset First → Scale to Hundreds):**
  1. **AAA Vertical Slice #1 (Civilian Core):** Motion-matched walk/jog/run/stairs/catwalks + sitting & standing transitions (bars, diners, trains, ship primary pilot & secondary engineering controls) + eating/drinking + interacting with elevators, doors & screens + conversational body movements (standing & sitting across moods: neutral, cheerful, defensive, angry) + carrying/holding cargo crates.
  2. **Civilian Daily Life Overhaul:** Populate Port Meridian, Mos Karran, and outposts with MetaHuman civilians autonomously commuting, working their jobs, dining, conversing, and going about their daily routines.
  3. **Armed Locomotion & Combat Expansion (Later Phase):** Rifle-lowered patrol walk, weapon-aimed locomotion, gun combat, hand-to-hand combat, shooting stances, and cover stances.


