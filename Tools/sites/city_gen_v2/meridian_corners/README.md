# Meridian NEXT corner premises

Each property occupies the turn between two public frontages. It can meet the
next building along both party lines. The ground floor is a real walk-through
with a separate turn to the counter. The upper windows use Windward room charts
and are sealed. The ground-floor seating and the three ceiling light positions
are recorded in the asset manifest. Product models are scenery.

| Item | Square lot | Top of highest fitting | Street doors | Minimum elbow width |
| --- | --- | --- | --- | --- |
| cr48_optician | 6 m | 11.75 m | 1.9 m | 1.72 m |
| cr48_tea | 6 m | 14.5 m | 1.9 m | 1.72 m |
| cr48_observatory | 10 m | 20.8 m | 2.4 m | 2.1 m |
| cr48_sailhouse | 10 m | 17.6 m | 2.4 m | 2.1 m |

## Placement

The pivot is at the centre of the property on the terrace datum. The first
public face looks along −Y and the second along +X. The −X and +Y walls can
meet a neighbour. The floor surface is at +0.04 m with a skirt to −0.76 m.
Both art and collision remain in the square up to the height in the table.

`exits` gives the two property line connections. Each opens midway along its
own edge. `doors` gives the reveal 0.317 m in from the line. The centre of
the site is on the main walk, where the service route branches off. The
published paths include swept width and height. Keep the approaches open
through any external frontage, path, pavement dressing and lot rotation.
The curved inlay is also walkable. Its centre is given by `court.turn`.

## Generation and validation

Run these from the repository root. The inventory-only mode is suitable for
planning the block before building any meshes.

```sh
python3 -B -m Tools.sites.city_gen_v2.meridian_corners.kit --inventory /tmp/corners48.json
python3 -B -m Tools.sites.city_gen_v2.meridian_corners.kit
python3 -B Tools/unreal/import_meridian_corners.py --inventory /tmp/corners48.json
python3 -B -m unittest Tools.tests.test_meridian_corners
```

Generation uses the common Meridian beacon writer and the frontage kit.
Import from Unreal with `Tools/unreal/import_meridian_corners.py` after the
canopy leaf material, the Night Lane light instances and Windward are
installed. Visual meshes and custom paired collision meshes land in
`/Game/Art/Modular/MeridianCorners`. Use the Windward room material on the
published bay section when placing the primary mesh.

