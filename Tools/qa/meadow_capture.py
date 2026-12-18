"""Offline decoder and terrain masks for the #392 Arden descent."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import queue
import re
import shlex
import shutil
import subprocess
import threading

import numpy as np
from PIL import Image

PROJECT = Path(__file__).resolve().parents[2]


def build_probe(output):
    """Compile the exact local PlanetCore into a temporary analysis tool."""
    core = PROJECT / "Source/PlanetCore"
    cmd = shlex.split(os.environ.get("CXX", "c++"))
    subprocess.run(
        [
            *cmd,
            "-std=c++20",
            "-O3",
            "-ffp-contract=off",
            "-I",
            str(core / "Public"),
            str(Path(__file__).with_name("probe_meadow_motion.cpp")),
            *map(str, sorted((core / "Private/Core").glob("*.cpp"))),
            "-o",
            str(output),
        ],
        cwd=PROJECT,
        check=True,
    )


def unit(x):
    n = np.linalg.norm(x)
    if not np.isfinite(n) or n < 1e-8:
        raise ValueError("Invalid camera basis")
    return x / n


@dataclass
class Pose:
    id: int
    t: float
    at: np.ndarray
    forward: np.ndarray
    up: np.ndarray
    fov: float
    height: float

    def __post_init__(self):
        self.at = np.asarray(self.at, float)
        self.forward = unit(np.asarray(self.forward, float))
        self.up = unit(np.asarray(self.up, float))
        if (
            not np.isfinite(self.at).all()
            or not (637000.0 < np.linalg.norm(self.at) < 680000.0)
            or not (5.0 < self.fov < 170.0)
            or abs(self.forward @ self.up) > 0.001
            or not np.isfinite(self.t + self.height)
            or self.height < 0
        ):
            raise ValueError(f"Bad Arden camera at frame {self.id}")
        self.right = unit(np.cross(self.forward, self.up))
        self.up = np.cross(self.right, self.forward)
        self.tx = np.tan(np.deg2rad(0.5 * self.fov))

    def frame(self):
        return (" ".join(str(x) for x in [*self.at, *self.forward, *self.up, self.fov]) + "\n").encode()

    def project(self, p, w, h):
        v = p - self.at
        x, y, z = (v @ basis for basis in [self.right, self.up, self.forward])
        inv = 0.5 * w / self.tx / np.maximum(0.1, z)
        return 0.5 * w + x * inv, 0.5 * h - y * inv, z


class LogPoses(dict):
    def __init__(self):
        super().__init__()
        self.missed = set()


def read_log(path):
    matches = LogPoses()
    gap = re.compile(
        r"\[clip\] (?:no present for|no free readback for|missed readback) .*?[/\\]392[/\\](\d+)_\d+\.jpg"
    )
    rx = re.compile(
        r"\[meadow-film\]\s*frame=(\d+)\s+t=(\S+)\s+at=(\S+)\s+forward=(\S+)\s+up=(\S+)\s+fov=(\S+)\s+height=(\S+)"
    )
    with Path(path).open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if "[clip]" in line:
                skip = gap.search(line)
                if skip:
                    matches.missed.add(int(skip[1]))
            m = rx.search(line)
            if not m:
                continue
            k, t, a, fwd, u, v, h = m.groups()
            k = int(k)
            vectors = [np.array(list(map(float, s.split(",")))) for s in (a, fwd, u)]
            if any(b.shape != (3,) for b in vectors):
                raise ValueError("Expected 3-vector")
            if k in matches:
                raise ValueError(f"Duplicate [meadow-film] frame {k}")
            matches[k] = Pose(k, float(t), *vectors, float(v), float(h))
    if not matches:
        raise ValueError("No [meadow-film] rows. Pass a log containing the camera telemetry.")
    if sorted(matches) != list(range(len(matches))):
        raise ValueError("Incomplete #392 telemetry, expected serials starting at 0")
    if any(matches[i].t <= matches[i - 1].t for i in range(1, len(matches))):
        raise ValueError("Non-increasing camera timestamps")
    return matches


def software_ffmpeg():
    env = os.environ.get("IMAGEIO_FFMPEG_EXE") or shutil.which("ffmpeg")
    if env:
        return env
    try:
        import imageio_ffmpeg
    except ImportError as e:
        raise RuntimeError("Provide ffmpeg in PATH or use the raw JPEG directory") from e
    return imageio_ffmpeg.get_ffmpeg_exe()


def movie(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    args = [
        software_ffmpeg(),
        "-hide_banner",
        "-loglevel",
        "info",
        "-nostdin",
        "-nostats",
        "-hwaccel",
        "none",
        "-threads",
        "1",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(path.resolve()),
        "-filter_threads",
        "1",
        "-an",
        "-sn",
        "-vf",
        "format=gray,showinfo",
        "-threads",
        "1",
        "-pix_fmt",
        "gray",
        "-fps_mode",
        "passthrough",
    ]
    args += ["-f", "rawvideo", "pipe:1"]
    q = queue.Queue()
    messages = []
    rx = re.compile(rb"\bn:\s*(\d+).*?\bpts_time:\s*([0-9.eE+-]+).*?\bs:(\d+)x(\d+)")
    with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:

        def parse():
            try:
                for line in proc.stderr:
                    m = rx.search(line)
                    if m:
                        i, t, w, h = m.groups()
                        q.put((int(i), float(t), int(w), int(h)))
                    else:
                        messages.append(line.decode(errors="replace").strip()[:256])
                        del messages[:-3]
            finally:
                q.put(None)

        th = threading.Thread(target=parse, daemon=True)
        th.start()
        completed = False
        try:
            while True:
                try:
                    item = q.get(timeout=45)
                except queue.Empty as error:
                    raise RuntimeError(
                        "ffmpeg did not report frames. Verify the input and decoder."
                    ) from error
                if item is None:
                    break
                i, t, w, h = item
                if not 0 < w <= 8192 or not 0 < h <= 8192 or w * h > 34000000:
                    raise ValueError("Unsupported movie size")
                b = proc.stdout.read(w * h)
                if len(b) != w * h:
                    raise RuntimeError("Truncated software decoder frame")
                yield i, t, np.frombuffer(b, "uint8").reshape(h, w)
            completed = True
        finally:
            if not completed and proc.poll() is None:
                proc.terminate()
            proc.stdout.close()
            th.join(timeout=5)
            if proc.wait(timeout=10) and completed:
                raise RuntimeError("Movie decoding failed " + str(messages))


def sequence(path):
    frames = []
    for file in path.iterdir():
        m = re.fullmatch(r"(\d+)_(\d+)\.(jpg|jpeg|png)", file.name, re.I)
        if m:
            frames.append((int(m[1]), int(m[2]), file))
    if not frames:
        raise ValueError("No SpaceReview serial_timestamp.jpg files")
    for i, t, file in sorted(frames):
        with Image.open(file) as im:
            yield i, t * 1.0e-6, np.asarray(im.convert("L"))


def readbacks(path, poses):
    """A native movie has one sample per successful readback. CFR can repeat frames."""
    meta = json.loads(path.with_suffix(".json").read_text())
    saved = [i for i in sorted(poses) if i not in getattr(poses, "missed", ())]
    if (
        not isinstance(meta, dict)
        or meta.get("timing") != "native"
        or meta.get("frames") != len(saved)
        or meta.get("readbacks") != len(saved)
    ):
        raise ValueError(
            f"{path}: require native timing and one-to-one #392 poses. Use raw JPEGs if readbacks are unaccounted for."
        )
    return saved


def decoded(path, poses):
    """Keep serials intact, including skipped readbacks. Never synthesize frame times."""
    if path.is_dir():
        index = None
        stream = sequence(path)
    else:
        index = readbacks(path, poses)
        stream = movie(path)
    count = 0
    last_id = last_time = -1
    for i, t, img in stream:
        if index is not None:
            if i != count or i >= len(index):
                raise ValueError("Unexpected decoded movie serial")
            i = index[i]
        if i not in poses:
            raise ValueError(f"Missing camera for frame {i}")
        if i <= last_id or t <= last_time:
            raise ValueError("Non-increasing frame serial or timestamp")
        count += 1
        last_id, last_time = i, t
        yield i, t, img, poses[i]
    if count < 3:
        raise ValueError("At least three successive samples are required")
    if index is not None and count != len(index):
        raise ValueError("Short decode, verify the MP4")


@dataclass
class Capture:
    source: Path
    log: Path
    poses: LogPoses

    @classmethod
    def open(cls, path, log=None):
        path = path.resolve()
        if path.is_dir() and not any(
            re.fullmatch(r"\d+_\d+\.(?:png|jpe?g)", f.name, re.I) for f in path.iterdir()
        ):
            raw = path / "raw" if (path / "raw").is_dir() else path
            seq = raw / "sequence/392"
            path = seq if seq.is_dir() and any(seq.glob("*.jpg")) else raw / "clips/392.mp4"
        if not path.exists():
            raise FileNotFoundError(f"Missing #392 capture: {path}")
        if log is None:
            candidates = [d / "auto_qa.log" for d in list(path.parents)[:3]]
            log = next((p for p in candidates if p.exists()), None)
            if log is None:
                raise FileNotFoundError("Supply the matching auto_qa.log containing [meadow-film] lines")
        poses = read_log(log)
        if path.is_file():
            readbacks(path, poses)
        return cls(path, log.resolve(), poses)


class Grid:
    def __init__(self, probe, w, h):
        if min(w, h) < 10 or w * h > 2000000:
            raise ValueError("Unexpected terrain grid size")
        self.probe = str(probe.resolve())
        self.w = w
        self.h = h
        self.p = None

    def __enter__(self):
        self.p = subprocess.Popen(
            [self.probe, str(self.w), str(self.h)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=PROJECT
        )
        return self

    def __exit__(self, kind, value, trace):
        self.p.stdin.close()
        self.p.stdout.close()
        if self.p.wait() and kind is None:
            raise RuntimeError("Ground probe failed")

    def query(self, pose):
        self.p.stdin.write(pose.frame())
        self.p.stdin.flush()
        b = self.p.stdout.read(self.w * self.h * 32)
        if len(b) != self.w * self.h * 32:
            raise RuntimeError(f"Missing CPU grid at {pose.id}")
        return np.frombuffer(b, "<f4").reshape(self.h, self.w, 8)
