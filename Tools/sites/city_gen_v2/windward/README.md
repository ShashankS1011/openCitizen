# Windward

Windward is the outer masonry, steel, trim and glazing for seven existing
Meridian NEXT shell types. Six tower profiles and three residential variants
share an opaque interior material. The material is limited to blind windows
in those nine assets. The arcade, homes, street doors and navigable spaces
continue to use their real interiors. Do not use a sealed window at a portal.

## Rebuild

Run these commands from the repo root with NumPy, SciPy, Pillow and a
C++17 compiler. The desktop renderer is a CPU tool. It takes the current
room dimensions, two object sets and local lamps on stdin. No game or
device context is needed.

```
python3 -B -m Tools.sites.city_gen_v2.windward.atlas --publish --samples 6
python3 -B -m Tools.sites.city_gen_v2.windward.publish --publish
python3 -B Tools/unreal/install_meridian_bays.py
python3 -B Tools/unreal/import_meridian_windward.py
python3 -B -m unittest Tools.tests.test_meridian_windward
```

To distribute the same kit to several source libraries, append
`--also-verify /path/to/other/SourceAssets/generated` to the second command
for each revision. It must contain the six MC6 GLBs and both regular
and fitted crescent shells under the same relative paths. The packaged
Linux revisions include trim absent from some of the authoring meshes.
The exporter stores a per-variant SHA-256 and measured depth range for
each revision after probing the façade at nine positions per pane.
The import step rejects a shell that was never measured. Re-run the
survey instead of adding individual hashes manually.

In the target Unreal editor run `install_meridian_bays.py` then
`import_meridian_windward.py`. The original host collision and distance
fields stay authoritative. The new parts have a 1.25 mm Nanite position
grid. PBR slots use their imported materials. The HISM overrides only
the dedicated pane slot.

## Check in the player

With Meridian NEXT and the street layer loaded, use the `windward_survey`
suite for cameras 492–495. Record a control and then repeat with
`-MeridianWindward`. Add `-NoMeridianBays` to the latter for a control
with conventional glass and identical frames. Add `-WindwardTravel`
with `-AutoQAClips=492,493,494,495 -ClipSeconds=3.8 -ClipFPS=30` to
cross the room sightlines in motion. Check distribution, shallow-angle
reflections, rail occlusion and loss of detail at distance. The action
probe checks the actual materials, cameras and correspondence of all
in-world transforms with the original hosts.

## Projection

For each opening, encode the room number and blind in whole UV pairs.
The fractional coordinates preserve room proportions by cropping to the
physical aperture. A ray from the pane intersects the nearest wall,
floor or ceiling of the room. A second sample at the near furnishing
plane is composited over that perspective. All sampling stays within
dilated per-room gutters. This is a two-plane approximation, so close
walkable displays should use physical objects.

The box intersection follows Joost van Dongen's
[Interior Mapping paper](https://www.proun-game.com/Oogst3D/CODING/InteriorMapping/InteriorMapping.pdf).
The room meshes, light transport, two projections and blind materials
are generated here.
