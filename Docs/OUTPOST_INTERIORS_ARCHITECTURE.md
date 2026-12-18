# SpaceGame Walkable Multi-Room Outpost Interiors Architecture

**Status:** Active Production Standard (Track M2 — 2026-12-05)  
**Target Stack:** Unreal Engine 5.8 **Nanite + Lumen** (AWS NVIDIA L4 Vulkan/DX12 SM6 + Automatic Mac Metal SM5 Fallback)  
**Modular Interior Kits (`44` Total Nanite Parts):**
1. **`outpost_interior_military_kit`** (`oim_*` — `18` parts) → `SourceAssets/generated/loc_kit/outpost_interior_military_kit/`
2. **`outpost_interior_industrial_kit`** (`oii_*` — `14` parts) → `SourceAssets/generated/loc_kit/outpost_interior_industrial_kit/`
3. **`outpost_interior_frontier_kit`** (`oif_*` — `12` parts) → `SourceAssets/generated/loc_kit/outpost_interior_frontier_kit/`

**Reusable Composer & 3D BFS Validator:** [`Tools/sites/outpost_interiors_composer.py`](../Tools/sites/outpost_interiors_composer.py)  
**Visual Proof Renderer:** [`Tools/blender/loc_kit/preview_outpost_interiors.py`](../Tools/blender/loc_kit/preview_outpost_interiors.py) → `SourceAssets/generated/outpost_interiors_v1/`

---

## 1. Mission & Design Philosophy

Previously, SpaceGame's city districts featured fully navigable multi-floor street interiors (`city_diversity_interiors_kit`), whereas planetary outposts (military fortresses, desert garrisons, open-pit mines, smelter refineries, moisture homesteads, and frontier waystations) relied primarily on exterior macro silhouettes and single hangar/war-room shells.

Track M2 closes that gap completely by introducing **three cohesive, Nanite-tier modular interior kits (`44` parts)** plus a **deterministic 3D multi-floor outpost interior composer** so **every wing of every outpost** is physically enterable, richly furnished, and 100% 3D BFS-walkable directly from the spacecraft landing pad — with zero loading screens and zero sealed boxes.

### Permanent Architectural Contracts Enforced Across All 44 Parts
1. **Strict Law #7 Grounded Sci-Fi Architecture:** Every corridor, blast bulkhead, tactical ops war-room, reactor core, molten smelter hall, subsurface drill bunker, and plastered frontier dome reads as tactile, lived-in interstellar sci-fi (*Andor* / *Star Wars* / *Star Citizen* / *Mass Effect*) — chamfered armored ribs, recessed LED reveals, real hydraulic pipe bundles, grated deck trenches, and cross-kitbashed Tier-1 `micro_kit` props (`micro_kit`, `micro_kit_hangar_armory`, `micro_kit_living_civic`, `micro_kit_frontier`, `micro_kit_variants_wave2`). Zero 2024 Earth shipping containers or flat greyboxes.
2. **Uniform Scanned PBR Everywhere (Zero Bare Slabs & Zero `dark_metal` Bleed):** All 3 kits build dual-scale world-aligned CC0 scanned PBR materials from `SourceAssets/pbr_library/` with triplanar panel expansion seams and strict assertion `assert base_id != "dark_metal"`. `rusty_grate` is strictly reserved for floor grates and steel catwalk treads.
3. **Full Embedded GLB Multi-Materials (`geom.export_glb`):** Every exported `.glb` preserves exact named multi-material slots and primitive indices with zero texture bloat and zero UE5 slot collapse.
4. **Lumen Light-Leak-Proof Shells:** Standard structural wall thickness is `WALL_T = 0.32 m` (`>= 0.28 m` minimum for UE5 Lumen Surface Cache). Every unused corridor or room portal seals cleanly with `oim_interior_wall_bulkhead_cap_8m` (or an adjacent snapped room) so zero exterior void leaks occur.
5. **Real Open Doorways & Capsule Clearances (`R = 0.38 m, H = 1.80 m`):**
   - Military & Industrial standard interior doorway: **`2.80 m` wide × `2.90 m` tall** (`>= 2.2 × 2.6 m` minimum).
   - Frontier standard arched doorway: **`2.40 m` wide × `2.75 m` tall**.
   - Exterior blast airlock, hangar mech bay, cargo loading dock & salvage garage openings: **`3.60 m – 8.40 m` wide × `3.20 m – 3.80 m` tall**.
   - Walkable multi-floor staircases: **`>= 1.70 m – 2.05 m` clear tread width**, `<= 33°` pitch, full `>= 2.60 m` overhead headroom along every tread and landing.
