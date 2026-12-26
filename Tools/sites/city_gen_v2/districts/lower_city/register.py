"""Issue accessible shops and public gallery walks in a single graph update."""

from __future__ import annotations

from collections import defaultdict

from ..legacy_links import live, verify
from . import neighbors


def append(data, traffic, stores, connections, paths):
    from .tenants import activity

    served, network = neighbors.connected(connections, paths)
    if not served:
        return set()
    start = len(data["walks"])
    walks = []
    tags = defaultdict(list)
    places = []
    anchors = live.quarter_nodes(data)
    original = live.old_nodes(data)

    def add(bid, path, *, stop=False, old=False):
        number = start + len(walks)
        walks.append([bid, 15, *path.ravel().tolist()])
        tags["paths"].append(number)
        if stop:
            tags["stops"].append(number)
        if old:
            tags["retained"].append(number)
            tags["live_portals"].append(number)
        return number

    for i, (lane, old) in sorted(connections.items()):
        key, h, v, routes = stores[i]
        if tuple(lane[-1]) not in (original if old else anchors):
            raise ValueError(("Unregistered business address", key))
        if tuple(lane[0]) != tuple(routes["counter"][0]):
            raise ValueError(("Lower street moved", key))
        add(h.span.bid, lane[::-1], old=old)

    for i, j, path in network:
        if tuple(path[0]) != tuple(stores[i][3]["counter"][0]) or tuple(
            path[-1]
        ) != tuple(stores[j][3]["counter"][0]):
            raise ValueError("Business walk does not reach both doors")
        add(stores[i][1].span.bid, path)

    for i in sorted(served):
        key, h, v, routes = stores[i]
        bid = h.span.bid
        number = add(bid, routes["counter"][::-1], stop=True)
        places.append(activity(key, h, v, routes, number))
        add(bid, routes["staff"][::-1])
        if h.loft:
            add(bid, routes["gallery"][::-1], stop=True)

    fresh_routes = dict(traffic)
    for tag, keys in tags.items():
        prior = traffic.get(tag, ())
        if tag == "live_portals" and tag not in traffic:
            prior = traffic["gates"] + traffic["retained"]
        fresh_routes[tag] = [*prior, *keys]
    all_places = [*data["activity"]["places"], *places]
    if len({p["id"] for p in all_places}) != len(all_places):
        raise ValueError("Duplicate business address")
    next_data = dict(
        data,
        walks=data["walks"] + walks,
        activity=dict(data["activity"], places=all_places),
    )
    graph = verify.graph(next_data, fresh_routes)
    prior = data["walkways"]
    if graph["points"][: len(prior["points"])] != prior["points"] or any(
        graph[key] != prior[key] for key in ("doors", "upper")
    ):
        raise ValueError("A lower street moved a numbered entrance")
    if any(not set(prior[key]) <= set(graph[key]) for key in ("portals", "market")):
        raise ValueError("A business lost a public street")
    graph["approaches"] = prior["approaches"]
    next_data["walkways"] = graph
    nodes = live.quarter_nodes(next_data)
    for p in places:
        if any(
            tuple(u[k]) not in nodes for u in p["slots"] for k in ("approach", "point")
        ):
            raise ValueError(("Missing business address", p["id"]))
    data.update(next_data)
    traffic.update(fresh_routes)
    return served
