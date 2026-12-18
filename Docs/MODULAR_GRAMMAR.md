# SpaceGame Universal Multi-Culture Modular Grammar

**Status:** Active Standard (2026-12-03)  
**Target Rendering Stack:** Unreal Engine 5.8 **Nanite + Lumen** (NVIDIA GPU workstation / AWS G6e-G5 GPU build pipeline)  
**Scope:** All architectural kits, planetary settlements, outposts, cities, industrial plants, orbital stations, and navigable building interiors across every star system and faction.

---

## 1. Core Architectural Philosophy

SpaceGame spans ten star systems, fifteen factions, and eight planetary archetypes. Hand-sculpting unique monolithic buildings for every settlement does not scale, while low-poly flat-shaded "box kits" look like programmer greyboxes.

### Permanent Manmade Design Laws (ALL Buildings, Bases, Stations, Outposts, & Ships)
These seven non-negotiable rules govern **everything manmade** in SpaceGame:
1. **Uniform High-Quality PBR Texturing Everywhere (Zero Bare Slabs):** Every single surface — including colossal `50–400 m` concrete bastions, composite carapaces, flight decks, and retaining walls — MUST be fully rendered with properly scaled scanned PBR textures (albedo, roughness, normal relief, weathering/grime) plus crisp recessed architectural panel expansion seams and structural breakup so big macro planes match the visual fidelity of our hyper-detailed `micro_kit` parts. Never ship or showcase flat/bare untextured slabs.
2. **Unified Purpose-Scaled Variants Over Awkward Side-by-Side Stitching:** Never place two identical narrow modules (landing ramps, bridges, pads, towers, hangar bays) awkwardly side-by-side with a seam down the middle when adapting the design into a **single unified double-wide / custom-scaled variant** reads cleaner, grander, and more architectural.
3. **The Extra 10% Hand-Crafted Assembly Rule:** Never rely purely on mechanical/procedural snapping for hero manmade structures (`buildings, bases, stations, outposts, ships`) when investing an extra 10% of intentional hand-crafted assembly, custom transitions, and unified multi-floor/macro sculpting produces dramatically stronger results.
4. **One Cohesive Architectural Culture Per City / Settlement:** Every building in a given city, base, or settlement belongs to **one disciplined material and shape language** (e.g., New Babbage pearl-composite + cool blue-steel; Hurston/Foundry weathered gunmetal + dark brutalist concrete). Variation comes from proportion, scale, and silhouette within that unified civilization — never clashing mismatched styles side-by-side.
5. **80/20 Monumental Scale Hierarchy + Multi-Scale Libraries:** Pair bold, sweeping, uninterrupted macro architectural surfaces (~70–80% visual rest areas) with concentrated `micro_kit` / `micro_kit_variants` mechanical detail (~20–30% at seams, docking lips, overhangs, trenches, ground arcades, crowns, and navigable interiors) across **all 5 calibrated planetary scale tiers**.
6. **Zero Generic Modern Car Roads & Shared Multi-Scale Groundworks:** Never use 21st-century painted car lanes or zebra crosswalks on outposts, towns, or cities — use theme-matched sci-fi pedestrian concourses, recessed grated industrial deckways, frontier timber boardwalks, and elevated mag-transit guideways built cleanly on top of the shared `groundworks_kit` library (with zero dead-end road stubs).
7. **Unmistakably Grounded Sci-Fi Architecture (Zero Historical Earth Lookalikes & Zero 2024 Ocean Shipping Containers):** Every building, storefront, civic hall, industrial loft, and residential block MUST read unmistakably as grounded interstellar sci-fi (*Andor* / *Star Wars* / *Star Citizen* / *Mass Effect* / *Blade Runner*): chamfered monolithic geometry, cantilevered structural fins, recessed LED light reveals, alloy/composite trims, atmospheric scrubbers, and modular chamfered sci-fi hab-pods / orbital freight modules. NEVER build 19th-century neoclassical courthouses, 1920s red-brick Brooklyn factories with wooden rooftop water tanks, 2024 Earth corrugated ocean shipping containers, or generic modern street shops.

