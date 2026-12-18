# Meridian NEXT arcades

The arcades open automatically in Meridian NEXT. Run with `-MeridianNext -StarlingPost` for the complete wayfinding tour. Use `-LegacyMeridianArcades` to compare the previous gallerias. The overlay requires Tern House. Keep the original Meridian manifests intact.

## Playing the route

1. From the Starling Post arrivals hall follow Lantern Express to the elevator. Call it from outside, enter and use the cab control for Spice Pier. Walk the old pier and take the ferry reader to Crown Quay.
2. Follow the Tern House signs over the stairs and turn at the corner to find reception. The Arcade Express reader beside this branch goes to Uptown East. The existing reader at the arrival end goes back to Crown Quay. Both transfers use the city's instant transit service.
3. At the tall clock, Tempo is on the left and Selvedge on the right. Speak to the attendant, ask for a parcel and collect it from the short end of the counter. Payment happens only at pickup. Ask for a return or walk away to release it.
4. Take the time check from the watchmaker or begin at the regulator above the shop. Wind it, stop the needle between the blue marks, then send the miniature car over the bridge on the highest floor. Take the stamped slip to the **Uptown** Tern House desk. Either the clerk or the public bell can accept it. The other branches give directions.
5. The stamp grants a 15% discount across all six retailers. A current guest has 10% off until then. The better rate applies once. At the East Sorting Office opposite Tempo, stamped customers can deposit items in the same luggage store used by the Uptown room. Items can be collected here or at the Uptown desk, including after checkout. Other Tern House branches keep their own bags.
6. The first-floor press cases are free. Look at the object next to the press to identify the matching die. Try again freely. Browse a missing print to mark the nearest workshop. Six different impressions reveal a seventh picture. The finished pages include notes from the makers.

The optional `arcade_card` save entry holds the errand stage, six shop receipt flags and six print flags. An older save starts without any of these. A temporary order, a pin, a menu callback and a moving demonstration do not grant durable possession. Loading a save invalidates old offers and pages. Leaving the shop or changing ships clears pending sales. Guest storage remains in the guest ledger.

## Scope and authorship

The source city has 320 galleries with the same 28 m frontage. The overlay replaces 96 at their original transforms and preserves the original building and resident indices. It selects five facade styles and nine pairs of shops across twelve precincts. Two ground-floor shops flank a public stair. The two first-floor wings and a top bridge share the stair. Seats, tills, the press cases, lights, clock, pendulum and tabletop railway are part of the visit. The 14 room records per address include open landings and circulation space.

| Workshop | Counter stock | Plate |
| --- | --- | --- |
| Tempo | Scanner | Tide Table |
| Selvedge | Flight jacket | Every Flight |
| Clement | Ration | Night Bakers |
| Orchid | Medkit | Growing Light |
| Lucent | Shard | Forked Sky |
| Trundle | Spare parts | Last Call |

`flights.py` retains the original rail, glass and tread assemblies. The new floors leave openings for the stair runs. Street signs and the five pilot fronts use the same district names found on the transit network. The overlay adds 12 authored posts. The two attendants per branch use the existing streamed resident budget. There are 192 service positions and 384 lounge chairs. Density in play depends on streaming, the local activity budget and an NPC's persistent state.

## Build and check

Run from the repository root. Geometry requires the original source kits, the related public place overlays and Python with NumPy. The following regenerates both the art and the additional places file.

```sh
python3 -m Tools.sites.city_gen_v2.arcades.build
python3 -m Tools.sites.city_gen_v2.arcades.checkpoints
python3 Tools/unreal/import_meridian_arcades.py --materials Saved/Review/pbr-materials.txt
python3 -m unittest Tools.tests.test_arcade_card Tools.tests.test_arcade_prints Tools.tests.test_meridian_arcades
```

The material inventory argument is optional when validating offline. The tests also use a C++20 compiler for the actual order, save, print and route code. The print layout test estimates type widths as in the fallback canvas. Check the final rasterization in game.

- `build --existing` reuses the exported kit. Use `--layer` to write a separate candidate for inspection.
- `--retrace` regenerates the 95 terrace connections to a separate `arcade_connections.json` beside the specified output for review. The 96th connection belongs to the tour. Review the proposed routes before updating `connections.json` and regenerating the checkpoints.
- Published art lives under `SourceAssets/generated/loc_kit/meridian_arcades/`. Stage all GLBs, `meridian_arcades_manifest.json`, the existing `Tools/unreal/import_orbital_decks.py` helper and the new importer. Run `Tools/unreal/import_meridian_arcades.py` with the project's Unreal Python commandlet before cooking. The target is `/Game/Art/Modular/MeridianArcades` with 44 visible modules, including 8 glass overlays, and 20 collision companions.
- Stage `Content/Places/meridian_next_arcades_v1.json` alongside NEXT and its existing sidecars. A missing or stale base interior digest, an absent Tern House, changed host footprints, incompatible transfer readers or missing meshes prevent activation. Look for `[arcade] 96 sites, 192 shops, 12 residents, 1800 passages` followed by `[arcade] fitted 96 walk-ins, 192 working tills`.
- The geometry audit samples 153,690 interior floor positions, 55,494 on the public tour and 230,676 on the other terrace approaches. Largest measured steps were 20.4 cm, 24.37 cm and 27.01 cm respectively. Tests also check the 106 service poses, both sides of 19 signs, and three lanes along the C++ automation walks with the real cab floor placed at each stop. These are static measurements. The game run checks collisions with moving residents and calls the elevator.

## In-game QA

Use a fresh profile with the usual starting pack and credits, NPCs enabled and all three flags above. Run the stages in order in one game process to exercise the accumulated receipts, stamp and album. Each stage starts at a known position and uses gameplay movement, focus and menu controls for the rest of its route. Sheets do not substitute for the action result in the metrics.

| Sheet | Stages | Coverage |
| --- | --- | --- |
| 57 `arcade_tour` | 256–259 | Arrivals, a 15.84 m lift descent, ferry, Crown desk, express and shop entrance |
| 58 `uptown_arcade` | 260–263 | Return, purchase, walkout, first impression and chair |
| 59 `house_time` | 264–267 | Both model directions, practice, time check, luggage, discount and express home |
| 60 `arcade_districts` | 268–271 | Neon, Central, Atlas and Summit workshops, presses and directional markers |

Stage 266 expects a visitor without earlier time-check progress. Run 267 immediately after 266 to test the physical bag handoff. The check requires one spare parts package to put into storage and recover. On an unstamped profile 267 checks collection-only access. Stages 263, 265, 268 and 269 together exercise all six prints and the panorama. Running a single stage in isolation exercises only its own set. With `-NoNpcs`, sales and spoken exchanges are intentionally skipped. The desk, presses and time check remain accessible.

