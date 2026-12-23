"""Publish an audited set of 1080p district captures into the local review atlas.

    python3 Tools/qa/meridian_gallery.py STAGE TAKE/captures --district 1 \
        --label "Harbor · Day" --before CONTROL/captures --shots 564 565 570 577

TAKE and CONTROL are game runs using the same numbered district cameras.
Use review_clip.py on TAKE/captures before publishing camera walks. Keep the
original frames and measured playback timing. Rebuild meridian_districts.py
after adding the selected chapters.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import shlex
import struct

ROOT = Path(__file__).resolve().parents[2]


def read(source):
    return json.loads(source.read_bytes())


def rows(folder):
    result = {}
    for row in read(folder/'auto_qa_metrics.json')['views']:
        key = row['id']
        if row['skipped']:
            continue
        if key in result:
            raise ValueError(f"Duplicate stage {key}")
        result[key] = row
    return result


def frame(row, folder, bid, level):
    filename = row['file']
    if (Path(filename).name != filename or not filename.endswith('.png') or row['frames'] < 1
            or row['suite'] != 'district_blocks'):
        raise ValueError(f"Invalid source capture {filename}")
    words = dict(re.findall(r'(\w+)=([^ ]+)', row['note']))
    for token, expected in dict(quarter_ok=1, plot=bid, level=level, nulls=0, mismatch=0).items():
        if words.get(token) != str(expected):
            raise ValueError(f"Unexpected {token} in stage {row['id']} at lot {bid}")
    path = folder/filename
    with path.open('rb') as stream:
        header = stream.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', header[16:24]) != (1920,1080):
        raise ValueError(f"Expected a 1920×1080 PNG for {filename}")
    return path


def poses(work,folder,district):
    """Match every element the survey camera consumes, including the measured floor.

    Between two city publishes, equal shot IDs and block numbers alone do not
    imply the same camera. Check the launch chapter and pinned file individually.
    """
    launch = folder.parent/'route'
    if not launch.is_file():
        raise ValueError('Missing original camera launch arguments')
    opts = shlex.split(launch.read_text())
    chapters = [v.split('=',1)[1] for v in opts if v.lower().startswith('-quarterdistrict=')]
    if (chapters or ['1']) != [str(district)]:
        raise ValueError('District does not match the launched camera chapter')
    raw = (work/'architecture/meridian_next_quarters_v1.json').read_bytes()
    rows = {}
    for view in json.loads(raw)['survey']:
        key = view[0] - 1000*(district-1)
        if not 564 <= key < 577:
            continue
        if len(view)!=16 or key in rows:
            raise ValueError('Invalid or duplicate survey pose')
        rows[key] = view[1:]
    return hashlib.sha1(raw).hexdigest(),rows


def chapter(work, folder, before, district, shots, label, root, skip_before, *,
            lighting_control=False, day_night=False, compare=None, before_work=None, before_district=None, visual_study=False):
    if before_district is not None and not before_work:
        raise ValueError('A different camera chapter requires the matching earlier work directory')
    if before_work:
        if not compare or not before:
            raise ValueError('Name both survey builds with --compare and provide earlier captures')
        _, after_poses = poses(work,folder,district)
        before_digest, before_poses = poses(before_work,before,before_district or district)
    if compare is not None:
        if (not before or day_night or lighting_control or len(compare) != 2
                or not all(v.strip() for v in compare) or compare[0] == compare[1]):
            raise ValueError("Choose two distinct labels and a control capture")
        lighting_control = True
    if day_night:
        if not before or lighting_control:
            raise ValueError("Day and night require one daylight control")
        lighting_control = True
    lookup = {r['id']:r for r in read(work/'views.json') if r['district'] == district}
    digest = hashlib.sha1((work/'architecture/meridian_next_quarters_v1.json').read_bytes()).hexdigest()
    if not before_work:
        before_digest = digest
    current = rows(folder)
    original = rows(before) if before else {}
    selected = shots or list(current)
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("Choose distinct district stages")
    slug = re.sub('[^a-z0-9]+','-',label.lower()).strip('-')
    if not slug:
        raise ValueError("Use a distinct chapter name")
    posts, copies = [], []
    for stage in selected:
        view, take = lookup[stage], current[stage]
        bid = view['bid']
        title = view['subject']
        photo = frame(take, folder, bid, 3)
        words = dict(re.findall(r'(\w+)=([^ ]+)',take['note']))
        if words.get('layout', digest) != digest:
            raise ValueError(f"Stage {stage} was made with a different district layout")
        item = dict(bid=bid, stage=stage, title=title, image=f'{slug}/{stage}.png',
                    fps=round(take['fps'],1), chapter=label, p95=round(take['p95_frame_ms'],1),
                    gpu=round(take['gpu_ms'],1), draws=round(take['draws']))
        if 'layout' in words:
            item['build'] = words['layout']
        # An aerial can look across many parcels. Its bid is a jump target
        # in the street atlas, not the footprint of the pictured structure.
        if view.get('route', '').startswith(('skybridge ', 'landmark ')):
            item['area_view'] = True
        for count in ('visitors45','walking45','dressed45'):
            if count in words:
                item[count] = int(words[count])
        copies.append((photo, root/item['image']))
        if stage in original and stage not in skip_before and stage < 577:
            earlier = frame(original[stage],before,bid,3 if lighting_control else 0)
            if lighting_control:
                if 'build' not in item or f'layout={before_digest}' not in original[stage]['note'].split():
                    raise ValueError("Both comparison runs must match their verified layouts")
                if before_work:
                    if stage not in after_poses or after_poses[stage] != before_poses.get(stage):
                        raise ValueError(f"Stage {stage} camera changed between district builds")
                    if after_poses[stage][0] != bid:
                        raise ValueError(f"Stage {stage} survey and parcel disagree")
                    item['controlBuild'] = before_digest
                if compare:
                    item.update(control=compare[0], change=compare[1])
                elif day_night:
                    item.update(control="Day", change="Night")
                else:
                    item.update(control="Prior lighting", change="New daylight")
            layout = re.search(r'\blayout=(\S+)',original[stage]['note'])
            if layout and layout.group(1) != before_digest:
                raise ValueError(f"Stage {stage} control uses a different survey camera set")
            item['before'] = f'{slug}/{stage}-before.png'
            copies.append((earlier,root/item['before']))
            item['earlierFps'] = round(original[stage]['fps'],1)
        if stage >= 577:
            clip = folder/'clips'/f'{stage}.mp4'
            if not clip.is_file() or 'arrived=1' not in take['note'] or 'travel=1' not in take['note']:
                raise ValueError(f"Missing finished film for {stage}")
            item['film'] = f'{slug}/{stage}.mp4'
            copies.append((clip,root/item['film']))
        if visual_study:
            item['study'] = True
            for key in ('fps','earlierFps','p95','gpu','draws'):
                item.pop(key, None)
        posts.append(item)
    gallery = root/'gallery.json'
    existing = read(gallery) if gallery.is_file() else []
    for entry in existing:
        if entry['image'].split('/')[0] == slug and entry['chapter'] != label:
            raise ValueError("Ambiguous chapter file names")
    start = next((i for i,r in enumerate(existing) if r['chapter']==label),0)
    merged = [r for r in existing if r['chapter']!=label]
    merged[start:start] = posts
    (root/slug).mkdir(parents=True, exist_ok=True)
    for src, dest in copies:
        tmp = dest.with_suffix(dest.suffix+'.part')
        shutil.copyfile(src,tmp)
        tmp.replace(dest)
    pending = gallery.with_suffix('.tmp')
    pending.write_text(json.dumps(merged,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    pending.replace(gallery)
    return posts


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('captures',type=Path)
    p.add_argument('--before',type=Path)
    p.add_argument('--lighting-control',action='store_true',
                   help='Compare two captures of the same full geometry under different lighting')
    p.add_argument('--day-night', action='store_true',
                   help='Compare daylight (--before) with night in the same district layout')
    p.add_argument('--compare', nargs=2, metavar=('BEFORE','AFTER'),
                   help='Name both sides of a comparison at the same camera pose')
    p.add_argument('--before-work',type=Path,help='Verify the signed camera set of another build')
    p.add_argument('--before-district',type=int,help='Chapter of the earlier build if different')
    p.add_argument('--visual-study',action='store_true',
                   help='Exclude timing when the capture shared the machine with an asset import')
    p.add_argument('--district',type=int,default=1)
    p.add_argument('--shots',type=int,nargs='+')
    p.add_argument('--skip-before',type=int,nargs='+',default=[])
    p.add_argument('--label',required=True)
    p.add_argument('--root',type=Path,default=ROOT/'Saved/Review/meridian-harbor')
    args = p.parse_args()
    if args.lighting_control and not args.before:
        p.error('--lighting-control needs --before')
    result = chapter(args.work,args.captures,args.before,args.district,args.shots,
                     args.label,args.root,args.skip_before,lighting_control=args.lighting_control,
                     day_night=args.day_night,compare=args.compare,
                     before_work=args.before_work,before_district=args.before_district,
                     visual_study=args.visual_study)
    print(args.label,len(result),'views',sum('film' in r for r in result),'films',
          sum('before' in r for r in result),'comparisons')
