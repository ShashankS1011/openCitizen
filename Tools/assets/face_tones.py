"""Average skin colour of every MetaHuman head, read from the source picture inside its colour map (.uasset).

    python3 face_tones.py <liboo2core shared library> <T_Head_*BC*_VT.uasset> ...

Prints the lines of the table in SpaceMetaHuman.cpp (FaceTone). No editor needed: the source is a compressed buffer
(Oodle, big endian header) of BGRA rows, each row stored as the difference to the one above within blocks of rows.
"""
import ctypes
import struct
import sys
from pathlib import Path

import numpy as np

MAGIC = bytes.fromhex("b7756362")
ROWS = {4096: 32, 2048: 32, 1024: 32, 512: 64}     # height of the blocks (ImageCoreDelta.cpp)


def unpack(data, at, decode):
    _, _, method, _, _, block, count, raw, _ = struct.unpack(">IIBBBBIQQ", data[at:at+32])
    if not 1e5 < raw < 1 << 30 or count > 1e5:
        return None
    at += 64
    if method == 0:
        return data[at:at+raw]
    sizes = struct.unpack(f">{count}I", data[at:at+4*count])
    at += 4*count
    out, left = [], raw
    for size in sizes:
        want, part = min(1 << block, left), data[at:at+size]
        if size != want:
            room = ctypes.create_string_buffer(want+64)
            if decode(part, ctypes.c_longlong(size), room, ctypes.c_longlong(want), 1, 0, 0, None, ctypes.c_longlong(0),
                      None, None, None, ctypes.c_longlong(0), 3) != want:
                return None
            part = room.raw[:want]
        out.append(part)
        at += size
        left -= want
    return b"".join(out)


def tone(path, decode):
    data = Path(path).read_bytes()
    raw = unpack(data, data.index(MAGIC), decode)
    side = int(round((len(raw)/4)**.5))
    rows = np.frombuffer(raw, np.uint8).reshape(-1, ROWS[side], side, 4)
    bgra = np.cumsum(rows, axis=1, dtype=np.uint8).reshape(side, side, 4)
    c = bgra[..., 2::-1]/255.
    c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
    # Forehead and both cheeks, as shares of the map.
    parts = [c[int(a*side):int(b*side), int(l*side):int(r*side)].reshape(-1, 3)
             for a, b, l, r in ((.273, .371, .371, .629), (.488, .605, .273, .391), (.488, .605, .609, .727))]
    return np.median(np.concatenate(parts), axis=0)


if __name__ == "__main__":
    decoder = ctypes.CDLL(sys.argv[1]).OodleLZ_Decompress
    decoder.restype = ctypes.c_longlong
    for name in sys.argv[2:]:
        r, g, b = tone(name, decoder)
        print(f'{{TEXT("{name.split("/Face/")[0].split("/")[-1]}"), {r:.3f}f, {g:.3f}f, {b:.3f}f}},')
