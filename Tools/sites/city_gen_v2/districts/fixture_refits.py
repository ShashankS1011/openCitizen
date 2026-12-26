"""Level-three, address-stable changes to legacy street fixtures.

The approved source pose is deliberately stored, never re-read to make it
match a newer tape. Targets preserve all source fields other than XYZ and
an optional change of yaw. A missing target deactivates only this address.
"""
from __future__ import annotations

import math
from pathlib import Path

from . import pavement_refits, terrace_fixtures

TREE = "mkst_tree_grate_planter_bed_4m"
CROWN = "meridian_next_olive_crown"
BENCH = "mkf_civic_planter_bench_4m"
OLIVE = "mkhs_sculpted_olive_tree_planter_3m"
CORE = "sub_vertical_transfer_core_12m"
LAMP = "mkst_tall_civic_streetlamp_7m"
ALLOWED = {CORE, TREE, CROWN, BENCH, OLIVE, "mkf_water_cistern_pod", "mkl_vending_dispenser_unit",
           "mkst_solar_shade_pergola_6m", "mku_grimy_vending_kiosk_2m", "mkst_terraced_amphitheater_bench_6m"}
ALLOWED.update(key for _, key, _, _ in terrace_fixtures.REFITS)
# Pieces with a front may also be turned to the street they serve. See street_fronts.py.
TURNED = {"mkst_parcel_drop_locker_bank_4m", "mkst_cafe_bistro_patio_set_3m", "mkst_street_food_synth_cart_3m",
          "mkf_street_kiosk_counter_4m", "mkst_public_comm_booth_pod_3m", BENCH,
          "mkl_vending_dispenser_unit", "mku_grimy_vending_kiosk_2m", "mktr_ticket_holo_kiosk_2m"}
ALLOWED.update(TURNED)
# Equal pieces that give way to different ones, see plazas and wayside.
ALLOWED.update(("st2_civic_plaza_monument_16m", "mkhs_holo_art_pedestal_2m", "mkhs_brass_wayfinding_monolith_3m", "mkf_aeroponic_foliage_cluster", "mkl_holo_directory_kiosk"))

