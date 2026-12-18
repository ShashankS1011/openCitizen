# City Architectural Diversity & Walkable Multi-Floor Floorplan Specification

**Status:** Active Architectural & Gameplay Standard (2026-12-04)  
**Asset Kit:** `city_diversity_interiors_kit` (`SourceAssets/generated/loc_kit/city_diversity_interiors_kit/`)  
**UE Content Folder:** `/Game/Art/Modular/CityDiversityInteriorsKit`  
**Target Cities:** Port Meridian (Arden Capital), Arden Regional Large Towns (`Highreach`, `Vaelen Cross`, `Timberline Cross`), Secondary Cities across all 10 star systems, and future Ecumenopolis (`Coruscant`) districts.

---

## 1. Strategic Architecture: Breaking City Repetition + 100% Seamless Street-to-Interior Exploration

Normal-sized sci-fi cities fail immersion for two reasons:
1. **Silhouette Monotony:** Repeating box towers with identical proportions and uniform wealth levels make whole districts feel procedurally cloned.
2. **Painted Fake Doors:** Players walking down a detailed boulevard cannot step off the concourse into a bar, shop, clinic, diner, stairwell, or skybridge hall without hitting dead glass walls or loading screens.

The **City Architectural Diversity & Walkable Multi-Floor Interior Kit (`city_diversity_interiors_kit`)** solves both simultaneously by splitting every city superblock into two tightly interlocking architectural layers that obey all 6 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`):

- **Group A — 6 Diverse Urban Building Silhouettes (`32 m` macro frontage):** Radically varied heights (`20 m – 56 m`), footprints (cylindrical drums, stepped cantilevered terraces, horizontal sawtooth lofts, floating cultural pavilions, X-braced diagrids, gritty brutalist tenements), and wealth tiers (`wealth = 0.25` East Docks → `wealth = 0.92` Concord Core) — every single one featuring an open recessed ground-floor lobby, colonnade, shop alcove, or walk-in workshop bay!
- **Group B — 6 True Walkable Multi-Floor Street-Level Interiors (`16–24 m` frontage):** Open, fully enclosed (`WALL_T = 0.34 m >= 0.28 m` for zero Lumen light leaks), richly furnished with our 4 Tier-1 `micro_kit` libraries (`micro_kit_living_civic`, `micro_kit_frontier`, `micro_kit_variants_wave2`, `micro_kit`), and designed with **zero fake doors**, **back-alley pass-throughs**, and **walkable multi-floor staircases / escalators (`Z = 0.0 → +4.0 / +6.0 / +8.0 m`)**!

---

## 2. Superblock Pairing Grammar (Exterior Silhouettes + Snapped Interiors + Pass-Throughs + Skybridges)

Every `48 × 48 m` or `64 × 48 m` city superblock plinth (`urb_city_block_plinth_48m` / `groundworks_kit`) pairs macro Group A landmarks with snapped ground-level Group B walkable interiors along pedestrian concourses, internal courtyards, and gritty service alleys:

```mermaid
flowchart LR
    Boulevard["Sci-Fi Pedestrian Concourse (Z = 0.0m)"] --> Cantina["cdi_interior_city_cantina_bar_16m (2F: Z=0 -> +4m)"]
    Boulevard --> TechShop["cdi_interior_tech_market_shop_16m (Showroom + Stockroom)"]
    Boulevard --> Clinic["cdi_interior_medbay_clinic_16m (Reception + 3 Med-Bays)"]
    Boulevard --> Lobby["cdi_interior_apartment_lobby_stairs_16m (3F: Z=0 -> +4 -> +8m)"]
    Boulevard --> Diner["cdi_interior_industrial_dive_diner_16m (Pass-Through!)"]
    Diner -->|"Rear Door (Y=+6.83m)"| Alley["Gritty Service Back-Alley (urb_back_alley_16m)"]
    Alley --> Tenement["cdi_brutalist_concrete_tenement_32m (3 Shop Alcoves + Fire Escapes)"]
    Boulevard --> TransitHall["cdi_interior_transit_skybridge_hall_24m (Escalators + Lift)"]
    TransitHall -->|"Skybridge Portals (Z=+6.0m)"| Skywalk["Elevated Pedestrian Skywalk (urb_pedestrian_skywalk_24m)"]
