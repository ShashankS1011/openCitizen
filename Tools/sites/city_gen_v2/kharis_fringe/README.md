# Mos Karris outside the wall

The outer workshops are an optional layer on the original Mos Karris survey. Travel out of the northern gate to the blue filter gallery and dew combs. West of the old wall, stripped keels, lifting rings and dismantled hulls occupy a lee bank. Low basins feed the stills in the south. At the exchange, high shade shelters carry openwork shutters and cloth above the stacks. Broken windbreaks, drying kilns and scree fade back into the moving sand. The gaps between these places follow the existing traffic, landing and dune reservations.

## Build

From the root, use the city generator's normal Python environment, including NumPy, SciPy and Pillow. Use the Mos Karris v4 survey, seed 202612, the current Medina sidecars, the caravan plan and the existing location kits.

```sh
python3 -m Tools.sites.city_gen_v2.kharis_fringe.build
python3 -m Tools.sites.city_gen_v2.kharis_fringe.wear
python3 -m Tools.sites.city_gen_v2.kharis_fringe.build --check
python3 -m Tools.sites.city_gen_v2.kharis_fringe.wear --check
python3 -m Tools.unreal.import_kharis_fringe
python3 -m unittest Tools.tests.test_kharis_fringe Tools.tests.test_kharis_fringe_wear
```

The first command generates 18 paired render and collision GLBs and a manifest in `SourceAssets/generated/loc_kit/kharis_fringe`. It also writes `Content/Places/CityInteriors/mos_karran_fringe_v1.json`. Use `--layout-only` to recompute the survey from the installed GLBs. The layer uses existing kit materials. Each occupied piece has a deep foundation. Under-canopy loads have their own clearance checks against both rendered and physical surfaces.

The second command is optional. It writes `SourceAssets/generated/kharis/Wayfield_Fringe.png` and `.json` next to the existing Wayfield. A is compacted yard soil. R, G and B remain identical to the pre-existing RGBA8 survey at source resolution. Occupied 4×4 source blocks, including the original traffic, gravel and yard coverage, are protected. The lowest 22 codes of wind-only G can overlap the new work. The shader's existing filtering and coarser mips can mix nearby pixels at the borders. The new alpha occupies 64,137 texels between radii 338 and 524 m. The map and sidecar fingerprints belong together.

## Install and compare

Run `Tools/unreal/import_kharis_fringe.py` in the editor for the Nanite pieces and their paired solids. The package directory is `/Game/Art/Modular/KharisFringe`. Include all assets and the JSON sidecar in the build. The CPU invocation above runs source checks only.

For the soil pass, first build the current universal and biome ground materials. Then run `Tools/unreal/install_kharis_fringe_wear.py` in the editor. Rerun after changes to either parent. This creates independent `M_PlanetGround_Yards36` and, when present, `M_PlanetGround_Desert34_Yards36` copies. Each keeps the parent's shader program and sampler layout and substitutes the extended map on the original Wayfield input. The extra resident 4K mask takes about 21 MiB with BC3 and mips. Compacted areas can activate the existing track shading. Only the corresponding selected parent near Mos Karris can use the extension. Alternate ground programs and terrain material overrides retain priority.

* Use the normal Medina craft layer for both takes. Hold the other city and biome flags fixed.
* Compare the control to `-KharisFringe`. Use `-KharisFringe -NoKharisFringeWear` to isolate the geometry and grading. The old caravan mode bypasses the wear pass.
* The existing terrain, walking and placement systems read the same revised grid. The patch edits 6,671 full-weight heights on a 4 m grid. Original weights, all other terrain values, collision routes and clearing IDs stay intact. Local adjustments range from a cut of 1.63 m to a fill of 2.715 m. Mesh layouts or old heights that fail the runtime checks keep the original approaches.
* With track sweeping enabled, occupied footprints add 794 narrow bands to the existing plant and stone exclusion index. Small gravel remains. The broken bank, shale and rampart receive no extra bands.
* Use `kharis_fringe` on sheet 97. Shots 460 to 463 cover glasswater, the filter run, the lift ring and the salt exchange. Each has a fixed site-space camera across all three takes. Look for `fringe_ok=1`, `models=18`, `placements=237`, `seated=4` and, when installed and enabled, `wear=1`. The wear bit is reported independently from the geometry pass. Compare 18 for the skyline.

CPU checks verify the generated pairs, material inventory, physical contacts, routes, flight margins, old heights and map bytes. The editor test double checks graph ownership, pin order, optional biome parents and repeat installation. Only live shots can verify the selected package, rendered terrain LOD, final shadows and collision in play.
