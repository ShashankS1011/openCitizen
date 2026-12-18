"""Measure our Blender FBX jackets and compare an -ArmReview take to the clothes.

The bake uses each mesh's rest-pose sleeve weights.
The review runs on a workstation. It needs numpy and the matching source exports.
No GPU mesh readbacks or cooked CPU position buffers are required.

    python3 Tools/qa/garment_shell.py --write-profiles
    python3 Tools/qa/garment_shell.py Saved/.../arms_309.csv
"""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import json
import struct
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SUITS = ROOT / "SourceAssets/generated/orbital_workwear"
STREET = ROOT / "SourceAssets/generated/street_lods"
TABLE = ROOT / "Source/SpaceGame/Private/SpaceSleeveProfiles.inl"
SPINE = ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05")
ARMS = ("clavicle", "upperarm", "lowerarm", "hand")
JOINTS = (*SPINE, "thigh_l", "thigh_r", *(f"{bone}_{side}" for side in "lr" for bone in ARMS))


def _nodes(data):
    """Read the binary node offsets and only decode fields needed by our exports."""
    if not data.startswith(b"Kaydara FBX Binary"):
        raise ValueError("Expected a binary FBX")
    version, = struct.unpack_from("<I", data, 23)
    node = struct.Struct("<QQQB" if version >= 7500 else "<IIIB")
    scalars = dict(L="q", I="i", Y="h", F="f", D="d", C="B")
    arrays = dict(i="<i4", l="<i8", b="u1", d="<f8", f="<f4", c="u1")

    def properties(start, count):
        for _ in range(count):
            kind = chr(data[start])
            start += 1
            if kind in "RS":
                size, = struct.unpack_from("<I", data, start)
                start += 4
                value = data[start:start+size]
                start += size
                yield value.split(b"\0", 1)[0].decode() if kind == "S" else value
            elif kind in arrays:
                n, compressed, size = struct.unpack_from("<III", data, start)
                start += 12
                raw = data[start:start+size]
                start += size
                yield np.frombuffer(zlib.decompress(raw) if compressed else raw, arrays[kind], n)
            else:
                field = struct.Struct("<" + scalars[kind])
                yield field.unpack_from(data, start)[0]
                start += field.size

    def children(start, limit):
        while start + node.size <= limit:
            end, count, size, n = node.unpack_from(data, start)
            if not end:
                return
            start += node.size
            if end > limit or end < start+n+size:
                raise ValueError("Invalid FBX node extent")
            name = data[start:start+n].decode()
            start += n
            yield name, properties(start, count), children(start+size, end)
            start = end

    yield from children(27, len(data))


def _load(path):
    objects, bind, links = {}, {}, defaultdict(list)
    for section, _, nodes in _nodes(path.read_bytes()):
        if section == "Connections":
            for _, props, _ in nodes:
                relation, source, target, *_ = props
                if relation == "OO":
                    links[target].append(source)
        elif section == "Objects":
            for kind, props, children in nodes:
                if kind == "Pose":
                    for key, _, fields in children:
                        if key == "PoseNode":
                            row = {a: next(v) for a, v, _ in fields}
                            bind[row["Node"]] = row["Matrix"].reshape(4, 4).T
                elif kind in ("Model", "Geometry", "Deformer"):
                    uid, name, subtype = props
                    fields = {key: next(values) for key, values, _ in children
                              if key in ("Vertices", "Indexes", "Weights")}
                    objects[uid] = kind, subtype, name, fields
    models = {uid: name for uid, (kind, _, name, _) in objects.items() if kind == "Model"}
    parents = {models[j]: models[i] for i in models for j in links[i] if j in models}
    refs = {models[k]: m for k, m in bind.items() if k in models}
    for uid, (kind, subtype, _, fields) in objects.items():
        if kind != "Geometry" or subtype != "Mesh":
            continue
        clusters = {}
        for skin in links[uid]:
            if skin not in objects or objects[skin][:2] != ("Deformer", "Skin"):
                continue
            for cluster in links[skin]:
                _, _, _, values = objects[cluster]
                if "Indexes" in values:
                    clusters[models[links[cluster][0]]] = values["Indexes"], values["Weights"]
        if clusters:
            return refs, parents, fields["Vertices"].reshape(-1, 3), clusters
    raise ValueError(f"No skinned mesh in {path}")


