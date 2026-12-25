"""Selective retirement of unoccupied Meridian NEXT structures.

Addresses are absolute zero-based rows of the immutable base placement.
The overlay never compacts a report or removes a model from its package list.
Lengths are site metres. See renewal_scan to rebuild the support evidence.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
from types import MappingProxyType

import shapely as s

from . import survey

INDEX = Path(__file__).with_name("renewal_v9.json")
SINCE = INDEX.with_name("renewal_v9_since.json")
CATALOGUE = survey.ROOT / "Tools/sites/city_gen_v2/quarters/survey_v37.json"
ENVELOPES = survey.GEOMETRY.with_name("meridian_next_interiors_envelope.json")
INTERIORS = survey.PLACES / "CityInteriors/meridian_next_v2_interior_manifest_v2.json"
INTERACTIONS = survey.ROOT / "Content/Animation/SmartObjects/prop_interaction_registry.json"
SCHEMA = "meridian_renewal_v1"
EVIDENCE = "meridian_renewal_survey_v1"


def encoded(data):
    return (
        json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"), sort_keys=True) + "\n"
    ).encode()


def inputs():
    """Pin canonical sources only. The new overlay must never hash itself."""
    paths = (
        survey.source(),
        survey.GEOMETRY,
        ENVELOPES,
        INTERIORS,
        INTERACTIONS,
        CATALOGUE,
        survey.SOURCE / "SpaceMeridianSkyline.h",
        survey.SOURCE / "SpaceMeridianWindward.cpp",
        survey.source("case_lights"),
        *(survey.source(layer) for layer in survey.LAYERS),
    )
    return {p.relative_to(survey.ROOT).as_posix(): survey.digest(p) for p in paths}


def _integer(value, what):
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid {what} {value!r}")
    return value


def _level(value):
    if _integer(value, "tier") > 3 or value == 0:
        raise ValueError("The first replacement tier must be 1, 2, or 3")
    return value


@dataclass(frozen=True)
class Volume:
    row: int
    part: str
    footprint: object
    lo: float
    hi: float


@dataclass(frozen=True)
class Plan:
    """A selection plus its complete set of dependent wall and span rows."""

    basis: str
    base_count: int
    groups: tuple
    sockets: tuple
    expected: tuple

    @property
    def shells(self):
        return tuple(sorted(i for _, ids in self.groups for i in ids))

    @property
    def fixtures(self):
        return tuple(i for i, *_ in self.sockets)

    @property
    def rows(self):
        return tuple(i for i, *_ in self.expected)

    def _verify(self):
        if load().retire(dict(self.groups)) != self:
            raise ValueError("Incomplete or stale retirement plan")

    def document(self, first_level=3):
        """Attach to the signed replacement layout, alongside the normal cuts."""
        self._verify()
        return dict(
            schema=SCHEMA,
            basis=self.basis,
            first_level=_level(first_level),
            base_count=self.base_count,
            groups=[[b, *ids] for b, ids in self.groups],
            sockets=[list(v) for v in self.sockets],
            rows=[list(v) for v in self.expected],
        )

    def checked(self, report, active=None):
        """Check every pose before changing a single address, including mounts."""
        self._verify()
        ids, blocks, rows = report["block_part_ids"], report["blocks"], report["instances"]
        if len(ids) != len(blocks) or len(rows) < self.base_count:
            raise ValueError("Incomplete base placement")
        for i, key, *pose in self.expected:
            k = pose[0]
            if (
                k >= len(ids)
                or ids[k] != key
                or not blocks[k].endswith(".SM_" + key)
                or tuple(rows[i]) != tuple(pose)
            ):
                raise ValueError(f"Base row {i} no longer matches {key}")
            if active is not None and active[i] != (key, pose):
                raise ValueError(f"Overlaid host at row {i}")
        return frozenset(self.rows)

    def project(self, report, level, first_level=3):
        """Mirror the runtime slot change without copying the base city."""
        if _integer(level, "tier") > 3:
            raise ValueError("Invalid replacement tier")
        if level < _level(first_level):
            return report
        selected = self.checked(report)
        rows = list(report["instances"])
        for i in selected:
            rows[i] = []
        return {**report, "instances": rows}


class Registry:
    def __init__(self, city, data, basis):
        self.basis = basis
        self._start = city["counts"]["procedural_ground_chunks"]
        self._blocks = tuple(data["blocks"])
        self._known = frozenset(data["terraces"])
        if (
            len(self._blocks) != city["stage3_buildings_alleys_report"]["total_buildings"]
            or len(data["terraces"]) != city["counts"]["total_blocks"]
        ):
            raise ValueError("Stale block assignments")
        self._blocked = defaultdict(list)
        for reason, addresses in data["protected"].items():
            for address in addresses:
                self._blocked[address].append(reason)
        self.spans = tuple(tuple(v) for v in data["spans"])
        self.mounts = MappingProxyType({i: tuple(hosts) for i, *hosts in data["mounts"]})
        self._by_owner = defaultdict(list)
        self._offers = defaultdict(list)
        self._count = len(city["instances"])
        keys = city["block_part_ids"]
        self._original = {}
        for i, bid in enumerate(self._blocks, self._start):
            if not self._blocked.get(i):
                if bid not in self._known:
                    raise ValueError(f"Unknown terrace for row {i}")
                self._offers[bid].append(i)
        for i, supports in self.mounts.items():
            if not self._start + len(self._blocks) <= i < self._count or len(supports) not in (1, 2):
                raise ValueError(f"Invalid attachment row {i}")
            for j in supports:
                self.block(j)
                self._by_owner[j].append(i)
        for i in [*range(self._start, self._start + len(self._blocks)), *self.mounts]:
            pos = city["instances"][i]
            if len(pos) != 6:
                raise ValueError(f"Transformed shell or fitting {i}")
            self._original[i] = keys[pos[0]], tuple(pos)
        eligible = {j for seq in self._offers.values() for j in seq}
        if any(j in eligible for span in self.spans for j in span):
            raise ValueError("Skywalk support was released")
        if any(self._original[i][0] not in data["eligible_parts"] for i in eligible):
            raise ValueError("Unknown land use")
        self._extents = data["extent"]
        self._volume = {}

    @property
    def blocks(self):
        return tuple(sorted(self._offers))

    def block(self, i):
        j = _integer(i, "shell address") - self._start
        if not 0 <= j < len(self._blocks):
            raise ValueError(f"Address {i} is not an original shell")
        return self._blocks[j]

    def offers(self, bid):
        if _integer(bid, "block") not in self._known:
            raise ValueError(f"Unknown block {bid}")
        return tuple(self._offers.get(bid, ()))

    def reasons(self, address):
        self.block(address)
        return tuple(sorted(self._blocked.get(address, ())))

    def attachments(self, address):
        self.block(address)
        return tuple(sorted(self._by_owner.get(address, ())))

    def volume(self, address):
        """Conservative rotated visual envelope with foundations and roof."""
        i = _integer(address, "address")
        if i not in self._volume:
            if i not in self._original:
                raise ValueError(f"No shell or mount at address {i}")
            key, pose = self._original[i]
            shape, lo, hi = survey.obbs([(key, pose)], self._extents)
            self._volume[i] = Volume(i, key, shape[0], float(lo[0]), float(hi[0]))
        return self._volume[i]

    def touching(self, bid, outline, lo=-math.inf, hi=math.inf):
        """Find eligible structures in a 2D parcel or a 3D building band.

        Include independent wall fittings. A shared span can match two
        hosts, so this is a review selection, never an automatic eviction.
        Use Site for complete occupancy and circulation after selection.
        """
        if not lo <= hi or outline.is_empty or not outline.is_valid:
            raise ValueError("Invalid construction envelope")

        def overlaps(i):
            p = self.volume(i)
            return p.lo <= hi and p.hi >= lo and s.intersects(outline, p.footprint)

        return tuple(i for i in self.offers(bid) if any(overlaps(j) for j in (i, *self.attachments(i))))

    def retire(self, selection):
        """Select by owning block and absolute slot. No implicit re-planning."""
        groups, sockets = [], set()
        for bid, ids in selection.items():
            eligible = self.offers(bid)
            requested = tuple(_integer(i, "address") for i in ids)
            if not requested or len(set(requested)) != len(requested):
                raise ValueError(f"Empty or duplicate selection in {bid}")
            for i in requested:
                owner = self.block(i)
                if owner != bid:
                    raise ValueError(f"Row {i} belongs to block {owner}, not {bid}")
                if i not in eligible:
                    raise ValueError(f"Protected row {i} in {bid}: {self.reasons(i)}")
                sockets.update(self.attachments(i))
            groups.append((bid, tuple(sorted(requested))))
        if not groups:
            raise ValueError("No structures selected")
        chosen = sorted([i for _, group in groups for i in group] + list(sockets))
        expected = tuple((i, self._original[i][0], *self._original[i][1]) for i in chosen)
        return Plan(
            self.basis,
            self._count,
            tuple(sorted(groups)),
            tuple((i, *self.mounts[i]) for i in sorted(sockets)),
            expected,
        )

    def read(self, document):
        """Reject altered selections, missing attachments or a stale survey."""
        plan = self.retire({b: ids for b, *ids in document["groups"]})
        canonical = plan.document(document["first_level"])
        if encoded(canonical) != encoded(document):
            raise ValueError("Renewal manifest differs from verified selection")
        return plan


@lru_cache(maxsize=1)
def _cached(blob, since=b""):
    data = json.loads(blob)
    if since:
        # Houses that came into use after the first survey are kept as well.
        for reason, rows in json.loads(since)["protected"].items():
            data["protected"][reason] = sorted({*data["protected"].get(reason, ()), *rows})
    if data["schema"] != EVIDENCE:
        raise ValueError("Unrecognized renewal evidence")
    return Registry(survey.load(), data, hashlib.sha256(blob).hexdigest())


def load():
    blob = INDEX.read_bytes()
    data = json.loads(blob)
    checksum = data.pop("checksum")
    if checksum != hashlib.sha256(encoded(data)).hexdigest():
        raise ValueError("Corrupt renewal evidence")
    now = inputs()
    if now == data["sources"]:
        return _cached(blob)
    # The layouts record the hash of the first survey, so that file stays as it is. Later
    # revisions of its sources count once renewal_scan has surveyed exactly those (--since).
    changed = {p: h for p, h in now.items() if data["sources"].get(p) != h}
    since = SINCE.read_bytes() if SINCE.is_file() else b""
    if now.keys() != data["sources"].keys() or not since or json.loads(since)["sources"] != changed:
        raise ValueError("Rebuild Meridian renewal evidence for the current inputs")
    return _cached(blob, since)