6. **Zero Helicopter `H` Pads:** All exterior pad aprons use octagonal blast-grate sci-fi pad geometry and guidance chevrons.
7. **Native `cutaway_roof` Mode:** Every single one of the `44` modules supports `cutaway_roof=True` (omitting the opaque top roof deck while preserving perimeter structural headers, ceiling rib stubs, interior walls, staircases, and full room dressing) for crisp architectural floorplan verification.

---

## 2. Universal Outpost Interior Snap Grid & Portal Contract

All 44 modules use Blender right-handed meters (`1.0 m = 100 UU` on UE5 import via `ASpaceSite::SiteLocalCm`):

| Parameter | Value | Rule |
| :--- | :---: | :--- |
| Horizontal Snap Pitch | `4.0 m` (`8.0 m` spine grid) | Modules center on `(0, 0)` with footprint `W × D` (`4, 6, 8, 10, 12, 16 m`); adjacent modules kiss at `pos_b = pos_a + normal * (span_a/2 + span_b/2)` |
| Floor-to-Floor Height (`FLOOR_H`) | `4.0 m` exact | Ground Deck `Z = 0.0 m`, Upper Ops / Catwalk Deck `Z = +4.0 m`, Guard Tower / Roof Terrace `Z = +8.0 m` (or `+4.0 m` frontier terrace) |
| Wall Thickness (`WALL_T`) | `0.32 m` | Flush inside `[-W/2, +W/2]`; mated doorways form a watertight `0.64 m`-deep architectural bulkhead portal |
| Finished Walking Surface | `Z = 0.0 m` (per floor) | Zero trip sills across doorways; floor slab spans `Z ∈ [-0.28, 0.0]` |
| Primary Front Portal | `-Y` face `(0, -D/2, z)` | Default orientation enters from `-Y`; yaw rotations `0° / 90° / 180° / -90°` mate portals deterministically |

### Portal Mating & Clearance Invariant
For any two connected rooms `(A, portal_a)` and `(B, portal_b)` placed in world coordinates:
1. `|| world_pos(portal_a) - world_pos(portal_b) || <= 0.05 m`
2. `dot(world_normal(portal_a), world_normal(portal_b)) <= -0.99` (exact opposite outward normals)
3. `| world_pos(portal_a).z - world_pos(portal_b).z | <= 0.02 m`
4. Axis-aligned interior footprints of distinct modules on overlapping Z bands never interpenetrate (`overlap <= 0.05 m`).

---

## 3. Complete 44-Part Modular Interior Kit Catalog

### 3.1 Kit 1: `outpost_interior_military_kit` (`oim_*` — `18` Parts)
**UE Content Folder:** `/Game/Art/Modular/OutpostInteriorMilitaryKit`  
**Target Outposts:** `Fort Halcyon`, `Fort Dust-7`, `Citadel Vanguard`, `Citadel Red-Bastion`  
**Material Grammar:** Weathered forged slate-steel bulkheads, brutalist composite wall ribs, olive-drab armor trim, grated deck trenches, cyan tactical holo-emitters, amber caution strips, clear armored observation glass, and 2K `ui_screens_atlas` / `scifi_signage_atlas` panels.

