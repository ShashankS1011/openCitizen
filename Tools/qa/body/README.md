# What of a body is inside what else of it

`body_check.py` measures, in cm3, how much of each arm is inside the trunk, the thighs, the head or the other arm, and the legs in each other.

- **Without the game**: `python3 Tools/qa/body/body_check.py --acts all --solve` plays every act of `SpaceDailyActs.h` in three outfits (`sweep.cpp`). `--acts sweeping` plays one. Leave out `--solve` to see the pose as it was written.
- **From the game**: run any stage with `-BodyTape`; it leaves `bodytape_<stage>.bin` beside the pictures. Then `body_check.py <that folder>`. `--before` measures the pose as it came to the last solve, `--act words` picks acts, `--csv` keeps every frame.
- `--draw 6 --out sheet.jpg` draws the worst ones in their real clothes: orange the left arm, green the right, red where a surface is cut.
- It fails (exit code 1) when 400 cm3 or more of an upper arm, a forearm, a leg or the weapon in hand is inside trunk, head or thighs for a quarter of a second: what anybody sees from three metres. Hands, fingers and sleeves do not count; `--fine` lists them, from 60 cm3.

How it measures: `bake.py` lays 34 planes round each part of the trunk and the legs of all 200 outfits (`SpaceBodyShapes.inl`) and five slices along each limb; `SpaceBodyShape.h` adds up what of each slice is behind the nearest plane, less what cloth and flesh give. `body_check truth` counts the same on the real mesh by winding number.
A weapon in the right hand counts too, as a bar from its butt to its muzzle. 
## The other kinds of fault (faults.cpp)

Contorted joints, legs, jumps, other people, loads, furniture, facing and people in the air stand in the same ranked list; `body_check.py -h` names them all. The last line of the output says how often `SpaceBodyPace.h` had to hold a joint back, for each stage: a joint that needs it often has a fault further up.

- **Set on drawings.** 96 poses were looked at, flagged and not, on 23 December. Natural, so quiet: arms crossed, hands clasped or behind the back, hands on the hips, one knee on the floor, wiping the brow, a long stretch, hands over the head in fright, aiming, reaching to the belt for a magazine. Wrong, so listed: an elbow over 47 degrees behind the chest at shoulder height with the hand hanging from it, a knee more than 140 degrees round from where the hips have it.
- The roll of a limb about its own length is `rolled` and is not counted: the drawings hardly show it.
- After a change of a limit draw thirty flagged and thirty others (`--draw`) and look. A check that cries at natural poses is read by nobody.
- Known bad ones that must stay listed: guards on their round (left arm in the belly), somebody lying on their side with a rifle (both knees), low cover with a pistol (right arm in the chest).
- About what people do rather than how they are bent: `found standing` (a sitter whose hips are over the seat and come down on it, over 9 cm), `to and fro` (round by 60 degrees and straight back, twice within 15 seconds, by somebody unarmed on their feet), `gets nowhere` (legs under way for over a second within 25 cm), `skates` (along at over 2 m/s with a knee on the ground). Nearly always the cause is in who sends them, not in the pose.
- `solve.h` runs the last solves of the source tree on a tape, so `--solve` says what a change will do before it is built. It is a replay: look at the game too.
- `joints.cpp` learns joint ranges from clips that pass this check.

`SpaceBodyHold.h` is the cure, run last on every body in the game (`-PriorBodyHold` turns it off).
People on the ground go past all of that; `SpaceBodyLies.h` lays their arms beside their legs (`-PriorArmsLie`).
After a new outfit: `garments.py`, then `bake.py`.

Two more, both on tapes (build lines at the top of each file):
- `palm_check.cpp`: do hands stay on what they hold? After every change of the last solves run it on the tapes of weapon_hold. It measures the palms: a hand
  that turns with its forearm keeps its wrist where it was, and once passed for a perfect grip while the palm was 3 cm off the weapon.
- `gait_check.cpp before|after`: people who glide on still legs, stand with a foot in the air, or slide on the foot that carries them.

