# Mos Karris roofs

Run both exporters from the project root. The first pass seats the exposed equipment. The second rebuilds the missing terrace support between the walls. Each recipe accepts `--check` to replay the generator against the published files.

```sh
python3 -B -m Tools.sites.city_gen_v2.kharis_roofs.build
python3 -B -m Tools.sites.city_gen_v2.kharis_roofs.headers
python3 -B -m unittest Tools.tests.test_kharis_roofs
```

The roof family replaces selected copies of `fs_roof_dome_4m` in the assembled site. The street survey keeps the older domes where another fitting relies on a seat, around restricted approaches and at a varying rate in the seven districts. The lower coping, beam ends, normals and UVs come from the original. All 14 variations have their own simplified contact mesh. The paired solids include the walkable lower slab.

Deck framing starts at the original corner buttress because access improvements turned some front doors through 90° or 180°. The step back of the upper storey comes from the remaining walls. Recessed terraces retain their paving. The shared underside spans the gap between the outer walls and the procedural room ceiling. These profiles leave the full two-storey interiors and special galleries alone. Each position is checked against the site paths, the smart object volumes and both forms of the docking clearance boxes.

## Game check

Install the two kits with `Tools/unreal/import_kharis_roofs.py` and `Tools/unreal/import_kharis_eaves.py` through the Unreal editor. Both are in the `quarters` recipe. The packaged switches `-KharisRoofs` and `-KharisEaves` select independent layers under the standard Mos Karris craft setup.

Run `district_roofs` (#476–479) with both layers and with both absent. It checks the camera, installed counts, four identifiable roof transforms and actual traces on the header components. Also replay `mos_karran` (#15–18 and #98–100), `medina_vista` and `kharis_street`. Keep the same sky, display mode and time of day for a comparison. Distinguish traversal failures, missing surfaces and time spent rendering.

