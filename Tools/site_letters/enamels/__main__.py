"""Bake registered artwork in the original pixel space and bleed guard bands."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

from . import OUT, REGIONS, LAYOUTS, rectangles
from .panels import field, urban


def sheet(region, layout):
    make = field if layout == "Field" else urban
    out = Image.new("RGB", (2048,2048), (21,24,32))
    for n,(x,y,right,bottom) in enumerate(rectangles(layout)):
        picture = make(region,n).burnish()
        assert picture.size == (right-x,bottom-y)
        a = np.pad(np.asarray(picture), ((8,8),(8,8),(0,0)), mode="edge")
        out.paste(Image.fromarray(a), (x-8,y-8))
    return out


def write(folder=OUT):
    folder.mkdir(parents=True,exist_ok=True)
    records={}
    for layout in LAYOUTS:
        for region in REGIONS:
            image=sheet(region,layout)
            filename=f"{region}_{layout}.png"
            path=folder/filename
            image.save(path, compress_level=5)
            records[filename]=sha256(path.read_bytes()).hexdigest()
            print(filename,records[filename],flush=True)
    (folder/"enamels.json").write_text(json.dumps(records,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    write()
