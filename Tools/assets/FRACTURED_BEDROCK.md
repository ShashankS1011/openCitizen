# Fractured bedrock

This offline recipe replaces the geometry in the eight current Nanite bedrock packages. Existing IDs, anchors, material assignments, scale, procedural placement and gameplay switches stay the same. Source GLBs and the original bedrock survey stay separate.

## Bake and verify

Use Python 3 with NumPy and a C++17 compiler (`CXX`), from the project root. Both `SourceAssets/generated/cliffs` and the matching first release under `SourceAssets/generated/bedrock` must be present. The first three commands generate the eight meshes, verify the two releases and run the CPU tests.

```sh
nice -n 19 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m Tools.assets.fracture_bedrock
python3 -m Tools.unreal.import_fractured_bedrock
python3 -m unittest Tools.tests.test_fracture_bedrock
python3 -m Tools.assets.fracture_bedrock --check
```

The last command replays the bake and requires byte identity with the local output under `SourceAssets/generated/bedrock_fractures`. Use the same compiler and numeric environment for byte checks. For a local experiment use `--part megacliff_wall_b --output <scratch>`. A one-part bake omits the publishing manifest.

## Import and review

Run `Tools/unreal/import_fractured_bedrock.py` through the UE editor Python entry point. It verifies the source GLBs and manifests, requires a matching original or current SourceStamp on every existing package and backs up changed packages under `Saved/PbrBackups` before writing. The existing importer provides the Nanite setup, 28 percent fallback and complex collision. Re-entering the wrapper after partial import is supported. Keep the backup with the build record. For reversal restore its package files while the editor is closed or republish the previous survey through the original importer.

For a game comparison keep `-StrataCliffs -Bedrock` active in both runs. Check 402 and 406 on foot, 403 and 407 from above, and walk the contact line where the complex fallback meets the terrain. The new geometry requires a fresh cook. CPU proofs use a neutral material and sampled terrain. The final shading and the fidelity of the collision fallback need an engine run.

## Geometry

A 0.4 m lattice samples the original facets with signed distance, rejects thin fragments, protects the buried taper and cuts separate bedding and joint families. The cutter works in the proportions of a placed cliff. A tilted lattice and constrained dual contouring retain large flat faces and chipped step edges. Crossing checks and localized relaxation run before output. Each mesh requires one outward oriented watertight solid with valid connected vertex fans. Render splits preserve sharp edges above 33 degrees and the existing 4 m box UVs and single material.

The CPU survey counted 2,270,092 source triangles across eight meshes. In the sampled 1 m terrain grids at five anchors all 15 wall and placement combinations kept their root cap below the surface. The smallest margin was 7.22 m for vertices below local elevation −13.75 m. This test covers the measured stations and leaves arbitrary planet placements to runtime review.
