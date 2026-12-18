# Rebuild the Arden grass cards

Run the commands from the project root on a Mac or Linux machine with Bash, Clang C++20, Python 3.10 or newer, NumPy and Pillow. No editor, Blender, network or GPU is needed.

```sh
python3 -B Tools/assets/arden_cards/bake.py --check
python3 -B Tools/assets/arden_cards/test_cards.py
```

The first command builds the native helper and generates all five files in a unique temporary directory under `Intermediate/Flight/grasscards27/tool`. It compares their SHA-256 hashes with the installed files. A missing or different output fails the check. The helper and staging directory are removed on exit. The second command verifies the projection, sources, hulls, filters, packed channels and stale-file detection.

To regenerate the installed files omit `--check`. To make a separate copy for review use `--output`. This redirects all five files together. `--header-dir` optionally separates the two headers.

```sh
python3 -B Tools/assets/arden_cards/bake.py \
  --mesh-root Saved/Review/independent23 \
  --manifest Saved/Review/arden_fullfield25.json \
  --output Intermediate/Flight/grasscards27/review
```

## Inputs

- The three opaque VarA GLBs are expected in `Saved/Review/independent23` or the native Arden directory from `Tools/assets/arden_fullfield.py`. The mesh root accepts either flat filenames or the original species and variants subdirectories.
- The manifest is the complete 24-mesh UE FullField import report, first `Saved/Review/arden_fullfield25.json` and then `Saved/arden_fullfield.json`. It supplies the measured post-import sizes and original group hashes. The report's top-level list is `meshes`. The raw GLB build manifest uses a different schema.
- Native 4K B-O and ORT maps come from `SourceAssets/megascans_downloaded/plants/arden`. Scan IDs and hashes are checked before projection. Recipes are generated with the existing `build_arden_fullfield.py` code.

The reference build used Apple Clang 21, Python 3.12.8, NumPy 1.26.4 and Pillow 11.0.0. Byte checks include PNG encoding and manifest formatting. Reproduce with the same toolchain if another environment reports a mismatch.

## Outputs

| Destination | Contents |
|---|---|
| `SourceAssets/generated/arden_cards27/T_ArdenGrassCards_DA.png` | Untinted sRGB scan colour and linear fractional coverage in alpha |
| `SourceAssets/generated/arden_cards27/T_ArdenGrassCards_L.png` | Linear AO, roughness and encoded right/up components of the visible GLB normals |
| `SourceAssets/generated/arden_cards27/manifest.json` | Input and output hashes, channel meanings, dimensions, supports and per-height profiles |
| `Source/SpaceGame/Private/GrassCardBounds.h` | Four-corner supports per species, level and view |
| `Source/SpaceGame/Private/GrassCardSlant.h` | Low-elevation depth shear and pivot in metres, fit from the original triangles |

All 96 images use the same physical frame. Each 512 × 128 cell has a 448 × 96 inner image, 32 texels of horizontal margin and 16 texels of vertical margin. The underlying 5.50 m rectangle spans −0.12 to +1.04 m. Columns index D1 through D8. Rows index four views per species in the mesh order from FullField. The UE local object-to-eye directions are +X, +Y, −X, −Y, with screen right −Y, +X, +Y, −X respectively. Mip 5 retains half a texel of padding at the nearest cell edge.

The C++ rasterizer samples 64 subpixels per texel. It depth-tests the original opaque triangles on both sides. The source B-O alpha controls only albedo edge extension. Visible area determines output alpha. Linear payloads are averaged over covered samples and colours are extended into clear texels independently within each cell. The low-angle fit regresses visible area and centroid against six viewing elevations from 1° through 10°, with the nominal group sink of 1 cm.
