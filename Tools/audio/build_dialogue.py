#!/usr/bin/env python3
"""Bake original ambient and branching dialogue for in-world speakers.

The inference pipeline is offline. No model, service, Python or phonemizer
is needed in a shipping build. See Tools/audio/README.md for setup.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Source/SpaceGame/Private"
DATA = ROOT / "Content/Data/Dialogue"
RATE = 24000
FPS = 60
SAMPLE_STEP = RATE // FPS
MAX_SAMPLES = RATE * 22
# 0..3 and 4..7 map to voice groups in SpaceVoice.cpp. Blends share a dialect.
CAST = (
    ("af_heart,af_bella", 1.035), ("bf_emma,bf_isabella", 1.025),
    ("af_sarah,af_sky", 0.985), ("af_nicole,af_kore", 1.025),
    ("am_michael,am_fenrir", 1.02), ("bm_george,bm_daniel", 0.985),
    ("am_eric,am_puck", 1.06), ("am_adam,am_echo", 1.035),
)
LITERAL = r'TEXT\("([^"\\]+)"\)'
CACHE_VERSION = "3.0"
CHANNELS = {b"SVO1": 3, b"SVO2": 8}


def key(text: str) -> int:
    h = 2166136261
    for b in text.encode("utf-8"):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def script():
    """Extract ONLY spoken copy. Dynamic news and proper names stay subtitled."""
    def strings(code):
        return [s for s in re.findall(LITERAL, code) if "%" not in s and s.endswith((".", "?", "!"))]

    site = (SRC / "SpaceSite.cpp").read_text()
    table = site.split("const FPerson Parts[] = {")[1].split("};", 1)[0]
    lines = strings(table)
    lines += strings(site.split("Lines = {Says,", 1)[1].split("};", 1)[0])
    politics = (SRC / "SpaceFactions.cpp").read_text()
    lines += strings(politics.split("FSpaceFactions::Greeting(")[1].split("\n}", 1)[0])
    dialogue = (SRC / "SpaceDialogue.cpp").read_text()
    choices = dialogue.split("static const FDispatch Reports[] = {")[1].split("};", 1)[0]
    triples = re.findall(LITERAL, choices)
    if len(triples) % 3:
        raise ValueError("A dispatch must have an offer, a line from the player and an answer")
    lines += [s for i, s in enumerate(triples) if i % 3 != 1 and "%" not in s]
    lines += strings(dialogue.split("FString Greeting = Opening;")[1].split("MenuOpenedFrame", 1)[0])
    lines += re.findall(r"Respond\(" + LITERAL, dialogue)
    # Service crew speak from a state-driven routine outside the dialogue
    # graph. Include only their replies, never menu labels or player lines.
    fitter = (SRC / "SpaceWyvernFitter.cpp").read_text()
    lines += re.findall(r"constexpr const TCHAR\* \w+ = " + LITERAL, fitter)
    deck = (SRC / "SpaceRaiderAirTest.cpp").read_text()
    lines += re.findall(r"RespondToPlayer\(" + LITERAL, deck)
    lines += strings((SRC / "SpaceTernSpeech.h").read_text())
    for source in ("SpaceLocalStories.h", "SpaceSaffronStories.h", "SpaceTernStories.h", "SpaceRainStories.h", "SpaceArcadeStories.h", "SpaceStreetLifeStories.h"):
        stories = re.findall(LITERAL, (SRC / source).read_text())
        # The player's two written choices are silent.
        if len(stories) % 7 or not stories:
            raise ValueError(f"{source} does not have two complete exchanges per story")
        lines += [s for i, s in enumerate(stories) if i % 7 not in {1, 4}]
    lines += strings((SRC / "SpaceWalkPhrases.h").read_text())
    lines += strings((SRC / "SpaceCallPhrases.h").read_text())
    lines += strings((SRC / "SpaceDayTripLines.h").read_text())
    lines += strings((SRC / "SpaceShuttleSpeech.h").read_text())
    lines += strings((SRC / "SpaceRainSpeech.h").read_text())
    lines += strings((SRC / "SpaceArcadeSpeech.h").read_text())
    lines += strings((SRC / "SpaceHandSpeech.h").read_text())
    lines += strings((SRC / "SpaceShiftVoices.h").read_text())
    lines += strings((SRC / "SpaceStreetLifeSpeech.h").read_text())
    street = re.findall(LITERAL, (SRC / "SpaceStreetStories.h").read_text())
    # Four turns, a written prompt, invitation, then two alternate
    # responses per participant and the two reunion lines.
    if len(street) % 14 or not street:
        raise ValueError("Each street topic needs four turns and two complete votes")
    lines += [s for i, s in enumerate(street) if i % 14 not in {4, 6, 10}]
    by_id = {key(line): line for line in sorted(set(lines))}
    if len(by_id) != len(set(lines)):
        raise AssertionError("Two dialogue lines have the same lookup key")
    if any("%" in s or len(s) > 320 for s in lines) or len(by_id) < 70:
        raise ValueError("Check dialogue extraction")
    return by_id


def shape(token):
    """Jaw, rounding, lip press. Kokoro uses capitals for English diphthongs."""
    if not token:
        return (0., 0., 0.)
    if token in "mbp":
        return (0., 0., 0.96)
    if token in "woʊuOU":
        return (0.40 if token in "uw" else 0.62, 0.90, 0.)
    if token in "ɔɒQW":
        return (0.76, 0.67, 0.)
    if token in "aɑæʌAIY":
        return (0.89, 0.11, 0.)
    if token in "ɪiəɜɛeɚɐ":
        return (0.51, 0.04, 0.)
    if token in "vf":
        return (0.11, 0.0, 0.42)
    if token in "ʒʃɹʧʤ":
        return (0.25, 0.58, 0.)
    if token.isspace() or token in ".,;:!?…—":
        return (0., 0., 0.)
    return (0.22, 0.10, 0.)


def consonants(token):
    """Lip spread, tongue raised, dental contact and lower lip bite."""
    if not token:
        return 0., 0., 0., 0.
    if token in "θð":
        return .22, .47, .94, 0.
    if token in "fv":
        return .09, 0., 0., .96
    if token in "sz":
        return .73, .48, .11, 0.
    if token in "tdn":
        return .31, .86, 0., 0.
    if token in "lɫ":
        return .25, .99, .14, 0.
    if token in "ʒʃʧʤɹ":
        return .07, .53, 0., 0.
    if token in "iɪjy":
        return .97, .18, 0., 0.
    if token in "ɛæeYA":
        return .72, .11, 0., 0.
    if token in "aɑɐʌɚə":
        return .30, 0., 0., 0.
    return 0., 0., 0., 0.


def prominence(samples, rms):
    """Estimate vowel accents from voiced pitch movement and loudness.

    Compare each speaker to their own median. A pitch drop at a sentence
    ending has less emphasis than an equally loud, rising syllable.
    """
    import numpy as np
    stride = SAMPLE_STEP // 4
    width = 288
    low = samples.reshape((-1, 4)).mean(axis=1)
    pitch = np.zeros(len(rms))
    samples = np.pad(low, width//2)
    peaks = np.percentile(rms, 84)
    for i in np.flatnonzero(rms > max(.004, .12*peaks)):
        a = samples[i*stride:i*stride+width]
        a = a-a.mean()
        r = np.correlate(a, a, "full")[width-1:width+92]
        # Prefer the first strong maximum to a multiple of the period.
        prefix = np.cumsum(np.concatenate(([0.], a*a)))
        lag = np.arange(len(r))
        r /= np.sqrt(np.maximum(1.e-12, prefix[width-lag]*(prefix[-1]-prefix[lag])))
        maxima = np.flatnonzero((r[1:-1] > r[:-2]) & (r[1:-1] >= r[2:]))+1
        maxima = maxima[maxima >= 16]
        if len(maxima):
            voiced = maxima[r[maxima] >= max(.58, .89*max(r[maxima]))]
            if len(voiced):
                pitch[i] = RATE / (4.*voiced[0])
    base = np.median(pitch[pitch > 0]) if pitch.any() else 180.
    rise = np.clip((pitch/base - .875)/.52, 0, 1)
    level = np.clip(rms/max(.008, peaks), 0., 1.)
    dynamics = np.sqrt(level)*(.42 + .24*(pitch > 0) + .34*rise)
    return np.convolve(dynamics, np.hanning(9)/4, "same")


def performance(piece, vocab):
    import numpy as np
    tokens = [" "] + [c for c in piece.phonemes if vocab.get(c) is not None] + [" "]
    ticks = piece.pred_dur.numpy()
    x = piece.audio.numpy().astype(np.float64)
    if len(ticks) != len(tokens) or abs(len(x) - ticks.sum() * 600) > 600 or not np.isfinite(x).all():
        raise ValueError("Speech / phoneme alignment failed")
    edges = np.concatenate(([0], ticks.cumsum() * 600))
    samples = np.where(np.abs(x) > .004)[0]
    if len(samples) < RATE // 30:
        raise ValueError("Silent take")
    # Retain room for anticipatory lip movement. No generated leading silence
    # at the beginning of a reply or dead air after a change of dialogue.
    start = max(0, samples[0] - 2400)
    stop = min(len(x), samples[-1] + 3300)
    x = x[start:stop].copy()
    x -= x.mean()
    x = np.pad(x, (0, (-len(x)) % SAMPLE_STEP))
    if len(x) > MAX_SAMPLES:
        raise ValueError("Split dialogue into shorter exchanges")
    ramp = np.linspace(0, 1, 300)
    x[:300] *= ramp
    x[-300:] *= ramp[::-1]
    rms = np.sqrt(np.mean(np.square(x.reshape(-1, SAMPLE_STEP)), axis=1))
    x *= min(.93 / max(abs(x.max()), abs(x.min())), .118 / max(np.percentile(rms, 80), .005))
    pcm = np.rint(x * 32767.).astype("<i2").tobytes()

    poses = []
    for i, token in enumerate(tokens):
        # Timing markers and length marks belong to the adjacent vowel.
        if token in "ˈˌ":
            token = next((s for s in tokens[i+1:] if s not in "ˈˌ"), " ")
        elif token == "ː":
            token = tokens[i - 1]
        jaw, rounded, press = shape(token)
        if token in "fv":
            jaw, press = .16, .08
        if token in "θð":
            jaw = .29
        if token in "sz":
            jaw = .125
        poses.append((jaw, rounded, press, *consonants(token)))
    # Lead sound by 45 ms. Detector also suppresses motion in quiet pauses.
    timeline = np.arange(len(rms)) * SAMPLE_STEP + start + 1080
    active = np.clip(np.searchsorted(edges, timeline, "right") - 1, 0, len(poses) - 1)
    keys = np.array(poses)[active].copy()
    envelope = np.sqrt(np.clip(np.convolve(rms, np.ones(7) / 7, "same") / max(.01, np.percentile(rms, 74)), 0, 1))
    keys[:, 0] *= (.21 + .79 * envelope)
    for i in range(3):
        # Anticipate the round vowel. Keep closures short and clean.
        kernel = ([.10, .23, .35, .22, .10], [.22, .29, .28, .15, .06], [.12, .71, .17])[i]
        keys[:, i] = np.convolve(keys[:, i], kernel, "same")
    for i in range(3, 7):
        kernel = [.07, .18, .34, .27, .14] if i < 5 else [.16, .64, .20]
        keys[:, i] = np.convolve(keys[:, i], kernel, "same")
    opening = 1. - np.clip(keys[:, 2] * 1.5, 0., 1.)
    keys[:, :2] *= opening[:, None]
    keys[:, 3:7] *= opening[:, None]
    keys[:, 3] *= 1.-.92*keys[:, 1]
    keys = np.column_stack((keys, prominence(x, rms)))
    keys = np.clip(keys, 0., 1.)
    keys[0] = 0.
    keys = np.vstack((keys, np.zeros(8)))
    return struct.pack("<II", len(x), len(keys)) + np.rint(keys * 255.).astype("uint8").tobytes() + pcm


def validate(data, stride=3):
    if len(data) < 8:
        raise ValueError("Missing SVO header")
    samples, count = struct.unpack_from("<II", data)
    if (samples < RATE // 5 or samples > MAX_SAMPLES or count != 1 + samples // SAMPLE_STEP
            or samples % SAMPLE_STEP or len(data) != 8 + stride*count + samples*2
            or data[8:8+stride] != bytes(stride)
            or data[8+stride*(count-1):8+stride*count] != bytes(stride)):
        raise ValueError("Invalid SVO entry")
    return samples


def pack(takes, magic=b"SVO1"):
    table = bytearray(struct.pack("<4sI", magic, len(takes)))
    blob = bytearray()
    offset = 8 + 12 * len(takes)
    for code, data in sorted(takes.items()):
        validate(data, CHANNELS[magic])
        table += struct.pack("<III", code, offset + len(blob), len(data))
        blob += data
    return table + blob


def check(blob, expected=None):
    if len(blob) < 8:
        raise ValueError("Truncated SVO header")
    magic, n = struct.unpack_from("<4sI", blob)
    if magic not in CHANNELS or not 1 <= n <= 4096 or len(blob) < 8 + n*12:
        raise ValueError("Bad SVO directory")
    keys = set()
    at = 8 + n * 12
    total = 0
    for i in range(n):
        code, offset, size = struct.unpack_from("<III", blob, 8 + 12 * i)
        if offset != at or code in keys:
            raise ValueError("Overlapping SVO entry")
        keys.add(code)
        at += size
        total += validate(blob[offset:at], CHANNELS[magic])
    if len(blob) != at or (expected is not None and set(expected) != keys):
        raise ValueError("SVO directory does not match script")
    return total / RATE


def audition(blob, code, target):
    """Export a clean WAV for a single logged line. No model is needed."""
    check(blob)
    n = struct.unpack_from("<I", blob, 4)[0]
    for i in range(n):
        take, offset, size = struct.unpack_from("<III", blob, 8 + 12*i)
        if take != code:
            continue
        _, frames = struct.unpack_from("<II", blob, offset)
        start = offset + 8 + CHANNELS[bytes(blob[:4])]*frames
        target.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(target), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(blob[start:offset+size])
        return
    raise ValueError(f"Missing line {code:08x}")


def bake(cast, lines, cache, out):
    import torch
    from kokoro import KPipeline
    voice, pace = CAST[cast]
    pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M", device="cpu")
    takes = {}
    cache.mkdir(parents=True, exist_ok=True)
    for i, (code, line) in enumerate(lines.items()):
        fingerprint = f"{CACHE_VERSION}:{voice}:{pace}:{line}".encode()
        path = cache / (hashlib.sha256(fingerprint).hexdigest()[:24] + ".take")
        if not path.is_file():
            torch.manual_seed(code)
            # Spoken pronunciation for the game's invented proper nouns.
            copy = line.replace("Kharis", "Kah-ris").replace("Brannoch", "Brannock")
            pieces = list(pipe(copy, voice=voice, speed=pace))
            if len(pieces) != 1:
                raise ValueError(f"Expected one take for {line!r}")
            data = performance(pieces[0], pipe.model.vocab)
            validate(data, 8)
            path.write_bytes(data)
        takes[code] = path.read_bytes()
        if i % 10 == 0:
            print(f"cast {cast} take {i+1}/{len(lines)}  {line[:45]}", flush=True)
    blob = pack(takes, magic=b"SVO2")
    sec = check(blob, lines)
    path = out / f"local_{cast}.svo"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".tmp").write_bytes(blob)
    path.with_suffix(".tmp").replace(path)
    print(f"{path.name}  {len(takes)} lines  {sec:.2f} s", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--voices", default="0,1,2,3,4,5,6,7")
    p.add_argument("--cache", type=Path, default=ROOT / "Saved/DialogueCache")
    p.add_argument("--out", type=Path, default=DATA)
    p.add_argument("--list", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--audition", type=lambda word: int(word, 16), help="Hex line hash from --list or [SpaceVoice]")
    p.add_argument("--audition-dir", type=Path, default=ROOT / "Saved/Review/voice")
    args = p.parse_args()
    lines = script()
    if args.list:
        for code, line in lines.items():
            print(f"{code:08x} {line}")
        return
    for cast in map(int, args.voices.split(",")):
        if cast not in range(len(CAST)):
            p.error("Voice index must be between 0 and 7")
        if args.audition is not None:
            dst = args.audition_dir / f"{args.audition:08x}_{cast}.wav"
            audition((args.out / f"local_{cast}.svo").read_bytes(), args.audition, dst)
            print(dst)
        elif args.check:
            print(f"cast {cast}  {len(lines)} lines  {check((args.out / f'local_{cast}.svo').read_bytes(), lines):.2f} s")
        else:
            bake(cast, lines, args.cache, args.out)


if __name__ == "__main__":
    main()
