"""Gives heads that look too young the skin of somebody ten years older: lines, pores and spots of older heads, at part strength.

All MetaHuman heads share one layout, so a line at the eye of one head lies at the eye of every other. Only the fine part of the older
maps is taken over: the tone, the lips, the lids and the shape of the nose stay the young head's own. Needs numpy, scipy and Pillow, no editor.

The crowd's heads have a colour map of 512 with a third of the pores and freckles of the close-up ones, so a forehead in the sun looked
like wax although its relief was there. They get that fine colour from better maps, each head from another one, and stay as old as they are.

    python3 age_faces.py <folder with <head>_BC.png and <head>_N.png> <out> [head...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

SIDE = 2048      # (4096 for the heads that have close-up maps)
# head: (older head, strength of its lines, of its spots, mirrored), ...
MIX = {
    "MHC_pilot": (("MHC_meridian_citizen_a", .62, .6, False), ("TallMale_Head02", .7, .4, False)),
    "MHC_mechanic": (("TallMale_Head02", 1., .6, True), ("MHC_medbay_medic", .28, .25, False)),
    "ShortFemale_Head01": (("MHC_meridian_citizen_a", .75, .6, True),),
    "AverageFemale_Head01": (("MHC_medbay_medic", .3, .35, True), ("MHC_meridian_citizen_a", .35, .4, False)),
    "AverageFemale_Head02": (("MHC_medbay_medic", .38, .4, False),),
    "ShortMale_Head01": (("TallMale_Head02", .9, .5, False), ("MHC_meridian_citizen_a", .5, .5, True)),
}

# head: (whose pores and freckles, mirrored). (Not from the guard and the merchant: their stubble is painted on.)
GRAIN = {
    "AverageMale_Head02": ("MHC_dock_master", True), "ShortMale_Head02": ("MHC_engineer", True), "TallMale_Head01": ("MHC_dock_master", False),
    "TallMale_Head02": ("MHC_mechanic", True), "ShortFemale_Head02": ("MHC_medbay_medic", False),
}      # (The other dark heads have as much of it as the good ones.)
PORES, FRECKLES = .020, .021      # how much the lightness varies over a millimetre and over a centimetre on the close-up heads


def picture(path):
    return np.asarray(Image.open(path).convert("RGB").resize((SIDE, SIDE), Image.LANCZOS), np.float32)/255.


def ramp(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def places():
    """Where lines may go: the face without hairline, ears and neck, and not on lids, lips and the wings of the nose."""
    v, u = np.mgrid[0:SIDE, 0:SIDE].astype(np.float32)/SIDE
    side = np.abs(u-.5)
    wide = np.interp(v, (.16, .22, .30, .38, .70, .78), (.08, .15, .21, .26, .25, .16))
    face = (1.-ramp(side, wide-.05, wide))*ramp(v, .17, .22)*(1.-ramp(v, .68, .76))
    def spot(cu, cv, ru, rv): return ramp(np.hypot((side-cu)/ru, (v-cv)/rv), .85, 1.35)
    return face*spot(.125, .378, .066, .026)*spot(0., .585, .096, .036)*spot(0., .497, .082, .028)


def lines(path):
    n = picture(path)*2.-1.
    slope = n[..., :2]/np.maximum(n[..., 2:], .3)
    fine = slope-np.stack([gaussian_filter(slope[..., k], 22.*SIDE/2048) for k in (0, 1)], -1)
    return np.clip(fine, -.8, .8)


def spots(path):
    light = np.log(np.maximum(picture(path) @ np.array((.3, .5, .2), np.float32), .02))
    fine = light-gaussian_filter(light, 26.*SIDE/2048)
    return np.clip(fine, -.45, .12)      # (a dark line or mole counts, a highlight hardly)


def age(source, out, head):
    global SIDE
    SIDE = max(2048, Image.open(source/f"{head}_N.png").width)
    where = places()
    slope = picture(source/f"{head}_N.png")*2.-1.
    slope = slope[..., :2]/np.maximum(slope[..., 2:], .3)
    dark = np.zeros((SIDE, SIDE), np.float32)
    for older, much, spotted, mirrored in MIX[head]:
        add, tone = lines(source/f"{older}_N.png"), spots(source/f"{older}_BC.png")
        if mirrored:
            add, tone = add[:, ::-1]*np.array((-1., 1.), np.float32), tone[:, ::-1]
        slope = slope+add*(where*much)[..., None]
        dark += tone*where*spotted
    v, u = np.mgrid[0:SIDE, 0:SIDE].astype(np.float32)/SIDE
    tired = np.exp(-((np.abs(u-.5)-.115)/.05)**2-((v-.418)/.018)**2)      # a little shadow under the eyes
    skin = picture(source/f"{head}_BC.png")*np.exp(dark)[..., None]*(1.-tired[..., None]*np.array((.05, .08, .07), np.float32))
    n = np.concatenate((slope, np.ones_like(slope[..., :1])), -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for name, what in (("BC", skin), ("N", n*.5+.5)):
        Image.fromarray((np.clip(what, 0., 1.)*255.+.5).astype(np.uint8)).save(out/f"{head}_{name}.png")


def grain(source, out, head):
    donor, mirrored = GRAIN[head]
    light = np.log(np.maximum(picture(source/f"{donor}_BC.png") @ np.array((.3, .5, .2), np.float32), .02))
    if mirrored:
        light = light[:, ::-1]
    where, cheek = places(), np.s_[int(.44*SIDE):int(.55*SIDE), int(.62*SIDE):int(.71*SIDE)]
    skin = picture(source/f"{head}_BC.png")
    own = np.log(np.maximum(skin @ np.array((.3, .5, .2), np.float32), .02))
    add = np.zeros_like(light)
    for near, far, much in ((0., 4., PORES), (4., 26., FRECKLES)):
        def band(x): return (gaussian_filter(x, near) if near else x)-gaussian_filter(x, far)
        theirs, mine = band(light), float(band(own)[cheek].std())
        size = np.sqrt(max(much*much-mine*mine, 0.))/max(float(theirs[cheek].std()), 1e-4)      # (only what the head lacks)
        add += np.clip(theirs*size, -.16, .07)
    # Pigment takes more of the blue and green than of the red.
    skin = skin*np.exp(add[..., None]*where[..., None]*np.array((.8, 1.1, 1.25), np.float32))
    Image.fromarray((np.clip(skin, 0., 1.)*255.+.5).astype(np.uint8)).save(out/f"{head}_BC.png")


if __name__ == "__main__":
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for head in sys.argv[3:] or (*MIX, *GRAIN):
        (grain if head in GRAIN else age)(source, out, head)
        print(head, "done", flush=True)
