# Mos Karran Medina

The city on Kharis is named **Mos Karran** in the game. The existing site is
`Content/Places/mos_karran_v2.json`. Its internal version is
`mos_karran_v4`.

## What loads

An ordinary visit uses the Medina overlay when both files are present in
`Content/Places/CityInteriors`.

- `mos_karran_medina_v1_approaches.json` supplies height samples, measured wall
  and furnishing adjustments, walking routes, staff and player markers.
  It also supplies the paired market decks, 6 treaded stairs, 308 changes
  to roof panels and 1,077 additional instances. The handrail is the
  existing `/Game/Art/Modular/MicroKit/SM_mk_safety_rail_4m` asset.
- `mos_karran_medina_v1_interior_manifest_v2.json` supplies rooms, doors,
  furniture, interaction points and the retained elevator stops.

The paired files depend on the V4 seed, instance count, part identities and
original positions. A failed placement check keeps the V4 streets and rooms.
Use `-MosLegacyInteriors` for an explicit comparison. Both the planet terrain
reader and the site builder apply the same validated changes before the
first walk-in is streamed.

## Places to visit

Start at `medina_tea_room_entry` and walk into the tea room. Compare its
counter, seating and service with `medina_spice_shop` and
`medina_repair_workshop`. The home, hostel lobby, noodle bar, bookshop and
clinic have dedicated arrangements. Use `medina_domed_tea_house_entry` for a
public hall and `medina_upper_landing` for a loft. Read the actual names and
positions from `player_spots` in the approaches file.

In the Old Medina, climb from `medina_high_stair` to `medina_high_street`.
Turn left at the upper market to see the tea room at `medina_high_shop`.
Walk along the balcony to `medina_high_bridge` to cross to the south side.
Two crossings connect the parallel 132 m streets. The ring between them is
one of the 14 routes selected for pairs of pedestrians.

At **Wellhouse 07** by the cistern square, enter at site metres
(−214.746, 209.430, 14.338). The street steps lead
into the four-storey reservoir building. Turn right for the lift. Press
**F** inside to advance a floor. The office, living quarters and upper
waterworks each have a second room beyond the partition. A further ride
from the cistern returns to street level. Call the lift from a landing
when it is on another floor.

The [Public Places kit](public_places/README.md) supplies this refit,
compact salvage cars, regional cart signs and illuminated checkout
keyboards. A further 3,481 fittings in 1,091 houses and shops include
maps, tea shelves, dry goods, pipe fittings, hostel keys, medicine and
woven hangings. The mounting solver finds solid walls, clears doorways
and rejects conflicts with high furniture or recorded standing positions.
If the kit is unavailable the original tower remains on its plot.

The overlay maps 1,067 ground-floor homes and businesses, 24 upper shops,
187 original public venues including 47 lofts, and 30 retained elevator
buildings. The route solver confirms 1,230 street connections. The upper
shops have separate routes from their doorways to the gallery. A shell can
contain a usable room without a certified route from the street, so these
are separate counts. The 8,035 smart-object positions describe possible
actions throughout the city. Residents are instantiated near the player.
The first 112 town staff slots keep their original identities. Another six
serve on the Grand Bazaar and two work upstairs.

Run `-AutoQA -AutoQASuite=medina` to exercise the street entrances and
tavern loft in captures 74 through 84. Use `-AutoQA -AutoQASuite=medina_high`
for the stairs, upper market, bridge crossing and tea room in captures 98
through 101. The player walks via ordinary input after initial placement.
Look for `MEDINA` in the log to see the live building, actual path progress,
distance from the destination, height error and largest drop. If an upper
walk stalls, a capsule sweep along the unfinished leg identifies any
blocking component without changing the walker or the result.

An early run found a bookshop cushion 3 cm from the entry mark. The solver
now reserves a clear vestibule for standing up and trading in all 1,091
homes and shops. This refitted 243 interiors and cleared 261 places where
a customer could occupy the opening. In the packaged 04_06 run, case 79
walked 2.81 m and stopped within 6 cm of the mark. Case 98 completed all
three approach legs, climbed 3.78 m and stopped within 12 cm. Case 100
crossed the 10.38 m bridge, though at 28.9 fps it missed the frame budget.

For the refitted wellhouse and hostel, use
`-AutoQA -AutoQASuite=medina_service` with residents enabled. Test 133
walks from the square into the car and visits all four stops. Test 134
approaches the desk at Caravan Rooms and samples both index fingers
during checkout. Test 135 rides from the upper cistern to the square.
These checks require door closure in motion, cabin and landing photos,
feet on the moving floor, confirmed arrival, and a completed walk away.
All three passed the 04_07 route checks. The 10.80 m ascent and descent
both kept cabin slip at or below 2 cm. The check-in passed with 147 cm
between the player's head and the keys. All three scenes ran below the
45 fps target, at 33.4–44.5 fps.