### Permanent 5-Tier Planetary Scale Calibration Ladder
| Tier | Span | Canonical Examples |
| :--- | :---: | :--- |
| **1. Tiny** | `30 – 75 m` | Lone watchtower bunker, comms relay, prospecting post (1 pad) |
| **2. Small** | `120 – 280 m` | Extraction depot, fortified small garrison (`Fort Halcyon` single carrier arm + 1 hangar), rural camp |
| **3. Medium** | `350 – 700 m` | Regional starport town (`Vaelen Cross`, `Timberline Cross`), coastal refinery (`Tideforge`), Sherman-scale mountain fortress, engineered open-pit mine |
| **4. Large** | `900 m – 2.2 km` | **Iconic Hero Megastructures (NEVER horizontal sprawl!)**: curated in-the-mountains Sherman Citadel fortresses carved directly into alpine massifs (never giant bases on stilts), super-deep `-150 m+` abyssal open-pit mines with tight dramatic rim clusters & deep descending scaffolding, multi-terrace cliffside mega-towns & deepwater ports |
| **5. City** | `3.5 – 10+ km` | Secondary cities (`3.5–5 km`) → Capital Hero Cities (`Port Meridian`, `9+ km`, natural curving bay, fuller urban cores & cohesive mini-neighborhood patches on paved city ground) → City-Planet / Ecumenopolis (`Coruscant`) |

Our technical foundation is the **Universal Multi-Culture Modular Grammar**:
1. **One universal spatial snap grid and navigability contract** shared across *every* architectural culture so doorways, stairs, floors, ceilings, pads, and NPC walk nets interlock deterministically.
2. **True High-Poly Nanite-Tier Tier-1 Modules (`3,000–35,000` triangles per hero part)** crafted with Catmull-Clark Subdivision Surfaces, procedural surface displacement, real 3D corrugated profiles, catenary cloth drapery, curved Bezier pipes/cables, and deep multi-part mechanical detail.
3. **100% Modular, Navigable Walkable Interiors** built from snapped interior floors, vaulted ceilings, archway partitions, stairs, blast-door frames, and storytelling furniture—connected directly to the exterior street through real open portals (never fake painted doors).
4. **5-Axis Compositional Matrix (`Culture × Climate × Wealth × Wear × Faction`)** driven by layered PBR + world-aligned triplanar materials (`Tools/blender/loc_kit/pbr_materials.py`), allowing the *exact same* 32 high-poly modules of a culture to transform cleanly from sun-baked Kharis desert dust to damp moss-stained Arden timber to snow-drifted Vesper alpine dusk.

---

## 2. Universal Spatial Snap Grid & Coordinate System

All Tier-1 modular parts across every culture adhere strictly to the following right-handed Blender/glTF meter conventions (converted automatically on UE5 import where `1.0 m = 100 UU`):

| Constant | Value | Meaning |
| :--- | :---: | :--- |
| `GRID_M` | `4.0 m` | Primary horizontal module width/depth (`X`, `Y`) |
| `HALF_GRID_M` | `2.0 m` | Half-bay offset for walls, props, and trim spans |
| `DOUBLE_GRID_M` | `8.0 m` | Major plaza tiles, courtyard arches, civic bays |
| `PAD_GRID_M` | `12.0 m` | Frontier/outpost landing pad module (`12 m × 12 m`) |
| `GRID_H` | `3.6 m` | Exact floor-to-floor storey height (`Z`) |
| `WALL_T_MIN` | `0.22 m` | Minimum opaque wall thickness for Lumen Surface Cache (zero light leaks) |
| `WALL_T_STD` | `0.28–0.44 m` | Standard wall thickness (`0.28 m` aerospace/steel, `0.40–0.44 m` adobe/stone) |
| `FOUNDATION_DEPTH` | `-4.0 m` | Terrain-embedding foundation skirt extending below `Z = 0.0` for sloped sites |

### Axis & Pivot Rules
- **`+X` (Right):** Wall modules span `X ∈ [-2.0, +2.0]` (centered at `X = 0.0`).
- **`+Y` (Exterior Front Normal):** Wall modules are centered on `Y = 0.0` with exterior detailing facing `+Y` and interior wall face toward `-Y`.
- **`+Z` (Up):** Ground-level walkable floors have their finished walking surface at `Z = 0.0`. A single storey runs `Z ∈ [0.0, 3.6]`. Foundation plinths and skirts extend downward into `Z ∈ [-4.0, 0.0]`.
- **Watertight Seam Taper:** Procedural organic displacement (plaster undulation, stone erosion, sheet-metal dents) **MUST taper smoothly to `0.0`** within `0.12 m` of snap boundaries (`X = ±2.0`, `Z = 0.0`, `Z = 3.6`) so adjacent modules snap seamlessly without gaps or Z-fighting.

---

## 3. Navigable Interior & Human-Scale Clearances

Every interior room, hallway, cantina, trading post, workshop, stairwell, and rooftop terrace must be physically walkable by the player (`capsule R = 0.38 m, H = 1.80 m`) and NPC walk nets:

