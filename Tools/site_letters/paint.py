"""Bake an antialiased ink mask for an existing texture using numpy only."""
from __future__ import annotations

import numpy as np

from . import outline


def coverage(text, width, height, style="transit", samples=4):
    """A cropped, centred mask of shape (height, width). +Y points down."""
    points, faces = outline(text, width, height, style)
    work = np.zeros((height*samples,width*samples), bool)
    coords = np.asarray([((width*.5+x)*samples,(height*.5-y)*samples)
                         for x,y in points])
    # Use a union, never a sum. Shared edges inside filled glyphs are invisible.
    for a,b,c in faces:
        triangle = coords[[a,b,c]]
        x0,y0 = np.maximum(0,np.floor(triangle.min(0))).astype(int)
        x1,y1 = np.ceil(triangle.max(0)).astype(int)
        X = np.arange(x0,x1)[None,:] + .5
        Y = np.arange(y0,y1)[:,None] + .5
        test = True
        for i,j in ((a,b),(b,c),(c,a)):
            x,y = coords[i]
            u,v = coords[j]
            test &= (u-x)*(Y-y) <= (v-y)*(X-x) + 1e-7
        work[y0:y1,x0:x1] |= test
    return work.reshape(height,samples,width,samples).mean((1,3),dtype=np.float32)
