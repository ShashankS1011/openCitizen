"""Build a shared site-space collision index for standard Meridian blocks."""

from __future__ import annotations

from collections import Counter
import json
import re

import numpy as np
import shapely as s

from ..quarters import renewal, survey
from ..urban_blocks.concourse import STATION, SHA as STATION_SHA
from ..urban_blocks.verify.context import active_city
from ..urban_blocks.verify.geometry import Triangles, intersects, matrix
from ..urban_blocks.verify.scene import Host, Part
from ..urban_blocks.verify.sources import Sources, inactive

# The replacement crowns have no trunks of their own. Both imports explicitly
# attach the host collision (Tools/unreal/import_meridian_{canopy,bark}.py).
CANOPY = {"cy01_linden": "meridian_next_linden", "cy01_olive": "meridian_next_olive_crown"}

# Existing stock that was imported complex-as-simple from the render GLB.
# Other modules must have a real proxy, even if old source files disappear.
COMPLEX = (
    "ard_",
    "cdi_",
    "cdi2_",
    "cdi3_",
    "cg1_",
    "indc_",
    "m45_",
    "mc6_",
    "mer_",
    "mkf_",
    "mkhs_",
    "mkl_",
    "mkst_",
    "mktr_",
    "mku_",
    "mkvm_",
    "rf3_",
    "st2_",
    "urb_",
)
PAIRED = {
    "cdi2_artdeco_residential_crescent_32m",
    "cdi3_interior_walkin_apartment_block_18m",
    "cdi_brutalist_concrete_tenement_32m",
    "cdi_stepped_terrace_apartments_32m",
    "mkhs_upscale_cocktail_bar_4m",
    "mku_noodle_bar_counter_4m",
}


def display_only(key):
    """Match SpaceMeridianQuarters, SpaceSite and the overlay-only kit imports."""
    return (
        (inactive(key) and (not key.endswith("_grade") or key.startswith("ub49_")))
        or key.startswith(("mf01_", "ma01_", "mr38_", "rv01_", "mw37_", "mh01_number_", "ap01_name_"))
        or key.startswith(("ms01_case_", "ms01_blade_", "ms01_pool", "ms01_hall_"))
        or key.startswith(("mh01_", "wg01_", "sl01_", "th01_", "ap01_", "sp01_", "cc01_", "cq01_"))
        and key.endswith("_glass")
        or key
        in {
            "cp36_plant_bay",
            "cp36_plant_cascade",
            "cp36_plant_iris",
            "cp36_plant_rush",
            "sm01_fronds",
            "sm01_triage",
            "ms01_basin",
            "cc01_suites",
            "pp01_arcade",
            "ap01_crest",
            "cq01_aster",
            "cq01_beacon",
            "cq01_coral",
            "cq01_dawn",
            "cq01_ember",
        }
    )


def calibration(assets):
    """Read ASpaceSite's per-axis human scale adjustments without maintaining a second table."""
    path = survey.SOURCE / "SpaceSite.cpp"
    assets.watch(path)
    body = path.read_text().split("FVector ASpaceSite::GetHumanScalePropCalibration", 1)[-1]
    table, stop, _ = body.partition("CalibrationTable.Find")
    raw = re.findall(r'\{\s*TEXT\("(\w+)"\),\s*FVector\(([^)]+)\)\s*\}', table)
    if not stop or not raw or len(raw) != table.count("TEXT("):
        raise ValueError("Cannot read ASpaceSite's calibration table")
    return {key: np.fromstring(values, sep=",") for key, values in raw}


def rotation(row):
    """Blender XYZ Euler. Row-vector equivalent of SpaceSite.h::InstanceLocalTransform."""
    turn = matrix(row[5])
    if any(row[6:8]):
        pitch, roll = row[6:8]
        turn = matrix(roll)[[2, 0, 1]][:, [2, 0, 1]] @ matrix(pitch)[[1, 2, 0]][:, [1, 2, 0]] @ turn
    return turn


