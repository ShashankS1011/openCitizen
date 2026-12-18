# Meridian Conservatory

Six open gardens sit on independent paved lots at Meridian civic grade. Each is one opaque Nanite mesh paired with a dedicated physical mesh. The kit has no placement rules for the city.

| Garden pair | Full site footprint | X walk | Y walk | Seat poses per lot |
| --- | --- | --- | --- | --- |
| Manta and Tide | 8 m × 8 m | 2 m | 2 m | 6 |
| Iris and Gyre | 14 m × 14 m | 3.1 m | 3.1 m | 16 |
| Regatta and Aurora | 22 m × 16 m | 4 m | 5 m | 20 |

## Placement

Build the placement draft on any Python host. This step only needs the standard library.

```
python3 -m Tools.sites.city_gen_v2.meridian_conservatory.kit --inventory inventory.json
```

Use the same lot convention as CourtCity. The pivot sits at grade in the horizontal centre of the reservation. Coordinates are right-handed site metres with Z up. The parcel includes a solid foundation to −0.76 m. The collision deck is at +0.04 m. Base paving lies 3 mm below the flush inlays. Leave other paving below the bed or outside the lot to protect the reveals.

Rotate the part around its centre and apply the same transform to its points. Rotate facing vectors without translation. Four exits and two clear walks align with local X and Y. Each route reserves 2.68 m of headroom above the deck across its published width.

Each entry in `seats` has a point at the top of a slat, a horizontal facing unit vector and a standing approach on the walk plane. Group numbers follow the planter and index numbers follow the bench arc. Seat height above the deck is 0.45 m. Published points are surface contacts. Any animation-specific sitting offset belongs to its character rig.

## Build and validation

The generator uses NumPy. Contact tests use the repository's SciPy geometry helpers. Run these commands at the project root.

```
python3 -m Tools.sites.city_gen_v2.meridian_conservatory.kit
python3 Tools/unreal/import_meridian_conservatory.py --inventory inventory.json
python3 -m unittest Tools.tests.test_meridian_conservatory -v
```

The default destination is `SourceAssets/generated/loc_kit/meridian_conservatory`. Use `--out` to generate in a scratch directory and pass it to the importer as `--source` for an offline check. The optional `--materials` argument checks a newline-separated inventory of PBR material package names.

In the editor run `Tools/unreal/import_meridian_conservatory.py` after the original Meridian canopy has been imported. It requires the existing PBR instances and the opaque two-sided foliage material `/Game/Art/Modular/MeridianCanopy/MI_MeridianLeaf`. The importer only installs `/Game/Art/Modular/Conservatory/SM_pc42_*` and the matching `_c` packages. Spawn the visual once. Its companion is already attached as the complex collision mesh.

## Design

A collector consists of a folded, cambered shell with real transverse grooves. The two banks meet at a structural spar. Split supports rise from planted sockets into this spar. Iris and Aurora also hang curved, open light wells between the inner ends. A separate simplified airfoil follows both faces for collision so a landing does not close the opening underneath. The folded blade foliage, small flowers and trim have no individual collision. Beds, seats, arms, trays, canopy, framing and the crossing deck all have physical support.

The tests use exported triangles for the two through walks, each seat and its standing approach, including a route back to an aisle. They check material sections, leaf chart boundaries, physical and visual bounds, connected footings and shell orientation. They also compare individual collectors with the collision envelope and test for stems piercing a cell or vanes cutting into one another.

## Night lighting

Two records under `lights` follow the NightLane rectangle convention. Each has priority 3. Rotate `axis` and `aim` as directions. Place the source at the transformed `point`, 27 mm below the emitter surface. Its width and height are in metres and its output in lumens. Cool galleries use the clinic-white fixture and warmer canopies use the lantern fixture. The view-relative light bank owns their runtime lifetime. The geometry and its fine luminous trim remain present independently.
