# Everyday acts from real people

Turns trials of the CMU Graphics Lab Motion Capture Database into clips for our people: waits, talks in pairs, telling, drinking, sweeping, mopping,
wiping, a yawn, and lifting, carrying and setting down a box. "The data used in this project was obtained from mocap.cs.cmu.edu. The database was
created with funding from NSF EIA-0196217."

Neither the raw trials nor the finished clips are in the repository. Work in an empty folder outside of it that holds:

- `bvh/`: the trials that `wide.py`, `takes.py` and `six.py` name, as BVH (`18_08.bvh`);
- `bodyclips.bin`: our own clips as the game writes them with `-BodyTape` (skeleton and leg length are read from it).

Then, in that folder (Python with numpy, scipy, Pillow):

    python3 <repo>/Tools/qa/body/captured/wide.py      # fit, plant the feet, close the loops, join waits by steps  -> wide.pkl
    python3 <repo>/Tools/qa/body/captured/takes.py     # rings of waits, the box, the cup, hands on the broom      -> takes.pkl
    python3 <repo>/Tools/qa/body/captured/calmrings.py # the waits again, calm: see below                       -> takes.pkl
    python3 <repo>/Tools/qa/body/captured/export.py    # -> SourceAssets/captured/cmu/acts.json and meta.json

    python3 <repo>/Tools/qa/body/captured/stairs.py    # up and down a flight (trial 114_09), one tread to a step -> stairs.json

`Tools/unreal/import_acts.py` makes the clips from `acts.json` and `stairs.json` (job "acts", the two flights alone: job "stairs"). To look first: `look.py` (rows of pictures with the prop), `film.py` and
`grey.py` (a dressed grey figure), `totape.py` (a tape for `body_check.py`), `changes.py` with `played.cpp` (from one stand to another through all the
solves of the game).

What to know: markers on hands and knees are off by up to 24 degrees in some trials, so standing knees are calibrated leg by leg (`acts.py`); feet are
held where they stand and carried in an arc between (`plant2`); a joint that whirls faster than a wrist can is bridged (`wrists`). If an arm must move
more than about 10 cm from its captured way to meet a prop, take another trial.

The first waits were trials in which somebody plays "waiting for a bus": a foot moved up to half of the time and nobody stood still for five seconds
(`restless.py acts.json` measures it). `calmrings.py` builds them out of the standing takes of 100STYLE (`<Style>_ID.bvh`, in a folder `stands/`; CC BY 4.0,
Mason, Starke, Komura) and CMU's few calm ones: 13 s and more on one leg, one shift, then the other. `stand.py` ranks the takes by how calm they are.
