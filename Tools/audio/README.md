# Resident voices

The local conversation scripts use original English dialogue with synthetic
voices generated offline. Eight blends are defined in `CAST` in
[build_dialogue.py](build_dialogue.py). The packaged game reads the resulting
PCM and facial tracks from `Content/Data/Dialogue/local_0.svo` through
`local_7.svo`. Dynamic names, news and other unscripted strings use the
subtitle and procedural speech path. The `-NoVoices` flag forces this fallback.
`-NoSound` leaves recorded mouth timing active for visual QA.

## Verify and listen

Run from the repository root. These commands use only the standard library.

```sh
python3 Tools/audio/build_dialogue.py --check
python3 Tools/audio/build_dialogue.py --list
python3 Tools/audio/build_dialogue.py --voices 1,5 --audition 56bbfdbd
```

The final example extracts two readings of a line into `Saved/Review/voice`.
A line ID is the FNV-1a hash of its exact UTF-8 text. You can take the ID
from the script listing or the game's `[SpaceVoice]` log. The checker compares
all directory keys against the C++ script and validates sizes and the first
and last mouth poses. A script change invalidates only the changed words in
the recording cache. Rebuild all eight packs together when adding lines.

## Rebuild on a CPU worker

The first bake used Python 3.12 on Linux, [Kokoro 0.9.4](https://github.com/hexgrad/kokoro)
and [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M). The model card
identifies the weights as Apache-2.0. The generated performances are synthetic.
No recordings of project members were used and the game does not ship the
synthesis software or model. Keep any separately distributed model, voice and
package files with their upstream notices.

```sh
python3.12 -m venv studio/venv
source studio/venv/bin/activate
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install kokoro==0.9.4 misaki==0.9.4 transformers==4.57.6 numpy==2.3.5 spacy==3.8.21 soundfile
python -m spacy download en_core_web_sm
export HF_HOME="$PWD/studio/hf"
OMP_NUM_THREADS=4 python Tools/audio/build_dialogue.py
python Tools/audio/build_dialogue.py --check
```

Install eSpeak NG on the worker for unknown-word phonemes. The first bake
downloads the language model, acoustic model and voice embeddings. Retain
`Saved/DialogueCache` and the model cache on the art volume. Increase
`CACHE_VERSION` on changes to the pronunciation rules, synthesis model,
normalization, or timing extraction. To distribute CPU work, run separate
processes with disjoint comma-separated `--voices` sets.

## Runtime contract

Both `SVO2` and older `SVO1` files are little-endian. The header holds a four-byte magic and uint32
line count, followed by one uint32 triple per line for key, byte offset and
byte size. A take has uint32 sample and frame counts, then a pose stream
followed by one signed 16-bit sample per channel frame. Every pose starts
with three bytes for jaw opening, rounding and lip press. SVO2 adds five
more for stretch, tongue tip lift, dental contact, lower lip bite and
prominence. Values are unsigned in the range 0 to 255. Stress comes from
local pitch relative to the speaker and syllable power in the waveform.
The same stress pattern drives the upper body and face.
Samples are 24 kHz mono. The phoneme boundaries from inference are resampled
to 60 Hz with a short lead for visible articulation. There is a silent terminal
key. The runtime uses the pitch-adjusted take duration to interpolate both
mouth and lips and fades interruptions. A malformed or missing take falls
back to text. Run the packaged `dialogue` suite with `--with-npcs --with-sound`
and verify both the game logs and in-game delivery and return responses.


## Transfer a script revision

To save bandwidth, build an inventory from the installed banks with
`python3 Tools/audio/dialogue_delta.py inventory Content/Data/Dialogue Saved/DialogueDelta`.
Copy `Saved/DialogueDelta/source.json` to the studio, bake the new banks
there, and run `diff` in place of `inventory` with the master bank path.
Transfer the delta folder back. Run `apply` using the original bank path
and `--out Saved/DialogueStage`. It verifies each reconstructed bank against
the studio SHA-256. Verify all eight using `build_dialogue.py --check --out
Saved/DialogueStage` against the updated script before installing them.
Keep the old bank set until the check succeeds.