| Clearance Rule | Minimum | Target Standard |
| :--- | :---: | :---: |
| Clear doorway / archway width | `≥ 1.80 m` | `2.00 – 2.20 m` |
| Clear doorway / archway height | `≥ 2.50 m` | `2.60 – 2.75 m` |
| Interior floor-to-ceiling headroom | `≥ 2.80 m` | `3.05 – 3.45 m` (vaulted) |
| Stair flight geometry | Exact `3.60 m` rise over `4.00 m` run | `16` treads (`0.225 m` rise × `0.25 m` run), width `≥ 1.60 m` |
| Alleyway overhead clearance (awnings, pipe gantries) | `≥ 2.65 m` | `2.80 – 4.20 m` |
| Interior furniture walk lane | `≥ 1.20 m` | `1.50 – 2.40 m` around bars, booths, and workbenches |
| Collision mesh parity | 100% | Every visual `<id>.glb` pairs with `<id>_c.glb` preserving open doorway/stair passages |

### Interior Enclosure Rule (Lumen Quality)
- Navigable buildings are **fully enclosed 3D shells** (floors, four wall sides with real open doorways/shuttered windows, vaulted ceilings, and exterior roofs).
- Daylight enters interiors *only* through real portal openings and louvered windows; interior practical light fixtures (caged hanging lanterns, wall sconces, terminal monitors, work lamps) provide warm local bounce lighting.

---

## 4. The 5-Axis Style & World Matrix

Every settlement in SpaceGame is specified by five orthogonal parameters rather than bespoke one-off meshes:

1. **Architectural Culture (`culture`)** — Determines the Tier-1 modular mesh kit:
   - `concord_civic`: Smooth chamfered white aerospace cladding, cantilevered plazas, glass curtain towers (Meridian, Highspire, Sunreach core).
   - `frontier_shanty`: Hand-plastered organic adobe domes, battered sandstone foundations, corrugated sheet-metal patches, catenary cloth awnings, moisture vaporators, jury-rigged pipe gantries (Mos Karran, Outer Rim outposts, Verge havens).
   - `industrial_extraction`: Heavy steel frames, refinery silos, pressure vessels, blast shields, cranes (The Anchorage, Tamber mines, Orrin gas works).
   - `corporate_core`: Brutalist monolithic concrete, brushed titanium fins, high-security plazas (Aurum, Halvard/Okonjo shipyards).
   - `orbital_habitat`: Pressurized modular hulls, docking arms, observation rings, airlock bulkheads.
2. **Climate / Biome Layer (`climate`, `climate_amount ∈ [0, 1]`)** — Drives top-facing accumulation and weathering in `pbr_materials.py`:
   - `arid` (Kharis): Wind-scoured ochre/red dust accumulation in crevices & lower skirts.
   - `temperate` (Arden): Damp dark rain streaks, green moss on upward-facing ledges and shaded eaves.
   - `arctic` (Vesper / Hale): Heavy crisp snow drift mask on `+Z` roofs, domes, ledges, and awnings, plus frost roughness shift.
   - `volcanic` (Cinder): Dark basalt ash settle & heat-scorched lower trim.
   - `barren` (Pale / Airless): Fine pale regolith dust & sharp dry contrast.
   - `tropical` (Pelagos): Salt-bleached patina & warm humid algae staining.
3. **Wealth / Maintenance (`wealth ∈ [0, 1]`)** — Controls surface pristine-ness, paint intactness, lighting brightness, and prop density (`0.15–0.35` frontier shanty, `0.40–0.65` working port, `0.70–0.95` wealthy core).
4. **Wear / Age (`wear ∈ [0, 1]`)** — Modulates vertex-color edge chipping (`Wear.R`), concave grime (`Wear.G`), rust streaks, and plaster roughness variation.
5. **Faction Palette (`primary_tint`, `secondary_tint`, `accent_tint`, `cloth_tints`, `emissive_accent`)** — Shifts painted steel, plaster pigments, awning fabrics, and signage colors per controlling faction without changing geometry.

---

## 5. Tiered Asset Hierarchy

| Tier | Description | Source Location | Budget / Standard |
| :---: | :--- | :--- | :--- |
| **Tier 0** | Layered PBR Texture Library + Triplanar Shaders | `SourceAssets/pbr_library/` + `Tools/blender/loc_kit/pbr_materials.py` | Real 2K/4K CC0 PBR maps (PolyHaven / AmbientCG) + procedural climate/wear layers |
| **Tier 1** | High-Poly Nanite Modular Parts (`<id>.glb` + `<id>_c.glb`) | `SourceAssets/generated/loc_kit/<kit>/` | `3,000 – 35,000` tris per hero part, UV0 + `Wear` vertex color + explicit sockets |
| **Tier 2** | Composed Navigable Buildings & Rooms | `*_composer.py` recipes + JSON manifests | 100% instanced from Tier-1 parts; zero bespoke monoliths |
| **Tier 3** | Multi-Biome Settlements & Districts | `*_composer.py` site layouts | Terrain-seated (`-4.0 m` skirts), street hierarchy, starport pad, navigable hero interiors |
| **Tier 4** | Environmental Storytelling & Scatter | Props, cables, awnings, vaporators, crates | Grounded on walkable surfaces or snapped to wall/roof sockets (zero floating props) |

