"""From the surveyed city to a tested, staged district layout and asset library.

    python3 -m Tools.sites.city_gen_v2.districts Intermediate/Port --folder PATH
    python3 -m Tools.sites.city_gen_v2.districts Intermediate/Courts --around 701 2 --list

--folder points to matching earlier collision meshes if current library versions
have replaced them. The installed city is left alone unless --publish is passed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from . import assembly, fixture_refits, habitat, precincts, publish, references
from .. import publish_quarter_ground
from .survey import Source, _measure_city
from ..quarters import audit, finish, renewal
from ..quarters import publish as layers
from ..urban_blocks import kit
from ..urban_blocks.publish import install


def build(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('work', type=Path)
    cli.add_argument('--observations', type=Path, help='Optional districts.habitat snapshot')
    cli.add_argument('--folder', type=Path, action='append', default=[])
    cli.add_argument('--block', type=int, action='append', default=[], help='Include an ordinary lot')
    cli.add_argument('--around', type=int, nargs=2, action='append', default=[], metavar=('LOT','RINGS'))
    cli.add_argument('--compact', action='store_true', help='Use the original three clusters without the connecting streets')
    cli.add_argument('--add', type=int, metavar='N',
                     help='Continue the current signed street plan by N lots (default 0)')
    cli.add_argument('--grow', type=int, metavar='N',
                     help='Start a fresh sequence on the original streets or --extend-from baseline')
    cli.add_argument('--extend-from', type=Path, metavar='PRIOR',
                     help='Use the signed walks of a previous district build to plan --grow')
    cli.add_argument('--hold', type=int, action='append', default=[], metavar='LOT',
                     help='Defer a pending lot during --grow without waiving a street link')
    cli.add_argument('--ground-source', type=Path, help='Archived loc_kit for the seven fitted streets')
    action = cli.add_mutually_exclusive_group()
    action.add_argument('--list', action='store_true', help='Print addresses only')
    action.add_argument('--publish', action='store_true', help='Install after the final collision audit')
    args = cli.parse_args(argv)
    if args.add is not None and (args.add < 0 or args.grow is not None or
                                 args.compact or args.block or args.around):
        cli.error('--add requires a nonnegative count on the current production streets')
    if args.grow is not None and (args.grow < 0 or args.compact or args.block or args.around):
        cli.error('--grow requires a nonnegative count and the complete production streets')
    if args.extend_from is not None:
        if args.grow is None or args.work.resolve() == args.extend_from.resolve():
            cli.error('--extend-from requires --grow and a separate work directory')
        if args.observations is None:
            args.observations = args.extend_from / 'observations.json'
    if args.hold and args.grow is None:
        cli.error('--hold requires --grow')
    for root in args.folder:
        if not root.is_dir():
            cli.error(f'No collision folder at {root}')
    args.folder = list(references.folders(args.folder))
    if not args.list:
        references.check(args.folder)
    data = (args.observations.read_bytes() if args.observations
            else _measure_city(renewal.load().basis, tuple(args.folder)).encode('utf-8'))
    rows = {r['bid']:r for r in json.loads(data)}
    ids = (precincts.select(rows, args.block, args.around)
           if args.block or args.around else precincts.select(rows, compact=args.compact))
    plan = None
    if args.extend_from is not None:
        from . import infill
        plan = infill.read(rows, args.extend_from)
        ids = plan.select(args.grow, held=args.hold)
    elif args.grow is not None:
        from .growth import Growth
        ids = Growth(rows, base=ids).select(args.grow, held=args.hold)
    elif not (args.block or args.around or args.compact):
        from . import infill
        plan, ids = infill.production(rows, args.add or 0)
    batches = precincts.components(rows, ids)
    for i, sites in enumerate(batches, start=1):
        print('District', i, 'has', len(sites), 'blocks', *sites, flush=True)
    if args.list:
        return
    work = args.work
    if (work / kit.DEST.name).resolve() == kit.DEST.resolve():
        cli.error('The work directory must be outside the installed library')
    # Select streets and write briefs against the same survey. Ground
    # repairs affect construction and contacts, never the choice of sites.
    work.mkdir(parents=True, exist_ok=True)
    survey = work / 'observations.json'
    if not survey.exists() or survey.read_bytes() != data:
        survey.write_bytes(data)
    overlay = work / "meridian_quarter_ground" if fixture_refits.records(ids) else None
    if overlay:
        if overlay.exists():
            publish_quarter_ground.receipt.validate(overlay)
        else:
            publish_quarter_ground.publish(overlay, source=args.ground_source)
    source = Source(ids, survey, folders=(*args.folder, overlay) if overlay else args.folder)
    if source.buildable != ids:
        raise ValueError('Reserved sites changed since the survey')
    if plan is not None:
        exchanges = infill.prepare(source, plan, held=args.hold)
        print('Frontage exchanges', len(exchanges), exchanges, flush=True)
    sections = sorted([*habitat.FIXED, *ids])
    layers.generate(SimpleNamespace(library=[], stairs=True, section=sections,
                                    publish=False, block=[], work=work))
    if audit.audit(work, [], []):
        raise ValueError('Original street layer audit failed, check audit.json')
    finish.finish(work)
    assembly.generate(work, source)
    result = publish.build(work, args.folder)
    if args.publish:
        install(work)
    print('City', len(result['sections']), 'sections', len(result['walks']), 'routes',
          result['package_count'], 'packages')


if __name__ == '__main__':
    build()
