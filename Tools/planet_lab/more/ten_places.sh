#!/bin/bash
# ten_places.sh [eye m] [pitch]: ten wooded places of Arden from the air, once with every tree planted to 9 km and once painted (before, now): how far
# the mean colour of the same land is apart, and whether its spread holds. Pictures and table in Saved/farlook/ten/.
E=${1:-1500}; P=${2:--18}; O=Saved/farlook/ten; mkdir -p $O
while read -r lat lon head name; do
  for w in 1 2 3; do echo "LAB_TREES=9000 LAB_WOOD=$w bash Tools/planet_lab/lab.sh arden view $O/${name}_${E}_$w.jpg 800 $lat $lon $head $E $P 56 78 70 > /dev/null"; done
done <<'L' | xargs -P 3 -I{} bash -c '{}'
28.8968 100.6139 150 highland_wood
22.0 56.0 300 inlet
-43.674 145.57 20 lake_plain
22.0560 -60.88 40 mountain_river
10.8584 110.6472 140 lake_woods
34.8324 -161.4856 0 river_dome
17.2301 -57.8315 20 forest_wall
-27.74 124.84 30 river_plain
43.5384 65.2540 10 conifers
-22.0916 -165.7153 100 valley
L
PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3; [ -x $PY ] || PY=python3.12
$PY - $O $E <<'Y'
import sys, glob, numpy as np
from PIL import Image
o, e = sys.argv[1:3]
def lab(a):
    a = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4) @ np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]]) / [.9505,1,1.089]
    f = np.where(a > .008856, np.cbrt(a), 7.787*a+16/116); return np.stack([116*f[...,1]-16, 500*(f[...,0]-f[...,1]), 200*(f[...,1]-f[...,2])], -1)
print('place: colour apart from the planted wood (dE) before, now; now minus planted in L a b; spread of light in blocks of 8 points: planted, before, now')
rows = []
for f in sorted(glob.glob(f'{o}/*_{e}_3.jpg')):
    p = [np.asarray(Image.open(f[:-5]+f'{k}.jpg').convert('RGB'), float)/255 for k in (1,2,3)]; h = p[0].shape[0]; p = [q[int(h*.42):] for q in p]
    blue = (p[1][...,2] > p[1][...,0]*1.15) & (p[1][...,2] > .45); keep = ~blue
    m = [lab(np.stack([q[...,c][keep].mean() for c in range(3)])) for q in p]
    def spread(q):
        L = np.where(keep, lab(q)[...,0], np.nan); H, W = (s//8*8 for s in L.shape); b = L[:H,:W].reshape(H//8,8,W//8,8); return np.nanstd(b.mean((1,3)))
    s = [spread(q) for q in p]; d = [np.linalg.norm(m[k]-m[2]) for k in (0,1)]; rows.append(d+[s[2],s[0],s[1]])
    print(f"{f.split('/')[-1][:-(len(e)+7)]:18s} {d[0]:6.1f} {d[1]:6.1f}   L {m[1][0]-m[2][0]:+.1f} a {m[1][1]-m[2][1]:+.1f} b {m[1][2]-m[2][2]:+.1f}   {s[2]:5.1f} {s[0]:5.1f} {s[1]:5.1f}")
print('mean', np.mean(rows, 0).round(1))
Y
