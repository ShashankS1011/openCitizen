"""Pedestrian cuts through the west salvage hall to Fog-Runner's Den."""

from .next_routes import turn


def connect(site, grid, delta):
    # This uninterrupted run of metal panels separated two old circuits
    # from the shop. Keep the workbench, pump, barrels and stalls in place.
    ids, rows = site["block_part_ids"], site["instances"]
    door = ids.index("fs_wall_arch_door_4m")
    portals = []
    for index, pivot in ((1235, [-294.72, -157.12, 3.63]), (1245, [-275.93, -163.96, 3.63])):
        row = rows[index]
        if ids[row[0]] != "fs_wall_corrugated_4m" or row[2:] != [*pivot, 160.]:
            raise ValueError("West drydock wall has changed. Re-survey the public entrances")
        portals.append([index, *pivot, [door, *row[1:]]])
    _, x, y, _, _ = portals[0]

    def pavement(u, v):
        dx, dy = turn(u, v, -20.)
        px, py = round(x+dx, 3), round(y+dy, 3)
        return [px, py, round(grid.floor_z(px, py), 3)]

    # Open segments become passage edges, never additional stroller
    # patrols. Their endpoints sit on the actual service-yard grade.
    corner = pavement(11.77, 1.03)
    west = [
        list(delta["npc_spots"][12]["point"]), pavement(-.13, -12.2),
        pavement(-2.33, -12.2), pavement(-2.33, -6.65), pavement(-1.48, -2.65),
        pavement(0., -1.10), pavement(0., 1.03), corner, pavement(14.32, 2.67),
    ]
    east = [corner, pavement(20., 1.03), pavement(20., -1.13), pavement(18.18, -.90)]
    delta["foundry_arch_substitutions"] = portals
    delta["foundry_passages"] = [[a, b] for leg in (west, east) for a, b in zip(leg, leg[1:])]
