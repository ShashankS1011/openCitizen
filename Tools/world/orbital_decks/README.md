# Highport and Anchorage

Two orbital decks extend the original megastation kits. The approach vector and first pad stay at their V6 coordinates. The outside berth has its own passenger deck, lights and landing clearance. The passenger route goes through the same pressure shell you see from space.

## Find your way

1. Follow the blue edge of the hangar into the Galleria. Check-in faces the arrival hall. On the north side, a noodle shop and a three-stool bar face the concourse. Opposite it are the supply counter, bag scanner and ticket desks. Both Sky Club balconies have stairs behind the shops.
2. Follow Transfers through the pressure doors. Four side corridors lead to flight operations, the observation lounge, triage and the cantina. Continue straight for the bunks or turn toward the shuttle. Highport has a mess and an operations room here. Anchorage has an ore assay bench and workshop.
3. Turn right at the glass gallery. The west shuttle is one bay along. Beside it, the Sundial lounge overlooks the spire. The middle of the skyway has a two-level boarding lounge and a working inspection bay. The footpath along the windows stays open when the train is moving.
4. Either walk the length of the gallery or step up to the shuttle doors. The far landing calls the car automatically. Board when both doors have opened. The panels accept the ordinary use key to call, hold or depart. The cabin waits while you cross the threshold. Step out after docking and follow the signs through transfer control to Berth 02.

Each port has two furnished cocktail bars. The centre customer marks are `galleria_drinks` and `panorama_drinks`. The bartender's work position, the seats and the places where standing customers wait are separate. Drink service, conversation, trade and seating use the game's existing interaction system. The desk hosts keep their service positions while other residents can take breaks. The west lounge has a pair of regulars whose conversation you can join. Passenger service starts on demand. The decorative cabins around the ring and outlying refinery structures have no public walkways.

## Rim Market and freight dispatch

Look for the tea counter on the glass side of the gallery. The bartender’s end of the pass, standing customer position and passenger seats are separate. Anchorage also has a lit noodle counter in the Galleria and an assay desk by the ore workshop. Check the view through the dispatch hall glass as you leave the shuttle at Berth 02.

At the freight desk, face the time clock and press **F** with your hands free. Read the order of the three tender numbers above the clock. Go to the matching bay panel and press **F**. The tender leaves through the windowed dock. Each bay shows which one goes next. A wrong seal keeps the cargo aboard and displays the correct number. Finish the three releases to earn 35 credits. Tender flights take 18 seconds and the next manifest opens after a 24 second break.

Leaving the hall and customs foyer, boarding a ship, switching ships or losing the character cancels the active list. Any dispatched tenders return before a new list can start. The manifest rotates through all six orders independently at each station. The dispatch shift belongs to that live station visit.

## Runtime selection

The game looks for `Content/Places/orbit_highport.json` and `Content/Places/orbit_anchorage.json` and verifies each module and the moving car packages. A missing report or package keeps the earlier station available. Pass `-LegacyOrbitalDecks` for a direct comparison. The fallback files and original V3, V4 and V6 meshes remain independent of the refit.

The reports use right-handed site metres. Positive X runs from the interior pad toward the external berth. Positive Y is toward the shuttle guideway. The shared lower deck is at Z −8.64 m. `ASpaceSite::ToWorld` and `ToWorldDirection` handle the Unreal axis convention. The station gravity code in `SpaceWalkGravity.cpp` uses the station transform, including at the end of a moving ride.

| Feature | Highport | Anchorage |
| --- | ---: | ---: |
| Module instances | 828 | 889 |
| Public rooms and terminals | 21 | 21 |
| Staff and other fixed posts | 39 | 39 |
| Walking circuits | 36 | 36 |
| Customer waiting positions | 58 | 58 |
| Civilian interaction entries | 171 | 179 |
| Of which seats | 141 | 149 |
| Platform separation | 480 m | 552 m |
| Running time between stops | 28.2 s | 31.08 s |

The two verification volumes in each report cover the original 60 × 32 × 15 m hangar and the 160 × 90 × 65 m outside berth. The compiler rejects collision geometry inside the approaches, landing volumes and swept carriage and door volumes.

## Build the content

Start in the repository root with the generated `SourceAssets/generated/loc_kit` tree, including the stock orbital, room and furnishing GLBs. The compiler uses NumPy, SciPy and Pillow. It reads source triangles for the V3 lounge and drydock and V4 galleria and cuts the new entrances and stairwells in local copies. No Blender session is needed to rebuild from those archives.

```sh
python3 -m Tools.world.orbital_decks.kit
python3 Tools/unreal/import_orbital_decks.py
python3 -m Tools.world.orbital_decks.build
python3 -m unittest Tools.tests.test_orbital_decks Tools.tests.test_freight_shift Tools.tests.test_modular_geometry
```

