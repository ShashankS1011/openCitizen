"""Measure rendered dialogue against dispatch times in a live UE review clip.

python3 Tools/qa/voice_timing.py Saved/Review/example 189

Timestamps measure time from starting the voiced line in the game to its
waveform in the encoded master. The onset of the recorded jaw movement
still needs inspection against the movie. No microphone input is used.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import struct
import subprocess

import numpy as np
from scipy import signal

if __package__:
    from .review_clip import get_encoder
else:
    from review_clip import get_encoder

BANKS = Path(__file__).resolve().parents[2] / "Content/Data/Dialogue"
HZ = 24000
LINE = re.compile(r"\[(SpaceVoice|receiver)\] voice=(\d+) line=([0-9a-f]+) duration=([\d.]+)s .*?audio=1\b.*?pitch=([\d.]+)", re.I)
CLOCK = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\]")


def requests(log, view, image_us=0):
    epoch = None
    lines = []
    for line in log.splitlines():
        stamp = CLOCK.search(line)
        if not stamp:
            continue
        voice = LINE.search(line)
        if not voice and f"[clip] view={view} " not in line:
            continue
        at = datetime.strptime(stamp[1], "%Y.%m.%d-%H.%M.%S:%f")
        if voice:
            lines.append((at,voice))
        else:
            epoch = at
    if epoch is None:
        raise ValueError(f"Missing [clip] view={view} marker")
    for at, voice in lines:
        yield ((at-epoch).total_seconds() - image_us/1e6, int(voice[2]), voice[3],
               float(voice[4]), float(voice[5]), voice[1])


def source(path, key, pitch):
    """Read only the matching take and apply the actor's playback rate."""
    with path.open("rb") as stream:
        magic, count = struct.unpack("<4sI",stream.read(8))
        if magic not in (b"SVO1",b"SVO2") or count > 4096 or not .5 <= pitch <= 2.:
            raise ValueError("Unknown dialogue directory or pitch")
        for code, offset, size in struct.iter_unpack("<III",stream.read(12*count)):
            if code != int(key,16):
                continue
            stream.seek(offset)
            samples, shapes = struct.unpack("<II",stream.read(8))
            skip = shapes * (8 if magic == b"SVO2" else 3)
            if samples*2 + skip + 8 != size:
                raise ValueError("Bad dialogue dimensions")
            stream.seek(skip,1)
            pcm = np.frombuffer(stream.read(2*samples),"<i2").astype(float)/32768.
            return np.interp(np.arange(0.,samples-1,pitch),np.arange(samples),pcm)
    raise KeyError(f"Missing {key} in {path}")


def match(mix, take, expected):
    """Return delay and normalized correlation over an audible early phrase.

    Use a fixed reference segment across candidate lags. Avoid partial
    overlap at either end so a fragment cannot get a perfect score.
    """
    base = round(expected * HZ)
    early, late = int(.15*HZ), int(.42*HZ)
    first = max(0, early-base)
    end = min(len(take), len(mix)-base-late, first+int(1.35*HZ))
    if end-first < .15*HZ:
        return None
    # Ignore engine hum, air and high frequency codec noise.
    filt = signal.butter(2,[180,4300], btype="bandpass",fs=HZ,output="sos")
    query = signal.sosfilt(filt,take[first:end])
    actual = signal.sosfilt(filt,mix[base+first-early:base+end+late])
    width = len(query)
    energy = np.cumsum(np.r_[0., actual*actual],dtype=float)
    divisor = np.sqrt(np.maximum(0.,energy[width:]-energy[:-width]) * np.dot(query,query))
    corr = signal.correlate(actual,query,mode="valid",method="fft") / np.maximum(divisor,1.e-10)
    idx = int(np.argmax(corr))
    return (idx-early)*1000./HZ, float(corr[idx])


def inspect(root, view):
    movie = root/"raw"/"clips"/(str(view)+".mp4")
    meta = json.loads(movie.with_suffix(".json").read_text())
    if "sound" not in meta:
        raise ValueError(f"{movie} was captured without a mix")
    raw = subprocess.check_output([get_encoder(),"-loglevel","error","-i",str(movie),
                                   "-map","0:a:0","-f","f32le","-ac","2","-ar",str(HZ),"-"])
    stereo = np.frombuffer(raw,"<f4").reshape(-1,2).astype(float)
    if not len(stereo) or not np.isfinite(stereo).all():
        raise ValueError("Missing or invalid sound")
    mono = np.mean(stereo,axis=1)
    log = (root/"auto_qa.log").read_text(errors="replace")
    events = []
    hz = meta["sound"].get("sample_rate",48000)
    rate = meta["sound"].get("measured_rate",hz)/hz
    changed = meta["sound"].get("rate_change_s",float("-inf"))
    for at, cast, key, length, pitch, channel in requests(log,view,meta["sound"].get("first_image_us",0)):
        if at+length < 0. or at > len(mono)/HZ:
            continue
        adjusted = pitch*rate if max(at, 0.) >= changed else pitch
        score = match(mono,source(BANKS/f"local_{cast}.svo", key, adjusted),at)
        if score is not None:
            lag, r = score
            events.append(dict(start_s=round(at,3),voice=cast,line=key,channel=channel,
                               lag_ms=round(lag,2),correlation=round(r,4)))
    db = lambda a: round(20*np.log10(max(a,1.e-8)),2)
    return dict(seconds=round(len(mono)/HZ,3),peak_dbfs=db(np.max(np.abs(stereo))),
                rms_dbfs=db(np.sqrt(np.mean(stereo**2))),
                over_full_scale=int(np.sum(np.abs(stereo)>1.)),events=events)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("folder",type=Path)
    arg.add_argument("view",type=int)
    arg.add_argument("--check",action="store_true",help="Require at least one audible matching line")
    cmd = arg.parse_args()
    report = inspect(cmd.folder,cmd.view)
    print(json.dumps(report,indent=2))
    if cmd.check and not any(e["correlation"] > .18 for e in report["events"]):
        raise SystemExit(1)
