"""Site-space addresses for generated assemblies, additional structures and replay."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math


def numbers(row, minimum):
    return (
        isinstance(row, (list, tuple))
        and len(row) >= minimum
        and all(type(value) in (int, float) and math.isfinite(value) for value in row)
    )


def position(key, pose):
    x, y, z, angle = pose
    return key, *(round(float(v), 5) for v in (x, y, z, (angle + 180.0) % 360.0 - 180.0))


def placements(rows):
    """Check the public kit.layers format before it is converted to engine rows."""
    out = []
    for key, pose in rows:
        if not isinstance(key, str) or not key or not numbers(pose, 4) or len(pose) != 4:
            raise ValueError(f"Invalid assembly placement {key}: {pose}")
        out.append([key, list(pose)])
    return out


@dataclass(frozen=True)
class Manifest:
    schema: str
    study: bool
    blocks: dict
    flat: list
    additions: list

    @classmethod
    def read(cls, doc):
        """Support both single-block exports and one shared kit with multiple owners."""
        if "assemblies" in doc:
            groups = doc["assemblies"]
        else:
            groups = [doc]
        blocks = {}
        for group in groups:
            bid = group["block"]
            if type(bid) is not int or bid < 0 or bid in blocks or not group["placements"]:
                raise ValueError(f"Missing or repeated assembly {bid}")
            blocks[bid] = placements(group["placements"])
        known = [row for block in blocks.values() for row in block]
        flat = placements(doc["placements"]) if "placements" in doc else known
        named = Counter(position(*row) for row in known)
        all_parts = Counter(position(*row) for row in flat)
        if not all_parts or named - all_parts or max(all_parts.values()) != 1:
            raise ValueError("Missing or repeated parts in assembly manifest")
        extras = [row for row in flat if position(*row) not in named]
        return cls(doc.get("schema", ""), bool(doc.get("study")), blocks, flat, extras)


class Instances:
    """One lookup from a complete site pose to the corresponding engine row."""

    def __init__(self, records):
        self.records = list(records)
        self.index = {}
        for i, (key, row) in enumerate(self.records):
            stamp = position(key, row[2:6])
            if stamp in self.index:
                # More than one transform may share a base point. A requested
                # project placement at this address would then be ambiguous.
                self.index[stamp] = None
            else:
                self.index[stamp] = i

    @classmethod
    def published(cls, data):
        keys = data["block_part_ids"]
        if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
            raise ValueError("Invalid part IDs")
        parts = []
        for i, row in enumerate(data["instances"]):
            if (
                not numbers(row, 6)
                or len(row) not in (6, 9)
                or type(row[0]) is not int
                or not 0 <= row[0] < len(keys)
            ):
                raise ValueError(f"Malformed instance {i}")
            parts.append((keys[row[0]], row))
        return cls(parts)

    @classmethod
    def drafts(cls, projects, manifests, additions):
        """Draft owners supersede only their own assembly. Keep adjacent structures."""
        rows = [row for block in projects.values() for row in block]
        for manifest in manifests:
            if not projects.keys() & manifest.blocks.keys():
                continue
            for bid, group in manifest.blocks.items():
                if bid not in projects:
                    rows.extend(group)
            rows.extend(manifest.additions)
        stamps = {position(*p) for p in rows}
        if len(stamps) != len(rows):
            raise ValueError("Duplicate assembly addresses")
        for p in placements(additions):
            stamp = position(*p)
            if stamp not in stamps:
                rows.append(p)
                stamps.add(stamp)
        return cls((key, [0, 0, *pose]) for key, pose in rows)

    def claim(self, requested):
        """Reject an altered, tilted, absent or multiply owned project placement."""
        selected = set()
        missing = []
        for key, pose in requested:
            stamp = position(key, pose)
            if stamp not in self.index:
                missing.append(stamp)
                continue
            i = self.index[stamp]
            if i is None or i in selected:
                raise ValueError(f"Duplicate project instance {stamp}")
            row = self.records[i][1]
            if len(row) == 9 and tuple(row[6:]) != (0, 0, 1):
                raise ValueError(f"Transformed project instance {stamp}")
            selected.add(i)
        if missing:
            raise ValueError(f"Missing project placements: {missing[:3]}")
        return selected
