"""Build a wrapping canopy optical field for the part of Arden beyond live trees.

Each texel represents 75 cm. R/G contain the two premultiplied components
of radial bend in the atlas plane, B contains premultiplied leaf brightness
and A contains projected opacity. All quantities are linear so ordinary
mips preserve both the area and the distribution of normals.
"""
from pathlib import Path
from hashlib import sha256
import json

import numpy as np
from PIL import Image

DEST = Path(__file__).resolve().parents[2]/"SourceAssets/generated/arden_crowns"
SIDE = 2048
PITCH = 16
PIXEL_M = .75
SEED = 667117


def optics(side=SIDE):
    if side % PITCH or side<4*PITCH:
        raise ValueError("Expected an integral tile of crowns")
    rng = np.random.Generator(np.random.PCG64(SEED))
    peaks = np.zeros((side, side), dtype='f')
    planes = np.zeros((side,side,4), dtype='f')
    planes[:,:,:2]=.5
    # One jittered viable crown per cell. Finer site selection, age and
    # visible area are applied by the shader from the live tree population.
    xv,yv = np.meshgrid(np.arange(-14,15),np.arange(-14,15))
    for row in range(0,side,PITCH):
        for col in range(0,side,PITCH):
            x0,y0=(rng.random(2)-.5)*.94*PITCH
            xc, yc = round(x0),round(y0)
            x,y = xv+xc-x0, yv+yc-y0
            rr=rng.random(12)
            phi = 2.*np.pi*rr[4]
            angle = np.arctan2(y,x)
            distance = np.sqrt(x*x+y*y)
            rough = (.092*np.sin(5*angle + phi) + .054*np.cos(9*angle - 2.*phi)
                     + .082*np.cos(2*angle - phi) + .122*np.sin(3*angle + rr[9]*6.28))
            radius = 4.45 + 3.12*rr[0] + 1.26*rr[1]
            ratio = distance/((1.+rough)*radius)
            cover = np.clip((1.-ratio)*3.77+.32,0.,1.)
            rib = np.sin(3.91*ratio+rr[8]*6.28+2.*angle)
            cover *= np.clip(.896 + .092*rib + .179*np.sin(x*2.61+y*.83+phi),0.,1.)
            value = .43+.22*rr[5]+.112*rr[7]+.104*rib-.19*ratio
            opacity = cover+np.clip(.25-.35*ratio,0,.25)*(1.-cover)
            extension = .5+rr[2]*.625
            depth = opacity*(extension-.25*ratio)
            iy,ix = (row+yc+PITCH//2+yv)%side, (col+xc+PITCH//2+xv)%side
            win = depth > peaks[iy,ix]
            select = iy[win],ix[win]
            peaks[select]=depth[win]
            tilt=.45*opacity*np.clip(1.22*ratio,0.,1.)
            theta=angle+.25*np.sin(phi+5.*angle)
            planes[select]=np.stack((.5+tilt*np.cos(theta),.5+tilt*np.sin(theta),
                                    opacity*np.maximum(0.,value),opacity),axis=-1)[win]
    return np.rint(planes*255.).astype('u1')


def publish(destination=DEST):
    destination.mkdir(exist_ok=True, parents=True)
    data = optics()
    path=destination/"crown_optics.png"
    Image.fromarray(data).save(path, compress_level=6)
    raw=data.astype('d')/255.
    a=raw[:,:,3]
    stats=dict(size=SIDE,metres=SIDE*PIXEL_M,seed=SEED,pitch=PITCH,
               sha256=sha256(path.read_bytes()).hexdigest(),alpha=float(a.mean()),
               brightness=float(raw[:,:,2].mean()/a.mean()),rms=float(a.std()))
    (destination/"optics.json").write_text(json.dumps(stats,indent=2)+"\n")
    print(stats)


if __name__=="__main__":
    publish()