class Garment:
    """Linear blend skinning with the rigid bind offsets of each joint's children.

    Our motion clips animate the major links. Twist, corrective and finger joints
    use their bind offsets here. The upper sleeve, elbow and cuff probes exclude
    digits, crotch, armpit gussets and padding where the two panels are sewn.
    """

    def __init__(self, path):
        self.name = path.stem
        refs, parent, points, weights = _load(path)
        # UE and Blender disagree about handedness and the two game export
        # presets (Z-up for the wardrobe, Y-up for street bodies) differ.
        street = path.stem.startswith("SK_Street_")
        if street:
            world = np.eye(4)[[0, 2, 1, 3]]
        else:
            world = np.diag([-1., 1., 1., 1.])
        self.bind = {k: world @ m @ np.diag([1., -1., 1., 1.]) for k, m in refs.items()}
        self.vertices = points * [1., -1., 1.]
        weights_by_joint = np.zeros((len(points), len(JOINTS)))
        for k, (indices, w) in weights.items():
            while k in parent and k not in JOINTS:
                k = parent[k]
            if k in JOINTS:
                weights_by_joint[indices, JOINTS.index(k)] += w
        total = weights_by_joint.sum(axis=1)
        self.valid = total > .995
        weights_by_joint[self.valid] /= total[self.valid, None]
        self.major = weights_by_joint.argmax(axis=1)
        self.groups = []
        for i, k in enumerate(JOINTS):
            idx = np.flatnonzero(weights_by_joint[:, i] > 0.)
            if idx.size:
                self.groups.append((k, idx, weights_by_joint[idx, i, None], np.linalg.inv(self.bind[k])))
        self.torso = self.in_group(*SPINE)
        self.thighs = {}
        self.sleeves = {}
        self.caps = {}
        self.palms = {}
        for side in "lr":
            start = self.bind["upperarm_"+side][:3, 3]
            link = self.bind["lowerarm_"+side][:3, 3] - start
            along = (self.vertices-start) @ link / (link @ link)
            biceps = self.in_group("upperarm_"+side) & (along > .38)
            self.sleeves[side] = biceps | self.in_group("lowerarm_"+side)
            self.caps[side] = self.in_group("upperarm_"+side) & (along < .31)
            hand = self.bind["hand_"+side][:3, 3]
            self.palms[side] = self.in_group("hand_"+side) & (np.linalg.norm(self.vertices-hand, axis=1) < 8.)
            # The export includes boots and shin pads. Their joints are
            # absent in an arm take. Reject everything near or below the
            # knee before using the hip transform for the upper trousers.
            hip = self.bind["thigh_"+side][:3, 3]
            thigh = self.bind["calf_"+side][:3, 3]-hip
            along = (self.vertices-hip) @ thigh / (thigh @ thigh)
            self.thighs[side] = self.in_group("thigh_"+side) & (along > -.18) & (along < .73)
        self.trunk = self.torso | self.thighs["l"] | self.thighs["r"]
        self._surface_groups = None

    def in_group(self, *keys):
        return self.valid & np.isin(self.major, [JOINTS.index(k) for k in keys])

    def skin(self, bones):
        out = np.zeros_like(self.vertices)
        for key, ids, weights, inverse in self.groups:
            matrix = bones[key] @ inverse
            out[ids] += (self.vertices[ids] @ matrix[:3, :3].T + matrix[:3, 3]) * weights
        return out

    def medial(self, first, second):
        samples = []
        for side, sign in (("l", 1.), ("r", -1.)):
            start = self.bind[first+"_"+side][:3, 3]
            link = self.bind[second+"_"+side][:3, 3] - start
            axis = link / np.linalg.norm(link)
            medial = np.array([-sign, 0., 0.])
            medial -= (axis @ medial)*axis
            medial /= np.linalg.norm(medial)
            pts = self.vertices[self.in_group(first+"_"+side)]-start
            t = pts @ link / (link @ link)
            samples.extend(pts[(t > .24) & (t < .9)] @ medial)
        return np.percentile(samples, 99.)

    def profile(self):
        pelvis = self.bind["pelvis"][:3, 3]
        high = self.bind["upperarm_l"][2, 3] - pelvis[2]
        pts = self.vertices[self.torso] - pelvis
        t = pts[:, 2] / high
        chest = pts[(t > .38) & (t < .79)]
        waist = pts[(t > -.03) & (t < .31)]
        shell = pts[(t > -.03) & (t < .79)]
        return (np.percentile(abs(chest[:, 0]), 98.),
                np.percentile(abs(waist[:, 0]), 98.),
                np.percentile(shell[:, 1], 98.), np.percentile(-shell[:, 1], 98.),
                self.medial("upperarm", "lowerarm"), self.medial("lowerarm", "hand"))

    def pocket(self, side, waist):
        """Centre of a raised trouser pocket in this leg's own coordinates.

        Some jackets have an asymmetric matching pair of trousers. Test
        each side separately, with the bind rotation and handedness from
        that export. A plain seam already sits within the belt envelope.
        """
        points = self.vertices[self.thighs[side]]
        sign = 1. if side == "l" else -1.
        across = sign*points[:, 0]
        outer = np.percentile(across, 99.)
        if outer <= waist+1.:
            return None
        thigh = self.bind["thigh_"+side]
        edge = points[across > outer-2.8]
        local = (edge-thigh[:3, 3]) @ thigh[:3, :3]
        low, middle, high = np.percentile(local, [7.5, 50., 92.5], axis=0)
        # Centre the contact under the raised trim on the outside panel.
        return (.5*(low[0]+high[0]), .5*(low[1]+high[1])-sign, middle[2]+1.5*sign)

    def profile_row(self):
        shape = self.profile()
        if not all(1.5 < q < 40. for q in shape):
            raise ValueError(f"Invalid clothing profile {self.name} {shape}")
        pockets = [self.pocket(s, shape[1]) for s in "lr"]
        values = [f"{v:.1f}" for v in shape]
        if any(pockets):
            values.extend("{" + ",".join(f"{v:.1f}" for v in row or ()) + "}" for row in pockets)
        return '\t{"%s",{%s}},' % (self.name, ",".join(values))

    def _prepare_surface(self):
        """Cache only the local weighted points that will be probed."""
        # Store the target panels and the sleeve/palm probes in compact
        # contiguous runs. Avoid skinning shoes, fingers and loose trim in
        # every sampled frame of a long take.
        masks = [self.torso, *self.thighs.values(), *self.caps.values(),
                 *self.sleeves.values(), *self.palms.values()]
        ids = [np.flatnonzero(mask) for mask in masks]
        offsets = np.cumsum([0] + [len(row) for row in ids])
        self._regions = tuple(slice(a, b) for a, b in zip(offsets, offsets[1:]))
        lookup = np.full(len(self.vertices), -1, dtype=np.int32)
        lookup[np.concatenate(ids)] = np.arange(offsets[-1])
        self._count = int(offsets[-1])
        self._surface_groups = []
        for name, indices, weights, inv in self.groups:
            use = lookup[indices] >= 0
            keep = indices[use]
            local = np.empty((len(keep), 4))
            local[:, :3] = self.vertices[keep] @ inv[:3, :3].T + inv[:3, 3]
            local[:, 3] = 1.
            self._surface_groups.append((name, lookup[keep], local*weights[use]))

    def _points(self, bones):
        if self._surface_groups is None:
            self._prepare_surface()
        out = np.zeros((self._count, 3))
        for key, indices, points in self._surface_groups:
            out[indices] += points @ bones[key][:3, :].T
        return out

    @staticmethod
    def _gap(shell, probes, origin, axis, lateral):
        """Radial clearance measured along a single limb or spine."""
        length = np.linalg.norm(axis)
        if length < 10.:
            raise ValueError("Invalid body segment")
        up = axis/length
        front = np.cross(up, lateral)
        if np.linalg.norm(front) < .01:
            front = np.cross(up, np.eye(3)[np.argmin(abs(up))])
        front /= np.linalg.norm(front)
        basis = np.column_stack((np.cross(front, up), front, up))

        def polar(points):
            pos = (points-origin) @ basis
            angle = np.rint(np.arctan2(pos[:, 1], pos[:, 0]) * (60. / np.pi)).astype(int) % 120
            height = 32+np.rint(pos[:, 2]).astype(int)
            return angle, height, np.hypot(pos[:, 0], pos[:, 1])

        grid = np.zeros((120, 128))
        angle, height, radius = polar(shell)
        use = (height > 3) & (height < grid.shape[1]-4)
        np.maximum.at(grid, (angle[use], height[use]), radius[use])
        for _ in range(3):
            near = np.maximum.reduce([np.roll(grid, k, axis) for k in (-1, 1) for axis in (0, 1)])
            grid[grid == 0.] = near[grid == 0.]
        angle, height, radius = polar(probes)
        inside = (height >= 0) & (height < grid.shape[1])
        boundary = grid[angle, np.clip(height, 0, grid.shape[1]-1)]
        return np.where(inside & (boundary > 1.), radius-boundary, np.inf)

    def surface(self, bones):
        """Radial gaps at the same azimuth and height as each garment.

        Keep separate 3 degree by 1 cm grids for the spine and upper
        legs. A lifted leg can extend past the chest in a single view.
        Each point is tested against the closest of those surfaces.
        The sample includes pockets and straps. A negative gap indicates
        a possible local overlap, subject to binning and skin weights.
        """
        skin = self._points(bones)
        torso, left_leg, right_leg, left_cap, right_cap, *runs = self._regions
        across = bones["upperarm_l"][:3, 3]-bones["upperarm_r"][:3, 3]
        span = None
        if np.linalg.norm(across) > 10. and len(skin[left_cap]) and len(skin[right_cap]):
            across /= np.linalg.norm(across)
            span = float(np.percentile(skin[left_cap] @ across, 99.)
                         - np.percentile(skin[right_cap] @ across, 1.))
        probes = skin[runs[0].start:]
        hip = bones["pelvis"][:3, 3]
        axis = bones["spine_05"][:3, 3]-hip
        side = bones["spine_05"][:3, :3] @ self.bind["spine_05"][0, :3]
        gap = self._gap(skin[torso], probes, hip, axis, side)
        for arm, region in zip("lr", (left_leg, right_leg)):
            k = "thigh_"+arm
            rot = bones[k][:3, :3] @ self.bind[k][:3, :3].T
            axis = rot @ (self.bind["calf_"+arm][:3, 3] - self.bind[k][:3, 3])
            leg = self._gap(skin[region], probes, bones[k][:3, 3], axis, rot[:, 0])
            gap = np.minimum(gap, leg)

        def samples(run):
            v = gap[run.start-runs[0].start:run.stop-runs[0].start]
            return v[np.isfinite(v)]

        sleeves = {s: samples(r) for s, r in zip("lr", runs[:2])}
        palms = {s: samples(r) for s, r in zip("lr", runs[2:])}
        return span, sleeves, palms

    def clearance(self, bones):
        return self.surface(bones)[1]

    def posture(self, bones):
        """Per-arm angles and wrist travel in a frame that turns with the chest."""
        hip = bones["pelvis"][:3, 3]
        up = bones["spine_05"][:3, 3]-hip
        left = bones["spine_05"][:3, :3] @ self.bind["spine_05"][0, :3]
        fwd = np.cross(up, left)
        if min(np.linalg.norm(up), np.linalg.norm(fwd)) < 1.:
            return []
        fwd /= np.linalg.norm(fwd)
        left = np.cross(fwd, up/np.linalg.norm(up))
        records = []
        for side, sign in (("l", 1.), ("r", -1.)):
            _, shoulder, elbow, wrist = (bones[name+"_"+side] for name in ARMS)
            upper = elbow[:3, 3]-shoulder[:3, 3]
            lower = wrist[:3, 3]-elbow[:3, 3]
            if min(np.linalg.norm(upper), np.linalg.norm(lower)) < 1.:
                continue
            upper /= np.linalg.norm(upper)
            lower /= np.linalg.norm(lower)
            fingers = wrist[:3, 0]*sign
            angles = np.degrees(np.arccos(np.clip(
                (sign*(left @ upper), upper @ lower, lower @ fingers), -1., 1.)))
            records.append((90.-angles[0], angles[1], angles[2], fwd @ (wrist[:3, 3]-hip)))
        return records


