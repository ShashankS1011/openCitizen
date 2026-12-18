# Meridian NEXT

## Launch and navigation

Launch the game with `-MeridianNext` and visit Port Meridian. This option
uses the normal world destination and a separate site report, interior
manifest and kit. Leave off the flag to visit the original city. The
runtime protects saved staff identities by using separate key ranges for
the two layouts.

Land at **01 Crown Quay**. The two roofed arcades lead to the west and east
markets. Follow the west bridge to the Parliament stairs or the east
bridge toward the tram system. Each entrance plate identifies a real door.
Walk directly into the bakery, bazaar, serviced apartments and clinic.
The coastal promenade behind the shops also connects to the landing deck.

Face a departure reader and press **F**. The four readers at the inland
edge of the Crown Quay apron serve the Capitol, Neon Market, Skyport and
Waterfront Exchange. Enter a station for more services. The central
reader in a station returns to Crown Quay. The two map boards on the
apron show the 19 stops.

The [Winter Garden](#winter-garden) is a short walk across the bridge
opposite the ferry. Enter the old conservatory to see the Seed Archive,
or turn towards the flower stalls to reach the lift and roof gardens.
For the Q1 service along the boulevard also pass `-MeridianStreetcars`.

The [Saffron Steps](#saffron-steps) start beside the ticket office at
**Neon Market**. Turn towards the exit and look for the illuminated tea
run board. Both the stairs and the street lead to working shops.

Take either stair under **BAY FERRIES** on the seaward side of the pad.
Each of the nine terminals has two local readers and a gangway into a
passenger launch. Use the illuminated line diagram in the cabin for an
express trip. The Crown Quay express goes to Customs. All other cabins
return to Crown Quay. A transfer fades to a safe floor at the destination.
For the **Tide Line**, take the short bridge from the eastern end of the
Crown Quay jetty and walk through the paired gates. The glass-roofed
launch leaves after a 6.5 second boarding countdown. Aim at the cabin
board and press **F** to leave early. If the boat is at the opposite
landing, stand near the gate to call it. You can hold the doors by
standing on the sill. Countdown boards show openings and arrivals.

The outbound trip takes 39 seconds. Walk up three flights to the clock
tower court and follow the covered bridge to East Market. Stay aboard at
the market for a 12 second stop and the 78 second scenic return around
the headland. You can walk and look around during the crossing. The
cabin windows and roof enclose the moving deck. Other passing boats,
trains and air taxis form ambient traffic.

The Tide Line depends on the [Public Places kit](public_places/README.md).
Without it, the nine local terminals and their moored express launches
remain available.

From Crown Quay, take the local ferry to **Spice Pier**. The blue and
brass arch on the far side of the pier leads to the capital berths. See
[Capital Quay](#capital-quay) for the lift, gallery and express readers.

You can stop and join conversations at the Capitol walk, pastry arcade,
salt overlook, fish market and Crown pier. The first 141 fixed residents
keep their identities. Eight new neighbours in the site report and the
optional terminal staff use a separate range. Existing Atlas Walk hosts
and walking residents keep their save IDs with either layer installed.

## Generate the data and kit

From the repository root use Python 3 with NumPy, SciPy and Pillow.

```sh
python3 Tools/sites/city_gen_v2/meridian_next_builder.py
python3 Tools/sites/city_gen_v2/build_meridian_next_chunks.py
python3 -m Tools.sites.city_gen_v2.public_places.kit
python3 -m unittest Tools.tests.test_meridian_next_runtime Tools.tests.test_meridian_next_harbour Tools.tests.test_meridian_next_citygen Tools.tests.test_crescent_bay
```

The first command emits four matching files.

- `Content/Places/meridian_next_v2.json`
- `Content/Places/CityInteriors/meridian_next_v2_interior_manifest_v2.json`
- `Content/Data/World/meridian_next_geometry.json`
- `Content/Data/World/meridian_next_interiors_envelope.json`

The second command builds 33 ground tiles and 13 instanced models, each
with a visual GLB and a simplified collision GLB. Both commands run on
CPU. The generated GLBs and kit manifest live under
`SourceAssets/generated/loc_kit/meridian_next_chunks_kit/`. This directory
is excluded from version control. Send the complete directory to the
editor worker, or regenerate it there from the same geometry file and
source revision.

To stage an experiment use `--site-out` and `--geom-out` on the builder and
`--spec` and `--out-dir` on the compiler. Keep the site file named
`meridian_next_v2.json` so the corresponding sidecar name stays stable.

Run the project's existing Unreal editor import with
`Tools/unreal/import_modular_kits.py`, restricting the selection to this kit.
These environment variables are read by the importer.

```sh
export SPACEGAME_KITS=meridian_next_chunks_kit
export SPACEGAME_SKIP_SHIPS=1
export SPACEGAME_FORCE=1
```

Use a Vulkan-capable editor for material and Nanite builds. Check for all
46 visible and 46 collision packages in
`/Game/Art/Modular/meridian_next_ground_kit` before cooking and staging the
new data. A fresh cook is required after changing a mesh. The runtime
also relies on the existing Meridian, civic transit, micro and furnished
city kits. Import the Tide Line separately with
`Tools/unreal/import_public_places.py`. See the kit notes for the cook
and boarding tests.

## Verification and coverage

The site report's `playability` object contains the current counts. A
certified walk-in has a continuous route from the pavement into a
connected floor in its source mesh. The smaller furnished subset has
counters, seating and service points. New high-rise crowns and upper
market additions form exterior architecture. They do not imply a
walkable interior in every storey.

The tests read back actual GLB triangles, sample routes and landing
clearances, check timetable interpolation and verify each counter and
departure. For an independent furnished-room measurement, keep the
original city kit GLBs locally. Rebuild the room survey after changing
those source assets.

```sh
python3 -m Tools.sites.city_gen_v2.walkin_survey
```

The runtime uses site metres. The compiler transforms GLB axes, and
`ASpaceSite` performs site-to-world conversion. The ferry routes sample
the ocean on Arden's curved surface. `coastal_service.py` holds the
planet radius and sea offset used when calculating each stair flight.
Update the recipe and its tests if the world radius or coastal datum
changes.

Useful player markers for visual review are `scifi_grand_promenade`,
`quay_patisserie`, `next_customs`, `next_bazaar`, `next_cafe`, `medbay`,
`capitol_stairs`, `next_pier`, `next_launch` and `next_salon`.
For transfer checks use `next_ticket_gate`, `next_return_gate`,
`next_ferry` and `next_express`. In the packaged test, captures 62, 63,
94 and 95 exercised the four readers with residents enabled. All four
arrived within 90 cm of the destination. Fare machines are reserved for
boarding, and a directly aimed terminal takes priority over the proximity
prompt of a passenger beside it.

Use `-AutoQA -MeridianNext -AutoQASuite=tide_line` for the scenic launch.
The two crossing tests require actual arrival, a walk off the boat
and a stable deck-relative view. The report also records measured
heading, slip, jump height and gate dwell. The expected full turn on
the way back is 360 degrees.

## Concord and Atlas Walk

Arriving at Capitol station, take the stairs down between Tide Editions
and City Guide. Continue straight up the three broad flights across the
road to the public gallery. The wall chart depicts Helion and its planets.
Turn left along the terrace for a drink at Sundial. Two map cases show the
local reader destinations. The apartment lobby at Crown Quay also gains
solar screens, a shadow-casting layer within the old shell and a marquetry
panel along the stair.

This layer appends instances to the measured NEXT city at load time.
The existing residents, waypoints and addresses keep their IDs. The
sidecar adds 34 instances, 21 two-point passages, seven resident anchors
and 22 light sources. The counter uses the same model, register, three
stools and staff placement as the orbital Sundial. The timetable kiosk
and street furniture retain their original smart-object definitions.

### Build and verify Concord

Prepare the NEXT source kit and the orbital deck kit first. Then run the
following commands at the project root.

```sh
python3 -m Tools.sites.city_gen_v2.concord.kit
python3 -m Tools.sites.city_gen_v2.concord.build
python3 Tools/unreal/import_concord.py
python3 -m unittest Tools.tests.test_concord Tools.tests.test_modular_geometry
```

The import script verifies the manifest and hashes outside Unreal. In the
editor use `-ExecutePythonScript=<project>/Tools/unreal/import_concord.py`.
For one editor pass over OrbitalDecks, WallWalk and Concord, use
`import_arcades.py` instead, after preparing all three directories.
The editor skips current packages.

Stage `Content/Places/meridian_next_concord_v1.json` with
`meridian_next_v2.json`. Cook `/Game/Art/Modular/Concord` and retain
the `mkhs_upscale_cocktail_bar_4m` pair in
`/Game/Art/Modular/OrbitalDecks`. Missing modules or a mismatch in
the base station, hotel or Capitol placement preserve the prior streets.
Use `-LegacyConcord` for a direct comparison.

The local survey checks both collision and rendered triangles. It follows
the gate, news desk, north steps, bridge and upper gallery across 18,810
route samples. The maximum step is 18 cm. The four lanes have at least
5.27 m clear beneath the crossing. Twenty seating, counter and information
slots have a checked approach. The 1,416 stationary checks include the
staff, customer and viewpoint footprints.

Run `-AutoQA -MeridianNext -AutoQASuite=concord` with residents enabled.
Case 140 starts at the tram arrival, pauses at the bookseller and crosses
the bridge. Case 141 walks from the landing past the orrery to the bar,
checks that the correct host has focus and opens the real order menu.
Add `-OrderAt=141` to buy a dockside roast and measure the handoff. The
extra captures start with `atlas_140_` and `atlas_141_`. Inspect the
`CONCORD` and `SERVICE` log entries alongside the final frames.

The packaged 04_08 build completed both routes including the news
counter, the crossing, the Sundial host and the drink handoff. The next
layout moves the tree clear of the orrery on approach and adds a light
at each staffed counter. Both sides of the map kiosk stay accessible.

## Capital Quay

At Spice Pier walk up the nine shallow treads under **Capital Quay**.
The original ferry and the stair from pad 04 meet here. Continue across
the bridge to the harbour office. The dock master can open the job board.
The public stairs lead to departures. The three-stop **Lantern Express**
at the back of the hall also reaches the observation bar.

1. Face the landing doors and use **F** to summon the lift if needed.
   Step inside when both sets of doors are open. **F** cycles through
   Spice Pier, Capital berths and Lantern Room. The final ride returns
   directly to the pier.
2. At departures, turn left for the covered gallery. Follow the signs
   for Aster, Beacon, Coral, Dawn and Ember. The gallery spans 588 metres
   and the five piers have different names, colours and numbers. The
   sheltered footway stays open end to end.
3. For a shorter walk, face one of the five express readers on the side
   wall of departures. Press **F** for a direct transfer. At the gate,
   the hangar display is beside the boarding desk. The opposite reader
   returns to departures.
4. For refreshments, take the lift to the **Lantern Room**. The counter
   under the brass orrery has three seats and a standing customer space.

The optional layer adds five 192 × 96 m pads with 250 m vertical
clearance. The 12 existing pads keep their order and coordinates. Each
new pad uses the regular capital-berth checks in `SpaceServices`. The
compiler also tests a clear approach from 203 m seaward of the centre.
A scan of the terrain grid below every apron checks the original seabed.
The mooring hardware and hangar panels sit outside the landing volume.
Tugs, the ferry circuit and other galleries keep their original courses.

The layer adds 416 instances, 98 open walking links, 101 lights, 21
resident positions, eight player marks and ten ticket readers. Two
gatherings overlook the Beacon and Ember gates. The old ferry loop keeps
its stop and stair. Only its shared lower corner moves to clear the new
balustrade, in both directions. A stale turn, moved platform, absent kit
or invalid lift keeps the base layout. `-LegacyCapitalQuay` disables this
one expansion. It is independent of `-LegacyConcord`.

### Build and verify Capital Quay

Start with the NEXT and Orbital Decks source kits installed. The fitted
bar and its collision companion come from Orbital Decks.

```sh
python3 -m Tools.sites.city_gen_v2.capital.kit
python3 Tools/unreal/import_capital_quay.py
python3 -m Tools.sites.city_gen_v2.capital.build
python3 -m unittest Tools.tests.test_capital_quay
```

The compiler reads `meridian_next_v2.json` and produces
`Content/Places/meridian_next_capital_quay_v1.json`. Run
`Tools/unreal/import_capital_quay.py` in the editor and cook
`/Game/Art/Modular/CapitalQuay`. The kit contains 21 visual modules
including three pure window overlays, and 13 collision companions.
Pass `--materials path/to/materials.txt` to the standalone validator to
verify the target's material inventory before launching the editor.

Geometry checks cover 99,042 positions on the rendered and collision
meshes. The largest measured step is 17.55 cm, with at least 2.23 m of
sampled headroom. The collision audit checks approaches to 143 activity
and staff positions including 111 seat entries. The moving car has an
independent full-height shaft sweep.

Run `-AutoQA -MeridianNext -AutoQASuite=capital_quay` with residents
enabled. The regular runner accepts `--suite capital_quay --with-npcs`
and the extra launch flag `-MeridianNext`. The journey stills start with
`quay_`. The six `CAPITAL` results include walked distance, ending
position, view alignment and floor error.

| Case | Route and required result |
| --- | --- |
| 156 | Ferry mark to the visible, reachable dock master |
| 157 | Lift from pier to departures and the glass gallery |
| 158 | Lift to the Lantern Room and its bartender |
| 159 | Full descent from the top floor, then out onto the bridge |
| 160 | Express to Ember 05 and walk to the apron |
| 161 | Ember hangar screen, return express and public stair descent |

The lift checks all six phases, the cabin and shaft seals, floor slip,
lateral drift and the actual stop change. The express cases require
the correct reader and arrival point. Walking totals exclude the
transfer distance.


The first populated 04_09 run cleared all six routes at 42.5–48.4 fps
on the Linux test machine. This run predates the expanded luggage hall
and apron. Keep #157 and #160 in the regression pass when fitting the
extra traders, planters and cargo vehicles below.

## Saffron Steps

Take a train to Neon Market from Crown Quay or the Capitol. Visit the
ticket clerk, walk down the station stairs and turn towards the market.
The lantern shop, iron and silk stall and repair bench line the lower
walk. On the main steps, the first landing leads into a tea room and
the second into a record shop. Stay on the steps for the covered tram
bridge. Descend into the upper street for a drink or supper. The Night
Express at the far end runs back to Crown Quay and the Capitol.

For a timed trip, finish any drink you are carrying. At the station exit
face **TEA RUN** and press **F**. Climb the 55 steps, cross the bridge,
descend 17 steps and head for the mat in front of **Saffron Kitchen**.
Crossing the mat stops the clocks. Finish within 40 seconds and press
**F** at the finish plaque to claim a spice tea. You can look around
before collecting. The bartender serves at the adjacent pickup ledge.

The run measures unpaused elapsed time. Two gates check your progress up
the steps and across the high walk. Press **F** at the start during a
run to cancel. You can try again after the timer expires. Leaving the
district, boarding transport, changing ships, dying or relocating resets
the run. The offer and result last only for this visit. One finish earns
one drink and leaves the player's credits unchanged.

### Installation

Generate the NEXT site, Atlas Walk, Orbital Decks and Capital Quay first
for the combined geometry checks. From the project root run

```sh
python3 -m Tools.sites.city_gen_v2.saffron.kit
python3 Tools/unreal/import_saffron_market.py
python3 -m Tools.sites.city_gen_v2.saffron.build
python3 -m unittest Tools.tests.test_saffron_market Tools.tests.test_saffron_clock
```

The standalone import command validates the source kit. Run that same
script in the Unreal editor to import
`SourceAssets/generated/loc_kit/saffron_market`. Cook the 31 visual
meshes and 29 collision meshes under `/Game/Art/Modular/SaffronMarket`.
Stage `Content/Places/meridian_next_saffron_v1.json` next to the regular
NEXT report. The layer is optional. Use `-LegacySaffron` to compare
with the original stops, counters and orbital shop windows.

The layer moves the existing Crown Quay baker and fits a counter at the
clinic's existing post. The baker and medic retain their original names
and save slots. It adds 23 residents, 78 instances, 96 walking links,
46 lights and two express readers. When the Capital Quay terminal is
present it adds another 13 residents, 100 instances, 55 links and nine
lights there. The staff save IDs of the two additions occupy 6000–6035.
The 17 shopping routes alternate pauses facing displays with continuous
turns at corners. A conversation can interrupt a trip.

The source geometry check covers 65,206 samples over 155 walking legs
and standing areas in the market. It found a maximum step of 22 cm and
at least 2.11 m of headroom. Each shelf was checked along the cup's
travel. A separate audit walks from the queue to the actual pickup
position at all eleven drink counters across the city and both stations.
The combined Capital Quay audit checks 110 seat entries, 34 residents,
the lift and the original landing corridors. The new shopping routes
add 13,314 samples outside the old circuit.

### Playable checks

Run the game with `-AutoQA -AutoQASuite=saffron -MeridianNext` and
`-AutoQA -AutoQASuite=arcade -MeridianNext` with residents enabled.
The runner accepts `--suite saffron,arcade --with-npcs --extra-arg=-MeridianNext`.
The staffed journeys check the actual role at the post, open dialogue
with **F** and select a reply or a service. For a paid counter handover
use `-OrderAt=162` or `-OrderAt=168`. Stage 166 checks the timed reward
including cup contact, receipt and unchanged balance.

| Case | Route and required result |
| --- | --- |
| 162 | Enter the Crown Quay bakery and speak to the baker |
| 163 | Reach the triage desk and request a free vitals check |
| 164 | Find the Capitol ticket clerk and hear the Coast Line story |
| 165 | Use the train and locate the start card at Neon Market |
| 166 | Complete the timed run and receive a spice tea |
| 167 | Visit the balcony tea room, descend and meet the lantern maker |
| 168 | Walk from the bridge to the cook at Saffron Kitchen |
| 169 | Leave by Night Express and reach Crown Quay |
| 174 | Climb to the record shop and speak with the owner |
| 175 | Find the left luggage desk in the Capital Quay concourse |
| 176 | Walk the lower arcade, see four people and observe actual walking |
| 177 | Approach and speak to the Anchorage post clerk |

Extra stills start with `saffron_`. The main measurements include
distance travelled on foot, placement error, floor deviation, visited
marks and service outcomes. The movement check counts actual changes in
a visible person's position. It ignores people hidden behind walls.

The 04_11 packaged run reached 16 of 23 marks on case 166 before the
40 second clock expired. A pedestrian returning to work stopped in
front of the runner. The next test approaches the bridge on its right
timber strip. When two people meet head on in this market, a walking
resident can step aside using the usual floor and obstacle checks.
The change leaves the gates, time limit, handover and reward intact.

## Winter Garden

The Winter Garden faces Crown Quay across the boulevard. Follow the
bridge to the white crosswalk in front of the botanical tower. The
steps lead to the Seed Archive. Take the other entrance by the flower
stalls for **Stems and Seeds**. Two flights of stairs or the Garden Lift
lead to **Canopy Hall** and the Graft Room. On the top floor, walk past
the garden pool and brass globe to the sea balcony, or order a drink at
**Sundial Tea**. Four counters have local stories and follow-up replies.

Six waterfront towers now have individual silhouettes. A moved street
lamp clears the entrance to the archive. The surveyed terrace paths,
lift and staff belong to one optional file,
`Content/Places/meridian_next_winter_garden_v1.json`.
Use `-LegacyWinterGarden` to restore the prior facades, entrance and
street for comparison. Omit `-MeridianStreetcars` to keep the gardens
and disable Q1 independently.

### Boarding Q1

With `-MeridianNext -MeridianStreetcars`, wait at a shelter. The
one-way line serves Crown Quay, East Arcade, Winter Garden and
Parliament. Enter through the centre doors after the step extends.
Stand in the aisle or look at a seat and press **F**. Look around while
the car turns. Press **F** again to stand. If the aisle is occupied,
wait for room. At the destination, walk through the doors and over the
step onto the curb. No ticket or destination menu is required.

The three cars run on the road's measured 357.85 m loop. They stop
for people in their path and queue behind delayed cars. The doors
wait for people crossing the threshold. When a player is aboard, a
blocked landing also holds the car. Eight nearby residents move
between waiting positions. Three drivers travel with their cabs.
The carriage, eight seat anchors, aisle exits, steering and wheel
rotation all use the same local frame. Riders release claims on
relocation, death, departure or loss of the site. Far from the
boulevard the traffic controller sleeps.

### Build and verify

Run from the repository root with the main NEXT and Saffron assets in
place. When available, pass `--materials Saved/Review/pbr-materials.txt`
to the importer to check against the cooked PBR inventory.

```sh
python3 -m Tools.sites.city_gen_v2.winter_garden.build
python3 Tools/unreal/import_winter_garden.py
python3 -m unittest Tools.tests.test_winter_garden Tools.tests.test_street_motion Tools.tests.test_capital_arrival Tools.tests.test_modular_geometry
```

Use the editor switch
`-ExecutePythonScript=<project>/Tools/unreal/import_winter_garden.py`
with `SourceAssets/generated/loc_kit/winter_garden` available.
Cook `/Game/Art/Modular/WinterGarden` and retain
`/Game/Art/Modular/SaffronMarket/SM_sm01_counter` and its collision
companion. The kit has 33 visual modules including five glass overlays
and 23 collision companions. The loader checks the surveyed tower,
lots, lamp, package dependencies and post identifiers before changing
the site. The garden reserves its own staff keys from 7000 onward.

The generator checks collision and rendered geometry separately.
Each pass follows 176 links including entrances and resident positions,
checks 12 eye-level sightlines, sweeps the lift, and probes the doors
and aisles at all four shelters. The largest measured step on the
walking paths is 19.32 cm. Each road pass tests 672 body positions and
2,688 wheel contacts. The largest wheel deviation is 3.45 cm.
The standalone C++ tests run the actual motion controller for complete
circuits, late boarding, obstructed departures and a 90-second hold.

Use populated gameplay for the following suites.

| Suite | Case | Check |
| --- | --- | --- |
| `winter_garden` | 178 | Walk the waterfront bridge, cross the road and speak to the archivist |
| `winter_garden` | 179 | Enter the flower market and speak to the florist |
| `winter_garden` | 180 | Climb both flights and visit the Graft Room |
| `winter_garden` | 181 | Call the lift, ride 48.28 m and ask for the story at Sundial Tea |
| `winter_garden` | 182 | Walk the glasshouse, pool and sea balcony, then descend 55.641 m |
| `streetcars` | 183 | Stand ahead of a car, observe the stop and step aside for its departure |
| `streetcars` | 184 | Block the threshold for over eight seconds, walk in motion and step off |
| `streetcars` | 185 | Use a seat, ride all four stops, stand in the aisle and disembark |

Run `-AutoQA -MeridianNext -AutoQASuite=winter_garden` for the buildings
and `-AutoQA -MeridianNext -MeridianStreetcars -AutoQASuite=streetcars`
for the road. Additional screenshots use `garden_` and `q1_`.
The streetcar probes report controller and driver positions, door hold,
camera drift, feet relative to the deck, turn angle and seat release.

### Field checks from 04_11

Cases 178, 179 and 180 reached the archive, market and Graft Room with
the correct workers in view. Case 183 braked with a pedestrian ahead.
The first run also exposed four problems to keep on the retest list.

- Cases 181 and 182 reached the lift but a centre click missed the narrow
  active strip. The dedicated landing panel now summons a free cab from
  its whole face. It reports a moving or waiting cab directly. The
  multi-stop controls inside the lift retain their individual buttons.
- Case 184 travelled 128.29 m and held the door for 8.4 seconds. Its
  aisle test marked a foot on the extended boarding step unsafe before
  the player had returned to the cabin. The crossing now has separate
  step and aisle checks. A moving car, unsealed deck or falling rider can
  still fail the run.
- Case 185 waited at the second stop for a car that never arrived.
  A stopped car now asks a pedestrian in its path to step onto the
  nearest clear shoulder. A blocked shoulder keeps the car stopped.
  Inspect the `[streetcars]` lines for any remaining blockage.
- The low archive and flower market looked dark in rain. Eleven existing
  lamps now put more light on the aisles and merchandise. The other
  13 lights retain their original settings. The source check measures
  the contribution from these fixtures. Recheck the rendered result
  under cloud, especially the two workers and the seed trays.

The populated 04_12 retest passed all five Winter Garden and three Q1 routes. The full circuit covered 357.85 m, called at four stops and held the player to 0.1 cm of the seat at 36.8 fps. Case 183 averaged 30.2 fps with a 70 ms 99th percentile. Case 184 averaged 35.0 fps with a 55.3 ms 99th percentile. Review both again for frame pacing when changing the road or residents.

## Starling Post

[The Skylark guide](../../world/starling_post/README.md) covers a walk-on passenger service from the Lantern Room to Highport. The flight is optional and free. Use `-MeridianNext -StarlingPost` with the Orbital Decks, Capital Quay and Starling kits. A new game can also start beside the ship at Highport with `-StartPort=Highport`. Cases 208–215 cover boarding, the crossing, free return, transfer signage, the letterpress, the paper loft and the first flight cover.

## Tern House

See [the guest house guide](GUESTHOUSE.md) for the room keys, luggage,
four sitting room studies, photo lab, roof terrace and cases 200–207.
The 17 existing hotel entrances stay on the same street plots. This
layer is independent of Q1 and can be disabled with `-LegacyTernHouse`.

## New campaign starts

Pass `-StartPort=Meridian -MeridianNext` for Crown Quay, or
`-StartPort=MosKarris` for the central basin on Kharis. A loaded
campaign uses the saved berth. To test launch placement itself pass
`-AutoQA -AutoQASuite=arrival` alongside the port choice. Stage 170
keeps the actual starting positions of both player and ship.

The basin's 44 m landing volume extends beyond its 25.92 m metal deck.
The boarding strip faces the ship from the bazaar side, four centimetres
below the pad. The placement checks five support points, headroom, lines
of sight to the hull and ramp, and a walk around the ramp's raised edge.
Stage 170 also checks that the ramp lowered, the player faces the ship,
the feet are within 12 cm of deck height and the horizontal distance is
14–23 m. The offline test includes the visible corner walls and the
Wyvern refit's overhanging wing tips.

## Indoor lighting and performance comparisons

Meridian, Meridian NEXT and Mos Karran use the same distance rule on
generic streamed room fixtures. Original brightness, source dimensions,
attenuation radii and shadow settings remain unchanged. Each light can
reach its room's farthest corner before the distance fade begins, with
a further 2.75 m margin up to the original draw limit. Unshadowed lamps
also retain their full spill radius. The generic lamps no longer light
volumetric fog or translucent surfaces. This change does not affect the
exterior lamp list.

To compare, capture the same stages with and without `-LongRoomLights`.
AutoQA prints `[room-lights]` once when buildings enter the streamed set.
Use `-RoomLightStats` to see this outside AutoQA. The statistics report
registration and distance eligibility at the streaming position. The
renderer still applies its own frustum, screen size and shadow tests.

```sh
python3 -m unittest Tools.tests.test_room_lights
```

The native test checks both standard quality scales and the room ranges
at the two 04_11 interior viewpoints. In the Mos cantina at #17 the three
buildings have 49 lamps, 18 casting shadows. The eye-level estimate within
range is 22 lamps with 10 shadow casters. In the original Meridian tower at
#13 the corresponding estimates are 12 and 4 out of 18 and 6. Measurements
at the feet can differ slightly. The comparison requires a packaged run
to assess the actual rendering cost.

