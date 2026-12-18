# SourceAssets/space

Sky and sun imagery from public sources. The downloaded files are fetched by
`Tools/assets/fetch_space.py` (sha256-checked, skips files already present). The two
`starmap_*.png` files are derived locally from the EXR files; see "Derived files".

## Star maps: NASA SVS "Deep Star Maps 2020"

- Source page: https://svs.gsfc.nasa.gov/4851 (released 9 September 2020, visualisation by Ernie Wright)
- Licence: NASA SVS media, public domain (not copyrighted; NASA asks for a credit line).
  The star positions and colours come from the ESA Gaia DR2, Hipparcos-2 and Tycho-2 catalogues;
  ESA asks for the credit "ESA/Gaia/DPAC" wherever Gaia data is used.
- Required attribution text (as given on the source page):
  **NASA/Goddard Space Flight Center Scientific Visualization Studio. Gaia DR2: ESA/Gaia/DPAC.**
- Format: OpenEXR, half float, linear Rec.709, RGBA (alpha is 1 everywhere), zip compressed.
  All values lie in 0..1: the maps are linear but not high dynamic range, bright stars are clipped at 1.0.
- Projection: plate carrée (equirectangular), celestial coordinates (ICRF/J2000 right ascension and declination).

| File | What it is | Resolution | Size | Direct URL |
| --- | --- | --- | --- | --- |
| `starmap_2020_8k.exr` | Full star map: bright stars plus Milky Way | 8192 x 4096 | 130,530,278 bytes (124.5 MiB) | https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/starmap_2020_8k.exr |
| `starmap_2020_4k.exr` | Same, lower resolution | 4096 x 2048 | 35,997,085 bytes (34.3 MiB) | https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/starmap_2020_4k.exr |
| `milkyway_2020_8k.exr` | Milky Way background only: the star map without the bright (Hipparcos and Tycho) stars | 8192 x 4096 | 137,307,727 bytes (130.9 MiB) | https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/milkyway_2020_8k.exr |
| `hiptyc_2020_8k.exr` | Bright star foreground only (Hipparcos and Tycho stars) on black | 8192 x 4096 | 50,588,860 bytes (48.2 MiB) | https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/hiptyc_2020_8k.exr |

The same page also has 16k (423 MiB), 32k (1.4 GB) and 64k (3.8 GB) versions of every layer, and a second
set in galactic coordinates (`*_gal.exr`, Milky Way running horizontally through the middle). They were
not downloaded.

Brightness differs between resolutions: each pixel holds the light of the stars that fall in it, so the
4k map's background is about 4 times brighter than the 8k map's (median of the brightest channel
0.0081 against 0.0017). Expect to use a different intensity multiplier per resolution when using the EXR files.

### Orientation (checked against the downloaded images)

- North celestial pole is the top edge, south celestial pole the bottom edge. The celestial equator is
  the horizontal centre line.
- The image is centred on right ascension 0h, and right ascension increases to the LEFT. With u from 0
  (left) to 1 (right) and v from 0 (top) to 1 (bottom):
  `u = (0.5 - RA_degrees / 360) mod 1`, `v = (90 - Dec_degrees) / 180`.
