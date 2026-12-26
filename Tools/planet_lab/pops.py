#!/usr/bin/env python3
"""pops.py <folder of frames> <out.jpg> [frames a second]: what appears, vanishes or changes within one frame of a flight, motion taken out first.
Each frame is laid over the next along the measured motion (both ways, so that what a ridge uncovers does not count); what then still differs, stays different
afterwards and was not changing before, is a jump. Counted in cells of 40 x 40 points of a 1280 x 720 picture, by height in the picture."""
import sys, pathlib, cv2, numpy as np
D, out = pathlib.Path(sys.argv[1]), sys.argv[2]; rate = float(sys.argv[3]) if len(sys.argv) > 3 else 30.
files = sorted(p for p in D.iterdir() if p.suffix in ('.jpg', '.png')); W, H, C = 1280, 720, 40
def read(p): return cv2.resize(cv2.imread(str(p)), (W, H), interpolation=cv2.INTER_AREA)
flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); gx, gy = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4'))
def step(a, b):
    ga, gb = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b)); f = flow.calc(ga, gb, None); r = flow.calc(gb, ga, None)
    mx, my = gx + f[..., 0], gy + f[..., 1]; moved = cv2.remap(b, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    back = cv2.remap(r, mx, my, cv2.INTER_LINEAR); safe = (np.abs(f + back).sum(2) < 1.5) & (mx > 2) & (my > 2) & (mx < W - 3) & (my < H - 3)
    soft = lambda x: cv2.GaussianBlur(x.astype('f4'), (0, 0), 2.); d = np.abs(soft(a) - soft(moved)).max(2) * safe
    cells = lambda x: x.reshape(H // C, C, W // C, C).mean((1, 3)); return cells(d) / np.maximum(cells(safe.astype('f4')), .25), cells(safe.astype('f4'))
def main():
    seen, all_d, all_s = read(files[0]), [], []
    for p in files[1:]:
        nxt = read(p); d, s = step(seen, nxt); all_d.append(d); all_s.append(s); seen = nxt
    d, s = np.array(all_d), np.array(all_s); n = len(d); hit = np.zeros_like(d, bool); extra = np.zeros_like(d)
    for k in range(n):
        near = [j for j in range(max(0, k - 5), min(n, k + 6)) if j != k]; usual = np.percentile(d[near], 70, axis=0)
        extra[k] = d[k] - usual; hit[k] = (d[k] > 2.2 * usual + 3.) & (s[k] > .5)
    per = hit.sum((1, 2)); sec = n / rate; bands = np.array_split(hit.sum((0, 2)), 6)
    print(f'{D}: {n + 1} frames, jumping cells a second {per.sum() / sec:.1f}, frames with 3 or more {int((per > 2).sum())}, by height in the picture, top to bottom: ' + ' '.join(f'{b.sum() / sec:.1f}' for b in bands))
    order = np.argsort(-(extra * hit).sum((1, 2)))[:5]; rows = []; print('worst after frames', [(int(k), int(per[k])) for k in order])
    for k in order:
        a, b = read(files[k]), read(files[k + 1])
        for y, x in zip(*np.nonzero(hit[k])): cv2.rectangle(b, (x * C, y * C), (x * C + C, y * C + C), (0, 0, 255), 2)
        rows.append(np.hstack([cv2.resize(a, (960, 540)), cv2.resize(b, (960, 540))]))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 86])
main()