# (address, original part ID, old pose, destination). Keep each crown directly
# over its matching planter, including the original planting depth and scale.
BRIDGES = (
    (13742, "mkf_water_cistern_pod", [826.62, 459.89, 7.205, 236.44], [826.82, 444.586, 7.3119]),
    (13783, TREE, [976.68, 732.32, 10.196, 242.97], [957.88, 771.98, 12.134]),
    (13837, TREE, [1587.24, 1515.44, 26.57, 245.4], [1529.82, 1467.33, 25.634]),
    (13893, TREE, [1736.93, 1961.19, 29.864, 248.49], [1757.555, 2021.015, 29.9951]),
    (14016, BENCH, [1149.82, 725.01, 10.358, 73.79], [1141.81, 713.04, 10.2723]),
    (14088, "mkl_vending_dispenser_unit", [1859.88, 1948.66, 30.017, 75.64], [1841.23, 1941.71, 30.1012]),
    (14092, BENCH, [1864.14, 1965.57, 30.379, 76.08], [1849.54, 1968.17, 30.1925, 256.08]),
    (14187, "mkst_solar_shade_pergola_6m", [1724.29, 1967.44, 30.046, 246.05], [1701.554, 1975.389, 30.9301]),
    (15144, TREE, [1600.32, 1520.19, 26.592, 254.47], [1618.845, 1581.590, 27.3177]),
    (23537, OLIVE, [1729.93, 1965.24, 29.843, 278.07], [1745.08, 1979.74, 29.9321]),
    (51263, CROWN, [976.68, 732.32, 10.09, 58.12, 0., 0., 1.0995], [957.88, 771.98, 12.028]),
)
CROSSINGS = (
    (13370, TREE, [404.88, 340.03, 3.786, 1.88], [402.26, 314.37, 3.8715]),
    (20282, TREE, [-548.65, 885.76, 31.839, 270.0], [-611.94, 864.185, 31.328, 0.0]),
    # No nearby pavement supports this wide bed. Keep a paired empty
    # address for it and its crown, never a tree on the exchange roof.
    (26967, TREE, [-553.04, 751.05, 25.712, 173.47], []),
    # These tree grates and their concrete bearings filled four entire
    # sidewalk widths at the paired tram and hillside crossings. The new
    # poses retain the full canopies on open, level courtyard paving.
    # The old stop occupied the whole return from the painted crossing.
    # Turn the three active seats into the court, on the same trip. The
    # shallow platform remains part of the walking surface on the hill.
    (21031, BENCH, [32.7, 1251.52, 30.445, 90.0], [28.51, 1228.75, 28.643, 0.0]),
    (21734, TREE, [411.35, 1821.76, 38.989, 270.0], [433.69, 1883.94, 39.636]),
    (30470, TREE, [405.76, 1828.65, 38.998, 180.0], [462.42, 1854.35, 39.656]),
    (36403, TREE, [1225.23, 489.25, 7.683, -171.18], [1289.81, 483.75, 6.636]),
    (36408, TREE, [1237.25, 491.83, 7.805, 195.18], [1287.91, 475.77, 6.636]),
    (36852, "mkst_terraced_amphitheater_bench_6m", [1561.86, 838.6, 28.007, 12.0], [1511.4, 834.76, 26.328]),
    (37057, OLIVE, [1643.9, 980.2, 35.257, 8.19], [1625.68, 972.06, 35.2774]),
    (50756, CROWN, [404.88, 340.03, 3.593, 252.64, 0.0, 0.0, 1.1378], [402.26, 314.37, 3.6785]),
    (51278, CROWN, [-553.04, 751.05, 25.535, 75.42, 0.0, 0.0, 1.1309], []),
    (51377, CROWN, [-548.65, 885.76, 31.574, 314.65, 0.0, 0.0, 1.1696], [-611.94, 864.185, 31.063]),
)

# tile number, original bearing number, original host, surveyed depth
BEARINGS = (
    (14, 198, 20282, .401), (14, 507, 26967, .319),
    (19, 88, 21734, .343), (19, 313, 30470, .196),
    (21, 274, 36403, .195), (21, 277, 36408, .263), (21, 366, 36852, .267),
    (22, 15, 13837, .195), (23, 64, 14187, .269), (27, 8, 14092, .353),
)


# Solid visual mock-ups with neither landing nor lift. These five overlap
# active road centrelines at grade. Keep the real station portals and every
# other shaft. Address and full pose must match before a removal is applied.
ROAD_CORES = (
    (11347, CORE, [301.52, 325.02, 3.51, 222.27], []),
    (11356, CORE, [-395.02, 706.24, 17.95, 66.5], []),
    (11712, CORE, [-1404.92, 196.9, 13.81, 356.63], []),
    (11715, CORE, [-2146.04, 278.6, 19.09, 234.46], []),
    (11724, CORE, [-559.84, 1326.72, 47.92, 198.43], []),
)


def on_boulevards(folders):
    """Use the most recent staged ground that would win the mesh lookup."""
    from ....unreal import quarter_ground_receipt as receipt
    for folder in reversed(tuple(folders)):
        path = Path(folder) / receipt.RECEIPT
        if path.is_file():
            return receipt.read_receipt(path)["schema"] == "meridian_quarter_ground_v2"
    return False


def records(bids, *, folders=()):
    rows = (*ROAD_CORES, *BRIDGES, *CROSSINGS) if {87, 112} <= set(bids) else ()
    if rows and on_boulevards(folders):
        rows = (*rows, *terrace_fixtures.REFITS, *pavement_refits.records())
    return [[i, key, list(old), list(new)] for i, key, old, new in sorted(rows, key=lambda r: r[0])] if rows else ()


