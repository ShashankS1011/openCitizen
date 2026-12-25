#!/bin/bash
# wall2.sh <out.jpg> [rocks 0|1|2]: the canyon wall from 5 and 50 m, one above the other (the game's cameras 898 wall_5m and wall_50m)
cd "$(dirname "$0")/../../.."; O=Saved/farlook; mkdir -p $O; K=${2:-1}
bash Tools/planet_lab/more/run.sh wall_rocks $O/w5.ppm 1400 1.3450 -118.8887 330 1.72 14 78 70 $K 2>&1 | grep -v warn | tail -1; Intermediate/Standalone/more_wall_rocks $O/w50.ppm 1400 1.3437 -118.8879 330 1.72 22 78 110 $K | tail -1
P=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3; [ -x $P ] || P=python3
$P -c "
import sys
from PIL import Image
a=Image.open('$O/w5.ppm');b=Image.open('$O/w50.ppm');s=Image.new('RGB',(a.width,2*a.height));s.paste(a,(0,0));s.paste(b,(0,a.height));s.save('$1',quality=88)"; rm -f $O/w5.ppm $O/w50.ppm
