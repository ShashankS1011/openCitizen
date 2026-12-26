"""Bring isolated municipal shopping streets onto the pad’s numbered network."""

from __future__ import annotations

from math import dist

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from ...quarters import survey
from ...quarters.publish import packed, read
from ..legacy_links import geometry, verify
from . import display, fit, plan, signals
from .courses import COURSES
from .easements import reserve


def components(network):
    count = sum(len(row)-1 for row in network['points'])
    a, b = np.asarray(network['edges'], dtype=int).reshape(-1, 2).T
    graph = coo_matrix((np.ones(len(a), np.uint8), (a, b)), shape=(count, count))
    return connected_components(graph, directed=False)


def _survey(layout, traffic, work, courses):
    # Include previous frontage knots along each ribbon. They set intermediate
    # grades on approach to a dropped kerb, even if no new walk ends there.
    first = last = 0
    if (work/'tower_streets.json').is_file():
        tower = read(work/'tower_streets.json')
        first = tower['first']
        last = first + tower['summary']['walks']
    lower = read(work/'lower_access.json')['first']
    gates = set(traffic['gates']) | set(traffic.get('live_portals', ()))
    options, contacts = [], {}
    wanted = {p for course in courses for p in (course.origin, course.destination)}
    for n, (i, k, p) in enumerate(plan.knots(layout)):
        if layout['walks'][i][1] == 18 or i in gates or first <= i < last or i >= lower:
            options.append(p)
            if p in wanted:
                contacts[p] = (n, i, k)
    return options, contacts


def _proposal(layout, traffic, district, courses):
    options, contacts = _survey(layout, traffic, district.work, courses)
    count, labels = components(layout['walkways'])
    selected, absent = [], 0
    # Reserve no graph edge here. Only keep an itinerary if both original
    # endpoints are live and this measured street would join distinct islands.
    for course in courses:
        if course.origin not in contacts or course.destination not in contacts:
            absent += 1
            continue
        a, b = (labels[contacts[p][0]] for p in (course.origin, course.destination))
        if a != b:
            selected.append(course)
            labels[labels == b] = a
    if not selected:
        return [], contacts, dict(before=count, absent=absent)
    city = read(survey.GEOMETRY)
    streets = plan.Roads(city, list(contacts), options)
    world = geometry.Geometry(layout, district.folders)
    engine = fit.Fitter(city, streets, world)
    tested = [(course, engine.fit(course)) for course in selected]
    world.check()
    art = display.verify(layout, district.folders, [path for _, path in tested])
    world.check()
    return tested, contacts, dict(before=count, absent=absent, display=art)


def _append(layout, traffic, tested, contacts, summary):
    previous = layout['walkways']
    first = len(layout['walks'])
    rows, links = [], []
    for course, path in tested:
        # Own the route at the newly served address. The sampler has
        # checked both directions, including reverse ground intervals.
        a, b = contacts[course.destination], contacts[course.origin]
        for (_, row, k), p in ((a, course.destination), (b, course.origin)):
            if tuple(layout['walks'][row][2+3*k:5+3*k]) != p:
                raise ValueError('Unregistered municipal contact')
        owner, target = layout['walks'][a[1]][0], layout['walks'][b[1]][0]
        if (tuple(path[0]) != course.origin or tuple(path[-1]) != course.destination
                or not geometry.course_ok(path)):
            raise ValueError('Changed signed municipal endpoints or slope')
        centres = list(reversed(course.marks))
        links.append(dict(
            a=owner, b=target, route=first+len(rows), start=list(a[1:]), end=list(b[1:]),
            centres=centres, signals=len(list(signals.stripes(centres))),
            length=round(sum(map(dist, path, path[1:])), 3),
        ))
        rows.append([owner, 14, *path[::-1].ravel().tolist()])

    prospective = dict(layout, walks=layout['walks'] + rows)
    routes = dict(traffic, paths=[*traffic['paths'], *range(first, first+len(rows))])
    network = verify.graph(prospective, routes)
    before = set(zip(previous['edges'][::2], previous['edges'][1::2]))
    after = set(zip(network['edges'][::2], network['edges'][1::2]))
    if (network['points'][:len(previous['points'])] != previous['points'] or not before <= after or
            any(previous[key] != network[key] for key in ('doors', 'upper', 'portals', 'market', 'trips'))):
        raise ValueError('A previous public contact or appointment changed')
    remaining, _ = components(network)
    if remaining != summary['before']-len(rows):
        raise ValueError('Unexpected municipal component count')
    network['approaches'] = previous['approaches']
    summary.update(after=remaining, walks=len(rows), length=round(sum(p['length'] for p in links), 2),
                   crossings=sum(len(p['centres']) for p in links), signals=sum(p['signals'] for p in links))
    report = dict(version=1, first=first, links=links, proof=verify.digest(rows), summary=summary)
    layout.update(walks=prospective['walks'], walkways=network)
    traffic['paths'] = routes['paths']
    return report


def install(district, layout, traffic):
    """After tenants.install, append only fully checked public streets."""
    report = _append(layout, traffic, *_proposal(layout, traffic, district, COURSES))
    (district.work/'public_lanes.json').write_bytes(packed(report))
    print('Municipal footways', report['summary'], flush=True)
    return report