def _pose(v, sizes):
    return isinstance(v, (tuple, list)) and len(v) in sizes and all(
        type(x) in (float, int) and math.isfinite(x) for x in v)


def corrections(active, changes):
    """Return replacements keyed by unmodified address. Reject stale input."""
    output = {}
    previous = -1
    if not isinstance(changes, (tuple, list)) or not changes:
        raise ValueError("Empty fixture changes")
    for change in changes:
        if not isinstance(change, (tuple, list)) or len(change) != 4:
            raise ValueError("Malformed street fixture change")
        i, key, old, new = change
        if (type(i) is not int or not previous < i < len(active) or
                not isinstance(key, str) or key not in ALLOWED or
                not _pose(old, (4, 7)) or not _pose(new, (0, 3, 4))):
            raise ValueError(f"Invalid street fixture change {change}")
        if key == CORE and (i, key, list(old), list(new)) not in ROAD_CORES:
            raise ValueError(f"Unsurveyed transfer core change at address {i}")
        actual, row = active[i]
        alias = {CROWN: "cy01_olive", LAMP: "ft01_boulevard_lamp"}
        if actual not in (key, alias.get(key, key)) or list(row[2:]) != list(old):
            raise ValueError(f"Stale street fixture at address {i}")
        turned = key in TURNED and len(new) == 4 and new[3] != old[3]
        if new and (not (turned or 0. < math.dist(old[:3], new[:3])) or math.dist(old[:3], new[:3]) > 80. or abs(new[2]-old[2]) > 2.1
                    or len(new) == 4 and not -360. <= new[3] <= 360.):
            raise ValueError(f"Unreasonable relocation at address {i}")
        output[i] = (actual, [*row[:2], *new, *row[2+len(new):]] if new else [])
        previous = i
    return output


def unseat(chunks, matching_tiles, *, boulevards=False):
    """Remove these bearings from ORIGINAL tape, preserving unrelated indices.

    For tile 14 (and 17/18), also apply streets.plinths.refit to the original
    tape, then subtract both sets in a single pass over original indices.
    """
    from ..next_streetscape import StreetKit, _feet, transform
    from ..quarters import survey
    from ..streets import plinths

    city = survey.load()
    kit = StreetKit(city)
    selected = set(matching_tiles)
    skipped = {(i, j) for i, j, *_ in plinths.verified(chunks) if i in selected}
    for i, j, host, expected_depth in BEARINGS:
        if i not in selected:
            continue
        chunk = chunks[i]
        p, q, half, depth = chunk["plinths"][j]
        row = city["instances"][host]
        key = city["block_part_ids"][row[0]]
        _, lo, hi = kit.parts[key]
        a, b, c, d = _feet(key, lo, hi)
        xyz = (*row[2:4], row[4] + lo[2])
        start = transform(xyz, row[5], (a - .04, (b+d) * .5, 0.))
        end = transform(xyz, row[5], (c + .04, (b+d) * .5, 0.))
        if (chunk["chunk_id"] != f"meridian_next_chunk_{i:02d}" or key not in ALLOWED or
                max(math.dist(start, p), math.dist(end, q)) > .002 or
                abs(half - round((d-b) * .5 + .04, 3)) > .0001 or depth != expected_depth or
                (i, j) in skipped):
            raise ValueError(f"Stale bearing {i}:{j} for fixture {host}")
        skipped.add((i, j))
    if boulevards:
        extra = set(pavement_refits.bearings(chunks))
        if skipped & extra or not {i for i, j in extra} <= selected:
            raise ValueError("Unexpected boulevard fixture bearing")
        skipped.update(extra)
    return [dict(ch, plinths=[v for j, v in enumerate(ch["plinths"]) if (i, j) not in skipped])
            if i in selected else ch for i, ch in enumerate(chunks)]