def retained(assets, removed, floors, refits=(), fixtures=()):
    """Apply the same height corrections as signed replay. Keep absolute row labels."""
    city, active = assets.city(), assets.active()
    ground = city["counts"]["procedural_ground_chunks"]
    for i in removed:
        if not ground <= i < len(city["instances"]) or len(active[i][1]) < 6:
            raise ValueError(f"Invalid removal of original city row {i}")
    moved = {}
    if fixtures:
        from .fixture_refits import corrections
        moved = corrections(active, fixtures)
        if (removed.intersection(moved) or
                any(r[0] in moved for r in (*floors, *refits))):
            raise ValueError("Cannot reassign an already changed street fixture")
    changes = {}
    if refits:
        if removed.intersection(r[0] for r in refits):
            raise ValueError("Cannot remove and realign the same bridge")
        changes["span_refits"] = refits
    if floors:
        if removed.intersection(r[0] for r in floors):
            raise ValueError("Cannot remove and regrade the same station")
        changes["concourse_floors"] = floors
    if changes:
        rows = iter(active_city(changes, assets))
    else:
        rows = None
    for i, (key, row) in enumerate(active):
        if len(row) < 6:
            continue
        if rows is not None and i >= ground:
            key, row = next(rows)
        if i in moved:
            key, row = moved[i]
            if not row:
                continue
        if i not in removed:
            yield key, row, f"{'ground' if i < ground else 'base'}[{i}]"


class District:
    """One immutable broad phase for all routes, including neighbouring new blocks."""

    def __init__(self, folders, additions, removed, floors, base, *, refits=(), fixtures=()):
        assets = self.assets = Sources(folders)
        self.spec = {}
        self.kind = {}
        self.files = {}
        self.source_changes = {}
        assets.watch(renewal.CATALOGUE)
        self.legacy = json.loads(renewal.CATALOGUE.read_bytes())
        scales = calibration(assets)
        if not base and (removed or floors or refits or fixtures):
            raise ValueError("An isolated test cannot modify the base")
        source = list(retained(assets, removed, floors, refits, fixtures)) if base else []
        source.extend(additions)
        self.rows = []
        self.roles = []
        self.extents = {}
        self.calibrated = {}
        for key in sorted({k for k, _, _ in source}):
            path, kind = self._resolve(key)
            self.kind[key] = kind
            if path is None:
                continue
            self.files[key] = path
            factor = scales.get(key, np.ones(3))
            lo, hi = assets.bounds(path)
            if kind == "legacy_complex":
                # Never miss a changed source merely because its new bounds
                # receded beyond the search corridor.
                before = self.legacy[key]["extent"]
                lo, hi = np.minimum(lo, before[:3]), np.maximum(hi, before[3:])
            lo, hi = lo * factor, hi * factor
            self.extents[key] = np.r_[lo, hi]
            if np.any(factor != 1):
                self.calibrated[key] = factor
        self.counts = Counter()
        for key, row, role in source:
            self.counts[self.kind[key]] += 1
            if key not in self.files:
                continue
            if key in self.calibrated or "bollard" in key or "_curb_" in key:
                # Correct contact Z about the original mesh base, before yaw.
                row = list(row)
                scale = row[8] if len(row) == 9 else 1.0
                if scale > 1.05:
                    row[8] = scale = 1.0
                if key in self.calibrated:
                    z = assets.bounds(assets.files.get(key, self.files[key]))[0, 2]
                    if abs(z) > 0.005:
                        row[4] += float(z * scale * (1 - self.calibrated[key][2]))
            self.rows.append((key, row))
            self.roles.append(role)
        if self.rows:
            shapes, self.bottom, self.top = survey.obbs(self.rows, self.extents)
            self.tree = s.STRtree(shapes)

    def _resolve(self, key):
        if display_only(key):
            return None, "ignored"
        assets = self.assets
        visual = assets.files.get(key)
        proxy = assets.files.get(CANOPY.get(key, key) + "_c")
        if key in CANOPY:
            if not proxy:
                raise FileNotFoundError(f"Missing trunk proxy for {key}")
            return proxy, "trunk"
        if not visual and not proxy:
            raise FileNotFoundError(f"No GLB for {key}")
        if visual and proxy and proxy.parent != visual.parent:
            raise ValueError(f"Mixed exports for {key}. Supply the matching .glb and _c.glb together.")
        # The installed transfer core collides on its full shell. The old
        # five-metre box misses the projecting metre of steps and side piers.
        # Select the mesh here so both the street index and final sweeps see
        # its real footprint, including where it meets a sloping sidewalk.
        if key == "sub_vertical_transfer_core_12m" and key in self.legacy:
            if not visual:
                raise FileNotFoundError(f"Missing original transfer core {key}.glb")
            return visual, "legacy_complex"
        if key not in self.legacy and not key.startswith("meridian_next_chunk_"):
            spec = self.spec[key] = assets.contract(key, (visual or proxy).parent)
            if spec.get("glass") or spec.get("collision_triangles") == 0:
                if proxy:
                    raise ValueError(f"Unexpected proxy on visual-only asset {key}")
                return None, "ignored"
        if proxy:
            return proxy, "paired" if visual else "proxy_only"
        # Only the stock complex-as-simple assets may use the display mesh.
        # A typo in a new stair or an omitted _c.glb must fail closed.
        if key not in self.legacy or not key.startswith(COMPLEX) or key in PAIRED:
            raise FileNotFoundError(f"Missing {key}_c.glb")
        return visual, "legacy_complex"

    def scene(self, walks):
        chosen = set()
        points = []
        for walk in walks:
            p = walk.points
            points.append(p)
            if not self.rows:
                continue
            nearby = self.tree.query(s.LineString(p[:, :2]), predicate="dwithin", distance=0.45)
            vertical = (self.bottom[nearby] <= p[:, 2].max() + 2.1) & (
                self.top[nearby] >= p[:, 2].min() - 0.61
            )
            chosen.update(map(int, nearby[vertical]))
        points = np.concatenate(points)
        lo = points.min(0) - [0.45, 0.45, 0.61]
        hi = points.max(0) + [0.45, 0.45, 2.1]
        return Corridor(self, sorted(chosen), lo, hi)


