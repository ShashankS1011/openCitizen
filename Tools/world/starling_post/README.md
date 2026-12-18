# Starling Post

The **Skylark** is a free passenger and mail shuttle between [Highport](../orbital_decks/README.md) and [Meridian NEXT](../../sites/city_gen_v2/MERIDIAN_NEXT.md). It uses the normal station, planet, street and lift geometry throughout the crossing. The two endpoints and the vehicle are an optional layer. Enable them with `-MeridianNext -StarlingPost`. A new game can start at Hangar 01 with `-StartPort=Highport` or on the quay with `-StartPort=Meridian`. An existing campaign retains its own berth.

## Taking the flight

- **At Highport**, follow the blue hangar edge to the Galleria. Take the glass skyway or use the train to Rim Transfer. Follow the Meridian sign at Gate 3. The letterpress is behind a glass partition on the left as you face the sorting hall.
- **At Meridian**, go to Capital Quay. Take the lift from Spice Pier to the Lantern Room and follow the Highport sign through the newly opened bay. The artwork in the arcade here comes from the paper loft.
- **Board under the clock.** Go through the two open doors. Walk to the red chair at the nose and face the number 01 on its back. Press **F** or **E** to accept the destination shown. You can stand to cancel before closing starts. A person in the cabin aisle or between the gates holds the flight. If the doors are closing they reopen fully.
- **Look around.** Both routes have an 84 second airborne leg. The car backs onto its berth after turning in open sky. The landing gear retracts and the cheek shields move during the atmospheric portion. Look down at either brass dial beside the windscreen and press **F** for the illustrated flight card. Check the distance, local arrival time, transfer directions, your ship and any letter you are carrying. Escape or Tab returns to the window. This card closes automatically on landing.
- **Leave after the chime.** Press **F** to stand in the aisle, turn around and walk through the gate. The same seat works in the other direction. There is no reservation, fee or limit on return flights. You can also leave by your own ship and find a free service at the other end.
- **Controller input at the seat.** Use the south face button to board when the prompt is up. The right stick looks around, the south button reads a dial, the directional pad changes the selected row and the east button closes the card. Either face button lets you stand when the doors are fully open. Ordinary walking and dialogue retain the game's existing controls.

Your own ship stays at its pad. The flight card and the brass timetables at both ends list the berth and distance from the hall. A separate arrival never moves or sells the parked ship. A hidden site retains its deck collision when supporting a landed, unpiloted ship so it can keep testing the surface under the gear. Only the occupied vehicle travels. The rest of the terminal, crew and crowd keep their normal visibility limits.

## An optional first flight cover

Ask the postmaster about carrying the first envelope. The cousins make their own stamps and paper. Either can issue the cover. The blue ring comes from Highport and the red tower from Meridian. Carry the envelope aboard, deliver it to the other postmaster, take the reply back and have the original clerk frame the pair. Look at the case by the arrivals door for the result. The clerk's paper workshop or letterpress colleague also answers questions about the process.

A completed crossing is required for each delivery. Reaching the same desk in your own ship does not earn a mark. The first case has a self-service option when the desk is unattended, including `-NoNpcs`. The case is separate from the timetable and cockpit instruments. No letter is needed to travel. Losing the character clears a pending letter. The framed pair persists.

The optional save field `starling_first_cover_v1` stores the issuing desk, completed crossings and exchange state. The two values for each stage distinguish the point of origin. A save made without the kit preserves a prior cover. A missing, fractional or unrecognized value starts the archive empty. Seats, temporary menus and travel in progress do not persist.

## Generate and install

Start at the repository root with the existing modular kit libraries, both station reports and Capital Quay. The compiler uses Python, NumPy, SciPy and Pillow. It checks the installed host meshes, the public walking network, the furniture positions and both collision and render geometry.

```sh
python3 -m Tools.world.starling_post.kit
python3 -m Tools.world.starling_post.build
python3 Tools/unreal/import_starling_post.py
python3 -m unittest Tools.tests.test_starling_post Tools.tests.test_shuttle_course Tools.tests.test_shuttle_cabin Tools.tests.test_capital_arrival
```

The first command produces `SourceAssets/generated/loc_kit/starling_post`. The second produces two host-bound reports in `Content/Places`.

