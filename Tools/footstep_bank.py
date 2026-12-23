#!/usr/bin/env python3
"""Packs the footstep recordings (SourceAssets/Audio/KenneyImpactSounds, public domain, see License.txt there) into SpaceFootfallBank.inl.

24 kHz, one channel, eight bits on a logarithmic scale. Five of each ground, all equally loud. Needs numpy and soundfile.
"""
import pathlib
import sys

import numpy as np
import soundfile as sf

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "SourceAssets/Audio/KenneyImpactSounds"
RATE, MU = 24000, 255.0


def read(name):
    x, r = sf.read(SRC / f"{name}.ogg")
    x = x.mean(1) if x.ndim > 1 else x
    n = len(x)
    f = np.fft.rfft(x)
    m = int(round(n * RATE / r))
    y = np.fft.irfft(f[: m // 2 + 1], m) * m / n
    # Soles are not glass: the topmost frequencies go down gently.
    g = np.fft.rfft(y)
    hz = np.fft.rfftfreq(m, 1 / RATE)
    return np.fft.irfft(g / np.sqrt(1 + (hz / 6500.0) ** 4), m)


def cut(x, longest):
    e = np.abs(x)
    end = min(len(x) - int(np.argmax(e[::-1] > 0.012 * e.max())), int(longest * RATE))
    y = x[:end].copy()
    fade = min(len(y) // 3, int(0.03 * RATE))
    y[-fade:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))
    return y


def loud(x, level):
    w = int(0.03 * RATE)
    p = np.convolve(np.pad(x, (0, w)) ** 2, np.ones(w) / w, "same").max() ** 0.5
    y = x * level / p
    return np.tanh(y * 0.9) / 0.9


def over(a, b, share):
    out = np.zeros(max(len(a), len(b)))
    out[: len(a)] += a
    out[: len(b)] += share * b
    return out


rows, table, total = [], [], 0
for ground, level, longest in (("concrete", 0.26, 0.12), ("metal", 0.25, 0.28), ("wood", 0.25, 0.22), ("grass", 0.20, 0.24), ("snow", 0.20, 0.30)):
    for i in range(5):
        if ground == "metal":
            x = over(loud(read(f"footstep_concrete_00{i}"), 0.26), loud(read(f"impactMetal_medium_00{i}"), 0.26), 0.42)
        else:
            x = read(f"footstep_{ground}_00{i}")
        x = np.clip(loud(cut(x, longest), level), -1, 1)
        code = np.clip(np.round(np.sign(x) * np.log1p(MU * np.abs(x)) / np.log1p(MU) * 127) + 128, 0, 255).astype(np.uint8)
        table.append(len(code))
        total += len(code)
        rows.append(code)
data = np.concatenate(rows)
data = np.concatenate([data, np.full(-len(data) % 8, 128, np.uint8)]).view("<u8")
out = ROOT / "Source/SpaceGame/Private/SpaceFootfallBank.inl"
with open(out, "w") as f:
    f.write("// Written by Tools/footstep_bank.py from recordings by Kenney (www.kenney.nl), public domain (CC0). Stone, metal, wood, earth, loose; five of each.\n")
    f.write("static constexpr int BankLength[25] = {" + ", ".join(map(str, table)) + "};\n")
    f.write(f"static constexpr unsigned long long Bank[{len(data)}] = {{\n")
    for i in range(0, len(data), 8):
        f.write("\t" + ", ".join(f"0x{v:x}ull" for v in data[i : i + 8]) + ",\n")
    f.write("};\n")
print(out, total, "samples", round(out.stat().st_size / 1024), "KB", table, file=sys.stderr)