class Corridor(Triangles):
    """One block's exact candidate triangles, with the owning tape row on every face."""

    def __init__(self, district, ids, lo, hi):
        assets = district.assets
        self.host = []
        self.kinds = Counter()
        owners, batches = [], []
        for i in ids:
            key, row = district.rows[i]
            path = district.files[key]
            raw = assets.proxy(path)
            kind = district.kind[key]
            if kind == "legacy_complex":
                current = assets.digests[path]
                if key == STATION and current != STATION_SHA:
                    raise ValueError(
                        f"Station source differs for {key}. Supply the matching legacy --folder."
                    )
                old = district.legacy[key]["sha256"]
                if old != current:
                    # The geometric result concerns the actual selected GLB.
                    # Keep provenance visible even when that geometry is clear.
                    district.source_changes[key] = dict(survey_sha256=old, tested_sha256=current)
            spec = district.spec.get(key, {})
            if spec.get("collision_triangles", len(raw)) != len(raw):
                raise ValueError(f"Collision triangle count differs for {key}")
            scale = row[8] if len(row) == 9 else 1.0
            turn = rotation(row) * scale
            if key in district.calibrated:
                turn = district.calibrated[key][:, None] * turn
            part = Part(key, district.roles[i], tuple(row[2:6]), kind, scale)
            faces = raw @ turn + row[2:5]
            faces = faces[intersects(faces.min(1), faces.max(1), lo, hi)]
            if not len(faces):
                continue
            owners.append(np.full(len(faces), len(self.host), np.int32))
            batches.append(faces)
            self.host.append(Host(part, path))
            self.kinds[kind] += 1
        self.index_faces(np.concatenate(batches) if batches else [])
        self.ix = np.concatenate(owners) if owners else np.empty(0, np.int32)

    def owner(self, face):
        return self.host[self.ix[face]]

    def who(self, face):
        return self.owner(face).label()