The first command writes `orbital_decks/orbital_decks.json` and 53 visuals plus 37 collision companions under the generated kit tree. The second command validates geometry, signatures, material slots and separate glass overlays outside Unreal. Add `--materials path/to/package-list.txt` to compare the target's material inventory.

For editor import, run the project editor with `-ExecutePythonScript=/absolute/path/to/Tools/unreal/import_orbital_decks.py`. The importer uses the existing modular kit importer and PBR instances. It writes only to `/Game/Art/Modular/OrbitalDecks`. Cook with those assets, the two reports and the updated game module. Changes to layouts, staff, lights or queue coordinates need the site compiler and a content update. A geometry or material change also needs kit regeneration and editor import.

For an independent preview, pass `--out-dir` to the kit compiler and use the same directory for `--source` on the import validator and `--kit-dir` on the site compiler. The site compiler's own `--out-dir` selects the report destination.

## Validation

The build checks the full outbound and return legs of each level walk against both collision and render triangles. It measures each stair's two side lines and centre, including run-in, landing, tread heights and headroom. Furniture positions come from the game's interaction registry with the same loose-prop calibration and stand-off as runtime. Each entry must be reachable from a door or stairhead using a 36.8 cm radius. This offline test does not cover runtime animation or crowd avoidance.

The packaged 04_06 Linux run passed all 12 routes at 45–66 fps. Stage 119 recorded 4.62 seconds in the sill and a 28.36 second ride with 9 cm peak slip. The 04_08 run passed 12 of 12 at a minimum of 43.8 fps. It covered glass infill at the upper floor, a Sky Club pass desk, the maintenance panel opposite the technician and a menu clear of the cook's face. Those runs predate the new freight loop. Stage 112 pauses at the balcony for `orbit_112_balcony.png` before continuing to the desk.

The test suite rebuilds both reports when the kit is present and compares them to the shipping files. It checks both seed parities for strolling residents and opens and closes both pairs of sliding doors over the actual kit at each landing. On a checkout without generated meshes the report tests still run.

## Live checks

Use `-AutoQASuite=stations,orbital_decks,freight` on the packaged game. Enable residents for staffed checks. The standard runner takes `--suite stations,orbital_decks,freight --with-npcs`. The existing stations suite includes both exterior views and #27, the Galleria. Each walk places the character once and then uses movement input. The metrics log records the gravity field, actual up vector, foot height, head position, view direction, route completion and line of sight.

| Cases | Route |
| --- | --- |
| 111–114 | Arrivals, Sky Club stairs, Galleria drinks and clinic |
| 115–118 | Transfer hall, Sundial bar, boarding lounge stairs and drydock |
| 119 | Board, pause in the doorway through a full countdown, ride to Berth 02 and walk off |
| 120 | Transfer control to the outer landing pad |
| 121–122 | Anchorage market and ore assay bench |
| 148–149 | Tea counter and the staffed freight desk behind glass |
| 150–151 | Clock in and complete a paid release at Highport and Anchorage |

The two full dispatch tests use movement, camera and use input. The runner checks for the actual shift completion in each report. Native tests exercise all six permutations, repeated presses, interrupted visits and cooldowns.

Run `-AutoQAStage=119` for the ride alone. Its extra stills are `orbit_119_entry.png` and `orbit_119_window.png`. The action fails if the doors close on the player, the passenger drifts off the car, the deck field drops, the player falls or the end mark is missed. A run without residents verifies the route only and records that limitation in the action note.

## Serving aisles and kiosk openings

The [Saffron Market kit](../../sites/city_gen_v2/MERIDIAN_NEXT.md#saffron-steps)
also fits the Highport and Anchorage counters. The new counter leaves
the centre clear for pickup. The bartender station and both outer stools
remain interactive. The prior middle stool is absent from the mesh,
collision and seat registry. The three opaque promenade spans adjoining
the post and tea booths stop their trim at the serving opening. The
separate glazing, pressure barrier and station doors remain in place.

Run checks 113, 116, 148 and 177 with residents enabled. Use
`-OrderAt=113` or `-OrderAt=116` to test a paid handover. The source
audit checks 216 sightlines from different eye positions to the post
and tea staff at both stations. The original station reports and kit
remain usable without Saffron Market. Use `-LegacySaffron` for the
unmodified counters and windows.

## Highport mail and passenger flights

[Starling Post](../starling_post/README.md) opens a side bay at Rim Transfer when launched with `-MeridianNext -StarlingPost`. Walk through the Meridian sign for the letterpress, postmaster and Skylark. The train, the pedestrian skyway and the old route to Berth 02 remain connected. A new campaign can start at the original Hangar 01 pad with `-StartPort=Highport` when this route is available. Anchorage keeps its own terminal.
