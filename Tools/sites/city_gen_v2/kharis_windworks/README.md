# Mos Karris Windworks

Windworks is an optional layer for the existing Medina. It fits hearth and
water traders with ceramic inlets, adds woven screens over exposed windows,
mounts offset wind scoops on selected domes and dresses upper street rails,
food carts and pottery stalls. It leaves the original collision, walkable
floor, signs, door readers, interior bindings and NPC slots in place.

## Build and verify

Run the following from the repository root using the normal Python asset
environment. The source kit needs NumPy and the existing city survey tools.
It takes the installed Medina, Wall Walk, Rain House, craft fittings,
`pp01_cart_0` through `pp01_cart_2`, their GLBs and the Smart Object
registry as inputs. No Blender process is involved.

```sh
python3 -m Tools.sites.city_gen_v2.kharis_windworks.build
python3 -m Tools.sites.city_gen_v2.kharis_windworks.build --check
python3 Tools/unreal/import_kharis_windworks.py
python3 -m unittest -v Tools.tests.test_kharis_windworks
```

The generator writes `SourceAssets/generated/loc_kit/kharis_windworks/`
and `Content/Places/CityInteriors/mos_karran_windworks_v1.json`. Supply
`--kit` and `--output` for an isolated build, `--report` for a JSON summary
of accepted and rejected seats, or `--layout-only` to keep installed meshes.
The standalone importer verifies material names, geometry and file digests.
Run it through the same Unreal Python commandlet as the existing Medina
craft layer to install the meshes under `/Game/Art/Modular/KharisWindworks`.
It needs the existing material instances and the shared orbital deck importer.

For a packaged comparison include the sidecar and the imported folder. Run
the normal Medina setup once unchanged and once with `-KharisWindworks`.
The flag is opt-in and depends on the existing Medina craft layer. The
first survey should print `[kharis-windworks] Applied 18 meshes, 3925 fittings,
3162 verified hosts`. If an asset is absent or an anchor differs, the loader
keeps the old craft layer without a partial installation.

## Physical checks

The caster uses site metres and the original local pivots. A row contains
six values and its parallel `mounts` entry selects the verified host. The
loader takes uniform scale from that host. The four-metre rail profile
already includes the game's Y and Z calibration. Arch pier offsets follow
the two measured pier axes. The dome pieces turn in 90 degree increments
and keep a clear shaft around the original outlet.

Selection is deterministic by host and use. Each proposal is tested against
the final geometry of surrounding street modules and existing craft pieces.
The planner guards both glazed doors and the full-height central path in the
arched openings, and checks pedestrian centre lines, markers, station poses,
hand targets, docking and gate clearances. A reservation can remove an
individual proposal at a landmark. The first survey checks 19,457 moving
or stationary envelopes. They cover authored paths and poses. Free movement
and lighting still benefit from an in-game review.

| QA view | Check |
| --- | --- |
| 16 | The public arch takes the lower pair of ceramic intakes below its lamps. |
| 98 | The reader, lamp and opening remain clear of the worn arch shoes. |
| 99 | The cart taps and warming hood leave the original menu and lights visible. A lamp prevents a new window projection. |
| 100 | The high bridge has thin brass braces. The turned roof intake, shaded window and water guild crest remain distinct. |
| 227 | The original roof vents remain visible from the Wind Tea terrace. |