| # | Part ID | Footprint (`W×D×H m`) | Floor Z Levels | Declared Portals `(pos, normal, W×H)` | Key Architectural & Prop Features |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 01 | `oim_corridor_straight_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)` (`2.8×2.9`) | Ribbed blast bulkheads, grated floor trench, overhead cable trays, amber/cyan strip lighting, wall fire/med stations |
| 02 | `oim_corridor_t_junction_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)`, `+X (+4,0,0)` (`2.8×2.9`) | 3-way armored spine junction, sector tactical wayfinding screen wall, overhead duct manifold |
| 03 | `oim_corridor_corner_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+X (+4,0,0)` (`2.8×2.9`) | Chamfered L-turn bulkhead corridor with recessed wall security terminal & fire cabinet |
| 04 | `oim_airlock_blast_vestibule_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)` (`4.4×3.4` ext), `+Y (0,+4,0)` (`2.8×2.9`) | Heavy open retracted blast-door leaves linking outdoor tarmac/hangar directly to base interior, decon arch & pressure gauges |
| 05 | `oim_stairwell_2story_8m` | `8×8×8.0` | `0.0, +4.0` | `-Y (0,-4,0)`, `+X (+4,0,0)`, `-Y (0,-4,+4)`, `+X (+4,0,+4)` | Headroom-verified L-shaped 2-flight steel stairwell (`2.0 m` wide treads, `32°` pitch, mid-landing at `Z=+2.0 m`, safety rails) |
| 06 | `oim_lift_shaft_2story_6m` | `6×6×8.0` | `0.0, +4.0` | `-Y (0,-3,0)`, `-Y (0,-3,+4)` (`2.6×2.8`) | Glazed armored base elevator shaft with open cab doors, hydraulic twin rails, counterweight cables & deck indicator displays |
| 07 | `oim_tactical_ops_command_16m` | `16×16×8.0` | `0.0, +4.0` | `-Y (0,-8,0)`, `-Y (0,-8,+4)`, `±X (±8,0,+4)` | Two-story Tactical Command Center: glowing 3D orbital holographic war-table, curved console ring, sloped wall displays, elevated `Z=+4 m` commander catwalk + internal stair |
| 08 | `oim_hangar_control_gallery_12m` | `12×8×4.0` | `0.0` (placed at `Z=+4.0`) | `+Y (0,+4,0)`, `±X (±6,0,0)` (`2.8×2.9`) | Wide canted armored-glass flight-control window wall along `-Y` looking down onto Hangar Bay 01 + flight-control consoles & status boards |
| 09 | `oim_barracks_bunkroom_12m` | `12×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | 4 double-stacked recessed military bunk alcoves, personal armor locker banks, footlockers, central briefing bench, warm bunk lamps |
| 10 | `oim_armory_and_briefing_12m` | `12×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | Illuminated rifle weapon racks, tactical gear workbenches, armored ammo cages, glowing tactical mission board, inspection island |
| 11 | `oim_reactor_power_core_12m` | `12×12×8.0` | `0.0, +4.0` | `-Y (0,-6,0)`, `-Y (0,-6,+4)` (`2.8×2.9`) | Two-story glowing cylindrical fusion core column w/ copper toroidal coils, coolant manifolds, diagnostic consoles, `Z=+4 m` grated catwalk ring + internal stair |
| 12 | `oim_medbay_and_triage_12m` | `12×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | 2 scanner med-beds, overhead articulated surgical ring lamps, diagnostic monitor banks, cryo-med wall cabinets, surgical trolley & triage desk |
| 13 | `oim_mess_hall_canteen_12m` | `12×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | 4 bolted alloy dining tables & benches, rear galley serving counter, beverage dispensers, tray racks & warm overhead pendants |
| 14 | `oim_guard_tower_interior_8m` | `8×8×4.0` | `0.0` (placed at `Z=+8.0`) | `-Y (0,-4,0)` (`2.6×2.8`) | 360° panoramic canted armored glass observatory belt, curved perimeter radar/AAA console ring, overhead targeting ring |
| 15 | `oim_comms_server_vault_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | 6 cryogenic server rack towers with blinking cyan/emerald LED arrays, raised translucent cable subfloor, central encryption console |
| 16 | `oim_security_brig_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | 2 recessed armored detention cells with glowing cyan energy force-field bars, inmate bench ledges, guard watch desk & monitor bank |
| 17 | `oim_hangar_mech_bay_12m` | `12×8×4.0` | `0.0` | `-Y (0,-4,0)` (`8.4×3.6` open bay), `+Y (0,+4,0)` (`2.8×2.9`) | Open-front hangar maintenance alcove w/ spare thruster cradle, welding bot arm, hydraulic tool racks, overhead gantry hoist & rear personnel access |
| 18 | `oim_interior_wall_bulkhead_cap_8m` | `8×1.2×4.0` | `0.0` | `-Y (0,-0.6,0)` (plugs open portal) | Sealed armored pressure bulkhead end-cap with vertical hydraulic pipes, fire suppression cabinet & warning stencil (zero void leaks) |

### 3.2 Kit 2: `outpost_interior_industrial_kit` (`oii_*` — `14` Parts)
**UE Content Folder:** `/Game/Art/Modular/OutpostInteriorIndustrialKit`  
**Target Outposts:** `Deepvein Gorge`, `Crimson Maw`, `Red-Slag Smelter Works`  
**Material Grammar:** Oxidized structural steel I-beams, poured industrial concrete, yellow-black hazard striping, perforated catwalk grates, glowing molten orange-amber furnace troughs, raw blasted basalt rock tunnel linings, and high-voltage copper busbars.