- That is the sky as seen from INSIDE the sphere, which is what a sky dome needs. The image must appear
  unmirrored to a camera inside the sphere. A sphere mesh whose UVs are laid out for viewing from outside
  (such as the engine's basic Sphere with a two-sided or inverted material) shows it mirrored from
  inside; flip U (`u -> 1 - u`) in the material or mirror the mesh in that case.
- Quick check after import, looking at Orion with north up: orange Betelgeuse is upper LEFT of the belt,
  blue-white Rigel lower RIGHT, Sirius further down to the left, Aldebaran and the Hyades up to the right.
  If Betelgeuse is upper right, the map is mirrored.
- Galactic centre (Sagittarius A*, RA 17h45.7m, Dec -29.0 deg) is at u = 0.760, v = 0.661: three quarters
  of the way across, below the centre line. In pixels from the top-left: about (6226, 2708) in the 8k
  map and (3113, 1354) in the 4k map. It is the brightest, widest part of the Milky Way band, in the
  right half of the image. The Milky Way forms an arch that peaks near the top centre-left and dips to
  the bottom at both sides.
- The Large and Small Magellanic Clouds are near the bottom, left of centre (u about 0.28 and 0.46, v about 0.89).
- The celestial equator is tilted 23.44 degrees to the plane of the solar system. For a scene whose
  reference plane is the ecliptic, tilt the sky sphere by that angle about the axis through the image
  centre (RA 0h, Dec 0, the vernal equinox). The north ecliptic pole (RA 18h, Dec +66.56 deg) is at
  u = 0.750, v = 0.130; the north galactic pole is at u = 0.964, v = 0.349.
- The oval smears along the top and bottom edges are the projection stretching stars near the poles,
  not galaxies.

### Derived files

Made from the EXR files with Blender 5.2.1 (headless, numpy on the pixel buffer, saved through
`Image.save_render` with the Standard view transform, so the PNG data is sRGB encoded). Same
orientation and pixel grid as the EXR files, no resampling. Import into Unreal as sRGB colour textures.

| File | Made from | Processing | Resolution | Format | Size |
| --- | --- | --- | --- | --- | --- |
| `starmap_8k.png` | `starmap_2020_8k.exr` | +2 EV with a soft shoulder, see below | 8192 x 4096 | PNG, 16 bit per channel RGB, sRGB | 175,417,177 bytes (167.3 MiB) |
| `starmap_4k.png` | `starmap_2020_4k.exr` | none (straight conversion) | 4096 x 2048 | PNG, 16 bit per channel RGB, sRGB | 44,506,497 bytes (42.4 MiB) |

Exposure used for `starmap_8k.png`: with `L = max(R, G, B)` per pixel on the linear values,
`RGB_out = RGB * (1 - exp(-4 * L)) / L`. Faint values are multiplied by 4 (2 stops), which brings the
8k map's background to the level of the 4k map (median 0.0067 against 0.0081 linear) so the faint
Milky Way survives 8-bit texture compression; bright stars roll off towards 0.98 instead of clipping,
and keep their colour because all three channels are scaled together. The 4k map is already that bright
and was converted unchanged. Reloading each PNG and comparing with the intended linear values gave a
maximum error of 0.00003.

The Milky Way-only and bright-star-only layers were left as EXR only.

## Sun surface: Solar System Scope

- Source page: https://www.solarsystemscope.com/textures/ ("Sun", in the "Sun, Moon and Stars" group)
- Licence: Creative Commons Attribution 4.0 International (CC BY 4.0),
  https://creativecommons.org/licenses/by/4.0/ . The page states: "Distributed under Attribution 4.0
  International license: You may use, adapt, and share these textures for any purpose, even commercially."
- Required attribution text (credit must be shown, for example in the game's credits, and changes to
  the texture must be indicated):
  **Sun texture by Solar System Scope (https://www.solarsystemscope.com/textures/), licensed under CC BY 4.0.**
- Projection: equirectangular, 2:1, wraps horizontally. No baked lighting or shading (it is an emissive
  surface map); the brighter bands along the top and bottom edges are the polar regions. It is an
  artist-made map styled after solar imagery, not a direct observation.

| File | Resolution | Format | Size | Direct URL |
| --- | --- | --- | --- | --- |
| `8k_sun.jpg` | 4096 x 2048 (see note) | JPEG, 8 bit RGB | 3,696,361 bytes (3.5 MiB) | https://www.solarsystemscope.com/textures/download/8k_sun.jpg |
| `2k_sun.jpg` | 2048 x 1024 | JPEG, 8 bit RGB | 822,427 bytes (0.8 MiB) | https://www.solarsystemscope.com/textures/download/2k_sun.jpg |

Note: the file the site serves as `8k_sun.jpg` ("Ultra resolution") is 4096 x 2048 pixels, not 8192 x
4096. It is the highest resolution sun map the site offers; the filename is kept as downloaded.

## Not obtained

- A public-domain NASA equirectangular map of the visible solar surface: a keyword search of the NASA
  SVS catalogue (sun map, solar surface texture, SDO synoptic, sun cylindrical) turned up none. The
  only full-sun map it returned is an extreme-ultraviolet synoptic sequence (SVS 3505), not a
  visible-light surface texture. Other NASA sites were not searched.

## Other bodies of the system: Solar System Scope

Same source and licence as the sun map (https://www.solarsystemscope.com/textures/, CC BY 4.0,
attribution required: "Textures by Solar System Scope (https://www.solarsystemscope.com/textures/),
licensed under CC BY 4.0."). All 4096 x 2048 equirectangular unless noted.

| File | Used for |
| --- | --- |
| `8k_jupiter.jpg` | the ringed giant Brannoch (recoloured in its material) |
| `8k_saturn_ring_alpha.png` (8192 x 500) | Brannoch's rings: density across the ring, inner edge at the left |
| `4k_ceres_fictional.jpg` | the moon Pale |
| `4k_makemake_fictional.jpg` | the inner world Cinder |
