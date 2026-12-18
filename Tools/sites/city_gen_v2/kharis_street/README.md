# Mos Karris market fittings

Enable `-KharisStreet` to add the market fittings to Mos Karris. The layer requires the existing fitted approaches and Medina Craft. It can run with or without Windworks, Skyline, Souk and the replacement Windows. The street survey reserves space for these kits in either case.

The street pieces use 14 existing opaque Medina materials. No new collision, interactive actors, light sources, signs or gameplay data are required. Existing lamp lenses, sockets, routes, interiors and seating remain in use.

## Build and check locally

Run from the repository root with the project's Python asset dependencies and the existing source kits. The survey reads the authored city, Windworks, Skyline, Souk and all three sign variants on food carts. Its output is deterministic and contains no camera-relative choices.

```sh
python3 -B -m Tools.sites.city_gen_v2.kharis_street.build
python3 -B -m Tools.sites.city_gen_v2.kharis_street.build --check
python3 -B Tools/unreal/import_kharis_street.py
python3 -B -m unittest Tools.tests.test_kharis_street
```

The generator writes `SourceAssets/generated/loc_kit/kharis_street` and `Content/Places/CityInteriors/mos_karran_street_v1.json`. Use `--kit DIR` and `--output PATH` together for a trial build. Use `--report PATH` for the contact distribution, layout counts and reasons for rejected alternatives. The ordinary build checks the emitted mesh manifests and the required material set. The tests also regenerate the geometry byte for byte and check UVs, orientation, duplicate faces, floor height and the volume left for seated people.

Run `Tools/unreal/import_kharis_street.py` in the Unreal editor as a Python commandlet to install the meshes under `/Game/Art/Modular/KharisStreet`. Include this directory and the site sidecar in the cook. The scene loader resolves all packages and checks both ends of the stay attachments before appending anything. An incomplete kit, stale base, mismatched host or bad pair leaves the existing street intact and writes a `[kharis-street]` log entry.

## Placement

All coordinates are right-handed site metres. Windows never act as load-bearing anchors. Intersect the four original canopy jaws with real triangles first. Where no support touches a jaw, cast a fan outward from the upper socket into nearby structural solids. Choose a face with a useful bearing angle, select a stock stay length and apply uniform scale and pitch. Reserve the long reach for spans with fewer than two existing contacts. The station hardware is never attached to temporary actors or optional layers. A blocked or reserved fitting is left out.

The original six-value placement row goes through the shared package loader. A second four-value row supplies the host anchor index, an optional second anchor index, pitch and uniform scale. Each physical stay follows the clutch it belongs to. Its local +X axis runs from the swivel eye to the wall. The placement tests check the far end independently against actual wall triangles after serialization, within 0.12 mm in wall-local coordinates.

| Assembly | Placed | Purpose |
| --- | ---: | --- |
| Clutches and compact bearings | 429 | Retain the old cloth and bracket plates, including 20 pole contacts |
| Wall stays | 409 | Carry the other end into existing masonry or structural shells |
| Folded slings and tension controls | 366 | Fit tilted poles, including paired pitches with minimal space |
| Street lamp jackets | 241 | Preserve the old glass and indicator while shielding exposed mechanisms |
| Curved bays | 386 | Follow the plinth and taper, using a gutter alone above stacked stock |
| Trade alcoves | 383 | Tea equipment, woven goods, insulated repair reels and working jugs |
| Planter troughs and strainers | 90 | Stay inside the planter or its existing deck grate |

The fixed reference has 24 mesh types and 2,304 fittings. Two of the 211 existing cloth spans still lack verified mounting contact. Three have one verified contact. These counts describe visible surface contact, not a structural simulation. There is no new freestanding pole or collision obstacle. If the base city changes, review rejected positions and update the inventory checks in the generator, runtime, QA and tests together.

## Camera checks

Compare the same build and lighting with `-AutoQASuite=kharis_street` and then with `-KharisStreet` added. Keep other optional layers the same on both passes. The four views hide the HUD for capture and use the normal AutoQA restore path. The test checks camera placement, live mesh batches, Nanite data, materials, collision and seven physical poses including a pitched arm. Look for `street_ok=1` in the stage notes and `sheet_96_kharis_street.jpg` from the runner.

| Stage | Check |
| --- | --- |
| 452 | Cloth tied clear of the working aisle and existing valance |
| 453 | Fit between the lamp, the exposed rectangular plate and the hanging cover |
| 454 | Insulators and supply lines in the workshop, open shelf below the vessels |
| 455 | Curved jacket bearing on the old sill, ventilation and the adjacent market route |
