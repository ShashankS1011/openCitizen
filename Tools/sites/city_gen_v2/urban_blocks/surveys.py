"""Physical QA routes for the works. All coordinates are local metres."""
from __future__ import annotations

import math

from .plans import PITCH
from .circulation import Streets, corona_plate
from .routes import Ways
from .interiors import rooms
from .east_foundry import INGRESS, CENTRE


# Floor points. Stop far enough back to see the whole bench and its machinist.
WALKS = {
    549: [(139.,29.,0.), (149.3674,27.5234,0.), (166.2365,32.1478,0.),
          (166.686,34.442,0.), (166.686,35.702,0.), (166.686,36.572,0.)],
    550: [(117.,52.61,5.24), (123.293,49.5155,5.24), (123.4321,41.0521,5.24),
          (134.146,41.0404,5.24), (138.5581,47.2599,5.24)],
    551: [(108.1786,30.861,0.), (110.89,30.8,0.), (112.,30.8,0.),
          (116.8,30.8,2.62), (118.4,30.8,2.62), (123.2,30.8,5.24),
          (124.31,30.8,5.24), (123.4321,39.7089,5.24), (129.,41.,5.24)],
}


def streets_for(town):
    if town.bid==113:
        return Streets(town,town.site,INGRESS,ring=corona_plate(*CENTRE))
    if town.bid==701:
        from . import night_market
        return Streets(town,town.site,night_market.INGRESS)
    raise ValueError('Unregistered project '+str(town.bid))


def film(town,nav):
    if town.bid==113:
        return WALKS
    if town.bid==701:
        routes=dict(town.through)
        return {561:routes['concert hall'],562:routes['music gallery'],
                563:nav.route(nav.streets.flights[5][1])}
    return {}


def views(town,walks=None):
    # Z is a *floor* for walks, an altitude for aerials. Use a fixed lens
    # within each comparison across layout revisions.
    def shot(key, point, target, fov, airborne=False):
        eye = list(to_site(town, point))
        ground = -1 if airborne else eye[2]
        if not airborne:
            eye[2] = round(eye[2] + 1.64, 5)
        return [key, town.bid, *eye, *to_site(town, target), *([0.] * 6), fov, ground]

    if town.bid==701:
        if walks is None:
            walks=film(town,Ways(streets_for(town)))
        yield shot(552,(111,-42,66),(43,35,7),68,True)
        for k,point,aim,fov in (
            (553,(28.,20.,0.),(5.,19.8,3.),72),
            (554,(47.,6.24,0.),(47.,14.,3.7),79),
            (555,(47.,13.66,.04),(47.,22.,4.13),83),
            (556,walks[562][27],(40.,14.,4.9),80),
            (557,walks[562][68],(40.,20.,5.41),77),
            (558,(61.,14.,5.24),(57.,20.,7.08),77),
            (559,(56.,24.,10.48),(74.,25.,13.42),74),
            (560,(7.9,43.,0.),(8.,62.,2.7),76)):
            yield shot(k,point,aim,fov)
        for key,trace in walks.items():
            a,b=trace[:2]
            yield shot(key,a,(*b[:2],a[2]+1.64-math.dist(a,b)*math.tan(math.radians(2))),78)
        return
    for key, point, target, fov in (
        (535, (132,-13,13.8), (144,28,10.8), 80),
        (536, (138.5,-22,8.3), (140,24,9.1), 72),
        (540, (215,-50,143), (134,58,17), 68),
        (548, (134,43,44), (143,41,2), 73),
    ):
        yield shot(key, point, target, fov, True)
    for key, point, target, fov in (
        (504, (117,52,0), (142,43.1,3.2), 77),
        (505, (159,51.68,0), (145,42,4), 78),
        (506, (215,108.731,0), (169,110,3.2), 72),
        (507, (141,47,0), (161,40,3.4), 74),
        (508, (123,27,0), (140,31,2.4), 69),
        (509, (197.504,80,5.24), (186,76,6.93), 76),
        (510, (146.444,34.556,5.24), (135,41,8), 80),
        (511, (169,33.604,10.48), (180,29,13.2), 80),
        (520, (108.1786,30.861,0), (122,30.8,6.9), 76),
        (521, (124,40,5.24), (152,45,7.87), 76),
        (522, (121.836,29.646,10.48), (102,32,13.2), 74),
        (523, (104,30.494,15.72), (121,36,21), 71),
        (528, (86,49,0), (79,51,2.27), 66),
        (529, (136.48,5.44,0), (139,15,5.1), 78),
        (530, (134.666,26,5.24), (146,41,8.23), 81),
        (531, (129,41,0), (139,40,6), 82),
        (532, (132.4,51,15.72), (142,33,22.2), 79),
        (541, (108.3,7,0), (109,26,4.28), 71),
        (542, (183,31,0), (154,29,3.8), 78),
        (543, (166.2365,32.1478,0), (166.686,38.1,1.37), 69),
        (544, (129,41,5.24), (145,40,12), 86),
        (545, (127,53.214,5.24), (142,41,8.2), 79),
        (546, (144.106,27.467,15.72), (145,46,20.2), 83),
        (547, (142,26.5,15.72), (112,32,18.92), 77),
    ):
        yield shot(key, point, target, fov)
    for key, trace in WALKS.items():
        a, b = trace[:2]
        aim = (*b[:2], a[2]+1.64-math.dist(a,b)*math.tan(math.radians(2)))
        yield shot(key, a, aim, 78)


def to_site(town, point):
    u, v, h = point
    return [round(float(a), 5) for a in (*town.basis.xy(u, v), town.ground + h)]


def apply(plan, town):
    """Add exact routes, the counter reach checks and walks used to record film."""
    streets = streets_for(town)
    if streets.orphans:
        raise ValueError(('Isolated raised streets',town.bid,streets.orphans))
    nav = Ways(streets)
    walks=film(town,nav)
    shots = {row[0]: row for row in views(town,walks)}
    shots.update({row[0]: row for row in plan['survey']})
    plan['survey'] = [shots[i] for i in sorted(shots)]
    plan.setdefault('survey_walks',[])

    def add(group, points):
        flat = [v for p in points for v in to_site(town, p)]
        if len(flat) < 6:
            raise ValueError('Empty walk')
        plan['walks'].append([town.bid, group, *flat])
        return flat

    before = len(plan['walks'])
    for _, points in nav.survey():
        add(10, points)
    count = len(plan['walks']) - before
    for level in range(max(town.plates)+1):
        for item, role, _, route in rooms(town, level):
            if role != 'booth':
                continue
            if math.dist(*route) < .96:
                raise ValueError('Insufficient reach to '+item.key)
            plan['counters'].append([len(plan['walks']), item.key])
            add(4, [(*p, level*PITCH) for p in route])
    for key, trace in walks.items():
        plan['survey_walks'].append([key, 20., *add(12, trace)])
    return dict(routes=count, floors=len(streets.active), entries=len(streets.entrances),
                destinations=len(streets.counters), stairs=len(streets.flights))
