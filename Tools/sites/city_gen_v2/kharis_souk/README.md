# The weighing house and the ice shop

The optional Mos Karris souk reopens two existing houses beside the bazaar entry. Walk south along the west side of the lane, turn into the madder awning and take the passage behind the stairs. The ice shop opens both onto the original eastern plaza and back to the lane under the indigo sail. A 19-tread flight reaches a second passage over the lower connection, then the shaded desk and a valve beside the existing tank.

The street shells, upper roofs, cistern, original terrain and populated shop addresses stay in place. The gallery's blocked front entrance, behind a public flight, becomes the intake for a cooling fan. The new west entrances cut two formerly blank panels. Two offset rear panels share the axis of the lower ramp. The last cut is the upper bridge door.

## Build and install

Run from the project root after the Medina, approaches, Rain House, Medina Craft and Windworks data are available.

```sh
python3 -B -m Tools.sites.city_gen_v2.kharis_souk.build
python3 -B -m Tools.sites.city_gen_v2.kharis_souk.build --check
python3 -B Tools/unreal/import_kharis_souk.py
python3 -B -m unittest Tools.tests.test_kharis_souk -v
```

The optional arguments --kit and --output select alternate output paths. The default kit goes to SourceAssets/generated/loc_kit/kharis_souk. The location and room report goes to Content/Places/CityInteriors/mos_karran_souk_v1.json.

Use Tools/unreal/import_kharis_souk.py as the Unreal Python commandlet script to install the paired geometry in /Game/Art/Modular/KharisSouk. It uses existing material instances and the common orbital-deck importer. Include the report and all 20 visuals with their 20 matching collision packages in the build. A command line with -KharisSouk activates the overlay for mos_karran_v2. -KharisWindworks is independent. The game verifies the base manifest digest, old panel transforms, supporting roof kit and the new packages before it publishes the changed rows.

The two additions use the existing near-interior streamer, interaction registry and shop staffing. The paths are open pairs so the stroller sampling stride is unchanged. The door panels, floors and bridges are always built as part of the city. They stay in place while the interior furnishings unload. The cast scale, gauges and valve are physical scenery. Existing interactive furniture supplies the merchant and customer positions, kitchen workplace, terminals, desk and floor cushions.

## Reuse

The frame in site.py is reconstructed from genuine wall runs and checked against the occupied house catalogue. The --candidates option lists unverified pairs with compatible dimensions and relative bearing. This generation has just one such pair. Only those surveyed addresses are published. The editor does not guess structural suitability from an empty-looking facade.

Pair takes the gap, lateral setback, independent floors, connection drop and threshold elevations in metres. Its seed changes the weaving pattern, accent ceramics, worn edges and rigging without shifting doors or the walking hulls. The gate cutter also works independently for an interior, upper or street panel. A new pair needs its own clearance survey, measured plaza edges, upper support and cistern positions. The pilot addresses and six supporting pieces in SpaceKharisSouk.cpp are intentional safeguards for this version.

## Verification

The CPU test checks both the rendered source triangles and the collision companions on 34 passage segments. It measures clearance on three tracks at 4.4 cm intervals, sweeps a 73.4 cm wide body through them and tests the 11 real interaction stands. It also checks the nearby original routes, spawns and registered object stand or hand bounds against the new geometry. It includes the diagonal paving edge where the outer lane drops 34 cm and the second 28 cm drop at the turn off the city loop.

For the optional QA views, capture stage 414 with the flag off and then 414–417 with it on. The same outdoor tripod covers both versions of the street. The remaining cameras show the hall, the ice counter and the cistern desk. Verify lighting, occlusion and camera clearance in the game. Source geometry tests do not exercise the UE collision cooker, actor movement or the streamer's live budget.
