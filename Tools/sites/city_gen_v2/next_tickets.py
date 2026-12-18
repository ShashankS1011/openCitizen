"""Connect the three kinds of physical fare readers to a city-wide service."""

from __future__ import annotations

import math

from .next_public_realm import anchor, forward, look
from .next_routes import transform

# The coastal circuit calls at *public entrances*, which can be in a
# neighbouring pavilion rather than directly below an overhead line.
CIRCUIT = (
    "crown_quay", "downtown_waterfront", "foundry", "foundry_docks", "starport_east",
    "starport", "river_north", "uptown_east", "grand_central", "uptown_north", "hillside",
    "north_hills", "west_ridge", "west_cove", "harbor_quay", "midtown_west", "midtown_south",
    "neon_market", "capitol",
)
NAMES = {key: key.replace("_", " ").title() for key in CIRCUIT}
NAMES.update({"harbor_quay": "West Harbour", "downtown_waterfront": "Waterfront Exchange",
              "starport": "Meridian Skyport", "capitol": "Concord Capitol"})
SHORT = {key: key.replace("_", " ").upper() for key in CIRCUIT}
SHORT.update({"harbor_quay": "HARBOUR", "downtown_waterfront": "WATERFRONT", "starport_east": "EAST PORT"})


def ticket_gates(site, geometry, profile, shells, dock):
    hubs = site["stage5_elevated_train_report"]["transit_hub_records"]
    entrances = []
    destinations = {}
    for unit in shells:
        metro = unit["archetype"] == "underground_tram_station"
        if not metro and unit["archetype"] != "elevated_tram_maglev_transfer_hub":
            continue
        position, yaw = unit["origin"], unit["yaw_deg"]
        hub = min(hubs, key=lambda h: math.dist(position[:2], h["xy"]))
        key = hub["hub_id"][4:]
        if math.dist(position[:2], hub["xy"]) > 85.:
            continue
        # The broad lower concourse between the ticket barriers and exit
        # remains unoccupied when the adjacent retail props stream in.
        landing = (-.4, -7.55, .01) if metro else (-9.4, -3.95, .05)
        if metro or key not in destinations:
            destinations[key] = (transform(position, yaw, landing), forward(yaw - 90.))
        entrances.append((position, yaw, key, metro))

    origin, quay_yaw = dock["centre"], dock["yaw_deg"]
    destinations["crown_quay"] = (transform(origin, quay_yaw, (-18., 34., 0.)), forward(quay_yaw + 196.))
    stops = [key for key in CIRCUIT if key in destinations]
    if len(stops) < 2:
        raise ValueError("Need at least two staffed stops for a commuter service")
    gates = []

    def sign(base, yaw, mount, **labels):
        tile = min(geometry["chunks"], key=lambda c: math.dist(c["origin"][:2], base[:2]))
        tile.setdefault("departure_signs", []).append(dict(base=base, yaw_deg=yaw, mount=mount, **labels))

    def gate(start, end, point, service, heading, mount, reader_height):
        if end == start or end not in destinations:
            return
        entry, exit_vector = destinations[end]
        gates.append({"reader": point, "arrival": entry, "heading": exit_vector,
                      "from": start, "to": end, "label": f"{service} to {NAMES[end]}  /  fast travel"})
        foot = [*point[:2], round(point[2]-reader_height, 3)]
        code = f"{stops.index(end)+1:02d}"
        sign(foot, heading, mount, name=SHORT[end], express=service != "Coast line",
             service=code + "  " + service.upper())

    for position, yaw, start, metro in entrances:
        i = stops.index(start)
        # Match the five actual pods of each mesh. The outer pair take the
        # stops immediately before and after this one. Centre returns to
        # the player's ship. The remaining two call at the main exchanges.
        xs = (-4., -2.2, -.4, 1.4, 3.2) if metro else (-12.16, -10.92, -9.68, -8.44, -6.64)
        y, h = (-6.27, 1.02) if metro else (-2.36, 1.10)
        choices = [stops[i-1], "starport", "crown_quay", "neon_market", stops[(i+1) % len(stops)]]
        assigned = {start}
        for j in (2, 0, 4, 1, 3):
            for target in [choices[j], "grand_central", "west_cove", "hillside", *stops]:
                if target in destinations and target not in assigned:
                    choices[j] = target
                    assigned.add(target)
                    break
        for j, (x, end) in enumerate(zip(xs, choices)):
            gate(start, end, transform(position, yaw, (x, y, h)), "Coast line" if j in (0, 4) else "Express",
                 yaw, "subway" if metro else "tram", h)
        if metro:
            sign(transform(position, yaw, (0., -11.91, 0.)), yaw, "portal",
                 name=NAMES[start].upper(), code=f"{i+1:02d}")
        if metro and start == "capitol":
            stance = transform(position, yaw, (-.4, -7.77, .01))
            eye = [stance[0], stance[1], stance[2]+1.66]
            site["player_spots"]["next_return_gate"] = anchor(
                stance, look(eye, transform(position, yaw, (-.4, y, h))), "Capitol to Crown Quay")
        if not metro:
            for side in (-1, 1):
                gate(start, "crown_quay", transform(position, yaw, (side*13.8, -2.55, 1.4)),
                     "Pier shuttle", yaw, "kiosk", 1.4)

    ticket = "mktr_ticket_holo_kiosk_2m"
    kind = site["block_part_ids"].index(ticket)
    tint = site["palette_names"].index(profile.assets[ticket].palette)
    for x, end in ((-14., stops[-1]), (-10.5, "neon_market"), (10.5, "starport"), (14., stops[1])):
        if end not in destinations:
            continue
        kiosk = transform(origin, quay_yaw, (x, 39., 0.))
        site["instances"].append([kind, tint, *kiosk, quay_yaw])
        gate("crown_quay", end, transform(kiosk, quay_yaw, (0., -.29, 1.38)), "Pier shuttle",
             quay_yaw, "kiosk", 1.38)
    site["counts"]["total_instances"] = len(site["instances"])
    site["player_spots"]["next_ticket_gate"] = anchor(transform(origin, quay_yaw, (-14., 37.2, .01)),
                                                        forward(quay_yaw+90.), "Crown Quay to Capitol")
    for market in (m for c in geometry["chunks"] for m in c.get("markets", [])):
        side = market["side"]
        kiosk = transform(origin, quay_yaw, (side*141.71, 35., 1.46))
        gate("crown_quay", stops[-1] if side < 0 else stops[1], kiosk, "Pier shuttle",
             quay_yaw - side*90., "kiosk", 1.38)
    for side in (-1, 1):
        sign(transform(origin, quay_yaw, (side*21.35, 39.8, 0.)), quay_yaw, "map",
             stations=[{"key": key, "name": SHORT[key]} for key in stops], west=side < 0)
    site["player_spots"]["next_route_map"] = anchor(transform(origin, quay_yaw, (-21.35, 34.95, .01)),
                                                   forward(quay_yaw+90.), "West coast departures")
    site["high_line"].update(transfers=gates, commuter_stops=stops)
