# Tern House in Meridian NEXT

The lobby under the green and brass marquee opens straight off Crown Quay. The reception bell is on the left of the key book. The public stair is behind the desk on the right. There are 16 more branches in Hillside Old Town and the starport district. Each takes the place of an existing walk-in hotel on its original plot.

## What to try

- **Arrive from the street.** Launch with `-StartPort=Meridian -MeridianNext`. The Crown Quay hotel is at site coordinates (135.104, 251.459, 6.476) m. The `tern_street` marker is outside the door. Enter, turn left for breakfast or right for the pilots club. Look at the brass chart, tide book in the upstairs library or log at the roof telescope and press **F**.
- **Take a key.** Speak to the desk clerk with **F** or aim down at the bell or key book. Room 201 is on the blue corridor one floor up. Room 302 is on the red corridor two floors up. Rooms 202 and 301 are occupied. A 120 cr deposit covers one room at a time. Check out at any branch for the full deposit. There is no overnight charge or automatic checkout.
- **Find First Light.** Ask about lost property after taking a key. Look on the leather case under the window in your room. Use the developing bench in the level 3 photo lab, inspect the result, then bring it back to the desk at the same branch. The family leaves a print in the lab. Checking out early returns unfinished work to reception.
- **Complete the guest album.** Look at the object by the sitting room window and press **F**. You can close the album, study the object and try again. Wrong answers cost nothing. Each earned stamp appears above the chairs. Collect all four for a framed print. Both the album and the bedside planner list the nearest other studies. The bearing assumes you are facing the street from the front steps.
- **Mark another hotel.** Choose **MARK** beside a study to follow directions to its receptionist. **CLEAR** removes the marker. A meeting, introduction, letter, active visitor or another set of directions takes priority. Directions fall back to a bearing if a connected walking route is unavailable. At Crown Quay the next pair of studies are about 1.56 km away at plot 6432. Plot IDs remain stable when the instance array changes.
- **Use your room.** The bedroom chest takes 32 kg. A desk can return luggage stored at its branch, including after checkout. The bathroom tap runs while you wash. The board by the bed shows local time, the direction of the next study, ship distance, cargo, fuel, luggage and active job deadlines. You can set a 30 local minute departure reminder.
- **Rest.** Confirm a 15 local minute rest to recover up to 20 health. This runs for 12.5 seconds of play at the current world clock rate. The world and deadlines keep running. Walking away, getting hurt, losing the key, entering another menu or answering a call interrupts the rest.

A save keeps the key, deposit receipt, photographic plate, returned print, album stamps and luggage. The wallet already reflects the deposit. Loading never deducts it again. Old saves start without guest records. The reminder, directions, running tap and partial rest do not persist. A player left inside after losing the key can walk out and the door locks again behind them.

## Build and deployment

This layer requires the generated NEXT streets, their matching city interior manifest and the current modular libraries. The street survey also checks the neighbouring Saffron and Winter Garden overlays when installed. Run from the repository root.

```sh
python3 -m Tools.sites.city_gen_v2.guesthouse.build
python3 Tools/unreal/import_tern_house.py
python3 -m unittest Tools.tests.test_guest_stay Tools.tests.test_tern_house
```

The first command produces `SourceAssets/generated/loc_kit/tern_house/` and `Content/Places/meridian_next_tern_house_v1.json`. Use `--existing` to repeat the survey with the same source meshes. The standalone import command checks the kit. On the GPU editor host use `-ExecutePythonScript=<project>/Tools/unreal/import_tern_house.py`. Expect 36 visual modules including six glass overlays and 26 paired collision modules under `/Game/Art/Modular/TernHouse`.

Stage the JSON with `meridian_next_v2.json` and `CityInteriors/meridian_next_v2_interior_manifest_v2.json`. The loader checks the hash of the latter file, all 62 mesh packages, street anchors, staff and room records before changing the live site. If any input is missing the original NEXT lobbies stay in place. Use `-LegacyTernHouse` for that comparison. Original Meridian is unaffected.

