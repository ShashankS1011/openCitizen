"""Registration, paint and sampling invariants for installed site artwork."""
from __future__ import annotations

import math
import unittest

from PIL import Image, ImageStat

from Tools.site_letters.enamels import OUT,REGIONS,LAYOUTS,rectangles
from Tools.unreal.install_site_enamels import ENAMEL,validate


def remap(x,y,s,turn):
    a,b=math.floor(x/1016),math.floor(y/392)
    target=(a+b*2+min(7,math.floor(8*s)))%8
    if turn and y<1584:
        x+=(target%2-a)*1016
        y+=(target//2-b)*392
    return x,y


class EnamelTests(unittest.TestCase):
    def test_regional_art(self):
        validate()
        for region in REGIONS:
            for layout in LAYOUTS:
                with Image.open(OUT/f"{region}_{layout}.png") as im:
                    for box in rectangles(layout):
                        image=im.crop(box)
                        light=ImageStat.Stat(image.convert("L"))
                        self.assertGreater(light.stddev[0],15,(region,layout,box))
                        self.assertGreater(light.extrema[0][1],128)

    def test_bleed(self):
        for region in REGIONS:
            for layout in LAYOUTS:
                with Image.open(OUT/f"{region}_{layout}.png") as im:
                    for l,t,r,b in rectangles(layout):
                        for x in (l+9,r-9,(l+r)//2):
                            self.assertEqual(im.getpixel((x,t-7)),im.getpixel((x,t)))
                            self.assertEqual(im.getpixel((x,b+6)),im.getpixel((x,b-1)))

    def test_placement(self):
        self.assertIn("float2(1016.0, 392.0)",ENAMEL)
        self.assertEqual(ENAMEL.count("Texture2DSample("),1)
        boxes=rectangles("Field")
        for i,(l,t,r,b) in enumerate(boxes):
            for j in range(8):
                for x,y in ((l,t),(r,t),(r,b),(l,b),((l+r)/2,(t+b)/2)):
                    u,v=remap(x,y,j/8,True)
                    left,top,*_=boxes[(i+j)%8 if i<8 else i]
                    self.assertEqual((u-left,v-top),(x-l,y-t))
        for x,y,r,b in rectangles("Urban")+boxes:
            self.assertEqual(remap(x,y,1,False),(x,y))

    def test_paired_canopies(self):
        # The two canopy plates share the same seed, two rows of the
        # original atlas apart in linear numbering. Always give one of
        # them a landscape and the other an instrument or trade mark.
        for j in range(8):
            rows = [int(remap(1540,y,(j+.5)/8,True)[1]//392)%2
                    for y in (204,596)]
            self.assertEqual(sorted(rows),[0,1])


if __name__ == "__main__":
    unittest.main()
