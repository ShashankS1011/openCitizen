"""Sign visits to existing ground-level benches and tea settees.

Run after venue aisles and upper deck installation, before job offsets,
full collision replay and graph assembly. The group-17 survey remains
untouched. Every accepted kit gets a measured public spur and one or
more signed approaches. A failed approach cannot become a reservation.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from types import SimpleNamespace

import numpy as np

from ...quarters import wards
from ...urban_blocks.plans import Axis
from ...urban_blocks.verify.layout import Walk
from .. import aisle_clearance as ac
from .. import podia, street_trade
from ..streetscape import HOURS
from . import cushions, seat_turns
from .seat_links import SEAT, Front, Link, Pavement, fronts


def _place(front, row, walk, slots):
    climate = wards.local(row["zone"], row["bid"], *row["centre"])
    site = SimpleNamespace(axis=Axis(*front.pose[:2], front.pose[3]), climate=climate)
    mood = street_trade.sample(site)
    day, night = HOURS[mood.family]
    demand = 0.48 + 0.52 * mood.activity
    return dict(
        id=front.uid,
        block=front.bid,
        kind="bench" if front.asset == SEAT else "tea",
        district=row["zone"],
        trade=climate.trade,
        wealth=round(mood.wealth, 4),
        seediness=mood.seediness,
        day=round(demand * day, 4),
        night=round(demand * night, 4),
        walk=walk,
        slots=slots,
    )


def _add(job, row, front, link, seats):
    """One meeting on the original group-17 promenade feeds the fitted seats."""

    def append(label, path):
        job["walks"].append([front.bid, 15, *path.ravel().tolist()])
        job["labels"].append(label)

    index = len(job["walks"])
    place = _place(front, row, index, [q.slot for q in seats])
    job.setdefault("activity", []).append(place)
    append(f"visit {front.uid}", link.path)
    if link.split:
        job.setdefault("seat_links", []).append((link.route, link.segment, index))
    for k, seat in enumerate(seats):
        append(f"aisle {front.uid} {k}", seat.lane)
    return place


@dataclass
class Stop:
    front: Front
    seats: list[cushions.Seat]
    link: Link | None
    declined: list
    reasons: set

    def score(self):
        return (
            self.link is not None,
            len(self.seats),
            -abs(self.front.meeting),
            -self.length() if self.link else 0.0,
        )

    def length(self):
        return round(float(np.linalg.norm(np.diff(self.link.path, axis=0), axis=1).sum()), 3)


class Survey:
    def __init__(self, district, jobs, rooms):
        self.district = district
        self.fixtures = ac.Furnishings(district, jobs, extra=("ub49_verge_",))
        self.pads = cushions.fit(district, {f.asset for room in rooms for f in room})
        # Include even unapproved chairs while planning. Keep the two
        # sides of every seat clear regardless of publication order.
        future = [
            dict(id=f.uid, slots=[cushions.make(f, p).slot for p in self.pads[f.asset]])
            for room in rooms
            for f in room
        ]
        self.occupants = ac.Occupants([*jobs, dict(activity=future)])
        self.rows = []

    def fits(self, graph, fronts):
        """Index the full corridor of every alternative before testing any of them."""
        choices = []
        queries = []
        for f in fronts:
            links = graph.options(f)
            chairs = [list(cushions.arrivals(f, p)) for p in self.pads[f.asset]]
            choices.append((f, links, chairs))
            queries.extend(Walk(0, 15, q.path, None) for q in links)
            for variants in chairs:
                queries.append(Walk(0, 15, variants[0].body, None))
                queries.extend(Walk(0, 15, chair.lane, None) for chair in variants)
        if not choices:
            return
        scene = self.district.scene(queries)
        for f, links, chairs in choices:
            stop = Stop(f, [], None, [], set())
            for k, variants in enumerate(chairs):
                for chair in variants:
                    reason = cushions.test(scene, self.fixtures, self.occupants, f, chair, k)
                    if not reason:
                        stop.seats.append(chair)
                        break
                else:
                    stop.declined.append([k, reason])
            if stop.seats:
                for q in links:
                    reason = ac.assess(scene, self.fixtures, self.occupants, (f.uid, -1), q.path)
                    if not reason:
                        stop.link = q
                        break
                    stop.reasons.add(reason)
            yield stop

    def block(self, job, row, plan, room):
        if not room:
            return
        graph = Pavement(job, plan)
        best = {s.front.uid: s for s in self.fits(graph, room)}
        # At a sloping plot edge the middle of a bench row can be right on
        # the drop. Try both sides on its real measured promenade instead.
        alternatives = [
            replace(s.front, meeting=x) for s in best.values() if s.declined for x in (-1.23, 1.23)
        ]
        for proposal in self.fits(graph, alternatives):
            uid = proposal.front.uid
            if proposal.score() > best[uid].score():
                best[uid] = proposal

        pending = []
        success = {}
        for stop in best.values():
            f = stop.front
            table = dict(bid=f.bid, id=f.uid, asset=f.asset, trace=f.walk, slots=0)
            self.rows.append(table)
            if stop.declined:
                table["declined"] = stop.declined
            if f.meeting:
                table["offset"] = f.meeting
            if not stop.seats:
                table["withheld"] = "furniture"
            elif stop.link:
                self.install(job, row, stop, table)
                success[tuple(f.centre)] = table["walk"]
            else:
                pending.append((stop, table))
        if pending:
            turns = seat_turns.Turns(self, graph, job, [s.front for s, _ in pending], success)
            for stop, table in pending:
                stop.link = turns.connect(stop.front, stop.reasons)
                if stop.link:
                    self.install(job, row, stop, table)
                    table["promenade"] = True
                else:
                    table["withheld"] = "street"
                    table["reasons"] = sorted(stop.reasons) or ["no ground approach"]

    @staticmethod
    def install(job, row, stop, table):
        link = stop.link
        place = _add(job, row, stop.front, link, stop.seats)
        table.update(
            slots=len(stop.seats),
            walk=place["walk"],
            parent=link.route,
            segment=link.segment,
            attachment=link.split,
            length=stop.length(),
        )

    def report(self):
        if list(self.district.assets.changed()):
            raise ValueError("Inputs changed during street seating audit")
        present = [q for q in self.rows if q["slots"]]
        counts = Counter(q["asset"] for q in present)
        summary = dict(
            fixtures=len(self.rows),
            open=len(present),
            blocks=len({q["bid"] for q in present}),
            seats=sum(q["slots"] for q in present),
            kinds=dict(counts),
            withheld=dict(Counter(q["withheld"] for q in self.rows if not q["slots"])),
        )
        return dict(summary=summary, rows=self.rows)


def connect(data, jobs, plans, rows, *, folders=()):
    rooms = [list(fronts(job)) for job in jobs]
    if not any(rooms):
        return dict(summary=dict(fixtures=0), rows=[])
    district = podia.scene(data, folders)
    survey = Survey(district, jobs, rooms)
    for job, plan, room in zip(jobs, plans, rooms, strict=True):
        if job["bid"] != plan["bid"]:
            raise ValueError("Mismatched promenade job")
        survey.block(job, rows[job["bid"]], plan, room)
    return survey.report()