## People in the market

Five pairs of stationary neighbours have room to face each other and the
street at the teahouse lamps, booksellers, oasis cistern, salvage row and
sensor shop. Pause by the speakers and look at one of them to join their
conversation. The ten neighbours follow the 120 original fixed posts in
the Medina report. The runtime keeps existing resident and walker IDs.

The tea host and the stall vendor stand behind their own working edges.
Manual doors and landing switches now check where the player is looking.
Inside the cab, **F** still advances one stop at a time. When standing
next to a closed lift, face its call plate or the doors to summon it.

## Wall Walk

With the optional Wall Walk kit, each of the 25 perimeter domes has a
front room, an upstairs flat and a roof terrace. The ground floors mix
spice merchants, lodgings, coppersmiths, survey shops, weavers and dining.
The 25 buildings retain their address and lift index. The new rooms
hold 445 furnishings and 255 usable slots. A low stone apron connects
each doorway to the existing street. Fitting the routes required moving
17 small objects. An offline sweep sampled 31,250 points against the
paving, terrain, treads and the GLBs. The largest step was 20.1 cm and
sampled overhead clearance was at least 2.4 m.

Generate after the Medina and Public Places, with source meshes present.

```sh
python3 -m Tools.sites.city_gen_v2.wall_walk.kit
python3 -m Tools.sites.city_gen_v2.wall_walk.build
python3 Tools/unreal/import_wall_walk.py
python3 -m unittest Tools.tests.test_wall_walk Tools.tests.test_modular_geometry
```

Import `Tools/unreal/import_wall_walk.py` with the Unreal Editor's
`-ExecutePythonScript` option or use the combined `import_arcades.py`.
Stage `Content/Places/CityInteriors/mos_karran_medina_wall_walk_v1.json`
and cook `/Game/Art/Modular/WallWalk`. The six paired house meshes and
the Public Places car must all be present. A stale house transform or
missing dependency leaves the existing domes in place. Use
`-LegacyWallWalk` to compare.

Run `-AutoQA -AutoQASuite=wall_walk` with residents enabled. Case 136
enters Indigo Loom and meets the shopkeeper. Cases 137–139 take the
lift through the flat, the rooftop tea room and back to street level.
The same checks used for Wellhouse 07 measure each leg and the actual
cabin seals, ride drift and dial state. The packaged 04_08 build passed
all four visits. The following pass checks that a nearby door or lift
cannot take focus while looking at the bed or the tea set. Wall Walk
rooms now use separate intensity ranges for baked indoor spaces and open
terraces. The two tea roofs have a local warm pool over the low table.

## Rebuild and test

Run from the project root with Python 3, NumPy, SciPy and Pillow.

```sh
python3 -m Tools.sites.city_gen_v2.kharis_medina
python3 -m unittest Tools.tests.test_mos_karran_walkins Tools.tests.test_mos_karran_v4_city_blocks
```

Use `--out-dir` to stage both files together. The generator reads the V4 site
and its original interior manifest. Neither is rewritten. Stage both
JSONs in the game build and include the site and interior runtime
changes. Build and import the optional Public Places meshes to see the
additional fittings and Wellhouse 07.

After a change to the shanty or furnished city kits, refresh the measured
mesh data on a machine with the source GLBs, then rerun the build and tests.

```sh
python3 -m Tools.sites.city_gen_v2.medina_survey
python3 -m Tools.sites.city_gen_v2.walkin_survey
python3 -m Tools.sites.city_gen_v2.medina_links
```

`medina_land.py` fits the street and lower floor grades. `medina_routes.py`
checks reachability and can exchange one doorway and a solid panel within
an existing house. `medina_rooms.py` fits furnishing programs to the clear
floor. `medina_streets.py` lays out staff, vendors and walkers.
`medina_balconies.py` fits the two decks and treads to the finished paving.
`medina_market.py` adds occupied stalls, handrails, shade and roof equipment.
The generic
interior runtime streams active props and residents while keeping the
original room walls and town façades visible.

## Courtyard lanterns

The small houses built from `fs_wall_arch_door_4m` fit the hanging
light's radius to 1.35 times the distance to the farthest floor corner.
The light fades from 22 to 29 m. The Wall Walk, Wellhouse and other
larger buildings keep their own lighting.

Around house 01991 the nearest ten houses have 28 room lanterns. The
former mean radius was about 10.9 m. Typical fitted radii are 6.94 m
in the main room and 6.13 m in the adjoining room. The sum of the
light volumes drops by roughly 81 percent. Use the populated Medina
walks for actual frame times and check both the street and loft for
light loss.

## Rain House

