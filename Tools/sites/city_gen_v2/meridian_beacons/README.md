# Meridian Beacons

Three public institutions fit the court grid. Each building has two ground-floor exhibitions, a forecourt arcade and an open passage through its centre. Gallery windows, transfer decks and the space under the foundry bridge have physical openings. Sealed upper rooms use the existing Windward material.

| Building | Crest | Upper terrace | Ground collections | Visual faces | Collision faces | Sealed bays |
|---|---:|---:|---|---:|---:|---:|
| mb43_sound | 62 m | 49.2 m | A fjord in relief under a survey glider, a pressure bell with sample cassettes | 230,660 | 15,828 | 170 |
| mb43_crucible | 88 m | 76.4 m | A reduction gear train, a sectional tide pump | 179,968 | 15,448 | 192 |
| mb43_orchard | 74 m | 59.2 m | A trained fruit tree and a bed of salt-tolerant pitchers | 326,806 | 31,332 | 176 |

## Placement

Use the right-handed 22 × 14 m footprint centred on the local origin. The front faces −Y. Paving sits at +0.04 m and the foundation reaches −0.76 m. The arcade and studio approaches reproduce the clearances of `cc41_cove_22`. Keep a clear exit to the back of the parcel.

The standalone inventory has the footprint, room uses, two doors, six exits, four approach routes and three downward-facing area lights. The full generated manifest adds six seat poses and the mesh metadata. Seat origins lie on their slats at +0.488 m. Each has a facing vector and an approach point on the floor. The displays and all upper structures are fixed. Visitors can walk around the displays in each lobby. Upper rooms have no pedestrian access.

## Rebuild and validate

Use the repository Python environment from the project root. The first command only writes the planning inventory. The default kit directory is `SourceAssets/generated/loc_kit/meridian_beacons`.

```sh
python3 -B -m Tools.sites.city_gen_v2.meridian_beacons.kit --inventory Intermediate/meridian_beacons.json
python3 -B -m Tools.sites.city_gen_v2.meridian_beacons.kit
python3 -B Tools/unreal/import_meridian_beacons.py --inventory Intermediate/meridian_beacons.json
python3 -B -m unittest Tools.tests.test_meridian_beacons
```

The compiler also accepts `--out DIRECTORY`. In a standalone Python process the importer accepts `--source DIRECTORY` and an optional `--materials FILE` containing deployed PBR names. Build dependencies are the existing civic castings, Conservatory plant charts and Windward room exporter.

## Engine integration

Run `Tools/unreal/import_meridian_beacons.py` in the editor after the existing civic materials and `/Game/Art/Modular/MeridianCanopy/MI_MeridianLeaf` are installed. Each `/Game/Art/Modular/MeridianBeacons/SM_mb43_*` visual mesh receives a companion ending in `_c`. Use the visual once and let complex collision reference the companion. Apply `SpaceMeridianWindward::FitBays` to the occupied-room material slot. The ordinary architectural glass material remains available as its fallback.

The CPU tests cover deterministic local replay, actual GLB material and UV precision, connected geometry, closed castings, lamp placement, seat approaches, both pedestrian crossings, the rear walk and the upper sight lines. Check lighting, streaming and draw cost in a packaged build at street level and in flight.