| # | Part ID | Footprint (`W×D×H m`) | Floor Z Levels | Declared Portals `(pos, normal, W×H)` | Key Architectural & Prop Features |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 01 | `oii_ore_control_gallery_12m` | `12×8×4.0` | `0.0` (elevated `+4.0`) | `+Y (0,+4,0)`, `±X (±6,0,0)` (`2.8×2.9`) | Angled glass smelter/drill observation window wall overlooking machinery + multi-screen telemetry consoles & e-stop stands |
| 02 | `oii_smelter_catwalk_hall_16m` | `16×12×8.0` | `0.0, +4.0` | `-Y (0,-6,0)`, `+Y (0,+6,0)`, `-Y (0,-6,+4)`, `+Y (0,+6,+4)` | Two-story furnace hall with twin glowing molten slag troughs, refractory crucibles, `Z=+4 m` steel-grate catwalks + internal stair, massive exhaust ducts & crane rails |
| 03 | `oii_drill_bunker_subsurface_12m` | `12×12×4.0` | `0.0` | `-Y (0,-6,0)`, `+X (+6,0,0)` (`2.8×2.9`) | Rock-carved/concrete subsurface drill bunker with massive hydraulic vibration dampers, circular bore-shaft telemetry well, bore consoles & open blast doors |
| 04 | `oii_industrial_corridor_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)` (`2.8×2.9`) | Exposed hazard-striped kickplates, dense overhead pipe bundles, grated floor trench & caged amber work lamps |
| 05 | `oii_industrial_junction_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)`, `+X (+4,0,0)` (`2.8×2.9`) | 3-way heavy industrial corridor junction with main pressure valve manifold, pipe risers & hazard signage |
| 06 | `oii_industrial_stairwell_8m` | `8×8×8.0` | `0.0, +4.0` | `-Y (0,-4,0)`, `+X (+4,0,0)`, `-Y (0,-4,+4)`, `+X (+4,0,+4)` | Headroom-verified L-shaped 2-flight steel-grate stairwell with yellow safety handrails & central exhaust riser |
| 07 | `oii_mine_shaft_elevator_lobby_10m` | `10×10×4.0` | `0.0` | `-Y (0,-5,0)`, `+X (+5,0,0)` (`3.2×3.0`) | Heavy cage-lift staging bay with safety mesh hoist shaft, narrow-gauge ore cart rails, loaded ore carts & winch signals |
| 08 | `oii_workshop_and_fabrication_12m` | `12×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | CNC/welding fabrication bay w/ overhead gantry hoist, welding robot arm, tool pegboards, workbenches & spare plasma drill bits |
| 09 | `oii_power_substation_10m` | `10×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | High-voltage transformer banks, overhead copper insulated busbars, circuit breaker cabinet walls & hazard exclusion floor |
| 10 | `oii_miner_locker_and_decon_10m` | `10×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)` (`2.8×2.9`) | Pass-through miner staging room with EVA suit lockers, decon shower arch, changing benches & boot grates |
| 11 | `oii_ore_assay_lab_10m` | `10×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.8×2.9`) | Mineral sample display cases, spectrometer console, stereo microscope bench & glowing specimen cylinders |
| 12 | `oii_cargo_loading_dock_12m` | `12×10×4.0` | `0.0` | `-Y (0,-5,0)` (`6.4×3.6` ext), `+Y (0,+5,0)` (`2.8×2.9`) | Open freight loading dock linking outdoor pad to interior roller conveyor line, strapped cargo racks & dock leveler |
| 13 | `oii_subsurface_mine_tunnel_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)` (`3.4×3.0` arch) | Ribbed horseshoe steel arch-supported rock mine tunnel with narrow-gauge rail tracks, lagging planks & caged work lamps |
| 14 | `oii_mine_tunnel_junction_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)`, `+X (+4,0,0)` (`3.4×3.0` arch) | 3-way rock-cut mine tunnel junction with rail switch frog, steel header ring, ore hopper & refuge cabinet |

### 3.3 Kit 3: `outpost_interior_frontier_kit` (`oif_*` — `12` Parts)
**UE Content Folder:** `/Game/Art/Modular/OutpostInteriorFrontierKit`  
**Target Outposts:** Kharis homesteads, salvage yards, waystations & smuggler hideouts (`theme="kharis_adobe"` warm hand-plastered desert adobe & sandstone) OR Arden frontier timber/concrete outposts (`theme="arden_frontier"`).

