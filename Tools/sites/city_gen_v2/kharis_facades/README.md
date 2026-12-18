# The street workshops of Mos Karris

This optional kit dresses the exterior of the seven furnished prefabs. The original jambs, shops, glazing, occupants, stairs and interiors keep their positions. Each exterior fixture has an identified host and an independently surveyed wall position. Local rules choose the number of bays, their arrangement, the services, the glaze and the fabric at each address.

The dishes in a recessed tea cabinet and the copper boiler in the next lane belong to the same trade. The two assortments alternate across short links between shops. The cloth merchants alternate between woven blankets and red, blue and cream bolts. The service shops show either a protected heat exchanger or a bank of stills. Corners can take a two-sided cast return with ceramic cheek plates and low, collared copper pipes. Projecting service windows and high gallery screens cast their own street shadows.

## Build and inspect

Run from the project root after the original Mos Karris source kits, occupied halls and optional Medina layers have been produced.

```sh
python3 -B -m Tools.sites.city_gen_v2.kharis_facades.build --check
python3 -B -m unittest Tools.tests.test_kharis_facades
python3 -B Tools/unreal/import_kharis_facades.py
```

The first command validates the existing binaries, then replays every placement. To regenerate the catalogue and plan, run the build command without `--check`. Use `--layout-only` when keeping a validated set of meshes. The optional `--kit`, `--output` and `--report` paths permit an isolated build or an additional JSON audit. The importer validates the files on an ordinary Python installation. In the Unreal editor it installs just this kit using the existing PBR materials, opaque Nanite setup and companion collision convention.

The visual and physical assets belong under `SourceAssets/generated/loc_kit/kharis_facades`. The placement plan belongs at `Content/Places/CityInteriors/mos_karran_facades_v1.json`. Keep the `kc01_` order in the importer consistent with `SpaceFacadeKit.h`. Revisit `SpaceFacadeSurvey.h` whenever a reference address moves.

## Runtime review

Load Mos Karris with the regular Medina craft layer active and add `-KharisFacades`. The loader checks the original interior manifest, hall identities, transforms, model paths, companion packages, scale and position on each elevation before appending the layer. A missing asset or stale plan leaves the existing market intact.

The `kharis_facades` suite on sheet 105 uses the same standing camera positions in both configurations. Each has a walker position on verified paving behind the lens to stream the nearby steps.

| Stage | Target |
| --- | --- |
| 488 | An indigo timber gallery, intake wheel, shutters and turned corner |
| 489 | A working clinic doorway, the original staircase and distilling vessels |
| 490 | A tea boiler and a second, differently stocked stall in the same view |
| 491 | Sailcloth bolts, the fluted intake, louvers and screened return |

## Measures and limits

The 51 source meshes use 19 existing opaque materials. The 25 low-level projections have collision companions. Thin inlays use the host's existing wall collision. The release survey found 4,059 seats on 552 elevations across all 140 furnished halls, including 1,292 placements with paired collision. It tests 74,107 existing mesh instances and alternatives, 5,205 streamed stair, floor and overhead volumes, 21,538 paths or protected positions and 18 reserved volumes. It keeps both marker alternatives for the two service openings whose original metadata reverses the actual position.

Every exposed casting must connect to the host. Corners are tested against both faces. Contacts, outward winding, UVs, normals, roles, source replay and independent whole-segment clearance are covered by the CPU tests. A change to the actual prefab invalidates its recorded SHA-256 and calls for a new aperture survey. Existing baked trades remain interactive through the original thresholds. Decorative displays add no interactions.
