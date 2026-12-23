"""Shared frames for the risers, railings and planted walls of each terrace."""
from __future__ import annotations

from itertools import groupby
from math import ceil, fsum

from ...urban_blocks import kit
from . import gardens, revetment


def rail(m, width, zone, ordinal):
    """Keep the entire parapet on the outer side of the surveyed coping."""
    c = gardens.DISTRICTS[zone]
    length = width - .019
    # The twin shoes bookend each section, including either side of an opening.
    m.box(0., -.086, -.012, length, .171, .144, c.field, True, cut=.036)
    m.box(0., -.067, .974, length, .121, .092, c.trim, True, cut=.034)
    m.box(0., -.082, .895, length-.022, .088, .078, c.shell)
    posts = ceil((length-.17) / (2.28 if c.form < .92 else 1.79))
    pitch = (length-.17) / posts
    for j in range(posts+1):
        x = pitch*(j-posts*.5)
        m.beam((x,-.11,.051),(x,-.058,.946),.085,c.shell,depth=.111,solid=True)
        m.box(x,-.1,.144,.131,.147,.19,c.trim,cut=.028)
        m.box(x,-.075,.86,.15,.135,.126,c.field,cut=.019)
    if zone in ('east_foundry', 'grand_starport', 'maritime_harbor'):
        # Raked braces on service wharves and aprons.
        m.box(0.,-.068,.409,length-.131,.068,.069,c.shell,True)
        for j in range(posts):
            x = pitch*(j-posts*.5)
            side = 1 if (ordinal+j)%2 else -1
            m.beam((x+pitch*.5-side*.343,-.119,.127),
                   (x+pitch*.5+side*.343,-.119,.85),.061,c.trim,depth=.051)
    elif zone in ('capitol_civic','midtown_residential','hillside_oldtown'):
        # A narrow pair of mouldings under a turned timber or brass rail.
        for k,z in enumerate((.29,.49,.746)):
            m.box(0.,-.068,z,length-.139,.068,.044 if k else .091,
                  c.field if k else c.shell,not k)
    else:
        m.box(0.,-.078,.46,length-.137,.073,.209,c.shell,True)
        m.box(0.,-.119,.444,length-.149,.021,.053,c.trim)
    if ordinal%3==0:
        m.box(0.,-.124,.875,.531,.037,.096,c.field)
        m.box(0.,-.151,.873,.431,.036,.038,c.light)


def face(m, q):
    if q.planted:
        gardens.bay(m, q.width, q.start, q.end, q.zone, q.seed+q.ordinal)
    else:
        revetment.bay(m, q.width, q.start, q.end, q.zone, q.seed, q.ordinal)
    if q.rail:
        rail(m, q.width, q.zone, q.ordinal)


def courses(seats, destination):
    """A single local mesh pair per terrace, never one actor per panel."""
    parts, placements = [], []
    for bid, stream in groupby(sorted(seats,key=lambda q:q.bid),key=lambda q:q.bid):
        bays = list(stream)
        x = round(fsum(q.axis.x for q in bays)/len(bays),3)
        y = round(fsum(q.axis.y for q in bays)/len(bays),3)
        z = bays[0].z
        m = kit.studio()
        for q in bays:
            face(m.moved(q.axis.x-x, q.axis.y-y, q.z-z, q.axis.angle), q)
        key = f'ub49_gradebank_{bid}'
        parts.append(kit.export(m, key, destination))
        placements.append([key, [x,y,z,0.]])
    return parts, placements
