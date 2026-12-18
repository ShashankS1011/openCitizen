# Sources for the people (SourceAssets/people)

## Human Base Meshes (Blender Studio)

- What: "Human Base Meshes" asset bundle, version 1.4.1 (the README inside the file says "Version 1.4").
- Publisher: Blender Foundation / Blender Studio, listed on blender.org under Download > Demo Files > Asset Bundles.
- URL: https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip
- Downloaded: 2026-11-14, 50,643,039 bytes, sha256 811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515
- Kept at: downloads/human-base-meshes-bundle-v1.4.1.zip, extracted to downloads/human-base-meshes-bundle-v1.4.1/
- Licence: CC0 (public domain). The README text block inside the .blend says "All provided assets are public domain
  under the CC0 license", and every asset's own metadata in the file has `license = CC0`
  (the two bodies used here: author Dan Ulrich, "Realistic scan data model with multiresolution details").
  Note: the .blend also carries a stray text block named "License" that talks about a different product
  ("The Rain Rig ... Creative Commons Attribution 4.0"); it does not describe these meshes.
- Used: only the objects `GEO-body_male_realistic` and `GEO-body_female_realistic` (the body surfaces, at
  multiresolution level 1, with their sculpt face sets) and the positions and size of their eyeballs. They are
  appended into an empty scene by Tools/blender/people_base.py; nothing in the file is executed (Blender runs with
  --disable-autoexec, and the file's text blocks are not loaded).
- Everything else on the characters (reshaping, clothes, hair, eyes, colours, skinning) is made by
  Tools/blender/make_people.py and the people_*.py modules beside it.

## Skeleton

- Intermediate/mannequin/SKM_Manny_Simple.fbx: Epic's UE5 mannequin as exported from the project's own Unreal
  content (Tools/unreal/export_mannequin.py). Used for its skeleton and, as a reference only, its skin weights.