Follow the upper market to the glazed blue sign at site metres (53.47, 204.6, 17.69). The covered bridge beyond the brass ledger leads to a water clock and a working dye loft. There is another entrance in the street below, near (56.16, 231.4, 14.31). The two switchback stairs share a middle landing. Use the lower one for the basins and scales. The upper one leads through the cooling court and over the bridge roof to Wind Tea.

- **At Bell Orders**, ask the clerk for a water slip. The public slips on the opposite wall work independently. Look down at the open return ledger on the same wall to release an unfinished order.
- **Match the emblem** at the brass water clock across the bridge. Press **F** to turn the hand. The three marks on the clock, tanks and slips are threads for Indigo, a flame for Kiln and a palm for Garden.
- **Go downstairs.** Open the corresponding tap. Watch the water against the engraved scale and close it at the marked quantity. A short measure or overflow drains back. There is no charge or journey timer.
- **Seal the slip** in the cool room past the scales. Offer it to the named worker. If a worker is absent, the weaver's daybook, the glaze scales or the tea tray can receive the matching sealed order.
- **Collect the tea** on the roof. The server hands over one real cup. Use the tray if the counter is unattended. The well takes 83 unpaused seconds to recover. The next visit in the same day serves another workshop.

The order belongs to the current visit. Leaving the neighbourhood, going aboard a ship, changing the active ship, going down or leaving the session releases an unfinished slip. The drink is never charged. With or without a job, spin the potter's wheel, try the loom treadle, read the illustrated daybook, inspect a glaze recipe, check the wind press or sit under the awning.

### Building and testing

The layer is independent of the original market, Wall Walk and Wellhouse. It reuses the addresses and doorways of `medina_gallery_03003` and `medina_house_32261`. Six solid panels are exchanged at their existing instance indices and four roof or wall fittings are reused. The ten existing social and service additions keep their positions in the roster. The seven new posts use IDs 4010 through 4016.

1. Run `python3 -m Tools.sites.city_gen_v2.rain_house.build` for the CPU generator and geometry audit. Pass `--existing` to verify exported geometry and refresh the overlay alone. The inputs to the editor are the entire `SourceAssets/generated/loc_kit/rain_house` directory and `Tools/unreal/import_rain_house.py`, which uses `import_orbital_decks.py`.
2. Validate the kit with `python3 Tools/unreal/import_rain_house.py`. The editor script installs 28 visible modules and 15 collision meshes under `/Game/Art/Modular/RainHouse`. The ten moving modules and three glass inserts deliberately have no solid collision. Package the new `Content/Places/CityInteriors/mos_karran_medina_rain_v1.json` alongside the existing Medina files. A missing dependency or changed host keeps the old shops. The explicit comparison flag is `-NoRainHouse`.
3. Run `python3 -m unittest Tools.tests.test_rain_house Tools.tests.test_room_lights` for both sites, all shift destinations, register and seat clearances, the two stair profiles and the timed draw, seal, delivery, return and cooldown. The survey checks imported triangle contact and standing headroom at the centre and 35 cm either side of every directed corridor. Each sightline is also retested with offsets to the visitor's stance and eye height.
4. Run `-AutoQA -AutoQASuite=rain_house` in a packaged build, both populated and with `-NoNpcs`. Check for `[rain] bridge active 18 parts 62 links 7 posts from 130, 22 fixtures`, `[rain] 2 doors, 16 spaces, 44 treads`, the individual `rain_` shots and sheet 48. The isolated comparisons are `-AllRainLights`, `-NoRainAudio` and `-HideWaterSlip`.

| Case | What the player does |
| --- | --- |
| 222 | Walk through the market, spin a pot, get a slip and return it |
| 223 | Cross the gallery, work the loom, read the book and ask about the sailboat |
| 224 | Enter the lower shop from outside and inspect the scales and seal press |
| 225 | Walk up 44 treads from the street to the wind press and roof garden |
| 226 | Use the order board, try a wrong tap, underfill, overflow, recover, seal and return to the ledger |
| 227 | Check the windcatcher, visit the server, take a cushion and stand again |
| 228 | Walk down both flights from the roof to the opposite street |
| 229 | Complete a shift, deliver the marked quantity, collect the tea and finish all three sips |

### West bastion

The older large curtain-wall towers retain their rooms and furnishings. When the player is inside a tower, the light from rooms separated by solid storeys is culled. There is an overlap of 1.19 m at each floor. Use `-AllBastionLights` for a comparison or the room audit log for the actual lamp counts. The Rain House has its own floor groups and short-throw lamps.

Use `-AutoQA -AutoQASuite=bastion` for the west tower in case 17. Case 230 starts at the spice hall and takes the hoist to the upper alcove. Case 231 returns to the same position. These checks require the actual lift controls and landing doors, verify the player's feet against the cab and count active lights on arrival. See sheet 49.