| New report | Matching host | Replaced bay |
| --- | --- | --- |
| `highport_starling_post_v1.json` | `orbit_highport.json` | Rim Transfer shell and glass |
| `meridian_next_starling_post_v1.json` | `meridian_next_capital_quay_v1.json` | Lantern Room shell and glass |

The standalone importer validates file signatures, material slots, moving meshes and collision pairings. Add `--materials path/to/package-list.txt` to check the target material inventory. In the project editor run `-ExecutePythonScript=<project>/Tools/unreal/import_starling_post.py` then cook `/Game/Art/Modular/StarlingPost`. Expect 26 visual packages including eight glazing overlays and 12 collision companions. Preserve both report files when staging. The original city and station reports stay untouched.

The live loader verifies both host hashes, the exact host instance and orientation, the 38 packages, furniture and marks before opening each bay. A port without its counterpart keeps its outer gate shut. Omitting `-StarlingPost`, opting out of NEXT, or using `-LegacyCapitalQuay` or `-LegacyOrbitalDecks` turns the additional route off.

Each port gets 15 fitted instances, 13 short-range lamps, 31 open pedestrian links, eight player marks and five residents with stable roster indices 9000–9004. The two public addresses of `starling_door` in right-handed site metres are (430.39, 59.408, −8.64) at Highport and (−745.1789, −110.4509, 18.672) in Meridian. Cabin +Y in Unreal points toward the nose. Before runtime conversion, +Y in the authoring frame points back to the port. Pedestrian routes end before the pressure gate.

Mechanical cues and the stereo cabin sound follow the doors, speed, altitude, gear and shields. The letterpress has a second knock mid-turn. Water drains over the loft table. Both workshops fall quiet during conversation. `space.FlightVolume` controls the passenger mix. `-NoShuttleAudio` disables these additional sounds independently.

## Verification

Current offline checks include 38,004 floor samples, a minimum clear radius of 44.83 cm, a maximum step of 8.6 cm, 20 lounge seats, 180 interaction rays and 180 canopy rays. Both pressure gates are checked for clearance and for actual separation between the platform and aisle when closed. The native test covers both route directions, irregular gate timing, reopening after a one-frame obstruction, a lost seat, look controls and old saves. The editor test `SpaceGame.StarlingPost.FlightCover` checks the JSON round trip.

Use `-AutoQA -MeridianNext -StarlingPost -StartPort=Highport -AutoQASuite=starling_post` with people for the complete visit. Use `-AutoQAStage=170` with the same feature flags for the initial Hangar 01 spawn. A fresh independent 211 can begin at Meridian with `-StartPort=Meridian`. With 210 and 211 in one run the return flight must carry the reply from the first.

| Case | Checked activity |
| --- | --- |
| 208 | Walk from the east platform to the postmaster and ask about the fare |
| 209 | Inspect the framed proof, visit the letterpress, speak to the printer and reach the glass gallery |
| 210 | Collect a new cover, board, fly down, check the card and parked ship, disembark, deliver and inspect the case |
| 211 | Carry the reply up, leave the flight card open through landing, stand, deliver and verify both framed marks |
| 212 | Walk from the Lantern lift past the astrolabe and ask about Spice Pier |
| 213 | Board from the side aisle and cancel before departure, then inspect a timetable |
| 214 | Walk into the paper loft, ask about the water bath and reach the compass overlook |
| 215 | Walk from Berth 02 past transfer control, check the timetable and step through both gates |

Both flight checks require a physical seal, uninterrupted seat contact, working free look, the normal interaction key, a valid aisle, arrival without falling, the same landed ship on its initial pad, unchanged credits and the destination clerk or self-service handoff. Look for `[starling] Skylark active=1`, the `starling_` stills and sheet 45. The offline tests do not certify runtime rendering, animation or frame rates.

### Reading the first flight results

In the 04_13 packaged run, case 213 boarded from the side, cancelled and returned through the gate. Case 215 passed the 62.9 m connection from Berth 02. The populated desk tests selected the correct spoken answers, but the automation expected a hotel receipt farewell. It stopped before boarding. The 04_14 test uses the same closing action as ordinary conversations and waits for a queued guide introduction. A full populated crossing still needs a packaged replay.

On the deck walks, `step` is the maximum three-dimensional distance travelled from one frame to the next. Check `rise` for vertical displacement, `stride` for horizontal displacement and `step_leg` and `dt` for the frame that produced the maximum. The original floor-height and distance checks remain enabled.
