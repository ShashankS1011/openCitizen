# Mos Karris foundry

The optional `-KharisType` pass changes the lettering and suspended trade symbols in the existing Medina. It leaves the site data, workshop interactions, furniture slots, lights and motion in place. The original meshes stay available to other sites. Removing the flag restores all original visuals.

## What to look for

| QA | View | Detail |
| --- | --- | --- |
| 500 | Oasis crown | Glazed cast letters, a steaming cup, blue beads and four toes fastened through the roof |
| 501 | Coffee bells | Bent roof hooks carry separate menu lines and price weights on the side of the same cart |
| 502 | Water Guild lintel | The name sits above the entry arch. The return carries five double-sided suspended castings under its original beam |
| 503 | Old Medina exchange | Raised letters over the service window with the original placards removed from the selection controls |

Use sheet 108, group `kharis_type`, with the same launch options for the before and after shots except for the flag. Keep the normal Rain House and Medina craft layers active. The survey checks the lens, all 25 street models, the 1,198 permanent instances, four measured transforms and absence of the opposite kit. The two additional prop types in streamed rooms use the same meshes and keep their original IDs. The survey excludes streamed room counts because these depend on the camera.

Also inspect the canopy on 16, the older cart view on 99, the Guild approach on 100 and the lower works at the Rain House. The sun and well pendants are suspended from two different cloth folds. The repair rotor and fruit at the dates counter are separate small fittings. The freestanding tariff stands keep their original shaded frame, lamp and copper leads. The price wheels are legible from either side.

## Build and verify

Run from the project root. The ordinary mesh generation uses NumPy, the repository builders, the original scans and the included outlines. The geometry tests use the project's SciPy helpers.

```sh
python3 -m Tools.sites.city_gen_v2.kharis_type.build
python3 -m Tools.sites.city_gen_v2.kharis_type.build --check
python3 Tools/unreal/import_kharis_type.py
KHARIS_TYPE_FULL=1 python3 -m unittest Tools.tests.test_kharis_type -v
```

Output goes in `SourceAssets/generated/loc_kit/kharis_type`. For a scratch build use `--directory` on the builder and `--source` on the offline importer. The checker replays each mesh in its own short-lived directory. Exact byte comparison covers the machine that generated the kit. Use the geometry tests for transfers between platforms with different math libraries.

In the editor run `Tools/unreal/import_kharis_type.py` after the existing legacy shanty kits, Medina craft, Rain House and the three older microkits have been installed. It resolves the original collision and finish references before creating the 25 Nanite packages under `/Game/Art/Modular/KharisType`. Package names begin with `SM_ky01_`. Use the importer as a separate step in the same editor session as other city work. The runtime enables the active set together after checking every required package, section count, material and collision policy.

## Construction and source checks

* `drawings.py` contains the original hand-drawn contours. `dies.py` recalculates the triangulated `punches.json` after an outline edit. The regular build has no system font dependency. The foundry bench uses metres, with X to the reader's right, Y up and Z out of the lettering face. `front()` points the face down site −Y.
* `hosts.sha256` pins the original geometry. The `offcuts.py` masks remove complete old plates or lamps. `measure.py` replays the Rain House builder to match the exact oriented triangles of 41 original title assemblies on 14 source parts. Recompute `rain.json` only when deliberately refitting a changed original. The two original projecting faces of the Guild share a single double-sided replacement.
* All retained oriented corners preserve the original position, normal, UV and any vertex colour, including the 16-bit shanty tint. The 22 dressed or cleaned originals lose 50,127 triangles. The kit adds 230,710 triangles of lettering, ceramic emblems and supporting metal, including three independent cart fittings. It carries 747,704 triangles total.
* Eighteen visuals use the original paired collision bodies. The three native microkits retain their old complex collision through the original installed mesh. The three cart ornaments and dates fitting have no new body. This intentionally preserves existing contact and trace behaviour even where the old menu backing has been opened up.
* An older installed cart can have a different finish table. Lookup uses names. Four case panes labelled clear glass in the source use the opaque desert glass when the installed slot is absent. The editor keeps the old donor finish for every matching opaque slot. With `-CraftFinishes` only the new metal and glaze and already eligible craft pieces receive the optional surface treatment.
* The full test remeasures every Guild title and checks that no previously connected fragment separated after removal. Four arch medallions needed 5 mm tenons. The ordinary checks test every new casting for closed faces, positive volume and real support against retained triangles. The market scales hang off the original stall rail, and a handful of doorway letters are pinned into neighboring beams.
