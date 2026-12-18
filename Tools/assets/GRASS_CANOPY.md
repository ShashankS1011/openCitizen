# Arden grass viewed from the air

The canopy bake measures what a viewer sees looking into a full stand of grass.
Each tile covers 28.8 × 28.8 metres with 16 × 16 patches of 50 real tufts each.
The terrain shader remains responsible for density, biome, snow and bare ground.
The short tile uses `SM_Patch_MS_WildGrassVlkhcbxia` and the tall tile uses
`SM_Patch_MS_RoughMeadowGrassSkfjj`.

## Rebuild

Use system Python with NumPy, Numba and Pillow. Run from the repository root.
The first command is needed only if the source patches have changed.

```sh
python3 Tools/assets/build_arden_grass_patches.py
python3 Tools/assets/bake_grass_canopy.py
python3 -m unittest discover -s Tools/tests -p test_grass_canopy.py
```

The defaults read `Intermediate/ArdenGrassPatches` and the Arden folder of the
opaque source batch. For a separate CPU machine, pass `--patch-root` pointing
to the manifest and the two named GLBs, and `--albedo-root` pointing to the
folder containing `<pack>/T_<pack>_Opaque_B.png` for each pack. The generated
PNGs and measurement manifest live in `SourceAssets/generated/grass_canopy`.
That directory is ignored by Git, so include it in asset transfers.

## Texture contract

Import as linear RGBA data. Use wrap addressing, ordinary averaged mips and
four-channel compression. Disable sRGB, normal-map interpretation and alpha
coverage remapping. Coordinate scale is one repeat per 28.8 metres. Each of
the 1024² output texels covers 2.8125 cm and integrates 64 subpixel samples.

| Channel | Meaning | Decode |
|---|---|---|
| R | Fraction of overhead rays whose first hit is grass above the soil | Use directly |
| G | Coverage-weighted height of visible leaves | Divide by R and multiply by 0.45 m for meadow or 1.10 m for pasture |
| B | Coverage-weighted occlusion, with 0 open and 1 fully shaded | Divide by R |
| A | Coverage-weighted linear Rec. 709 luminance from the opaque albedo | Divide by R |

Filter first, then divide. Where R is close to zero, use the stand means
below to avoid amplifying quantization noise. For precise mixed heights,
multiply each G by its own height scale before blending, then divide by the
blended R. The height scales are encoding bounds. A ray often lands on a low
leaf even in tall grass, so the visible mean is below the tallest blade.

| Stand | Mean R | Visible height | Occlusion | Luminance | Angular factor |
|---|---:|---:|---:|---:|---:|
| Meadow | 0.522324 | 0.06344 m | 0.51365 | 0.24299 | 0.704 |
| Pasture | 0.382428 | 0.30490 m | 0.50770 | 0.14772 | 1.161 |

Each patch gets a random yaw, ±13% horizontal cell jitter, 1.15 horizontal
scale, 0.916–1.084 vertical scale and 22 mm of sink. The projection wraps
individual ray hits around tile boundaries. A second pass measures sky access
from 16 directions, weighted by each two-sided leaf's normal. The B channel
stores one minus this visibility times a root-to-tip factor of
`0.8 + 0.2 * mean_vertex_alpha`. Each species has its own texture atlas.

## Oblique viewing

The bake measures ground concealment at eleven viewing elevations including
overhead. The manifest stores the samples as pairs of absolute view/ground
normal cosine and projected cover, plus a fitted angular factor. The following
form keeps the measured stand mean when the renderer switches mip levels.

```hlsl
float mu = saturate(abs(dot(viewDirection, groundNormal)));
float path = sqrt(1.0 + k*k*(rcp(max(0.0025, mu*mu)) - 1.0));
float locallyCovered = saturate(R * density);
float meanCovered = saturate(meanR * density);
float concealment = 1.0 - (1.0 - locallyCovered)
    * pow(max(0.0001, 1.0 - meanCovered), max(0.0, path - 1.0));
```

The first intersection uses the local texel. The extra path through the
stand uses its mean coverage. At full density the fitted mean differs from
the measured values by at most 0.49 percentage points for meadow and
0.75 points for pasture. Additional biome masks can reduce coverage.
