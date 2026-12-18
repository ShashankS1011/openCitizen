"""Encode real-time review clips from the packaged game's asynchronous reads.

Pass -AutoQAClips=42,45 -ClipAt=-1 -ClipSeconds=5 -ClipFPS=24 to the game.
Add -RecordMix with sound enabled for live output from the master submix.
Default variable frame rate preserves individual game-frame timestamps. Use
--rate 30 only for destinations that require a constant frame rate.
Use python3 Tools/qa/review_clip.py Saved/AutoQA_take on the capture host.
Requires ffmpeg on PATH, or imageio-ffmpeg. Render timestamps are microseconds
since the start of the clip. No motion interpolation or retiming.
"""
import argparse
import bisect
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def get_encoder():
    path = os.environ.get("IMAGEIO_FFMPEG_EXE") or shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def timeline(frames, rate):
    if not frames or rate < 1:
        raise ValueError("A nonempty frame list and positive frame rate are required")
    # Select by elapsed simulation time, preserving real stalls and pauses.
    ordered = sorted((int(p.stem.split("_")[1]), p) for p in frames)
    times = [stamp - ordered[0][0] for stamp, _ in ordered]
    span = times[-1]
    count = round(rate * span / 1e6) + 1
    selected = []
    for i in range(count):
        stamp = round(i * 1e6 / rate)
        right = bisect.bisect_left(times, stamp)
        if right >= len(times) or (right and stamp - times[right-1] < times[right] - stamp):
            right -= 1
        selected.append(ordered[right][1])
    return selected, {"readbacks": len(ordered), "duration": span / 1e6, "frames": count,
                      "hz": rate, "max_gap_ms": max((b-a for a,b in zip(times,times[1:])), default=0)/1000}


