"""Original, seamless, physically scaled finishes for the small settlement props.

The profiles are authored in millimetres. Paint the *surface*, not the
outline of the object. A cup, a turned dial and a thin rail should not acquire
the door seams and bolt heads from a tiled structural panel. The same height
field drives the shading normal, pore occlusion and highlighted cut edges.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import math

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"SourceAssets/generated/city_finishes"
PITCH={"Turned":416., "Foundry":542., "Kiln":312.}
RESOLUTION=1024
# Use more of the 8-bit normal range for shallow machining marks. The
# material removes this gain before applying each finish's relief scale.
NORMAL_GAIN=3.5


def unit(x):
    return np.clip(x,0.,1.)


def rise(x):
    x=unit(x)
    return x*x*(3.-2.*x)


def encode(x):
    return np.rint(unit(x)*255).astype(np.uint8)


class Field:
    def __init__(self,name,n=RESOLUTION):
        self.n=n
        self.mm=PITCH[name]/n
        self.rng=np.random.default_rng({"Turned":4980264,"Foundry":37262,"Kiln":217353}[name])

    def noise(self,y,x=None):
        """Unit variance Gaussian field. Periodic at every octave."""
        sigma=np.array([y,y if x is None else x])/self.mm
        # Coarse fields are faster to synthesize on their own grid.
        if min(sigma)>5:
            from scipy.ndimage import map_coordinates
            m=max(16,round(self.n*3.75/min(sigma)))
            lo=self.rng.standard_normal((m,m),dtype=np.float32)
            lo=gaussian_filter(lo,sigma*m/self.n,mode="wrap")
            xx=np.arange(self.n,dtype=np.float32)*m/self.n
            data=map_coordinates(lo,np.meshgrid(xx,xx,indexing="ij"),order=3,mode="grid-wrap")
        else:
            data=self.rng.standard_normal((self.n,self.n),dtype=np.float32)
            if max(sigma)>.16:
                data=gaussian_filter(data,sigma,mode="wrap")
        return (data-data.mean())/max(data.std(),1.e-7)

    def score(self,count,lo,hi,wide):
        """A tapered scratch with displaced lips. Wrap at both seams."""
        n=self.n
        cut=np.zeros((n,n),np.float32)
        lip=cut.copy()
        for i in range(count):
            a=self.rng.uniform(-math.pi,math.pi)
            if i%3:a=.105*self.rng.normal()
            c,s=math.cos(a),math.sin(a)
            p=self.rng.uniform(0,n,2)
            r=.5*self.rng.uniform(lo,hi)/self.mm
            b=max(.44,self.rng.uniform(.12,wide)/self.mm)
            w,h=np.ceil(r*np.abs([c,s])+b*3).astype(int)
            y,x=np.ogrid[-h:h+1,-w:w+1]
            x=x-(p[0]%1.)
            y=y-(p[1]%1.)
            u=(c*x+s*y)/r
            v=(-s*x+c*y)/b+.29*(1.-u*u)
            power=(self.rng.uniform(.32,1.)*rise(1.3*(1.-u*u))).astype("f")
            valley=power*np.exp(-2.48*v*v)
            ridge=power*np.exp(-4.97*(np.abs(v)-1.)**2)
            ids=np.ix_((int(p[1])+np.arange(-h,h+1))%n,(int(p[0])+np.arange(-w,w+1))%n)
            cut[ids]=np.maximum(cut[ids],valley)
            lip[ids]=np.maximum(lip[ids],ridge)
        return cut,lip

    def cells(self,grains):
        n=self.n
        positions=self.rng.uniform(0.,n,(grains,2))
        warp=np.stack([self.noise(7.5)*1.88+self.noise(.68)*.34+self.noise(.18)*.117 for _ in range(2)],-1)
        y,x=np.indices((n,n),dtype=np.float32)
        q=(np.stack([x,y],-1)+warp/self.mm)%n
        distance,idx=cKDTree(positions,boxsize=n).query(q,k=2,workers=1)
        first=(distance[:,:,0]*self.mm).astype("f")
        ridge=((distance[:,:,1]-distance[:,:,0])*self.mm).astype("f")
        shade=self.rng.uniform(-1,1,grains)[idx[:,:,0]].astype("f")
        return first,ridge,shade


def turned(f):
    # Fine feed lines on a lathe, anisotropic scuff, intermittent tool
    # chatter and much softer patches left by handling and polishing.
    broad=f.noise(24.)
    thumb=f.noise(6.)
    cloud=f.noise(1.63)
    grain=f.noise(.31,4.7)
    drag=f.noise(.075,17.6)
    thread=f.noise(.113)
    furrow,lip=f.score(1149,1.5,37.,.52)
    oxide=rise((.67*broad+.52*thumb+.43*cloud+.23*thread-1.16)/1.3)
    chatter=rise((f.noise(.27,11.)-1.48)*.75)
    patina=unit(.058+.025*thumb+.034*cloud+.71*oxide-.29*furrow)
    height=(.112*broad+.051*thumb+.018*cloud+.009*grain+.0082*drag+.0021*thread
            -.019*chatter-.041*furrow+.012*lip-.046*patina)
    polish=unit(.465+.052*thumb-.066*broad+.039*cloud+.033*grain+.044*thread+
                .084*drag+.322*oxide-.291*furrow-.099*lip+.12*chatter)
    tone=.832+.027*thumb+.022*grain+.011*thread+.026*drag-.074*oxide+.105*lip+.135*furrow
    return height,tone,polish,patina


def foundry(f):
    # Light hammer planishing over sand-cast pores. Stains and darkening
    # follow low spots. Only the polished high points approach a mirror.
    wide=f.noise(39.)
    mottling=f.noise(8.3)
    scale=f.noise(1.8)
    sand=f.noise(.29)
    indent,edge,_=f.cells(1201)
    dint=rise(1.-indent/6.)*rise(edge/2.13)
    abrasion,rim=f.score(591,1.5,21.,.88)
    pock=rise((.87*sand-.31*mottling-.41*scale-1.12)/1.17)
    patina=unit(.107+.61*rise((wide-.64*mottling+.58*scale+.27*sand-.64)/1.83)+.36*pock-.17*rim)
    height=(.198*wide+.057*mottling+.033*scale+.017*sand-.226*dint-.107*pock
            -.043*patina-.078*abrasion+.022*rim)
    tone=.756+.053*mottling+.055*scale+.03*sand-.198*pock+.102*rim+.137*abrasion
    polish=.57+.062*wide+.054*scale+.078*sand+.29*patina+.186*pock-.316*rim-.271*abrasion
    return height,tone,polish,patina


def kiln(f):
    # Fired slip with fine crazing, interrupted before the pattern can
    # become a continuous web. Iron spots sit beneath the glaze.
    tide=f.noise(22.)
    colour=f.noise(4.1)
    salt=f.noise(.49)
    dust=f.noise(.125)
    _,line,facet=f.cells(844)
    pool=rise(.66*tide-.26*colour+.29*salt+.1)
    crack=rise(1.-line/.61)*pool
    iron=rise((salt+.51*dust+.22*colour-2.1)/1.27)
    flake=rise((dust+.33*salt-2.76)/.93)
    patina=unit(.036+.045*colour+.349*crack+.67*iron+.69*flake)
    height=.158*tide+.054*colour+.0058*salt+.0014*dust-.042*crack-.033*flake+.009*iron
    polish=.368+.064*pool-.039*colour+.042*salt+.03*dust+.37*crack+.295*flake
    tone=.863+.032*tide+.027*colour+.015*facet+.01*dust-.116*pool-.092*iron-.086*crack
    return height,tone,polish,patina

def make(name):
    f=Field(name)
    z,tone,polish,patina={"Turned":turned,"Foundry":foundry,"Kiln":kiln}[name](f)
    # Centred differences in increasing texture coordinates. The master
    # consumes signed slopes in this orientation (no automatic Y flip).
    def tilt(axis):
        return (np.roll(z,1,axis)-np.roll(z,-1,axis))/(2.*f.mm)
    v=np.stack([NORMAL_GAIN*tilt(1),NORMAL_GAIN*tilt(0),np.ones_like(z)],-1)
    normal=v/np.maximum(1.e-7,np.linalg.norm(v,axis=-1,keepdims=True))
    relief=unit((gaussian_filter(z,4.8/f.mm,mode="wrap")-z)*2.+.5)
    # Store profile displacement relative to the local datum as alpha.
    # Ambient occlusion and colour remain distinct material inputs.
    finish=np.stack([tone,polish,patina,relief],-1)
    if not np.isfinite(normal).all() or not np.isfinite(finish).all():
        raise ValueError("Non-finite output")
    return encode(finish),encode(normal*.5+.5)


def publish(dest):
    dest.mkdir(exist_ok=True,parents=True)
    tables={}
    for name,mm in PITCH.items():
        row={"pitch_mm":mm}
        for suffix,pixels in zip(("Surface","Normal"),make(name),strict=True):
            path=dest/f"{name}_{suffix}.png"
            Image.fromarray(pixels).save(path,compress_level=5)
            row[suffix]=sha256(path.read_bytes()).hexdigest()
            print(path.name,len(path.read_bytes()),pixels.mean((0,1)).round(2),pixels.std((0,1)).round(2),flush=True)
        tables[name]=row
    data={"schema":"settlement_craft_v1","size":RESOLUTION,"normal_gain":NORMAL_GAIN,"finishes":tables}
    (dest/"finish.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=SOURCE)
    args=parser.parse_args()
    publish(args.output)


if __name__=="__main__":
    main()