def frame(row):
    """Per-joint component location and XYZW rotation from the visible garment."""
    result = {}
    for k in JOINTS:
        values = [float(row[k+"_"+a]) for a in ("x", "y", "z", "qx", "qy", "qz", "qw")]
        x, y, z, w = values[3:]
        matrix = np.eye(4)
        matrix[:3, 3] = values[:3]
        matrix[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                           [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                           [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
        if not np.isfinite(matrix).all() or abs(x*x+y*y+z*z+w*w-1.) > .001:
            raise ValueError(f"Invalid transform for {k}")
        result[k] = matrix
    return result


def wrist_motion(rows):
    """Find the largest departure from a locally linear wrist trajectory.

    This is a diagnostic for abrupt projection through the belt. Use the
    actual time intervals, reject dropped samples and remove actor travel.
    """
    if len(rows) < 3:
        return {}
    times = np.array([float(r["time"]) for r in rows])
    delta = np.diff(times)
    valid = (delta > .0001) & (delta < .15)
    if not (valid[1:] & valid[:-1]).any():
        return {}

    def track(key):
        return np.array([[float(r[key+"_"+c]) for c in "xyz"] for r in rows])

    wrists = np.stack([track("hand_"+s) - track("pelvis") for s in "lr"], axis=1)
    speed = np.linalg.norm(np.diff(wrists, axis=0)[valid], axis=-1) / delta[valid, None]
    use = np.flatnonzero(valid[1:] & valid[:-1])+1
    alpha = delta[use-1]/(delta[use-1]+delta[use])
    line = wrists[use-1]+alpha[:, None, None]*(wrists[use+1]-wrists[use-1])
    residuals = np.linalg.norm(wrists[use]-line, axis=-1)
    idx, hand = np.unravel_index(np.argmax(residuals), residuals.shape)
    return dict(wrist_cm_per_s_p95=round(float(np.percentile(speed, 95.)), 3),
                wrist_residual_cm_peak=round(float(residuals[idx, hand]), 3),
                wrist_residual_time_side=(float(times[use[idx]]), "lr"[hand]))


def hand_contacts(rows):
    """Optional build 18 columns. Missing or reduced finger LODs stay absent."""
    if not rows or "natural_swing" not in rows[0]:
        return {}
    report = {"natural_swing": int(rows[0]["natural_swing"])}
    for digit in ("thumb_01", "index_02", "middle_02", "ring_02", "pinky_02"):
        values = [float(v) for row in rows for side in "lr"
                  if (v := row.get(digit+"_"+side+"_flex_deg"))]
        if values:
            report[digit+"_flex_deg_median"] = round(float(np.median(values)), 2)
    for name in ("prop_cargo_crate_small", "prop_cargo_crate"):
        carried = [row for row in rows if row.get("case_prop") == name]
        if carried:
            error = [float(row[key]) for row in carried for key in ("case_left_cm", "case_right_cm")]
            report[name] = dict(frames=len(carried),
                                error_cm_median_max=np.round(np.percentile(error, [50., 100.]), 3).tolist(),
                                min_thumb_up=min(float(row["case_thumb_up"]) for row in carried))
    return report


def review(path, stride=1):
    with path.open(newline="", encoding="utf-8-sig") as source:
        rows = list(csv.DictReader(source))
    subjects = defaultdict(list)
    assets = {p.stem.casefold(): p for p in [*SUITS.glob("SKM_Orbital_*.fbx"), *STREET.glob("SK_Street_*.fbx")]}
    for row in rows:
        subjects[row["garment"], row["actor"], row["enabled"]].append(row)
    for (name, actor, enabled), samples in subjects.items():
        key = name.casefold()
        asset = assets.get(key)
        if asset is None and key.startswith("sk_"):
            asset = assets.get("sk_street_" + key[3:])
        report = dict(file=path.name, garment=name, actor=actor, enabled=int(enabled), frames=len(samples))
        report.update(wrist_motion(samples))
        report.update(hand_contacts(samples))
        for key in ("span_cm", "elbows_cm", "wrists_cm", "drift_cm"):
            v = [float(row[key]) for row in samples]
            report[key+"_min_median_max"] = np.round(np.percentile(v, [0., 50., 100.]), 3).tolist()
        if asset is None:
            yield dict(report, skipped="No local garment export")
            continue
        garment = Garment(asset)
        worst, ratios, marks = [], [], []
        palm_ratios, spans, posture = [], [], []
        for row in samples[::stride]:
            bones = frame(row)
            span, sleeve, palms = garment.surface(bones)
            posture.extend(garment.posture(bones))
            if span is not None:
                spans.append(span)
            palm_ratios.extend(np.mean(gap < -.5) for gap in palms.values() if gap.size)
            for side, gap in sleeve.items():
                if gap.size == 0:
                    continue
                worst.append(np.percentile(gap, 1.))
                ratios.append(np.mean(gap < -.5))
                marks.append((float(row["time"]), side))
        if posture:
            names = ("abduction_deg", "elbow_flex_deg", "wrist_deviation_deg", "wrist_forward_cm")
            for key, values in zip(names, np.asarray(posture).T):
                report[key+"_p01_median_p99"] = np.round(np.percentile(values, [1., 50., 99.]), 2).tolist()
        if spans:
            report.update(shoulder_cap_width_cm_min_median_max=np.round(np.percentile(spans, [0., 50., 100.]), 3).tolist())
        if palm_ratios:
            report.update(palm_points_inside_pct=round(float(np.mean(palm_ratios))*100., 3))
        if worst:
            report.update(sleeve_samples=len(worst), worst_time_side=marks[np.argmin(worst)],
                          sleeve_gap_cm_p01_min_median=np.round(np.percentile(worst, [0., 50.]), 3).tolist(),
                          sleeve_points_inside_pct=round(float(np.mean(ratios))*100., 3))
        else:
            report.update(skipped="No overlapping height samples")
        yield report


def profiles():
    rows = ["// Generated by Tools/qa/garment_shell.py --write-profiles.",
            "// Half chest, half waist, front, back, medial upper sleeve and forearm in cm.",
            "// Optional left and right pocket centres are local to each thigh."]
    for path in sorted([*SUITS.glob("SKM_Orbital_*.fbx"), *STREET.glob("SK_Street_*.fbx")]):
        rows.append(Garment(path).profile_row())
    if len(rows) < 3:
        raise FileNotFoundError("No local garment FBXs")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-profiles", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stride", type=int, default=1)
    parser.add_argument("takes", type=Path, nargs="*")
    options = parser.parse_args()
    if options.stride < 1:
        parser.error("--stride must be positive")
    if options.write_profiles:
        TABLE.write_text(profiles())
    if options.check and TABLE.read_text() != profiles():
        parser.error(f"Rebake {TABLE.name}")
    for take in options.takes:
        for report in review(take, options.stride):
            print(json.dumps(report))


if __name__ == "__main__":
    main()
