#!/usr/bin/env python3
"""relief.py <heights.f32> <edge in m> <out.jpg>: a field of relief_at.cpp as a shaded picture, north up."""
import sys, numpy as np
from PIL import Image
h = np.fromfile(sys.argv[1], '<f4'); n = int(round(len(h) ** .5)); h = h.reshape(n, n); s = float(sys.argv[2]) / (n - 1)
gy, gx = np.gradient(h, s); v = np.dstack([-gx, -gy, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2, keepdims=True); l = np.array([-.6, .5, .62]); l /= np.linalg.norm(l)
q = (h - h.min()) / max(float(np.ptp(h)), 1e-6); c = np.dstack([.5 + .4 * q, .48 + .4 * q, .42 + .4 * q]) * (.2 + .95 * np.clip(v @ l, 0, 1))[..., None]
Image.fromarray((np.clip(c, 0, 1)[::-1] * 255).astype('u1')).save(sys.argv[3], quality=90); print(f'{h.min():.0f} to {h.max():.0f} m')
