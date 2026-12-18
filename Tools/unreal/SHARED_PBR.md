# Restoring opaque ship, building and clothing surface data

The two updates run independently. Neither rebuilds a mesh or changes geometry, UVs, authored paint colours, cockpit layout, glass or emissive materials. Run the editor commandlets one at a time in an uncooked project. Reapply after any tool that replaces these materials, then cook the affected assets.

## Inputs

* Stage the eight directories under `SourceAssets/generated/textures/` named by `refresh_arch_textures.NAMES`. Each needs its own `*_diff.png`, `*_nor.png` and `*_arm.png`. If the generated files are absent, reproduce them on an asset machine with ordinary Python and NumPy using `python3 Tools/assets/generate_arch_textures.py --size 1024`. Check them with `python3 Tools/unreal/refresh_arch_textures.py` outside the editor.
* Install the original Tiered and Wyvern master materials and stock PBR library first. Keep `tiered_materials.py`, `wyvern_finish_material.py`, `pbr_snapshot.py`, `shared_pbr_detail.py` and both refresh scripts in `Tools/unreal/`.
* For the ten legacy officer and smuggler clothing instances, stage `SourceAssets/generated/surface_scans/manifest.json` and the matching generated ORMH maps. Run the separate `refresh_surface_scans.py` pass first so the current cloth masks contain calibrated height in alpha. The graph refresh checks the actual mask source, alpha settings, linear sampling and green-channel orientation. It does not modify the scans.

## Editor commands

From the project root, set `UE_EDITOR` to the absolute path of the command-line editor binary. The following Linux commands keep the original package paths.

```sh
run_surface_editor() {
    "$UE_EDITOR" "$PWD/SpaceGame.uproject" -unattended -nop4 -nosound -nullrhi \
        -run=pythonscript -script="$PWD/Tools/unreal/$1"
}

run_surface_editor refresh_arch_textures.py
SPACEGAME_ARCH_APPLY=1 run_surface_editor refresh_arch_textures.py

run_surface_editor refresh_shared_pbr.py
SPACEGAME_SHARED_PBR=apply run_surface_editor refresh_shared_pbr.py

SPACEGAME_SCAN_REPORT=graph_after_pbr run_surface_editor audit_surface_channels.py
run_surface_editor refresh_shared_pbr.py
```

The first invocation of each refresh without an environment override is an audit. The architecture pass replaces only recognised 4×4 neutral placeholders and corrects settings on previously restored textures. Its final report is `Saved/Review/arch_refreshed.json`. Expect eight sRGB base colours, eight linear DirectX normal maps and eight linear AO/roughness/metal masks. The original 1K set costs roughly 22 MiB including mips. A fresh `build_content.py` import will reuse a full-sized installed map if the matching source is absent. `SPACEGAME_ARCH_PREVIEW=1` explicitly permits a neutral substitute for a missing preview asset.

The graph updater refuses unknown shader digests or disconnected input layouts. It saves `Saved/Review/shared_pbr_apply.json` with the texture and scalar census, response selected for each instance and all changed paths. Check `complete`, then run the audit again. Expect no pending graph or instance changes. In the original editor census the 203 Tiered instances comprised 146 matched height sets, 39 aerospace panels with no separate height, 10 packed garments, 6 untextured garment coatings and 2 unmatched rugs. Counts may change with new materials. The 181 architecture shader users retain their original shader, now backed by the real source maps.

## What to inspect

* Check the cooked High or Epic quality tier. Medium and Low use the original lightweight Tiered shader. Verify the editor and cook logs for any shader compile or missing-texture errors. An editor run with `-nullrhi` checks graph wiring, not rendering.
* Compare a raking light across a wall and floor, a painted port or outpost structure, the Wyvern hull and cockpit trim, and the wool and leather on the two clothing sets. Recheck a wet or snowy surface. Puddle and snow normal flattening still occur after the new relief. The surface change is visible in shading under light and does not move silhouettes or collide with gameplay.
* `ScanResponse` stores added height span in millimetres, centred mask mean and a packed-fabric flag. A negative mean maps the weave's highlights to roughness, keeping thread dielectric. `DisplacementStrength` retains its legacy AO control and adjusts the new height gain around a default of one. Height uses surface-space gradients of the existing samples. Added slope is bounded to 0.18 and fades to zero by 19 m. Stock normals are oriented into their individual projection planes before conversion to tangent space.
* Only matching calibrated clothing uses `TPacked`. Other materials retain the six-map path. The bound mask default satisfies the graph input type and never supplies fabric data to architectural surfaces. The Wyvern adds two existing panel textures, sampled across three planes for non-rubber materials within 23 m. Both additions fade to zero by 21 m. The weather masks and six-face printed sheet keep their original coordinates.

## Comparison and recovery

For a shading comparison run `SPACEGAME_SHARED_PBR=legacy run_surface_editor refresh_shared_pbr.py`. This turns off `SurfaceDetail` on the two updated masters. It leaves the restored architecture textures in place. Use `apply` to turn the response back on, and cook again after either change.

Each modifying run copies every potentially changed package and its sidecars under a new `Saved/PbrBackups/<UTC>_<operation>/Content/` before the first write. It verifies SHA-256 hashes recorded in the sibling `snapshot.json`. For an exact restoration, stop editor, cooker and game processes, check that the recorded package paths match the intended operation, and copy the selected backup's `Content/` tree over the corresponding project paths without deleting other files. Choose the pre-install backup for each independent pass. Recook the changed assets. The scan import maintains its own backups.

Run CPU regressions with `python3 -m unittest Tools.tests.test_shared_pbr Tools.tests.test_p0b_shader_and_orbital_parity Tools.tests.test_wyvern_finish`. Generated-art and saved-census checks need their corresponding local inputs.
