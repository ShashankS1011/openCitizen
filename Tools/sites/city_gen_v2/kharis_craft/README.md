# Mos Karris craft and street fittings

This pass fits the existing Medina and its three corner bastions. The source city, physical shells, room plans and approach overlays remain the authoritative geometry. Neither the call buttons nor any seats, counters, collectibles or other interactions move. All distances below are in metres in the original site or room frame.

## In the street

Six kinds of arch surround are keyed to the door and district. The finish wraps into the entry and beds into the lower paving. The outer pier carries a professional stamp on a separate enamel plate. Shade choices range from timber and woven reeds in the older settlements to strapped sheet metal in the yards. The generator chooses a smaller subset of openings for these projecting pieces.

The finished street survey includes approach edits, the well house, Wall Walk and Rain House. Each candidate is tested against actual neighbouring triangles after pitch, roll, yaw and loose-prop scale. Components that are occupied by an existing awning, cut into a stair or meet a landing are omitted independently. Nearby stalls and archways also have minimum separation rules. A prominent entrance may still only carry its trade plate. The existing entrance and physical threshold carry all traffic.

| Existing view | Inspection target |
| --- | --- |
| 16 | The knotted valance in the first bay, scales and cloth attached to the dates stall on the left, tilework under the courtyard arch |
| 17 | The South Oasis lower room, mural, fire-dried peppers, ceiling and a clear lift throat |
| 74–84 | The different shop interiors through their original doorways, public service points and passage up to a counter |
| 98–101 and 136–141 | Check the open Wall Walk and its existing entrances where stairs and foreground objects can preclude an eave |

The layer contains 603 street fittings at 368 anchors. The 316 arch addresses share 236 surrounds, 230 plates and 85 shades. In the markets 52 additional pieces match installed arch, canopy and stall sizes. The art uses 64 opaque modular meshes with 40 existing material instances. The kit supplies no new physics meshes or lights.

## In a room

In 1,136 adobe units and three corner halls, attachments are expressed as building-local origins, matched decorative cleats or matched sideboards. The floor, service positions and walk routes remain in the host sidecar. The two bespoke Rain House premises are excluded. Ordinary multi-storey units keep their existing upper clearances.

* 1,040 matched ceiling grids surround the existing lantern. Rooms with tall tank backs or kiosk shades too close to a ceiling haunch keep the plain soffit.
* 4,040 lower wall sections stop short of partitions, existing props, shutters and door gaps. 1,066 stone or timber threshold inserts rise at most 18 mm over their supporting tread.
* 2,418 decorative cleats display items such as stitched cloth, instrument panels and cupboards. The primary role and individual room seed control the selection. Unchanged mounts use their original artwork.
* 474 arrangements fit around the two raised inserts already present on the sideboard. Their placement inherits the runtime rug correction.
* The three bastion halls share one fitted set of mouldings. Each has a different panel of relief, shelf contents, finishes and personal belongings. The public stair and lift keep the full opening.

Only the exterior ornaments are placed in street HISM groups. Projecting shades can cast nearby shadows. Interior fittings stream with the original room through the same lifecycle as existing decorative panels.

## Publish and verify

Run at the project root after the original Medina and other site kits are in place. The offline survey needs NumPy, SciPy and the existing site and furniture GLBs.

```sh
python3 -m Tools.sites.city_gen_v2.kharis_craft.build
python3 -m Tools.sites.city_gen_v2.kharis_craft.build --check
python3 Tools/unreal/import_kharis_craft.py
python3 -m unittest Tools.tests.test_kharis_craft
```

The GLBs and their SHA-256 manifest go to `SourceAssets/generated/loc_kit/kharis_craft`. The separate survey goes to `Content/Places/CityInteriors/mos_karran_craft_v1.json`. Pass `--materials <file>` to the standalone importer to check a list of editor material paths. In Unreal use `-ExecutePythonScript=/absolute/project/path/Tools/unreal/import_kharis_craft.py` before cooking. This updates only `/Game/Art/Modular/KharisCraft`.

Successful startup logs `[medina-craft] 64 static pieces, 603 street fittings, 1139 interiors`. The importer and runtime validate package names, anchor transforms and the source interior hash. An incomplete layer leaves the underlying Medina in place. A room with a changed transform, unsupported parent or changed prop count keeps its baseline fittings. Use `-NoMedinaCraft` for a comparison with the unadorned city.