def playback_clock(blocks, hz, frames, origin_us):
    """Fit the device clock to the same monotonic clock as the images.

    The callback jitter is often a whole buffer or two. Use long chords
    between medians instead of measuring the first and last buffers.
    Reject a discontinuous clock or implausible sample rate. A short take
    works fine with its original sample rate and the first callback.
    """
    if not blocks:
        return hz, origin_us
    from statistics import median
    previous, clock = -1, -1
    for start, us in blocks:
        if not (previous < start < frames and clock <= us and us >= 0):
            raise ValueError("Discontinuous audio clock")
        previous, clock = start, us
    if blocks[0] != [0, origin_us]:
        raise ValueError("Audio and first buffer timestamps disagree")
    if frames < hz * 5 or len(blocks) < 96:
        return hz, origin_us
    buckets = []
    for i in range(16):
        group = blocks[i*len(blocks)//16:(i+1)*len(blocks)//16]
        pos = median(start for start, _ in group)
        lag = median(us - start * 1.e6 / hz for start, us in group)
        buckets.append((pos, lag))
    slope = median((b-a)/(y-x) for x,a in buckets for y,b in buckets if y-x > frames*.43)
    step = 1.e6/hz + slope
    if not 0.97 < step*hz/1.e6 < 1.03:
        raise ValueError("Audio device drift exceeds 3 percent")
    rate = round(1.e6/step) if abs(slope*frames) >= 10000 else hz
    offsets = [us-start*1.e6/rate for start, us in blocks]
    fitted = round(median(offsets))
    if median(abs(v-fitted) for v in offsets) > 30000:
        raise ValueError("Unstable playback clock")
    return rate, fitted


def mix_args(folder, first, info):
    """Align the first mixer callback with the first surviving readback.

    No mic input or external recording. Keep the session's channel order on
    disk, then downmix to stereo and pad or trim to the video cut points.
    """
    meta = folder / "mix.json"
    audio = folder / "mix.f32le"
    if not meta.exists() and not audio.exists():
        return ["-an"]
    data = json.loads(meta.read_text())
    channels, hz, frames, first_us = (int(data[k]) for k in ("channels", "sample_rate", "frames", "first_us"))
    if not (1 <= channels <= 8 and 8000 <= hz <= 192000 and frames > 0 and
            audio.stat().st_size == channels*frames*4):
        raise ValueError(f"Unexpected mix dimensions in {folder}")
    rate, base = playback_clock(data.get("blocks"), hz, frames, first_us)
    offset = round((base - first) * hz / 1e6)
    adjusted = round(frames * hz / rate)
    # Trim sample-accurately at both ends. The first callback may be a
    # few milliseconds late. A skipped readback can reverse the sign.
    duration = round(info["frames"] * hz / info["hz"])
    if offset >= duration or adjusted <= -offset:
        raise ValueError(f"No overlapping sound in {folder}")
    filters = []
    if rate != hz:
        filters.extend([f"asetrate={rate}", f"aresample={hz}"])
    if offset > 0:
        filters.append(f"adelay={offset}S:all=1")
    elif offset < 0:
        filters += [f"atrim=start_sample={-offset}", "asetpts=PTS-STARTPTS"]
    filters += ["apad", f"atrim=end_sample={duration}"]
    info["sound"] = dict(channels=channels, sample_rate=hz, first_image_us=first, first_buffer_us=first_us,
                         offset_ms=offset*1000/hz,
                         measured_rate=rate, clock_origin_us=base, duration=frames/hz,
                         tail_ms=(adjusted+offset-duration)*1000/hz)
    return ["-f", "f32le", "-ar", str(hz), "-ac", str(channels), "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0", "-af", ",".join(filters),
            "-ac", "2", "-c:a", "aac", "-b:a", "224k"]


def native_timeline(shots):
    """One picture per readback with the duration until the next actual frame."""
    ordered = []
    for part in shots:
        tokens = part.stem.split("_")
        if len(tokens) != 2 or not all(x.isascii() and x.isdecimal() for x in tokens) or part.suffix != ".jpg":
            raise ValueError(f"Invalid frame name {part.name}")
        ordered.append((int(tokens[1]), part.name))
    ordered.sort()
    if not ordered:
        raise ValueError("No frames")
    first = ordered[0][0]
    gaps = [b-a for (a, _), (b, _) in zip(ordered, ordered[1:])]
    if any(x < 1000 for x in gaps):
        raise ValueError("Expected ordered, distinct millisecond readbacks")
    # Sub-millisecond game timestamps accumulate before conversion to MP4.
    # No repeat of the last frame, which some concat examples use to hold it.
    lines = ["ffconcat version 1.0"]
    for i, (_, name) in enumerate(ordered):
        lines += ["file " + name, "option framerate 1000"]
        if i < len(gaps):
            lines.append(f"duration {gaps[i]/1e6:.6f}")
    duration = (ordered[-1][0]-first)/1e6
    # The MP4 muxer uses the nominal 30 Hz duration for its last image.
    seconds = duration + 1./30
    info = dict(readbacks=len(ordered), frames=len(ordered), duration=duration,
                hz=len(ordered)/seconds, max_gap_ms=max(gaps, default=0)/1000, timing="native")
    return first, "\n".join(lines)+"\n", info


def encode(root, rate=0):
    sequence = root / "sequence"
    if not sequence.is_dir():
        return
    dest = root / "clips"
    dest.mkdir(exist_ok=True)
    encoder = get_encoder()
    for folder in sorted(sequence.iterdir()):
        if not folder.is_dir() or not folder.name.isdigit():
            continue
        shots = list(folder.glob("*.jpg"))
        if not shots:
            raise RuntimeError(f"No readback images for {folder.name}")
        movie = dest / (folder.name + ".mp4")
        base = [encoder, "-hide_banner", "-loglevel", "error", "-y", "-threads", "2"]
        target = ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-threads", "3",
                  "-preset", "veryfast", "-crf", "17", "-movflags", "+faststart", str(movie)]
        if rate:
            frames, info = timeline(shots, rate)
            sound = mix_args(folder, int(frames[0].stem.split("_")[1]), info)
            args = [*base, "-f", "image2pipe", "-framerate", str(rate), "-c:v", "mjpeg", "-i", "pipe:0",
                    *sound, *target]
            with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
                for frame in frames:
                    proc.stdin.write(frame.read_bytes())
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError(f"Encoder failed for {movie}")
        else:
            first, sequence_text, info = native_timeline(shots)
            sound = mix_args(folder, first, info)
            with tempfile.NamedTemporaryFile(mode="w", suffix=".ffconcat", dir=folder) as sequence_file:
                sequence_file.write(sequence_text)
                sequence_file.flush()
                subprocess.run([*base, "-nostdin", "-f", "concat", "-safe", "0", "-i", sequence_file.name,
                                *sound, "-fps_mode:v", "vfr", "-x264-params", "fps=30/1:force-cfr=0", "-enc_time_base:v", "1:1000",
                                "-video_track_timescale", "90000", "-bf", "0", *target], check=True)
        movie.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")
        print("[clip]", movie.name, info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--rate", type=int, default=0, help="CFR output Hz, 0 follows each readback timestamp")
    args = parser.parse_args()
    encode(args.root, args.rate)

