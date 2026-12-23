"""Take the words of loose.json off the Rain House boards and set small tiles there."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..kharis_type import guild
from . import frieze

LOOSE = json.loads(Path(__file__).with_name("loose.json").read_text())
_house, _relief = guild.house, guild.relief


def house(base, key):
    host = _house(base, key)
    for row in LOOSE.get(key, ()):
        for i, start, end in row["ranges"]:
            if not 0 <= start < end <= len(host.cuts[i]) or host.cuts[i][start:end].any():
                raise ValueError(f"Word measured twice or out of range at {key}")
            host.cuts[i][start:end] = True
    return host


def relief(key):
    p = _relief(key)
    for row in LOOSE.get(key, ()):
        # The board lies about a millimetre behind the painted word.
        q = p.place(row["at"], axes=np.asarray(row["basis"])).place((0.0, 0.0, -0.002))
        name, w, h = row["name"], row["w"], row["h"]
        if name.isdigit():
            frieze.letter(q, name, w, h * 0.86, 0.008, face="slip")
        else:
            frieze.title(q, name, w, h, 0.01, face="slip")
    return p