| # | Part ID | Footprint (`W×D×H m`) | Floor Z Levels | Declared Portals `(pos, normal, W×H)` | Key Architectural & Prop Features |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 01 | `oif_domed_homestead_living_8m` | `8×8×4.6` | `0.0` | `-Y (0,-4,0)`, `+Y (0,+4,0)`, `+X (+4,0,0)` (`2.4×2.75`) | Curved plastered dome vault with louvered oculus, recessed banquette alcoves, hearth cooking counter, shelves w/ clay jars & desert rug |
| 02 | `oif_domed_sleeping_alcove_6m` | `6×6×4.2` | `0.0` | `-Y (0,-3,0)` (`2.4×2.75`) | Curved domed sleeping chamber with twin inset wall bunks, woven blankets & pillows, carved lantern niche & foot chest |
| 03 | `oif_courtyard_arch_passage_6m` | `6×6×4.0` | `0.0` | `-Y (0,-3,0)`, `+Y (0,+3,0)` (`2.8×2.9` arch) | Shaded barrel-vaulted interior-to-courtyard passage with timber vigas, clay urns, bench nook & hanging cloth valance |
| 04 | `oif_cistern_pump_vault_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.4×2.75`) | Sunken circular stone water cistern with translucent teal water, moisture-condenser pipes, pressure gauges & hand valves |
| 05 | `oif_cantina_bar_main_12m` | `12×10×4.4` | `0.0` | `-Y (0,-5,0)` (`3.2×2.9`), `+X (+6,0,0)` (`2.4×2.75`) | Curved frontier bar counter, glowing bottle tower, bar stools, 3 sunken arched booths, overhead timber beams & cloth swags, holo-jukebox stage nook |
| 06 | `oif_smuggler_vault_room_10m` | `10×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.6×2.75`) | Recessed open armored blast-door entry, contraband cargo crates, glowing cyan holo-map table, hidden weapon stash & comms rig |
| 07 | `oif_salvage_mechanic_bay_12m` | `12×10×4.4` | `0.0` | `-Y (0,-5,0)` (`6.0×3.6` ext), `+Y (0,+5,0)` (`2.4×2.75`) | Open arched salvage garage bay with suspended half-dismantled thruster nacelle on chain hoist, messy tool benches & cable reels |
| 08 | `oif_frontier_clinic_bay_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.4×2.75`) | Rustic vaulted desert clinic with weathered scanner med-cot, apothecary supply shelves, wall monitor & articulated exam lamp |
| 09 | `oif_trader_storage_cellar_8m` | `8×8×4.0` | `0.0` | `-Y (0,-4,0)` (`2.4×2.75`) | Vaulted merchant cellar with stacked ribbed spice barrels, plump woven spice sacks, timber ledger desk & hanging scales |
| 10 | `oif_interior_adobe_stairs_6m` | `6×6×4.0` | `0.0, +4.0` | `-Y (0,-3,0)`, `+Y (0,+3,+4)` (`2.4×2.75`) | Built-in curved plastered mudbrick/stone steps hugging vaulted stairwell wall up to upper roof terrace with timber handrail |
| 11 | `oif_waystation_lobby_10m` | `10×8×4.2` | `0.0` | `-Y (0,-4,0)` (`3.0×2.9`), `+Y (0,+4,0)`, `+X (+5,0,0)` | Arched caravan reception counter, illuminated travel notice board, cushioned stone waiting benches & luggage alcoves |
| 12 | `oif_frontier_doorway_connector_4m` | `4×4×4.0` | `0.0` | `-Y (0,-2,0)`, `+Y (0,+2,0)` (`2.4×2.75`) | Flush vaulted plaster-and-timber doorway adapter cleanly bridging adjacent domed rooms with zero void gaps |

---

## 4. Full-Base Multi-Floor Composition & 3D BFS Walkability Topology

[`Tools/sites/outpost_interiors_composer.py`](../Tools/sites/outpost_interiors_composer.py) generates complete, zero-overlap, 100% 3D BFS-walkable interior layouts for **6 outpost archetypes**:

