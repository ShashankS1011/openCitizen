# Verify the assembled city on the CPU

Use the same Python environment as the urban generator. This tool reads the
source GLBs and placement tapes. It never launches the editor, changes the
city report or writes an asset. Run from the repository root. The geometry
pass uses NumPy and Shapely. The existing city utilities also import Pillow
and SciPy.

## Typical runs

Check a new building against its floor plans, declared entrances, stair
lanes, physical guards, service counters and public graph before publishing.

```sh
python3 -B -m Tools.sites.city_gen_v2.urban_blocks.verify \
  --project night_market:draft --folder "$KIT" --draft-walks --journeys
```

Verify a signed release with both districts, camera moves and all five
station approaches. Set `CITY_SOURCE` to the folder of original meshes used
by the build, including the surveyed station. Set `WORK` to the new
generator output folder.

```sh
python3 -B -m Tools.sites.city_gen_v2.urban_blocks.verify \
  --project east_foundry:draft --project night_market:draft \
  --folder "$CITY_SOURCE" --folder "$WORK/meridian_paving" \
  --layout "$WORK/architecture/meridian_next_quarters_v1.json" \
  --dense --spacing .049 --journeys --linked-group 13 --json "$WORK/access.json"
```

Use `--published` in place of `--layout` for the installed Content file.
The stamp check compares both the signed base and the layout where a
matching stamp is present, and requires it for the installed layout.
Additional `--folder` paths override normal asset discovery, last match
first. Use matching exports for the plan, paving, legacy sources and works.
The hall is the SHA-256 pinned by `urban_blocks.concourse.SHA`.

Run the tests without a cooked game. Fixtures contain small indexed GLBs
written in a temporary directory. The narrow-phase test compares 240
capsule and triangle cases against a constrained optimizer.

```sh
python3 -B -m unittest \
  Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry \
  Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_contract
```

## Inputs and reports

- Each project factory returns a town with `bid`, `basis` and `ground`.
  The default is `east_foundry:draft`. `--placed kit:placed` produces
  objects with `key`, `plot`, `role` and `pose()` returning local XYZ in
  metres and yaw in degrees. Fully qualified Python module names work too.
- Drafts accept `--assembly` with additional `[key, [siteX, siteY, siteZ, yaw]]`
  records and `--overlay` with `renewal` or `concourse_floors`. A project
  module's explicit `RETIRE` selection is validated by the renewal registry
  for CLI draft runs. Full replay uses only the recorded overlay.
- The manifest can hold a single `block` and `placements`, or `assemblies`
  with one such record per project. The top-level `placements` array can
  additionally contain free-standing structures. The declared block
  arrays must agree with `kit.layers` in export order. Site rows in the
  survey are matched by full pose across the whole tape. Signed replay
  checks the works manifest hash and every declared position.
- `parts` records use the existing `id`, `routes`, `exits`, `companions`,
  `collision_triangles` and `signature` fields. Source signatures cover
  the visual bytes followed by the optional proxy. Inactive contracts
  include `*_grade`, `nl41_cape*`, lettering, stock, paving, viaduct skins
  and glass. Missing collision for an ordinary host is an error. The one
  explicit legacy complex-surface case is the surveyed station. The
  collision GLBs are authoritative for newly generated structures.
- `--group 12` restricts the engine replay to film paths. Local contract
  checks and exposure checks still run. `--linked-group 13` additionally
  checks group 13 where it passes outside the selected projects. Its
  `links` records are relative to the reported `site_origin`.
- `--isolated` omits terrain and the previous city. `--no-context` keeps
  the actual ground tiles. Other requested projects and shared assembly
  additions remain testable in both modes.
- Exit codes are 0 for clear, 1 for measured issues and 2 for incomplete
  input. A multi-project result keeps per-block reports in `blocks`.
  `failures` names the test phase, route, owner and location as available.
  Replay `index` is the zero-based source walk address. `ordinal` is
  one-based within the selected block and group. `section` follows the
  numeric offset used by SpaceQuarterSurvey.

## Python API

```python
from Tools.sites.city_gen_v2.urban_blocks import east_foundry, kit, verify

town = east_foundry.draft()
report = verify.validate(town, kit.placed(town), dense=True, draft_walks=True)
batch = verify.validate_many(kit.projects(), kit.placed, layout=survey_path,
                             folders=[legacy_folder], journeys=True, linked_group=13)
```

The batch call evaluates each placement iterable once. It shares the
city index and a bounded collision cache, then checks each block in its own
metre frame. Extra paths, cameras, ingress points, custom ground lists
and optional ring geometry are keyed by block ID in batch mode.

For a self-contained prototype use `Scene(town, items, ground=False)`,
`design(scene, traces)` and `camera_check(scene, cameras)`. For raw UE
tape tests use `replay(scene, {"walks": rows, "counters": stops}, group=4)`.
The high-level calls install the city context, compare contracts and
aggregate diagnostics. The low-level calls operate on the scene supplied.

The `--paths` file is an array of local traces. Supply `block` when running
more than one project. Ordinary points are feet. A service line ends at
the open floor limit. Camera points are eye positions.

```json
[
  {"block":113,"name":"press","points":[[129,41,5.24],[131,41,5.24]]},
  {"block":113,"kind":"camera","name":"profile","points":[[138.5,-22,8.3]],
   "target":[140,24,9.1],"fov":72}
]
```

## What the result establishes

1. The design pass sweeps a 0.49 m radius, 2 m high capsule. It clips the
   continuous centreline to upward floor triangles within 81 mm of the
   declared grade, reports unsupported intervals over 1 mm, and checks
   steps over 82 mm. Vertical support follows a rolling shoe with 6 mm
   margin, 0.8 mm path simplification and 1 mm intersection tolerance.
   Stair support is sampled at most every 22 mm. Five lanes are standard,
   nine with `--dense`. Ramp sign, slope, ownership and handrails are
   checked independently. Rail rays use three heights at 114 mm spacing
   or finer. The last 680 mm of a service aisle belong to the standing
   allowance.
2. The parallel UE replay uses a 0.34 m radius, 1.76 m capsule, 60 mm foot
   margin and the game's shared tangent lift at grade changes. It measures
   vertical hits from +420 mm to −610 mm at intervals no larger than
   0.9 m, checking −140 to +160 mm offsets. The final service approach
   stops 360 mm back. Its 700 mm high hand probe must meet the expected
   host between 340 and 760 mm ahead. Shared sweeps retain all affected
   route indices. `--journeys` also runs every complete replay polyline
   through the larger design capsule and continuous support checks.
3. Sweeps use exact minimum distance from each source triangle to the
   moving vertical spine on each linear segment. Eye clearance tests the
   entire curve of line segments against display geometry, with a 150 mm
   minimum. Camera group 12 floor polylines must match recorded films.
   The walking lens follows the engine arc-length clock and smoothed
   gaze. Its forward diagnostics sample at 10 Hz. On stills, an enclosing
   inherited building fails only when one host covers all 15 early
   frustum rays and all six cardinal rays.
4. Source tests cover the declared routes and surveyed placements.
   Unspecified rooms, runtime animation, moving actors, imported physics
   simplification and lighting need separate checks in Unreal. A 3D
   capsule sweep is continuous along its tested segments. Grade fitting
   and rail coverage use the stated tolerances and samples. The shoe
   follows the centreline, so a very small raised trim alongside a foot
   can produce a conservative warning. Inactive art crossing a body is
   a separate advisory. Eye clearance is a hard check. Pitched or rolled
   adjacent solids are reported as unsupported when a physical test
   requires them. Optical-only unsupported tilt is recorded on the shot.

