"""Small drawing primitives for the port's enamel and the market's rolled foil."""
from __future__ import annotations

from math import cos, sin, pi
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageColor

from .. import outline


# Ground, low, body, oxide, leaf, light, patina
INK = {
    "ink": ("#101b29", "#173648", "#255363", "#af5844", "#e3ad67", "#fff2c9", "#81c2b9"),
    "dawn": ("#281e2d", "#502c3f", "#974649", "#d37546", "#e9ad63", "#f6e9b3", "#98c0ae"),
    "ochre": ("#25171c", "#622e27", "#8e472b", "#c67839", "#edb85d", "#ffedbc", "#c6c6a6"),
    "indigo": ("#171831", "#2d3550", "#5c4c70", "#b05657", "#eca757", "#fce6af", "#62abab"),
    "bay": ("#0c2231", "#103a46", "#166260", "#ae6851", "#e6b575", "#fff2d3", "#95d6c1"),
    "fog": ("#1c253b", "#2f485e", "#4e7491", "#c77b5d", "#e5b989", "#f5e8d5", "#9bced5"),
    "reed": ("#142526", "#224537", "#426448", "#ae6238", "#daa34e", "#ffe5a0", "#acce95"),
    "kiln": ("#201728", "#462635", "#6d3340", "#bb5548", "#e79d61", "#ffe2a8", "#96b2b6"),
    "metal": ("#101b24", "#1b3039", "#405057", "#ed8954", "#deb467", "#f0e6c6", "#77c6c7"),
}


def mix(c, d, t):
    return tuple(round(a+(b-a)*t) for a,b in zip(c,d))


def curve(points, steps=24):
    a,b,c,d=points
    return [tuple(round(v*s**3+3*w*t*s**2+3*x*t*t*s+y*t**3,3)
                  for v,w,x,y in zip(a,b,c,d))
            for j in range(steps+1) for t in [j/steps] for s in [1-t]]


class Copper:
    def __init__(self, width, height, key, index, ss=3):
        self.colours = tuple(ImageColor.getrgb(c) for c in INK[key])
        self.ground,self.low,self.body,self.oxide,self.leaf,self.light,self.patina = self.colours
        self.ss,self.w,self.h = ss,width,height
        self.rng = Random(9011+4721*index)
        self.index = index
        self.im = Image.new("RGB", (ss*width,ss*height), self.ground)
        self.draw = ImageDraw.Draw(self.im)

    def pts(self, points):
        return [(round(x*self.ss),round(y*self.ss)) for x,y in points]

    def line(self, points, ink, w=2.5):
        self.draw.line(self.pts(points), fill=ink, width=max(1,round(w*self.ss)), joint="curve")

    def poly(self, points, ink):
        self.draw.polygon(self.pts(points), fill=ink)

    def rect(self, x, y, width, height, ink):
        self.draw.rectangle(self.pts([(x,y),(x+width,y+height)]), fill=ink)

    def orb(self, x, y, r, ink, ry=None):
        ry = r if ry is None else ry
        self.draw.ellipse(self.pts([(x-r,y-ry),(x+r,y+ry)]), fill=ink)

    def arc(self, x, y, r, ink, w=2, start=0, end=360, ry=None, angle=0):
        ry = r if ry is None else ry
        c,s=cos(angle),sin(angle)
        n=max(4,int(abs(end-start)*min(420,max(r,ry))**.5/38))
        self.line([(x+c*r*cos(t)-s*ry*sin(t),y+s*r*cos(t)+c*ry*sin(t))
                   for i in range(n+1) for t in [(start+(end-start)*i/n)*pi/180]],ink,w)

    def label(self, word, x, y, width, height, ink, style="civic"):
        vertices,faces = outline(word, width, height, style)
        points=self.pts([(x+u,y-v) for u,v in vertices])
        for i,j,k in faces:
            self.draw.polygon([points[i],points[j],points[k]], fill=ink)

    def sky(self, y0=0, y1=None, start=None, end=None):
        y1 = y1 or self.h
        for y in range(y0,y1):
            t=(y-y0)/(y1-y0)
            self.rect(0,y,self.w,1,mix(start or self.ground,end or self.body,t))

    def stars(self, count, top, bottom):
        for i in range(count):
            x=self.rng.uniform(10,self.w-10)
            y=self.rng.uniform(top,bottom)
            r=self.rng.uniform(1.,2.6)
            ink=self.leaf if i%2 else self.light
            if i%9==1:
                self.star(x,y,r*4.3,ink)
            else:
                self.orb(x,y,r,ink)

    def star(self,x,y,r,ink):
        self.poly([(x-r*.81,y),(x-r*.18,y-r*.17),(x,y-r*1.4),(x+r*.18,y-r*.17),
                   (x+r*.81,y),(x+r*.18,y+r*.17),(x,y+r*1.4),(x-r*.18,y+r*.17)],ink)

    def burnish(self):
        """Wear follows the rolling direction. Keep the strokes clean at small mips."""
        grain=np.random.default_rng(self.index+81239)
        h,w=self.h,self.w
        def grain_map(x,y):
            field=grain.standard_normal((y,x)).astype(np.float32)
            return np.array(Image.fromarray(field).resize((w,h), Image.Resampling.BICUBIC))
        y,x=np.ogrid[:h,:w]
        falloff=np.minimum(np.minimum(h-y-1,y),np.minimum(w-x-1,x))
        buff=1.+0.048*grain_map(13,7)+0.019*grain_map(85,37)+0.027*grain_map(5,h)
        buff-=.26*np.exp(-.27*falloff)
        buff+=.025*grain_map(w,h)
        fine=self.im.resize((w,h),Image.Resampling.LANCZOS)
        a=np.asarray(fine).astype(np.float32)*buff[:,:,None]
        chips=grain_map(w//3,h//2)+grain_map(56,16)*.4
        a[chips>2.53]=mix(self.ground,self.oxide,.29)
        a[chips<-2.78]*=1.24
        return Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8))