```mermaid
flowchart TD
    Pad["Outdoor Hangar Flight Deck (Z=0m, Wyvern V4.5)"] --> Airlock["oim_airlock_blast_vestibule_8m (0,-4,0)"]
    Pad --> MechBay["oim_hangar_mech_bay_12m (+16,-4,0)"]
    Airlock --> Spine1["Central Spine T-Junctions (0,+4/+12/+20,0)"]
    Spine1 --> Ops1F["oim_tactical_ops_command_16m (1F Z=0m & 2F Z=+4m)"]
    Spine1 --> EastWing["East Wing: Stairwell (2F) + Mech Bay + Barracks + Brig"]
    Spine1 --> WestWing["West Wing: Armory + Reactor Core (1F/2F) + Medbay + Mess Hall"]
    EastWing -->|"L-Stair Z=0 -> +4m"| Deck2F["2F Ops Deck (Z=+4m): Hangar Control Gallery + Comms Vault + 2F Reactor Catwalk + 2F Ops Catwalk"]
    Deck2F -->|"Glazed Lift Z=+4 -> +8m"| Tower3F["3F Guard Tower Observatory (Z=+8m, 360° Armored Glass)"]
```

| Outpost Archetype | Kit Family | Connected Rooms / Modules | Floors (`Z` levels) | Target Sites (Wave 2 Wiring) |
| :--- | :--- | :---: | :---: | :--- |
| `military_fortress` | `outpost_interior_military_kit` | `28` modules (`18/18` unique parts!) | `3` (`0, +4, +8 m`) | `Citadel Vanguard`, `Citadel Red-Bastion` |
| `military_garrison` | `outpost_interior_military_kit` | `12` modules | `2` (`0, +4 m`) | `Fort Halcyon`, `Fort Dust-7` |
| `mining_complex` | `outpost_interior_industrial_kit` | `15` modules (`14/14` unique parts!) | `2` (`0, +4 m` + subsurface tunnels) | `Deepvein Gorge`, `Crimson Maw` |
| `refinery_works` | `outpost_interior_industrial_kit` | `13` modules | `2` (`0, +4 m`) | `Red-Slag Smelter Works`, `Tideforge` |
| `frontier_homestead` | `outpost_interior_frontier_kit` | `8` modules | `2` (`0, +4 m` terrace) | `Lars-Ridge Homestead`, Arden rural farms |
| `frontier_waystation` | `outpost_interior_frontier_kit` | `13` modules (`12/12` unique parts!) | `2` (`0, +4 m` terrace) | `Sirocco Arch Waystation`, `Rust-Gulch Scrapper Yard`, `Krait's Alcove` |

### 3D BFS Walkability Validation Rules (`validate_outpost_interior_layout`)
Every composed outpost passes a strict automated audit before export:
1. **100% 3D BFS Reachability from Landing Pad Spawn:** Builds a 3D walk-net graph across all floor waypoints, mated doorway handshakes, interior staircases, and elevator shafts; verifies `reachable_rooms == total_rooms` (`100.0%`) and `reachable_waypoints == total_waypoints` (`100.0%`).
2. **Zero Footprint Interpenetration:** Checks every pair of placed modules sharing any vertical Z interval (`overlap_xy <= 0.05 m`).
3. **Zero Unplugged Open Interior Portals:** Every declared portal either mates to an opposite portal (`dist <= 0.05 m`), faces an explicit exterior opening (Hangar Flight Deck / Cargo Apron / Salvage Yard / Roof Terrace), or is sealed with an end-cap.
4. **Zero Helicopter `H` & Zero NaNs:** All coordinates, rotations, lights, NPC spots, and pad records are strictly validated.

---

## 5. Wave 2 Integration Plan (Arden & Kharis Outpost JSONs)

Because Track M2 strictly owns only brand-new kit, composer, doc, and preview files during Wave 1, Wave 2 wires `Tools/sites/outpost_interiors_composer.py` directly into `arden_hero_locations_builder.py`, `arden_lowtier_builder.py`, and `kharis_outposts_builder.py` via a single function call:
```python
from Tools.sites.outpost_interiors_composer import compose_outpost_interior, emit_site_v2_records
layout = compose_outpost_interior("military_fortress", origin=(0.0, 48.0, 0.0), yaw_deg=0.0)
emit_site_v2_records(site_builder, layout)
```
This seamlessly injects all Nanite interior blocks, mated 3D walk-net polylines, MetaHuman interior `FSpot` rosters, and local Lumen practical lights into any planetary outpost JSON without duplicating code.
