# Public Places

This incremental kit serves [Meridian NEXT](../MERIDIAN_NEXT.md) and
[Mos Karran](../MOS_KARRAN_MEDINA.md). It reads the quay dimensions from
`Content/Data/World/meridian_next_geometry.json`. Changes to the city
layout need a fresh kit when these dimensions change.

## Generation and import

Use Python 3, NumPy, SciPy and Pillow at the project root. The meshes are
CPU generated. The geometry checks use the local modular source GLBs,
including the Crescent Bay launch, surrounding terrain and interior
furnishings. Keep the stock generated sources in place.

```sh
python3 -m Tools.sites.city_gen_v2.public_places.kit
python3 Tools/unreal/import_public_places.py
python3 -m unittest Tools.tests.test_crescent_bay Tools.tests.test_mos_karran_walkins
```

The first command generates the kit in
`SourceAssets/generated/loc_kit/public_places/`. The second validates all
23 visuals, seven collision meshes, 31 materials and their signatures
outside Unreal. Provide `--materials` with a file containing one target
material package path per line for an inventory check. For an isolated
generation pass `--out-dir` on the first command and `--source` on the
second. The tests use the normal generated kit directory.

Transfer the generated directory to the editor worker. Include
`Tools/unreal/import_public_places.py`, `import_orbital_decks.py` and
`import_modular_kits.py` together. Run the project editor with
`-ExecutePythonScript=/absolute/path/to/Tools/unreal/import_public_places.py`.
The importer reuses the project's PBR materials. The destination is
`/Game/Art/Modular/PublicPlaces`. Expect 30 static mesh packages, with
the two translucent overlays kept separate from the opaque Nanite
meshes. Reimport uses signatures and saves changed parts only.

Cook with the current game module, the imported meshes, and the NEXT
site and paired Medina files described in the linked guides. Compiling
the complete site and sidecars also recalculates placement and routes.
To update just the two launch schedules and harbour traffic in a
compatible NEXT report, use the command below. Pass `--out` to save a
separate candidate.

```sh
python3 -m Tools.sites.city_gen_v2.public_places.loop
```

## Packaged verification

Enable residents. Use
`-AutoQA -MeridianNext -AutoQASuite=tide_line,medina_service` or the
runner options
`--suite tide_line,medina_service --with-npcs --extra-arg=-MeridianNext`.
The runner flags missing direction results, absent actions, early ends,
missed landings and skipped stages. Inspect both the individual stills
and the action notes.

| Stage | Check |
| --- | --- |
| 128 | Cross the raised boarding bridge at Crown Quay. |
| 129 | Hold the sill for more than seven seconds, board, jump on the moving deck and walk onto the east pier. |
| 130 | Ascend three flights to the clock tower court. |
| 131 | Cross the court, descend to East Market and check the arcade. |
| 132 | Request the scenic return by looking at the board, ride through the full turn and disembark at Crown Quay. |
| 133 | Enter Wellhouse 07 from the street and operate the four-stop lift. |
| 134 | Approach the Caravan Rooms desk and measure the clerk's two hands against illuminated keys. |
| 135 | Return from the upper cistern and walk back to the square. |

The crossing checks measure attitude and relative gaze during unaided
turns. The cabin remains enclosed. A jump is tested within the cabin.
A person moving around the market may use the planter benches, while
seating on the moving launch is outside this kit's scope.

Local source tests sweep the launch past traffic and fixed structures,
verify separated gate positions, and check foot support and headroom at
the steps, the pier and the lift. They inspect both the rendering and
collision triangles. Wall-mounted details must fit a real solid panel
or partition, leave the door aperture free, and keep standing positions
usable. The wellhouse preserves the four old stop indices. It has
purpose-cut floor plates and a compact car with retracting shutters.
Its test covers the shaft envelope and all four landing gates.


## Packaged check

In the 04_07 Linux run, all eight routes in the table completed. Case 129
held the gate for 7.2 seconds, rode for 39.4 seconds and jumped 97 cm
inside the cabin. Case 132 measured 78.4 seconds and a complete 360 degree
turn. Peak deck slip measured 12.0 and 12.4 cm. Both legs recorded zero
unsafe frames. Cases 133 and 135 verified both directions of the 10.8 m
wellhouse lift. Frame rate remained a separate limitation. Seven scenes
ran below 45 fps, with a low of 33.4 fps at the clerk's desk. Subsequent
changes rebalance the ferry interior and the shaded market lighting.