---

## 6. Nanite + Lumen Craftsmanship Rules

1. **No Low-Poly Boxes:** Every architectural wall, dome, roof, stair, and prop must read as crafted, tactile geometry even at 1 meter eye-level inspection:
   - **Organic masonry / adobe:** Catmull-Clark Subdivision Surface (`SUBSURF` levels 2–3) with selective edge creases + seam-tapered procedural plaster displacement + exposed brick/rebar patches.
   - **Sheet metal:** True 3D sinusoidal corrugated geometry with dents, bowed ribs, bolted patch plates, and hex rivets.
   - **Cloth & awnings:** High-density subdivided meshes deformed with real hyperbolic catenary sag (`cosh`), wind ripples, corner grommets, rope lashings, and guy-ropes.
   - **Pipes, hoses, & cables:** True 3D circular swept paths (`12–16` radial segments) with flanged collars, valves, brackets, and gravity sag.
   - **Hard-surface framing:** Multi-segment `BEVEL` modifiers (`segments = 2..3`) + smooth shading + weighted normals.
2. **Vertex Color `Wear` Channel Standard:**
   - `R` = Convex edge wear / plaster chipping mask (`0..1`)
   - `G` = Concave crevice occlusion + ground-splash grime near `Z = 0` (`0..1`)
   - `B` = Faction accent / secondary tint mask (`0..1`)
3. **Starport Landing Pad Mandate (ZERO Helicopter `H`):**
   - Landing pads MUST use sci-fi visual language: `make_scifi_pad_material()`, octagonal recessed exhaust blast trench with 3D radial grate bars, perimeter guidance beacon pods, approach chevrons, and geometric pad numerals (`PAD 01`).
   - **NEVER** paint or model a real-world helipad `H` on any spacecraft landing pad.
4. **Cloud GPU Build Mandate:**
   - All Blender geometry builds and Cycles OptiX beauty renders execute on AWS NVIDIA GPU workers (`Tools/cloud_gpu.py`), never on local CPU/M1 Mac.

---

## 7. Standard Socket Taxonomy

Every Tier-1 component exports a JSON record in `<kit>_components.json` with exact world-local bounds, triangle count, collision flag, and typed snap sockets:

| Socket Kind | Typical Position | Normal | Purpose |
| :--- | :--- | :---: | :--- |
| `wall_edge` | `(±2.0, 0.0, 0.0)` | `(±1, 0, 0)` | Horizontal wall-to-wall and corner buttress snap |
| `tier` | `(0.0, 0.0, 0.0 / 3.6)` | `(0, 0, ±1)` | Vertical storey stacking (walls, domes, terraces, foundations) |
| `door_portal` | `(0.0, 0.0, 0.0)` | `(0, ±1, 0)` | Walkable exterior↔interior and room↔room NavMesh portal |
| `interior_floor` | `(0.0, 0.0, 0.0)` | `(0, 0, 1)` | Walkable interior floor/ceiling grid alignment |
| `stair_bottom` / `stair_top` | `(0, -2, 0)` / `(0, +2, 3.6)` | `(0, ∓1, 0)` | Vertical walkable floor transition |
| `alley_span` | `(±2.0 / ±4.0, 0.0, 3.2)` | `(±1, 0, 0)` | Overhead awnings, pipe gantries, and courtyard arches |
| `roof_mount` | `(0.0, 0.0, roof_z)` | `(0, 0, 1)` | Rooftop dishes, vents, cisterns, antennas |
| `pad_edge` | `(±6.0, 0.0, 0.0)` | `(±1, 0, 0)` | Blast deflector walls, fuel skids, approach ramps |
| `prop_ground` | `(0.0, 0.0, 0.0)` | `(0, 0, 1)` | Street clutter, vaporators, stalls, lanterns, generators |

---

## 8. Reference Implementation: `frontier_shanty` Kit

The first full Nanite-tier implementation of this grammar is the **32-part Frontier / Shanty / Market Settlement Kit**:
- Contract & validator: `Tools/blender/loc_kit/kit_contract.py`
- 32 High-Poly Tier-1 components: `Tools/blender/loc_kit/shanty_components.py`
- Multi-biome settlement & navigable interior composer: `Tools/blender/loc_kit/shanty_composer.py`
- Cloud GPU export & 6-shot Cycles OptiX preview driver: `Tools/blender/loc_kit/preview_shanty.py`
- Generated assets & renders: `SourceAssets/generated/loc_kit/shanty_modular/`