Hands in pockets are inside the hips on purpose and are not counted. Legs are measured as legs: the two halves of a coat lie against each other at every step.
- `aim_check.cpp`: how far a raised rifle points from the chest, how fast it swings, how low the hips get in cover.
- `toe_check.cpp`: how much speed the swinging foot loses again just after toe-off (a hitch in every step; before 22 December 18:30 about 74 cm/s).
- `still_legs.cpp`: people who move on legs that keep one pose. Before 22 December 18:40 that was 53 % of the time for armed runners who are only looked at every few frames.
- `plant_check.cpp before|after`: how far the ball of a standing foot slides. Ordinary walkers: a median of 3 to 6 % of their pace. The older figure of `gait_check` (29 %) followed the ankle and says nothing.
- `spot_check.cpp`: people who walk or run on the spot, against something.
- `elbow_check.cpp`: elbows lifted to shoulder height by the solves (a cure for clipping that looks worse than the clipping).

## What moved: posture.py

A cure can bring in a fault that no limit knows. `python3 Tools/qa/body/posture.py <run folders>` compares how every act is held, part by part (where head, chest, hips, arms and legs point), with `posture_approved.json`, and lists the ten acts that moved most, whether or not a limit is broken. Every round prints it after the BODIES lines and keeps it in `<wave>/posture.txt`. A row is something to look at, not a fault.

- `since approved`: how far a part points from any way it pointed in the approved rounds.
- `by the solves`: how far the last solves push a part from the pose they were given; for a known act only what they do more of than when it was approved.
- `--approve` adds the acts of a round to what counts as good. Only after somebody has looked at its films, and only for the suites they looked at.
- `--solve` runs the last solves of this source tree on the tape, without the game.

The first approved set (23 December) is the poses of acts3, carry3, day1 and body5 with the solves of that day, run without the game. Fights are not in it yet.
- `held off` (faults.cpp): a sitter with the arm out straight to what it holds, for more than two seconds. SpaceBodyReach.h brings the trunk along.
- Switches of the replay (environment, with `--solve`): `NOHEFT`, `NOREACH`, `NOMANNER`, `NOSTANCE`, `NOSEAT`, `NOSTRAIGHT` leave out the weight of a load, the lean to far things, everybody's own carriage, the steps of standers, the legs of sitters, the straight leg of a stander; `AS=<number>` gives everybody another carriage.

## Two things on the tape since 23 December, late

- **At the change**: when the simple body somebody has from afar gives way to the one in full, the last pose of the simple one goes onto the tape as a frame of its own (label `as before|`). `tape.h` keeps these in `Changes`, apart from `Frames`, so no other tool meets them; `faults.cpp` counts what leaps in the first .4 s as `at the change`, a fault. A pose less than .15 s out goes through, a quarter of a step does not. Not measured: the height of the hips and the face.
- **Laid down**: people thrown or shot down are on the tape too (label `laid down|`). They were missing before, so counts of fights from before cannot be compared with later ones.

`cornerdip` counts slowings in mid-walk by how far the way turned (LIST=1 names them), `way <tape> <person> <from> <to>` prints pace and direction frame by
frame, `lodpace` compares the pace the legs are told with the way made (only for rounds at a fixed 30 frames a second).
- `draw_at.py out.jpg tape.bin frame:person`: one person at one moment, as the game had them and with the solves of the source tree. A number is not enough: a hand lifted off a wound into the air measured well and looked wrong.
- `hops.cpp`: people who stand and in the next frame go at walking pace. The leaps of `body_check.py` are leaps of joints; a body that hops as a whole is only seen here. Also dashes: standing, over 180 cm/s and standing again within .7 s.
- `stalls.cpp`: a walker whose place stands still for one frame while the legs go on. Seen as a jerk.
- `swing.cpp`: the same swings one by one, each with its cause: somebody near whom they go round, a stop or a start, or nobody.
- `zigzag.cpp`: walkers whose whole body swings over 12 degrees one way and back within 1.2 s.
- `hipway.cpp`: how far the hips are turned for each way of going against the facing, clip by clip.
- `cadence.cpp`: steps a minute and the length of a step at each pace beside what people take (`SpaceBodyStep.h`), the bend of the knee that carries them, the rise of the hips.
- `lunge.cpp`: how far apart the feet land for each leg length, on the walking loops and in the captured takes. About .8 to .87 of the leg looks like a walk, over .9 like a lunge.
- `crowd.cpp`: how near people pass one another (middle to middle), how many different walks one sees in each minute and for how much of the time walked, and whether two side by side ever go in step.
- `captured/`: everyday acts of real people (CMU) made into clips for ours; its own README says how.