The 17 branches share a 20 m by 18 m footprint, three enclosed floors and a public roof garden. Each branch has 29 room records, 15 sliding doors, 17 pieces of registered furniture, 41 short-range lights in the streamed interior and one exterior lamp. The layer adds 1,037 pedestrian links and 68 people using staff IDs 8000–8067. The Crown Quay clerk retains staff slot 76. Public paths end at guest doors. Guests have exclusive access to the sitting room seats. The roof variants, curtains, interiors and planted terraces are instanced. The replacement W06 waterfront tile removes the baked hotel roof and windows while preserving the surrounding triangles and collision.

## Verification

Source checks cover all 17 street approaches plus the oblique Crown arrival, the W06 triangle comparison, furniture stands, resident routines, closed door barriers, open routes on all four levels and the visible and collision geometry of six flights of stairs. The current export has 11,766 street samples, 43,284 interior route samples, 968 standing point checks and 1,200 interaction rays across four room variants. The maximum step is 24.31 cm outside and 17.4 cm inside. The minimum surveyed headroom is 2.192 m. These are offline measurements.

Run the packaged game with `-AutoQA -MeridianNext -AutoQASuite=tern_house` for the eight checks below. Start with an unbooked room ledger and the ordinary starter inventory. The normal run uses residents. A separate `-NoNpcs` run exercises the self-service alternative. Look for `[tern] 17 hotels, 68 guest doors, 68 residents, 1037 links` and `[tern] fitted 17 walk-ins, 68 suites`. Extra stills start with `tern_`.

| Case | Expected outcome |
| --- | --- |
| 200 | Walk in from Crown Quay, take a key and check out with exactly one charge and refund |
| 201 | Cross the breakfast salon and pilots club, read the chart, visit laundry and kitchen |
| 202 | Test both occupied and vacant locked doors, including physical contact |
| 203 | Take room 201, search for the plate, try the album twice, develop the print and return it |
| 204 | Use the bell, climb to 302, wash, inspect the model, plan departure, confirm rest, store and reclaim an item |
| 205 | Walk to the library and open the tide book |
| 206 | Walk up 72 risers without relocation, then read the rooftop log |
| 207 | Start in an occupied room without a key, leave and verify the locked door resists re-entry |

The engine test `SpaceGame.Meridian.TernHouse` covers manifest parsing and a JSON save round trip. Native tests cover duplicate actions, malformed receipts, stale keys, album answers, guide ownership, interruptions and older saves. A packaged run is still required to verify control, appearance and frame times.


### The public stair

In the populated 04_12 run the lobby refund, public rooms, suite locks, First Light, tide book and emergency egress passed. First Light completed all 63 walking marks over 149.5 m, climbed 8.21 m, developed the photograph and earned the stamp after a retry. The room 302 and rooftop walks stopped at people who had settled on the stairs. The 17 cm rise exceeded their 16 cm foot limit, and the waist probe could also catch the tread after the one being climbed.

The 04_13 candidate measures the stair in each hotel's own frame. Pedestrians on the flights can climb one riser at a time, walk clear of an abandoned errand and step aside for somebody going the other way. Breaks and conversations start on the galleries. Use `python3 -m unittest Tools.tests.test_guest_stair` to check the dimensions against the exported steps and exercise the native walking profile.

On cases 203, 204 and 206, compare `max_floor` with `tread`. The first measures the straight line between waypoints. The second measures the rounded sole of the capsule against the individual step edges. The previous maximum deviation from the line was 30.6 cm. Both height gates remain active. The same cases now check the player's gaze up the stairs, down on a return trip and the duration of any stationary group on the steps.

On the populated 04_13 replay all eight action checks passed, with frame-time warnings. The desk refunded the 120 credit deposit on both long walks. The 66-mark after-hours visit covered 127.7 m, moved luggage twice, washed and rested, then checked out. Both the east suite and First Light reached a maximum tread error of 2.4 cm, with no stationary group blocking the steps. The 30.7 cm maximum against the straight waypoint line remained visible in the report. The rooftop walk covered 66 m and climbed 12.26 m.