```

### District Pairing Matrix Across Wealth Tiers

| District Archetype | Wealth / Wear | Group A Macro Silhouettes | Snapped Group B Walkable Interiors | Groundworks & Vertical Connectors |
| :--- | :---: | :--- | :--- | :--- |
| **Civic & Residential Core** (Meridian West / Capitol Ring) | `0.85–0.95` / `0.15` | `cdi_stepped_terrace_apartments_32m`, `cdi_civic_library_pavilion_32m` | `cdi_interior_apartment_lobby_stairs_16m`, `cdi_interior_medbay_clinic_16m`, `cdi_interior_tech_market_shop_16m` | `urb_boulevard_4lane_32m` pedestrian promenade + `urb_intersection_plaza_32m` |
| **Financial & Commercial Spine** (Midtown / Concourse) | `0.82–0.92` / `0.18` | `cdi_cylindrical_atrium_tower_32m`, `cdi_diagrid_corporate_midrise_32m` | `cdi_interior_transit_skybridge_hall_24m`, `cdi_interior_tech_market_shop_16m`, `cdi_interior_city_cantina_bar_16m` | `urb_pedestrian_skywalk_24m` snapped at `Z = +6.0 m` |
| **Artisan & Maker Quarter** (Foundry Terrace / Regional Towns) | `0.42–0.60` / `0.55` | `cdi_sawtooth_workshop_lofts_32m`, `cdi_stepped_terrace_apartments_32m` | `cdi_interior_city_cantina_bar_16m`, `cdi_interior_tech_market_shop_16m`, `cdi_interior_industrial_dive_diner_16m` | `urb_side_street_24m` + open courtyard service bays |
| **Working-Class & East Docks** (Seedy / Lower Quarter) | `0.20–0.38` / `0.78` | `cdi_brutalist_concrete_tenement_32m`, `cdi_sawtooth_workshop_lofts_32m` | `cdi_interior_industrial_dive_diner_16m` (pass-through!), `cdi_interior_city_cantina_bar_16m`, `cdi_interior_medbay_clinic_16m` | `urb_back_alley_16m` connecting diner rear exits to tenement roll-shutter alcoves |

### Snapping & Clearance Rules
1. **Zero Side-by-Side Clashes:** Every Group A module sits on a `32 m` frontage module (`X ∈ [-16, +16]`), while Group B interiors sit on clean `16 m` (`X ∈ [-8, +8]`) or `24 m` (`X ∈ [-12, +12]`) modules — allowing two Group B street interiors (`16 + 16 = 32 m`) to align flush beneath or directly opposite any Group A macro tower!
2. **Front Street Alignment:** Every module's primary street facade faces **`-Y`** (local Blender space), with finished walkable ground threshold at **`Z = 0.0 m`** and terrain-embedding foundation skirts descending to **`Z = -4.0 m`**.
3. **Alley Pass-Through Alignment:** Placing `cdi_interior_industrial_dive_diner_16m` (`Y ∈ [-7.0, +7.0]`) between a pedestrian promenade (`Y < -7.0`) and a `6 m`-wide `urb_back_alley_16m` (`Y ∈ [+7.0, +13.0]`) opens a continuous sightline and pedestrian shortcut directly through the diner (`X = -0.8 m`), exiting straight onto the rear service alley opposite `cdi_brutalist_concrete_tenement_32m`!
4. **Skybridge Portal Alignment:** `cdi_interior_transit_skybridge_hall_24m` provides **3 open elevated portals at exact `Z = +6.0 m`** (`-X`, `+X`, and `+Y`) so `urb_pedestrian_skywalk_24m` bridges snap directly onto any side without awkward elevation ramps or clipping walls!

---

## 3. Exact Door Portal Coordinates & Clearance Contract

All local coordinates below are in **Blender right-handed meters** (matching `city_diversity_interiors_kit_manifest.json`). On UE5 runtime import into `ASpaceSite` (`bIsModularV2 = true`), `ASpaceSite::SiteLocalCm(PlaceM, true)` maps `(X, Y, Z)_m → (X * 100, -Y * 100, Z * 100)_cm` automatically.

Every walkable doorway exceeds SpaceGame's capsule clearance standard (`player capsule R = 0.38 m, H = 1.80 m`; required `>= 2.2 m × 2.8 m`), and every interior staircase exceeds `>= 2.0 m` clear tread width.

| Module ID | Footprint `(W×D×H m)` | Portal ID | Local Pos `(X, Y, Z) m` | Outward Normal | Clear Opening `(W×H m)` | Floor Z Levels `(m)` |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| `cdi_stepped_terrace_apartments_32m` | `32.0 × 26.0 × 42.0` | `lobby_south` | `(0.0, -11.80, 0.0)` | `(0, -1, 0)` | `4.8 × 3.8` | `0.0` |
| `cdi_cylindrical_atrium_tower_32m` | `32.0 × 32.0 × 56.0` | `rotunda_south` | `(0.0, -14.10, 0.0)` | `(0, -1, 0)` | `6.4 × 6.4` | `0.0, +4.0` |
| `cdi_brutalist_concrete_tenement_32m` | `32.0 × 22.0 × 34.0` | `alcove_west` / `center` / `east` | `(±9.6 / 0.0, -11.00, 0.0)` | `(0, -1, 0)` | `6.2 × 3.8` (×3) | `0.0` |
| `cdi_diagrid_corporate_midrise_32m` | `32.0 × 28.0 × 48.0` | `colonnade_lobby_south` | `(0.0, -9.20, 0.0)` | `(0, -1, 0)` | `4.4 × 3.8` | `0.0` |
| `cdi_sawtooth_workshop_lofts_32m` | `32.0 × 24.0 × 20.0` | `bay_west` / `center` / `east` | `(±9.6 / 0.0, -11.82, 0.0)` | `(0, -1, 0)` | `4.8 × 3.8` (×3) | `0.0, +4.4` |
| `cdi_civic_library_pavilion_32m` | `32.0 × 28.0 × 22.0` | `ceremonial_south` | `(0.0, -8.60, +1.2)` | `(0, -1, 0)` | `5.2 × 4.2` | `0.0, +1.2, +5.2` |
| `cdi_interior_city_cantina_bar_16m` | `16.0 × 16.0 × 8.4` | `street_south` | `(-1.6, -7.83, 0.0)` | `(0, -1, 0)` | `3.4 × 3.2` | `0.0, +4.0` |
| `cdi_interior_tech_market_shop_16m` | `16.0 × 14.0 × 5.2` | `storefront_south` | `(0.0, -6.83, 0.0)` | `(0, -1, 0)` | `3.6 × 3.2` | `0.0` |
| `cdi_interior_tech_market_shop_16m` | `16.0 × 14.0 × 5.2` | `stockroom_inner` | `(-2.4, +3.60, 0.0)` | `(0, +1, 0)` | `2.4 × 2.8` | `0.0` |
| `cdi_interior_medbay_clinic_16m` | `16.0 × 16.0 × 5.2` | `vestibule_south` | `(0.0, -7.83, 0.0)` | `(0, -1, 0)` | `3.4 × 3.0` | `0.0` |
| `cdi_interior_apartment_lobby_stairs_16m` | `16.0 × 14.0 × 12.4` | `vestibule_south` | `(-2.4, -6.83, 0.0)` | `(0, -1, 0)` | `3.2 × 3.2` | `0.0, +4.0, +8.0` |
| `cdi_interior_industrial_dive_diner_16m` | `16.0 × 14.0 × 5.2` | `street_south` | `(-0.8, -6.83, 0.0)` | `(0, -1, 0)` | `3.0 × 3.0` | `0.0` |
| `cdi_interior_industrial_dive_diner_16m` | `16.0 × 14.0 × 5.2` | `back_alley_north` | `(-0.8, +6.83, 0.0)` | `(0, +1, 0)` | `2.6 × 2.9` | `0.0` |
| `cdi_interior_transit_skybridge_hall_24m` | `24.0 × 14.0 × 10.4` | `street_south` | `(0.0, -6.83, 0.0)` | `(0, -1, 0)` | `6.8 × 4.2` | `0.0, +6.0` |
| `cdi_interior_transit_skybridge_hall_24m` | `24.0 × 14.0 × 10.4` | `skybridge_west` / `east` | `(±11.83, +4.60, +6.0)` | `(±1, 0, 0)` | `4.0 × 3.4` (×2) | `+6.0` |
| `cdi_interior_transit_skybridge_hall_24m` | `24.0 × 14.0 × 10.4` | `skybridge_north` | `(0.0, +6.83, +6.0)` | `(0, +1, 0)` | `5.2 × 3.4` | `+6.0` |

---

## 4. Interior Walk-Net Floor Nodes & Multi-Floor Stair Z-Links

Because `ASpaceSite::BuildNav()` builds its planet-up-aware floor graph (`Nodes`, `Links`, `Paths`, `SpotNodes`) from the site JSON's `walks` polylines and `spots` (`ASpaceSite::FSpot`), every Group B interior exports deterministic **interior floor walk-net waypoints** and **multi-floor Z-link segments** so NPCs (`ASpaceNpc`) and players share one unbroken street-to-upper-floor navigation topology:

### Standard Node Spacing & Stair Z-Link Rules
- **Portal Handshake Pair:** Every exterior portal registers an outer street node `1.6 m` outside the doorway and an inner vestibule node `1.6 m` inside the doorway on the exact portal centerline (`dZ = 0.0 m`). `ASpaceSite::ClearWay(A, B)` verifies unobstructed line-of-sight across the threshold.
- **Floor Spine Nodes:** Interior aisles place walk-net nodes every `2.0–3.0 m` along clear lanes (`>= 1.5 m` wide around counters, stools, display cases, and med-beds).
- **Stair & Escalator Z-Links:** Every vertical flight emits a 3-point (or 5-point switchback) sloped polyline from bottom landing (`Z0`) → mid-flight / mid-landing (`0.5*(Z0+Z1)`) → top landing (`Z1`) at the exact tread centerline, with rise/run compliant slopes (`<= 38°` for stairs, `<= 44°` for transit escalators).

### Per-Interior Walk-Net & Vertical Z-Link Table (Local Meters)

1. **`cdi_interior_city_cantina_bar_16m` (2 Floors: `Z = 0.0 ↔ +4.0 m`)**
   - Ground Entry Spine: `(-1.6, -9.4, 0.0) → (-1.6, -6.2, 0.0) → (-1.0, -1.5, 0.0) → (-0.8, +3.6, 0.0) → (+4.8, +6.0, 0.0)`
   - Bar Service Lane (East): `(-1.0, -1.5, 0.0) → (+1.5, -1.5, 0.0) → (+1.5, +1.8, 0.0)`
   - Stair Z-Link (`2.2 m` wide): `(+4.8, +6.0, 0.0) → (+2.1, +6.0, +2.0) → (-0.6, +6.0, +4.0)`
   - VIP Mezzanine Loop (`Z = +4.0 m`): `(-0.6, +6.0, +4.0) → (-3.8, +5.6, +4.0) → (-4.0, +1.0, +4.0) → (-4.0, -3.4, +4.0)`

2. **`cdi_interior_tech_market_shop_16m` (Showroom + Back Stockroom, `Z = 0.0 m`)**
   - Showroom Ring: `(0.0, -8.4, 0.0) → (0.0, -5.2, 0.0) → (-2.4, -3.4, 0.0) → (-2.4, +1.6, 0.0) → (+2.4, +1.6, 0.0) → (+2.4, -3.4, 0.0) → (0.0, -5.2, 0.0)`
   - Stockroom Branch: `(-2.4, +1.6, 0.0) → (-2.4, +3.6, 0.0) → (-2.4, +5.4, 0.0) → (+0.4, +5.4, 0.0)`

3. **`cdi_interior_medbay_clinic_16m` (Reception + 3 Open Exam Bays, `Z = 0.0 m`)**
   - Triage Spine: `(0.0, -9.4, 0.0) → (0.0, -5.8, 0.0) → (0.0, -0.6, 0.0)`
   - Clinical Cross-Hall: `(-5.0, -0.6, 0.0) ↔ (0.0, -0.6, 0.0) ↔ (+5.0, -0.6, 0.0)`
   - Bay Walk-In Spurs: `(-5.0, -0.6, 0.0) → (-5.8, +3.4, 0.0)`, `(0.0, -0.6, 0.0) → (-0.8, +3.4, 0.0)`, `(+5.0, -0.6, 0.0) → (+4.2, +3.4, 0.0)`

4. **`cdi_interior_apartment_lobby_stairs_16m` (3 Stacked Landings: `Z = 0.0 ↔ +4.0 ↔ +8.0 m`)**
   - Ground Lobby: `(-2.4, -8.4, 0.0) → (-2.4, -4.4, 0.0) → (-0.2, +1.6, 0.0)` (elevator call) & `(-2.4, -4.4, 0.0) → (+3.4, -2.6, 0.0)` (stair foot)
   - Switchback Z-Link L1→L2 (`2.15 m` wide): `(+3.4, -2.2, 0.0) → (+3.4, +1.8, +2.0) → (+6.2, +1.8, +2.0) → (+6.2, -2.6, +4.0)`
   - Level 2 Corridor (`Z = +4.0 m`): `(+6.2, -4.4, +4.0) → (-4.6, -4.4, +4.0) → (-4.6, +2.2, +4.0) → (-0.2, +2.2, +4.0)`
   - Switchback Z-Link L2→L3 (`2.15 m` wide): `(+3.4, -2.2, +4.0) → (+3.4, +1.8, +6.0) → (+6.2, +1.8, +6.0) → (+6.2, -2.6, +8.0)`
   - Level 3 Corridor (`Z = +8.0 m`): `(+6.2, -4.4, +8.0) → (-4.6, -4.4, +8.0) → (-4.6, +2.2, +8.0) → (-0.2, +2.2, +8.0)`

5. **`cdi_interior_industrial_dive_diner_16m` (Full Street ↔ Back-Alley Pass-Through, `Z = 0.0 m`)**
   - Unbroken Pass-Through Spine: `(-0.8, -8.4, 0.0) → (-0.8, -4.8, 0.0) → (-0.8, 0.0, 0.0) → (-0.8, +4.8, 0.0) → (-0.8, +8.4, 0.0)`
   - Booth & Stool Spurs: `(-0.8, -0.2, 0.0) → (-3.4, -0.2, 0.0)` (booths), `(-0.8, -0.2, 0.0) → (+0.6, -0.2, 0.0)` (counter stools)

6. **`cdi_interior_transit_skybridge_hall_24m` (Street `Z = 0.0` ↔ Elevated Skywalk `Z = +6.0 m`)**
   - Ground Concourse: `(0.0, -8.4, 0.0) → (0.0, -5.0, 0.0) → (-4.6, -4.6, 0.0)` (Up Escalator), `(+1.7, -4.6, 0.0)` (Grand Stair), `(+8.2, -1.6, 0.0)` (Glass Lift)
   - Escalator Up Z-Link (`2.0 m` wide): `(-4.6, -3.6, 0.0) → (-4.6, -0.5, +3.0) → (-4.6, +2.6, +6.0)`
   - Escalator Down Z-Link (`2.0 m` wide): `(-1.9, +2.6, +6.0) → (-1.9, -0.5, +3.0) → (-1.9, -3.6, 0.0)`
   - Grand Stair Z-Link (`2.8 m` wide): `(+1.7, -3.8, 0.0) → (+1.7, -0.6, +3.0) → (+1.7, +2.6, +6.0)`
   - Upper Skywalk Departure Concourse (`Z = +6.0 m`): `(-13.4, +4.6, +6.0) ↔ (-4.6, +4.6, +6.0) ↔ (0.0, +4.6, +6.0) ↔ (+1.7, +4.6, +6.0) ↔ (+13.4, +4.6, +6.0)` + North Skybridge branch `(0.0, +4.6, +6.0) → (0.0, +8.4, +6.0)`

---

## 5. `ASpaceSite` Streaming & MetaHuman Population Contract

To keep Port Meridian and regional Large towns running smoothly at 60+ FPS under UE5.8 Nanite + Lumen while feeling packed with believable human life:

### 5.1 Two-Tier HISM + Interior Proximity Streaming
1. **Always-Resident Macro Shell (`Blocks` HISM):** All Group A silhouettes (`cdi_stepped_terrace_apartments_32m`, `cdi_cylindrical_atrium_tower_32m`, etc.) and Group B architectural shells register directly in `ASpaceSite::BuildBlocks()` as Nanite `UHierarchicalInstancedStaticMeshComponent` batches (`bIsModularV2 = true`). Nanite automatically handles sub-pixel triangle streaming from orbital descent all the way down to `1 m` eye-level inspection with zero pop-in.
2. **Interior Practical Lighting & MetaHuman Active Bubble (`R <= 95 m`):**
   - Each Group B interior registers its local `FSpot` roster and interior practical lights in the site JSON (`Content/Places/<city>.json`).
   - Within `95 m` of the player camera (or when inside the same superblock district), `ASpaceSite::Populate()` activates the interior's `ASpaceNpc` cast via `SpaceMetaHuman::ApplyToCharacter()` (`/Game/MetaHumans/`) and enables shadow-casting local Lumen fill lights inside the room.
   - Outside `120 m`, interior NPCs sleep cleanly (or are culled via `SetShown(false)` on distant regions), while the exterior emissive glazing and storefront signage remain warmly lit down the avenue!
3. **Foliage Clearing Registration:** Every superblock plinth and Group A/B footprint registers an `FFootprintClearing` box in `ASpaceSite::RegisterPlanetClearings(InPlanet)` so Arden conifers and ground shrubs never poke through interior terrazzo floors or basement stairs.

### 5.2 Per-Interior MetaHuman `FSpot` & Stroll-Loop Roster

| Walkable Interior | Recommended MetaHuman Count | Stationary `FSpot` Roles & Poses | Active Stroll / Commuter Loops |
| :--- | :---: | :--- | :--- |
| **City Cantina Bar (2F)** | `6 – 9` | `bartender` (`stand` behind curved bar), `patron` (`sit` on 3 bar stools + 2 ground booths + 2 mezzanine VIP lounge) | 1 server loop circling bar ↔ booths; 1 patron climbing `Z=0 → +4m` mezzanine stair |
| **Tech Market Shop** | `4 – 6` | `trader` (`stand` at curved checkout), `shopper` (`stand` inspecting glass display cases & UI kiosks), `clerk` (`stand` in stockroom) | 2 shoppers browsing showroom loop ↔ outside boulevard |
| **Medbay Clinic** | `4 – 6` | `medic` (`stand` by Bay 1 & Bay 2 scanner beds), `receptionist` (`sit` behind curved desk), `patient` (`sit` in waiting lounge) | 1 medic walking between reception ↔ exam bays |
| **Apartment Lobby & Stairs (3F)** | `4 – 7` | `concierge` (`stand` at desk), `resident` (`stand` at parcel lockers, `sit` in lounge) | 2 residents walking street vestibule ↔ switchback stairs `Z=0 → +4 → +8m` ↔ apartment doors |
| **Industrial Dive Diner** | `5 – 8` | `cook` (`stand` behind steaming kitchen pass), `diner_patron` (`sit` on counter stools & West booths) | 2 dockworkers using the **front-street ↔ rear back-alley pass-through** shortcut! |
| **Transit Skybridge Hall (2F)** | `8 – 12` | `security` (`stand` at scanner arch), `commuter` (`stand` reading departure boards, `sit` on benches on `Z=0` & `Z=+6m`) | Continuous commuter loops ascending Up-escalator (`Z=0→+6m`) → Skybridge East/West → returning via Down-escalator / Grand Stair |

---

## 6. Lumen, Collision & Architectural QA Verification Checklist

Every exported GLB in `SourceAssets/generated/loc_kit/city_diversity_interiors_kit/` enforces:
- [x] **100% World-Aligned Dual-Scale CC0 Scanned PBR:** Real PolyHaven/AmbientCG textures (`concrete_brutalist`, `interior_plaster`, `adobe_plaster`, `sandstone_block`, `brushed_titanium`, `painted_steel`, `corrugated_rust`, `weathered_wood`, `canvas_tarp`, `rusty_grate` strictly on grates) with triplanar panel expansion seams.
- [x] **ZERO `dark_metal` (Diamond-Plate) Bleed:** Asserted in shader factory (`assert base_id != "dark_metal"`).
- [x] **Preserved Exact 2K Atlas UVs:** `scifi_signage_atlas.png` and `ui_screens_atlas.png` quads are isolated in `_build_atlas_obj()` and never overwritten by box UV projection.
- [x] **Zero Lumen Light Leaks:** All exterior & interior opaque enclosure walls and slabs are `>= 0.34 m` thick (`WALL_T = 0.34 m >= 0.28 m`).
- [x] **Slope-Safe Foundation Skirts:** All 12 modules embed `-4.0 m` battered foundation skirts below `Z = 0.0 m`.
- [x] **Zero Fake Doors & Verified Clearances:** Every portal opening is true subtracted geometry (`2.4–6.8 m` wide × `2.8–6.4 m` tall); every staircase is `2.0–2.8 m` wide with compliant rise/run and clean floor-slab headroom cutouts.
- [x] **Per-Poly / Complex-as-Simple Collision Parity:** UE5 import (`SM_cdi_*`) uses `CTF_UseComplexAsSimple` (or convex hull decomposition excluding portal volumes) so the player capsule (`R=0.38 m, H=1.80 m`) walks smoothly through every doorway, booth lane, pass-through alley, stairwell, and escalator without invisible collision blockers!


---

## 7. Wave 2 Expansion (`city_diversity_interiors_kit_w2` / `cdi2_*`)

**Asset Kit:** `city_diversity_interiors_kit_w2` (`SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w2/`)  
**UE Content Folder:** `/Game/Art/Modular/CityDiversityInteriorsKitW2`  
**Scope:** 12 brand-new Nanite modules with zero architectural overlap with Wave 1 — **6 contrasting macro building silhouettes** (monumental courthouse, 52 m botanical glass conservatory, cantilevered working-class shipping-container flats, 10 m-overhanging aerospace lab, sweeping curved Art Deco limestone crescent, and brick/water-tank heritage brewery) + **6 new enterable walkable multi-floor & subterranean interiors** (Starport Customs Lounge, Bounty Armory Guild, 2F Covered Market Bazaar, Ship-Parts Garage, Luxury Hotel Lobby, and an Underground Maglev/Tram Descent Station going cleanly down to `Z = -6.0 m`!).

### 7.1 Wave 2 Exact Door Portal Coordinates & Clearance Contract

All local coordinates below are in **Blender right-handed meters** (matching `city_diversity_interiors_kit_w2_manifest.json`). Every walkable portal exceeds `>= 2.4 × 2.8 m` clear opening and every stair/escalator exceeds `>= 2.0 m` clear width.

| Module ID | Footprint `(W×D×H m)` | Portal ID | Local Pos `(X, Y, Z) m` | Outward Normal | Clear Opening `(W×H m)` | Floor Z Levels `(m)` |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| `cdi2_civic_courthouse_hall_36m` | `36.0 × 30.0 × 34.0` | `rotunda_arch_south` | `(0.0, -10.40, 0.0)` | `(0, -1, 0)` | `6.4 × 5.4` | `0.0` |
| `cdi2_botanical_greenhouse_tower_32m` | `32.0 × 28.0 × 52.0` | `botanical_lobby_south` | `(0.0, -13.10, 0.0)` | `(0, -1, 0)` | `5.6 × 4.4` | `0.0` |
| `cdi2_modular_container_flats_32m` | `32.0 × 22.0 × 30.0` | `arcade_west` / `center` / `east` | `(±7.4 / 0.0, -8.20, 0.0)` | `(0, -1, 0)` | `6.4 × 4.2` (×3) | `0.0` |
| `cdi2_cantilever_research_lab_32m` | `32.0 × 28.0 × 44.0` | `research_atrium_south` | `(+8.2, -11.00, 0.0)` | `(0, -1, 0)` | `5.0 × 4.2` | `0.0` |
| `cdi2_artdeco_residential_crescent_32m` | `32.0 × 24.0 × 40.0` | `curved_portico_south` | `(0.0, -9.20, 0.0)` | `(0, -1, 0)` | `5.2 × 4.4` | `0.0` |
| `cdi2_weathered_foundry_brewery_32m` | `32.0 × 26.0 × 26.0` | `taproom_west` | `(-6.8, -12.68, 0.0)` | `(0, -1, 0)` | `4.8 × 3.8` | `0.0` |
| `cdi2_weathered_foundry_brewery_32m` | `32.0 × 26.0 × 26.0` | `loading_east` | `(+7.2, -12.68, 0.0)` | `(0, -1, 0)` | `5.4 × 4.0` | `0.0` |
| `cdi2_interior_starport_customs_lounge_24m` | `24.0 × 18.0 × 9.0` | `concourse_south` | `(0.0, -8.83, 0.0)` | `(0, -1, 0)` | `5.0 × 3.8` | `0.0, +4.4` |
| `cdi2_interior_starport_customs_lounge_24m` | `24.0 × 18.0 × 9.0` | `gate_north` | `(0.0, +8.83, 0.0)` | `(0, +1, 0)` | `4.6 × 3.6` | `0.0, +4.4` |
| `cdi2_interior_bounty_armory_guild_16m` | `16.0 × 16.0 × 8.0` | `guild_entry_south` | `(0.0, -7.83, 0.0)` | `(0, -1, 0)` | `3.4 × 3.2` | `0.0, +4.0` |
| `cdi2_interior_covered_market_bazaar_24m` | `24.0 × 20.0 × 11.0` | `bazaar_south` | `(0.0, -9.83, 0.0)` | `(0, -1, 0)` | `5.4 × 4.0` | `0.0, +4.0` |
| `cdi2_interior_covered_market_bazaar_24m` | `24.0 × 20.0 × 11.0` | `bazaar_north` | `(0.0, +9.83, 0.0)` | `(0, +1, 0)` | `5.4 × 4.0` | `0.0, +4.0` |
| `cdi2_interior_ship_parts_garage_20m` | `20.0 × 16.0 × 8.0` | `bay_door_south` | `(-1.2, -7.83, 0.0)` | `(0, -1, 0)` | `6.0 × 4.4` | `0.0` |
| `cdi2_interior_ship_parts_garage_20m` | `20.0 × 16.0 × 8.0` | `rear_service_north` | `(+5.6, +7.83, 0.0)` | `(0, +1, 0)` | `2.6 × 3.0` | `0.0` |
| `cdi2_interior_luxury_hotel_lobby_20m` | `20.0 × 18.0 × 10.0` | `hotel_vestibule_south` | `(0.0, -8.83, 0.0)` | `(0, -1, 0)` | `4.8 × 4.0` | `0.0, +4.5` |
| `cdi2_interior_underground_tram_station_24m` | `24.0 × 18.0 × 12.0` | `street_pavilion_south` | `(0.0, -8.83, 0.0)` | `(0, -1, 0)` | `7.2 × 4.2` | `0.0, -6.0` |

### 7.2 Wave 2 Per-Interior Walk-Net & Multi-Floor / Subterranean Z-Links (Local Meters)

1. **`cdi2_interior_starport_customs_lounge_24m` (2F Pass-Through Customs Concourse: `Z = 0.0 ↔ +4.4 m`)**
   - Central Customs Pass-Through Lanes: `(0.0, -10.4, 0.0) → (-2.6, -5.8, 0.0) → (-2.6, -3.4, 0.0) → (0.0, +2.8, 0.0) → (0.0, +10.4, 0.0)` and East Scanner Lane `(0.0, -6.8, 0.0) → (+2.2, -3.4, 0.0) → (0.0, +2.8, 0.0)`
   - Lounge & Ticket Spurs: `(-2.6, -0.4, 0.0) → (-5.8, +0.4, 0.0)` (Customs Desk), `(+2.2, -1.0, 0.0) → (+9.8, -2.0, 0.0)` (Stair Foot)
   - Mezzanine Stair Z-Link (`2.2 m` wide): `(+9.8, -2.0, 0.0) → (+9.8, +0.8, +2.2) → (+9.8, +3.6, +4.4)`
   - Mezzanine Overlook Loop (`Z = +4.4 m`): `(+9.8, +5.6, +4.4) → (+3.4, +4.8, +4.4) → (-4.2, +4.8, +4.4) → (-8.4, +4.8, +4.4) → (-8.4, -2.6, +4.4)`

2. **`cdi2_interior_bounty_armory_guild_16m` (2F Tactical Guild Hall: `Z = 0.0 ↔ +4.0 m`)**
   - Armory Ring around `NAV-01` Holo Table: `(0.0, -9.4, 0.0) → (0.0, -5.2, 0.0) → (-4.2, -3.2, 0.0) → (-4.2, +2.8, 0.0) → (0.0, +4.4, 0.0) → (+4.2, +2.8, 0.0) → (+4.2, -3.2, 0.0) → (0.0, -5.2, 0.0)`
   - Guildmaster Stair Z-Link (`2.15 m` wide): `(+5.8, +0.8, 0.0) → (+5.8, +3.4, +2.0) → (+5.8, +6.0, +4.0)`
   - Guildmaster Balcony (`Z = +4.0 m`): `(+5.8, +6.4, +4.0) → (+2.2, +4.4, +4.0) → (-4.8, +4.4, +4.0) → (-5.2, -3.2, +4.0)`

3. **`cdi2_interior_covered_market_bazaar_24m` (2F Skylight Pass-Through Bazaar: `Z = 0.0 ↔ +4.0 m`)**
   - Dual Street-to-Street Pass-Through Ring around Central Fountain: `(0.0, -11.4, 0.0) → (0.0, -6.2, 0.0) → (-4.4, -4.6, 0.0) → (-4.4, +4.6, 0.0) → (0.0, +6.2, 0.0) → (0.0, +11.4, 0.0)` and mirrored East Aisle `(0.0, -6.2, 0.0) → (+4.4, -4.6, 0.0) → (+4.4, +4.6, 0.0) → (0.0, +6.2, 0.0)`
   - Twin Balcony Stair Z-Links (`2.05 m` wide): NW `(-3.2, +8.35, 0.0) → (-5.7, +8.35, +2.0) → (-8.2, +8.35, +4.0)` and NE `(+3.2, +8.35, 0.0) → (+5.7, +8.35, +2.0) → (+8.2, +8.35, +4.0)`
   - 360° Wrap-Around Upper Balcony Ring (`Z = +4.0 m`): `(-7.2, +6.0, +4.0) ↔ (-7.2, -6.6, +4.0) ↔ (+7.2, -6.6, +4.0) ↔ (+7.2, +6.0, +4.0) ↔ (-7.2, +6.0, +4.0)`

4. **`cdi2_interior_ship_parts_garage_20m` (Pass-Through Walk-In Repair Bay, `Z = 0.0 m`)**
   - Primary Bay-to-Rear Pass-Through Spine: `(-1.2, -9.4, 0.0) → (-1.2, -5.2, 0.0) → (+4.4, -3.4, 0.0) → (+4.8, +3.6, 0.0) → (+5.6, +9.4, 0.0)`
   - Thruster Bay Inspection Loop: `(-1.2, -5.2, 0.0) → (-4.6, -2.6, 0.0) → (-3.8, +4.2, 0.0) → (+2.2, +4.2, 0.0) → (+4.8, +3.6, 0.0)`

5. **`cdi2_interior_luxury_hotel_lobby_20m` (2F Boutique Hotel Atrium: `Z = 0.0 ↔ +4.5 m`)**
   - Lobby Entrance & Concierge Loop: `(0.0, -10.4, 0.0) → (0.0, -5.6, 0.0) → (-3.6, -2.4, 0.0) → (-3.8, +1.0, 0.0)` (Concierge), `(0.0, -5.6, 0.0) → (+4.1, -1.6, 0.0)` (Curved Stair Foot)
   - Floating Curved Feature Stair Z-Link (`2.25 m` wide): `(+4.1, -1.6, 0.0) → (+6.6, +1.8, +2.25) → (+3.3, +5.3, +4.5)`
   - Champagne Lounge Terrace (`Z = +4.5 m`): `(+3.3, +5.8, +4.5) → (-2.6, +5.6, +4.5) → (-6.4, +5.4, +4.5) → (-5.8, -2.4, +4.5)`

6. **`cdi2_interior_underground_tram_station_24m` (Street Pavilion `Z = 0.0 m` ↔ Subterranean Maglev Platform `Z = -6.0 m`!)**
   - Street Pavilion & Turnstile Entry (`Z = 0.0 m`): `(0.0, -10.4, 0.0) → (-2.2, -5.6, 0.0) → (-4.2, -2.2, 0.0)` (Down Escalator), `(+1.4, -5.6, 0.0) → (+2.6, -2.2, 0.0)` (Grand Descent Stair)
   - Subterranean Descent Z-Links (`Z = 0.0 ↔ -6.0 m`):
     - Down-Escalator (`2.0 m` wide): `(-4.2, -2.2, 0.0) → (-4.2, +1.3, -3.0) → (-4.2, +4.8, -6.0)`
     - Up-Escalator (`2.0 m` wide): `(-1.2, +4.8, -6.0) → (-1.2, +1.3, -3.0) → (-1.2, -2.2, 0.0)`
     - Grand Descent Stair (`2.6 m` wide): `(+2.6, -2.2, 0.0) → (+2.6, +1.3, -3.0) → (+2.6, +4.8, -6.0)`
   - Subterranean Maglev Platform Spine (`Z = -6.0 m`): `(-9.6, +6.0, -6.0) ↔ (-4.2, +6.0, -6.0) ↔ (0.0, +6.0, -6.0) ↔ (+2.6, +6.0, -6.0) ↔ (+9.6, +6.0, -6.0)` (aligned cleanly along all 3 automated glass platform screen door bays!)

### 7.3 Wave 2 Per-Interior MetaHuman `FSpot` & Commuter Roster

| Walkable Interior (Wave 2) | Recommended MetaHuman Count | Stationary `FSpot` Roles & Poses | Active Stroll / Commuter Loops |
| :--- | :---: | :--- | :--- |
| **Starport Customs Lounge (2F)** | `8 – 12` | `customs_officer` (`stand` at curved desk & scanner arches), `traveler` (`sit` in East lounge rows & `Z=+4.4m` mezzanine) | Continuous passenger pass-through street ↔ scanner arches ↔ North departure gate + mezzanine stairs |
| **Bounty Armory Guild (2F)** | `5 – 8` | `armorer` (`stand` at weapon racks & armor bench), `guildmaster` (`sit` at `Z=+4.0m` balcony desk), `bounty_hunter` (`stand` around `NAV-01` holo table) | 2 guild mercs patrolling ground weapon wall ↔ holo table ↔ `Z=+4.0m` balcony |
| **Covered Market Bazaar (2F)** | `10 – 15` | `merchant` (`stand` behind all 6 ground & 4 upper stalls), `shopper` (`sit` on fountain ledge, `stand` inspecting wares) | Lively shoppers flowing through dual street portals, circling fountain & ascending NW/NE stairs to upper gallery stalls |
| **Ship-Parts Garage** | `4 – 6` | `mechanic` (`stand` tuning thruster on dolly & at `ENG-02` diagnostic console), `parts_clerk` (`stand` at East workbench) | 1 mechanic ferrying parts between North shelving ↔ thruster service bay ↔ front 6m bay apron |
| **Luxury Hotel Lobby (2F)** | `6 – 9` | `concierge` (`stand` at curved marble desk), `guest` (`sit` in burgundy/emerald velvet lounge clusters & `Z=+4.5m` champagne bar) | Guests strolling street vestibule ↔ floating curved marble stair ↔ `Z=+4.5m` champagne terrace |
| **Underground Tram Station (`Z=0→-6m`)** | `10 – 14` | `transit_agent` (`stand` by ticket turnstiles), `commuter` (`sit` on `-6.0m` platform benches, `stand` queueing at glass PSD doors) | Continuous rail commuters passing turnstiles → Down-Escalator (`Z=0→-6m`) → boarding PSDs → returning via Up-Escalator / Grand Stair |


---

## 8. Wave 3 Expansion (`city_diversity_interiors_kit_w3` / `cdi3_*`)

**Asset Kit:** `city_diversity_interiors_kit_w3` (`SourceAssets/generated/loc_kit/city_diversity_interiors_kit_w3/`)  
**UE Content Folder:** `/Game/Art/Modular/CityDiversityInteriorsKitW3`  
**Signage Atlas:** Dedicated 2048×2048 `SourceAssets/pbr_library/ui_decals/urban_storefront_signage_atlas.png` (20 bespoke urban, civic, retail, neon-alley & transit plates; zero industrial `HANGAR BAY 01` / `HYDRO-DOME A` bleed)  
**Scope:** 12 brand-new, 100% unmistakably grounded sci-fi (*Andor* / *Star Wars* / *Star Citizen* / *Mass Effect* / *Blade Runner*) Nanite modules uniting all 9 Tier-1 `micro_kit*` libraries (including `mku_*` Underworld Grunge, `mkhs_*` High-Society Luxury, and `mktr_*` Rail/Maglev/Tram Transit — ZERO road cars, ZERO shipping containers, ZERO neoclassical temples, ZERO 1920s red-brick factories!).

### 8.1 Wave 3 Exact Door Portal Coordinates & Clearance Contract

All local coordinates below are in **Blender right-handed meters** (matching `city_diversity_interiors_kit_w3_manifest.json`). Every walkable exterior portal meets or exceeds `>= 2.6 × 3.0 m` clear opening (interior apartment doors `2.2 × 2.8 m`), and every staircase/escalator meets or exceeds `>= 2.0 m` clear width.

| Module ID | Footprint `(W×D×H m)` | Portal ID | Local Pos `(X, Y, Z) m` | Outward Normal | Clear Opening `(W×H m)` | Floor Z Levels `(m)` |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| `cdi3_hillside_terrace_townhomes_24m` | `24.0 × 18.0 × 16.0` | `terrace_west_entry` | `(-7.7, -7.03, 0.0)` | `(0, -1, 0)` | `3.2 × 3.2` | `0.0, +4.0, +8.0, +12.0` |
| `cdi3_hillside_terrace_townhomes_24m` | `24.0 × 18.0 × 16.0` | `terrace_east_entry` | `(+7.8, -7.23, 0.0)` | `(0, -1, 0)` | `3.2 × 3.2` | `0.0, +4.0, +8.0, +12.0` |
| `cdi3_underworld_noodle_alley_block_24m` | `24.0 × 20.0 × 22.0` | `alley_south` | `(0.0, -9.85, 0.0)` | `(0, -1, 0)` | `8.0 × 5.2` | `0.0, +5.2, +10.6` |
| `cdi3_underworld_noodle_alley_block_24m` | `24.0 × 20.0 × 22.0` | `alley_north` | `(0.0, +9.85, 0.0)` | `(0, +1, 0)` | `8.0 × 5.2` | `0.0, +5.2, +10.6` |
| `cdi3_skybridge_arcade_galleria_28m` | `28.0 × 20.0 × 20.0` | `galleria_south` | `(0.0, -9.80, 0.0)` | `(0, -1, 0)` | `11.0 × 4.4` | `0.0, +4.4, +8.5` |
| `cdi3_skybridge_arcade_galleria_28m` | `28.0 × 20.0 × 20.0` | `skybridge_west` / `east` | `(±14.0, -0.40, +8.5)` | `(±1, 0, 0)` | `5.2 × 3.8` (×2) | `+8.5` |
| `cdi3_high_society_embassy_pavilion_32m` | `32.0 × 26.0 × 26.0` | `embassy_atrium_south` | `(0.0, -7.80, 0.0)` | `(0, -1, 0)` | `10.4 × 7.4` | `0.0` |
| `cdi3_elevated_tram_maglev_transfer_hub_32m` | `32.0 × 20.0 × 16.0` | `tram_concourse_south` | `(0.0, -9.80, 0.0)` | `(0, -1, 0)` | `28.0 × 4.2` | `0.0, +7.5` |
| `cdi3_elevated_tram_maglev_transfer_hub_32m` | `32.0 × 20.0 × 16.0` | `maglev_deck_west` / `east` | `(±16.0, +2.00, +7.5)` | `(±1, 0, 0)` | `6.4 × 4.8` (×2) | `+7.5` |
| `cdi3_harbor_maritime_guildhouse_28m` | `28.0 × 20.0 × 22.0` | `harbor_hall_west` | `(-8.5, -7.43, 0.0)` | `(0, -1, 0)` | `5.0 × 4.0` | `0.0` |
| `cdi3_harbor_maritime_guildhouse_28m` | `28.0 × 20.0 × 22.0` | `drydock_bay_east` | `(+6.7, -7.43, 0.0)` | `(0, -1, 0)` | `9.4 × 6.4` | `0.0` |
| `cdi3_interior_concord_security_precinct_20m` | `20.0 × 18.0 × 9.0` | `precinct_entry_south` | `(0.0, -8.83, 0.0)` | `(0, -1, 0)` | `4.2 × 3.4` | `0.0, +4.2` |
| `cdi3_interior_blackmarket_smuggler_den_18m` | `18.0 × 16.0 × 8.0` | `alley_shutter_south` | `(-0.6, -7.83, 0.0)` | `(0, -1, 0)` | `3.6 × 3.2` | `0.0, +3.8` |
| `cdi3_interior_blackmarket_smuggler_den_18m` | `18.0 × 16.0 × 8.0` | `escape_door_north` | `(+4.8, +7.83, 0.0)` | `(0, +1, 0)` | `2.6 × 3.0` | `0.0, +3.8` |
| `cdi3_interior_starport_observation_lounge_24m` | `24.0 × 18.0 × 10.0` | `lounge_concourse_south` | `(0.0, -8.83, 0.0)` | `(0, -1, 0)` | `4.8 × 3.8` | `0.0, +4.6` |
| `cdi3_interior_civic_data_archive_library_22m` | `22.0 × 18.0 × 11.0` | `archive_south` | `(0.0, -8.83, 0.0)` | `(0, -1, 0)` | `4.6 × 4.0` | `0.0, +4.8` |
| `cdi3_interior_corner_cafe_bakery_16m` | `16.0 × 14.0 × 8.0` | `cafe_corner_south` | `(+1.2, -6.83, 0.0)` | `(0, -1, 0)` | `3.2 × 3.0` | `0.0, +3.9` |
| `cdi3_interior_walkin_apartment_block_18m` | `18.0 × 16.0 × 9.0` | `lobby_south` | `(0.0, -7.83, 0.0)` | `(0, -1, 0)` | `3.4 × 3.2` | `0.0, +4.2` |
| `cdi3_interior_walkin_apartment_block_18m` | `18.0 × 16.0 × 9.0` | `apt01_entry_inner` / `apt02_entry_inner` | `(±1.55, +1.40, +4.2)` | `(∓1, 0, 0)` | `2.2 × 2.8` (×2) | `+4.2` |
| `cdi3_interior_walkin_apartment_block_18m` | `18.0 × 16.0 × 9.0` | `apt01_balcony_south` / `apt02_balcony_south` | `(±5.20, -7.83, +4.2)` | `(0, -1, 0)` | `2.6 × 2.9` (×2) | `+4.2` |

### 8.2 Wave 3 Per-Interior Walk-Net & Multi-Floor Z-Links (Local Meters)

1. **`cdi3_interior_concord_security_precinct_20m` (2F Precinct HQ: `Z = 0.0 ↔ +4.2 m`)**
   - Ground Entry & Bullpen Ring around Holo Map Table: `(0.0, -10.4, 0.0) → (0.0, -5.6, 0.0) → (-3.8, -3.2, 0.0) → (-3.8, +2.6, 0.0) → (+3.2, +2.6, 0.0) → (+3.2, -3.2, 0.0) → (0.0, -5.6, 0.0)`
   - Armory & Detention Cell Spurs: `(-3.8, +2.6, 0.0) → (-6.8, +2.6, 0.0)` (Armory Wall), `(+3.2, +2.6, 0.0) → (+3.4, +6.2, 0.0)` (Holding Cells)
   - Chief's Mezzanine Stair Z-Link (`2.15 m` wide): `(-6.2, -1.8, 0.0) → (-6.2, +1.0, +2.1) → (-6.2, +3.8, +4.2)`
   - 2F Chief's Briefing Deck (`Z = +4.2 m`): `(-6.2, +5.4, +4.2) → (-2.6, +5.4, +4.2) → (+1.4, +4.8, +4.2) → (+6.6, +5.8, +4.2)`

2. **`cdi3_interior_blackmarket_smuggler_den_18m` (2F Alley-to-Alley Smuggler Hideout: `Z = 0.0 ↔ +3.8 m`)**
   - Roll-Shutter Pass-Through Spine: `(-0.6, -9.4, 0.0) → (-0.6, -4.6, 0.0) → (+2.6, -2.4, 0.0) → (+3.2, +3.8, 0.0) → (+4.8, +9.4, 0.0)`
   - Workbench & Holo-Ledger Loop: `(-0.6, -4.6, 0.0) → (-3.2, -1.2, 0.0) → (-3.6, +4.2, 0.0) → (+3.2, +3.8, 0.0)`
   - Rear Steel Catwalk Stair Z-Link (`2.05 m` wide): `(-3.6, +6.0, 0.0) → (-1.2, +6.0, +1.9) → (+1.2, +6.0, +3.8)`
   - 2F Lookout Catwalk Loop (`Z = +3.8 m`): `(+1.2, +6.0, +3.8) → (+4.4, +5.8, +3.8)` & West Overlook `(+1.2, +6.0, +3.8) → (-5.8, +5.8, +3.8) → (-5.8, -3.4, +3.8)`

3. **`cdi3_interior_starport_observation_lounge_24m` (2F Observation Sky-Lounge: `Z = 0.0 ↔ +4.6 m`)**
   - Ground Entry & Bar/Window Concourse: `(0.0, -10.4, 0.0) → (0.0, -5.2, 0.0) → (-3.8, -2.0, 0.0)` (Curved Bar), `(0.0, -5.2, 0.0) → (+1.8, +0.8, 0.0) → (-3.2, +6.8, 0.0)` (Canted Window Walk), `(+1.8, +0.8, 0.0) → (+9.8, -5.4, 0.0)` (Stair Foot)
   - Sky-Balcony Stair Z-Link (`2.25 m` wide): `(+9.8, -5.4, 0.0) → (+9.8, -2.3, +2.3) → (+9.8, +0.8, +4.6)`
   - 2F Cantilevered Glass Sky-Balcony (`Z = +4.6 m`): `(+9.8, +1.6, +4.6) → (+9.4, -5.2, +4.6) → (0.0, -4.8, +4.6) → (0.0, -1.4, +4.6)` (Glass Prow) & West Lounge `(0.0, -4.8, +4.6) → (-6.4, -5.2, +4.6)`

4. **`cdi3_interior_civic_data_archive_library_22m` (2F Sunlit Optical-Crystal Archive: `Z = 0.0 ↔ +4.8 m`)**
   - Ground Atrium & Stack Aisles: `(0.0, -10.4, 0.0) → (0.0, -6.8, 0.0) → (-3.8, -4.4, 0.0) → (-4.4, +0.4, 0.0) → (-3.2, +6.6, 0.0)` and mirrored East aisle `(0.0, -6.8, 0.0) → (+3.8, -4.4, 0.0) → (+4.4, +0.4, 0.0)`
   - Grand Archive Stair Z-Link (`2.6 m` wide): `(-3.2, +6.6, 0.0) → (0.0, +6.6, +2.4) → (+3.2, +6.6, +4.8)`
   - 360° Mezzanine Gallery Ring (`Z = +4.8 m`): `(+5.4, +6.6, +4.8) ↔ (+8.4, +6.6, +4.8) ↔ (+8.4, -7.0, +4.8) ↔ (-8.4, -7.0, +4.8) ↔ (-8.4, +6.6, +4.8) ↔ (-5.4, +6.6, +4.8)`

5. **`cdi3_interior_corner_cafe_bakery_16m` (2F Sci-Fi Corner Cafe & Reading Loft: `Z = 0.0 ↔ +3.9 m`)**
   - Street & Patio to Counter Spine: `(+1.2, -9.6, 0.0) → (+1.2, -5.2, 0.0) → (+1.2, -1.6, 0.0) → (-1.2, +0.4, 0.0)` (Espresso & Pastry Counter), `(+1.2, -1.6, 0.0) → (+5.8, +0.4, 0.0)` (Loft Stair Foot)
   - Reading Loft Stair Z-Link (`2.05 m` wide): `(+5.8, +0.4, 0.0) → (+5.8, +3.0, +1.95) → (+5.8, +5.6, +3.9)`
   - 2F Reading Loft (`Z = +3.9 m`): `(+5.8, +6.0, +3.9) → (+1.8, +5.2, +3.9) → (-4.8, +3.2, +3.9) → (-5.2, -1.8, +3.9)`

6. **`cdi3_interior_walkin_apartment_block_18m` (2F Lobby → Hallway → TWO Walkable Furnished Apartments + Exterior Balconies: `Z = 0.0 ↔ +4.2 m`)**
   - Ground Lobby Spine: `(0.0, -9.4, 0.0) → (0.0, -5.0, 0.0) → (-2.0, -1.2, 0.0)` (Concierge), `(0.0, -5.0, 0.0) → (+4.8, -2.2, 0.0)` (Parcel Lockers), `(0.0, -5.0, 0.0) → (-3.6, +6.2, 0.0)` (Stair Foot)
   - Residential Stair Z-Link (`2.15 m` wide): `(-3.6, +6.2, 0.0) → (-0.9, +6.2, +2.1) → (+1.8, +6.2, +4.2)`
   - 2F Central Hallway (`Z = +4.2 m`): `(+1.8, +6.2, +4.2) → (0.0, +3.6, +4.2) → (0.0, +1.4, +4.2) → (0.0, -4.8, +4.2)`
   - Apartment 01 (West) Walk-In & Balcony Branch: `(0.0, +1.4, +4.2) → (-3.8, +1.4, +4.2) → (-5.0, -2.4, +4.2) → (-5.2, -7.83, +4.2) → (-5.2, -8.9, +4.2)` (Sky-Balcony) + Bathroom spur `(-3.8, +1.4, +4.2) → (-5.2, +6.0, +4.2)`
   - Apartment 02 (East) Walk-In & Balcony Branch: `(0.0, +1.4, +4.2) → (+3.8, +1.4, +4.2) → (+5.0, -2.4, +4.2) → (+5.2, -7.83, +4.2) → (+5.2, -8.9, +4.2)` (Sky-Balcony) + Bathroom spur `(+3.8, +1.4, +4.2) → (+5.2, +6.0, +4.2)`

### 8.3 Wave 3 Per-Interior MetaHuman `FSpot` & Urban Life Roster

| Walkable Interior (Wave 3) | Recommended MetaHuman Count | Stationary `FSpot` Roles & Poses | Active Stroll / Commuter Loops |
| :--- | :---: | :--- | :--- |
| **Concord Security Precinct (2F)** | `6 – 10` | `officer` (`stand` at intake desk & holo map), `detainee` (`sit` inside amber energy holding cells), `chief` (`sit` at 2F briefing table) | 2 officers patrolling ground holo table ↔ armory wall ↔ holding cells ↔ 2F briefing stair |
| **Blackmarket Smuggler Den (2F)** | `5 – 8` | `broker` (`stand` at neon holo-ledger), `smuggler_tech` (`stand` at thruster workbench), `lookout` (`stand` on 2F catwalk console) | Shady buyers entering from the Underworld Noodle Alley roll-shutter ↔ ledger ↔ rear escape door |
| **Starport Observation Lounge (2F)** | `8 – 12` | `bartender` (`stand` at curved bar), `traveler` (`sit` in velvet booths & 2F cantilevered glass sky-balcony facing pads) | Travelers checking `PRT-03` departure wall ↔ ascending East stair ↔ sky-balcony |
| **Civic Data Archive Library (2F)** | `6 – 10` | `archivist` (`stand` at circular holo-index desk), `scholar` (`sit` at holo-study carrels & 360° mezzanine desks) | Readers browsing glowing optical-crystal stacks ↔ grand stair ↔ upper mezzanine gallery |
| **Corner Cafe & Bakery (2F)** | `7 – 11` | `barista` (`stand` behind espresso/stasis-pastry bar), `patron` (`sit` at outdoor patio bistro tables, interior booths & 2F reading loft) | Patrons stepping off terrace street ↔ ordering at pastry counter ↔ climbing NE stair to reading loft |
| **Walk-In Apartment Block (2F)** | `5 – 8` | `concierge` (`stand` at lobby desk), `resident` (`sit` at Apartment 01/02 window desks, sofas & exterior 2F sky-balconies) | Residents checking lobby parcel lockers ↔ climbing stair ↔ walking into Apartment 01/02 & out onto balconies |
