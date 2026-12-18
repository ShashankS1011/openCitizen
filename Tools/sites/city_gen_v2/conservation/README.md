# Fitted architecture for Meridian NEXT

In a new campaign use `-MeridianNext -StartPort=Meridian`. A saved campaign resumes at its previous berth. The arrival view faces the Wyvern. Walk aft beyond the ramp and follow the paired lines towards **Crown Quay**. The two side passages lead through the glazed markets. Everything in this layer is visual. The underlying doors, collision, streets, light controls, furniture and resident IDs belong to the existing city.

## Street-level inspection

Coordinates are site-local metres. The last column lists existing review routes. Check the same scene and time of day with `-NoMeridianFinishes` to see what the finishes add.

| Position | Look for | Existing review |
| --- | --- | --- |
| Crown Quay, 213, 214, 6.36 | Flush tiedowns and scuppers, covered ticket machines, the radial boarding hall and the two market roofs | First pad, 170 |
| Archive Way, 400, 880, 11.4 | Worn crossing bars, cambered kerb inlays, terraces, the dormer and louvres on the adjoining biosphere | 292–293, 306 |
| Folio entrance, 431, 897, 13.3 | Bronze portico, clock, upper galleries, acoustic roof, lit study and survey rose | 294–296, 307 |
| Courts, 520, 880, 11.5 | Dropped kerbs and flush drains beside the second crossing | 297 |
| Third Bell, −351, 812, 23.7 | Shutters, hanging greenery, rain chains, garden lanterns and overhead lamps | 298–301 |
| Civic Mail, −64, 349, 3.78 | Open shutters and doors, sorting room fittings and task lights | 302–305 |

## Build and verification

From the project root, with the existing NEXT and street kit sources available, run the following commands to regenerate the kit and verify placements.

```sh
python3 -m Tools.sites.city_gen_v2.conservation.publish
python3 -m Tools.sites.city_gen_v2.conservation.publish --check
python3 Tools/unreal/import_meridian_finishes.py
python3 -m unittest Tools.tests.test_meridian_finishes
```

For a target material inventory check, pass `--materials` followed by the editor's material list to the import script outside Unreal. In the editor run the same script via `-ExecutePythonScript=/absolute/path/to/Tools/unreal/import_meridian_finishes.py` with the existing orbital and modular import helpers alongside it. Stage the complete `SourceAssets/generated/loc_kit/meridian_finishes/` directory including the manifest. Cook `/Game/Art/Modular/MeridianFinishes` and stage both `Content/Places/meridian_next_finishes_v1.json` and `Content/Places/meridian_next_streets_v1.json`.

Meridian NEXT reads the layer only after the host streets pass validation. Missing modules leave the host layout intact. The startup log for the complete set is `[meridian-finishes] 19 modules, 89 fittings, 80 lamps`. Two modules hold the clear glass separately. The remaining 17 are opaque. No mesh in this folder has a collision companion. The 80 unshadowed light panels use the existing panel renderer and its distance fade.

The CPU suite checks the published checksums, per-material limits, fitted triangular surfaces, the landing envelope, aisles and every bay crossing. It sweeps the composed visual geometry of public routes and staff posts, seated sight lines and all seven streets. Run the host [street tests](../streets/README.md) alongside this suite to verify the existing collision companions. Engine shading and performance need a cooked comparison.

The follow-up to build 17 puts five warm diffusers under the library mezzanine and a pair of small chart lights at opposite ends of the aisle. The lower plate and ribbing follow the 4.87 m underside beneath the upper press. All lights have a reach under 3.8 m. The courtyard palms now pick up the three physical crown shafts of each host planter. Only the reading-room and palm meshes changed, so the same importer updates them by stamp. Review 292 and 296 from the public walk to check the foliage moving past the eye and read a book under the new fixtures.
