# Meridian NEXT • Archive Way, Third Bell and Civic Mail

Start a cooked build with `-MeridianNext -StartPort=Meridian`. The street layer opens automatically on `meridian_next_v2`. Use `-LegacyMeridianStreets` to compare the earlier streets or `-NoMeridianFinishes` to isolate the [architectural details](../conservation/README.md). The arcades and `-StarlingPost` are compatible. The previous Meridian manifests and generators are unchanged.

## Visiting

All coordinates below are site-local metres. Stand at the curb and use the same interact key as in other shops. The usual on-foot binding is **F**.

| Where | Nearby coordinates | What to try |
| --- | --- | --- |
| Archive Way | 400, 880, 11.4 | Press the pedestrian call plate, look up for the blue figure and listen for the repeater. Two crossings lead to the library. Another signal faces the courts at 520, 880. |
| Arden Library | 430.84, 908.53, 12.50 | Walk up the terrace and speak with the archivist or use the public counter bell. The blue Folio van stops at the shelter east of the entrance. Take one bundle at the raised shutter. Return, use the stairs on the right, and pull the gallery press. Read the print and return to ask about its map. Try a chair in the western reading room. |
| Third Bell | −351.6, 812.4, 23.64 | Take the garden path from Saffron. Talk to the buyer and open one of the three window tins. Bring the tag to the counter. The buyer can explain a mismatch and accept another tag. |
| The Letter Room | −61.06, 348.50, 3.64 | Meet the dispatcher. Set a ring on the brass dial and use the adjacent white lever. Look up to follow the carrier around both bends. Collect the receipt on the public side of the tube. Return to the clerk or wait for the mail van to open at the curb. Both actions are possible in one visit. |

The passenger cannot drive the commercial vans. These are moving delivery and street vehicles, independent of the rideable Q1 line. The letter changes hands at the local van. The dispatcher describes how the rest of the route works.

The active errand stays with the same pedestrian, ship and counter within 78 m. Boarding, death, relocation out of range, a different ship, a load or a city unload clears that errand. The finished edition, successful tasting, receipt and the dispatcher's story are stored separately under `meridian_keepsakes_v1` in the ordinary game save. Returning to the press can reopen a previously earned edition. Old saves and a new game begin with no keepsakes. None of these interactions costs credits or requires a free cargo slot.

## Rebuilding

The Python generation and survey tools use the source kits, NumPy and SciPy. Run from the repository root.

```sh
python3 -m Tools.sites.city_gen_v2.streets
python3 -m Tools.sites.city_gen_v2.streets.walksheet
python3 -m Tools.sites.city_gen_v2.streets --check
python3 -m Tools.sites.city_gen_v2.streets.walksheet --check
python3 Tools/unreal/import_meridian_streets.py --materials Saved/Review/pbr-materials.txt
python3 -m unittest Tools.tests.test_street_flow Tools.tests.test_street_walk Tools.tests.test_street_life Tools.tests.test_street_audio
```

Use `--kit` and `--output` together for a candidate outside of the published tree. `--layout-only` reuses a compiled kit. The importer can also run standalone without `--materials` to verify geometry when the cooked material inventory is unavailable.

Stage `SourceAssets/generated/loc_kit/meridian_streets/` with `Tools/unreal/import_meridian_streets.py` and its existing helper `Tools/unreal/import_orbital_decks.py`. Run `import_meridian_streets.py` with the Unreal Editor Python commandlet on the build machine. The destination is `/Game/Art/Modular/MeridianStreets`. Cook the 35 visual meshes, 17 collision companions, the existing Winter Garden wheel, and `Content/Places/meridian_next_streets_v1.json`. Three of the visual meshes are transparent overlays. Missing packages, a mismatched host or invalid lane data cause the layer to be rejected before installation.

The separate layer adds 83 placements, 89 walk links, 27 residents and 36 local lights, including six individual book lights and ten shelf or ceiling strips that fade before 64 m. It validates 54 surveyed host adjustments before applying them in memory, including the library pavilion opening and two tower scale corrections. Existing building indices and previous resident keys stay stable. New staff use the 11000 range within the NEXT staff namespace.

## Traffic and cost

The seven surveyed loops carry 38 vehicles. Each pose includes four independently traced tire heights. The controller follows the road's grade and camber, brakes before tight turns, reserves clearance behind a leading vehicle and waits while a pedestrian remains in its swept path. Cross traffic waits through amber, all-red and any occupied crossing. Passing a vehicle's side hatch is possible from the sidewalk. Never stand in traffic to call a van.

The controller sleeps away from the surveyed lanes. Bodies are visible to 205 m, collision is enabled within 40 m, and only two close vehicles within 22 m can enter the stereo street mix. The drive sound follows speed, braking, heading, occlusion and conversation volume. During a 5.24 s letter run, the moving pneumatic carrier temporarily occupies one of those two channels. The whistle follows the valve and the two bends. `-NoStreetAudio` disables that mix. `-NoSound` skips device creation. There is no additional sound asset import.

## Verification

The local tests run the production traffic, room tasks, save adapter and audio mixer as native C++. They sweep the vehicle and pedestrian routes against both visual and collision geometry. They also compare measured capsule support to rendered and collidable stairs and test alternate seats when an Uptown table is occupied.

The packaged tests use real player movement, ordinary interaction focus and dialogue options. Run `Tools/qa/auto_qa_runner.py` in the existing build workflow with `--stages 292-307 --with-npcs --extra-arg=-MeridianNext`. Include `--with-sound` for a listening run. The equivalent game plan is `-AutoQAPlan=292+293+294+295+296+297+298+299+300+301+302+303+304+305+306+307`. These are the new `FSpaceAvenueTake` routes. The older Neighbours tests retain `FSpaceStreetTake`.

| Sheet | Stages | Probes |
| --- | --- | --- |
| 66 · archive_way | 292–295 | Two calls across Archive Way, vehicle courtesy stop and release, counter, real Folio van handoff, press |
| 67 · reading_room | 296–299 | Reading seat and exit, two Courts calls, buyer, wrong and right tag |
| 68 · tea_gate | 300–303 | Garden passage, third tin and closing lid, dispatch clerk, rejected address, detents and carrier travel |
| 69 · civic_mail | 304–307 | Collect receipt and ask about the recipient, load the van and see it leave, news cart crossing, return to the archivist and re-read the edition |

A single process exercises callbacks across neighbourhoods. Stages 304, 305 and 307 include the prerequisite errand if launched alone on a fresh profile. Stage 307 checks the same reception JSON used in saves and an in-memory copy without the new field. It does not write a user save. The flow and visibility checks still need packaged play on the target hardware.
