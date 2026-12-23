"""Compare the same three Meridian cameras across the local sunset.

All images are native AutoQA PNGs. Read the solar elevation and key light
from the last in-game trace before the corresponding frame.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil

if __package__:
    from .meridian_gallery import ROOT, frame, read, rows
else:
    from meridian_gallery import ROOT, frame, read, rows

VIEWS = {570: 'Market square', 568: 'Covered lane', 574: 'Roof garden'}


def solar(path):
    last, samples = None, {}
    with path.open(errors='replace') as log:
        for line in log:
            if '[ground-sun]' in line:
                last = dict(re.findall(r'(\w+)=([^ ]+)',line.strip()))
            if last and (hit := re.search(r'\[auto-qa\] VIEW #(\d+) ',line)):
                samples[int(hit[1])] = {k:float(last[k]) for k in ('local','pole','lux','alt_m')}
                last = None
    return samples


def publish(work, previous, dusk, night, day, dest):
    files = []
    data = []
    shots = {v['id']:v for v in read(work/'views.json') if v['district']==2}
    for stage, title in VIEWS.items():
        bid = shots[stage]['bid']
        item = dict(title=title, bid=bid, stage=stage)
        for key, folder, angle in [('earlier',previous,-24),('night',night,-24),('dusk',dusk,-5),('day',day,None)]:
            view = rows(folder/'captures')[stage]
            source = frame(view,folder/'captures',bid,3)
            sun = {}
            if angle is not None:
                sun = solar(folder/'game.log')[stage]
                if abs(sun['local']-angle)>.1:
                    raise ValueError(f"Wrong elevation on stage {stage}")
            name = f'meridian-night/{stage}-{key}.png'
            item[key] = dict(src=name,fps=round(view['fps'],1),**sun)
            files.append((source,dest/name))
        if abs(item['earlier']['local']-item['night']['local'])>.05 or \
                abs(item['earlier']['alt_m']-item['night']['alt_m'])>.15:
            raise ValueError("Different cameras or sun angles")
        data.append(item)
    for src, dst in files:
        dst.parent.mkdir(parents=True,exist_ok=True)
        temp = dst.with_suffix('.part')
        shutil.copyfile(src,temp)
        temp.replace(dst)
    body = Path(__file__).with_suffix('.html').read_text()
    pending = dest/'meridian-night.part'
    pending.write_text(body.replace('@@NIGHT@@',json.dumps(data,allow_nan=False)))
    pending.replace(dest/'meridian-night.html')
    print(len(files),'verified captures',dest/'meridian-night.html')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for option in ('work','previous','dusk','night','day'):
        cli.add_argument(option,type=Path)
    cli.add_argument('--dest',type=Path,default=ROOT/'Saved/Review')
    publish(**vars(cli.parse_args()))
