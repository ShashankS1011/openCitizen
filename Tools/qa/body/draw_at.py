#!/usr/bin/env python3
"""draw_at.py out.jpg tape.bin frame:person [...]: those people in their real clothes from four sides, as the game had them and, below, with the last solves of the source tree run on them."""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import body_check
from PIL import Image

out, tape, *who = sys.argv[1:]
exe, ppm, sheet = body_check.tool(), body_check.WORK / "at.ppm", []
for at in who:
    for solve in (False, True):
        env = {k: v for k, v in os.environ.items() if k != "SOLVE"} | ({"SOLVE": "1"} if solve else {})
        print(subprocess.run([str(exe), "draw", str(body_check.WORK / "skin"), str(ppm), tape, at], capture_output=True, text=True, env=env).stdout.strip())
        if ppm.exists():
            sheet.append(Image.open(ppm).copy())
            ppm.unlink()
if not sheet:
    sys.exit("nothing drawn: is that person on the tape in that frame?")
page, y = Image.new("RGB", (sheet[0].width, sum(p.height for p in sheet))), 0
for p in sheet:
    page.paste(p, (0, y))
    y += p.height
page.save(out, quality=88)
