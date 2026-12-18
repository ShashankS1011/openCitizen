"""Check the two removable pavilion reliefs against the real NEXT Capitol."""
from __future__ import annotations

import json
import math
import struct
import unittest
from unittest.mock import patch

import numpy as np

from ..sites.city_gen_v2.concord import kit
from ..sites.city_gen_v2.concord.survey import CAPITOL, survey
from ..sites.city_gen_v2.conservation import publish as conservation
from ..sites.city_gen_v2.guesthouse.layout import relative
from ..sites.city_gen_v2.reliefs import build
from ..sites.city_gen_v2.walkin_survey import ROOT
from ..unreal.import_meridian_reliefs import REQUIRED, SOURCE, validate
from ..world.orbital_decks.parts import Part


def nearby(town, base, frame):
    """The street and architecture composition plus the adjacent Concord layer."""
    site = town.local(frame, 36.)
    concord = json.loads((ROOT/"Content/Places/meridian_next_concord_v1.json").read_text())
    town.src.sources.update({p.stem:p for p in kit.KIT.glob("*.glb")})
    names = base["block_part_ids"] + concord["block_part_ids"]
    ids = site["block_part_ids"] = list(site["block_part_ids"])
    for row in concord["instances"]:
        if math.dist(row[2:4], frame[:2]) > 140.:
            continue
        pid = names[row[0]]
        if pid not in ids:
            ids.append(pid)
        site["instances"].append([ids.index(pid), row[1], *relative(frame, row[2:5]),
                                  row[5]-frame[-1], *row[6:]])
    return site


def contacts(a, b, tolerance):
    """Separating axes for a pair of triangle soups, including coplanar edges."""
    lo, hi = a.min(1), a.max(1)
    hits = ((hi[:,None] >= b.min(1)-tolerance) & (lo[:,None] <= b.max(1)+tolerance)).all(-1)
    i, j = np.where(hits)
    if not i.size:
        return False
    x, y = a[i], b[j]
    p, q = x[:,(1,2,0)]-x, y[:,(1,2,0)]-y
    u, v = np.cross(p[:,0], p[:,1]), np.cross(q[:,0], q[:,1])

    def axes():
        yield u
        yield v
        for r in range(3):
            yield np.cross(p[:,r], u)
            yield np.cross(q[:,r], v)
            for s in range(3):
                yield np.cross(p[:,r], q[:,s])

    ok = np.ones(len(x), bool)
    for axis in axes():
        xs = np.einsum("ijk,ik->ij", x, axis)
        ys = np.einsum("ijk,ik->ij", y, axis)
        eps = tolerance*np.linalg.norm(axis, axis=1)
        ok &= np.maximum(xs.min(1)-ys.max(1), ys.min(1)-xs.max(1)) <= eps
        if not np.any(ok):
            return False
    return True


def mounted(members, front, side):
    """Follow actual surface intersections from the two backing walls."""
    lo = np.array([t.min((0,1)) for t in members])
    hi = np.array([t.max((0,1)) for t in members])
    tol = .00004
    possible = ((hi[:,None] >= lo-tol) & (lo[:,None] <= hi+tol)).all(-1)
    fitted = np.array([contacts(t, front if hi[i,1] < .10 else side, tol)
                       for i,t in enumerate(members)])
    while True:
        count = fitted.sum()
        for i in np.flatnonzero(~fitted):
            for j in np.flatnonzero(possible[i] & fitted):
                if contacts(members[i], members[j], tol):
                    fitted[i] = True
                    break
                possible[i,j] = False
        if fitted.sum() == count:
            return fitted


class CapitolReliefs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = validate(SOURCE)
        cls.base = json.loads((ROOT/"Content/Places/meridian_next_v2.json").read_text())
        cls.town = conservation.compose()
        cls.host = cls.base["block_part_ids"].index(CAPITOL.stem)

    def test_current_seats_and_materials(self):
        self.assertEqual(self.base["blocks"][self.host],
                         f"/Game/Art/Modular/arden_meridian/SM_{CAPITOL.stem}.SM_{CAPITOL.stem}")
        self.assertEqual([r for r in self.town.rows if self.town.ids[r[0]] == CAPITOL.stem],
                         [[self.host, 0, 32.32, 343.28, 3.5, 0.]])
        self.assertEqual({p["id"] for p in self.parts}, REQUIRED)
        self.assertLess(sum(p["triangles"] for p in self.parts), 108000)
        mats = [name for name,_ in build.sculpt.MATERIALS]
        for p in self.parts:
            self.assertEqual(p["materials"], mats)
            self.assertFalse(p.get("collision_triangles") or p["glass"] or p["moving"])
            blob = (SOURCE/(p["id"]+".glb")).read_bytes()
            doc = json.loads(blob[20:20+struct.unpack_from("<I",blob,12)[0]])
            for prim in doc["meshes"][0]["primitives"]:
                self.assertEqual(set(prim["attributes"]), {"POSITION","NORMAL","TEXCOORD_0","COLOR_0"})
                counts = {doc["accessors"][v]["count"] for v in prim["attributes"].values()}
                self.assertEqual(len(counts), 1)

    def test_half_precision_uvs(self):
        # The kit writer packs contiguous float32 UVs and uint32 indices.
        # Check both V conventions, including when a static mesh stores
        # half-precision UVs after import.
        def area(uv):
            u,v = uv[:,1]-uv[:,0], uv[:,2]-uv[:,0]
            return u[:,0]*v[:,1]-v[:,0]*u[:,1]

        for pid in REQUIRED:
            blob = (SOURCE/(pid+".glb")).read_bytes()
            end = 20 + struct.unpack_from("<I", blob, 12)[0]
            doc = json.loads(blob[20:end])

            def data(index, columns, dtype):
                acc = doc["accessors"][index]
                view = doc["bufferViews"][acc["bufferView"]]
                start = end + 8 + view.get("byteOffset",0) + acc.get("byteOffset",0)
                return np.frombuffer(blob, dtype, columns*acc["count"], start)

            for prim in doc["meshes"][0]["primitives"]:
                indices = data(prim["indices"], 1, "<u4").reshape(-1,3)
                uv = data(prim["attributes"]["TEXCOORD_0"], 2, "<f4").reshape(-1,2)[indices]
                self.assertTrue(np.isfinite(uv).all())
                for v in (0., 1.):
                    projected = uv - np.float32([0.,v])
                    half = projected.astype("f2").astype("f4")
                    self.assertTrue(np.all(area(half)*area(projected) > 0.))

    def test_metalwork_and_return(self):
        # Check before material batching so a single detached stud or
        # reversed sweep is visible to the test as an independent solid.
        loft = Part.loft

        def capture(obj, sections, mat, solid=False, caps=True):
            self.assertFalse(solid)
            faces = obj.mesh.faces[mat,solid]
            offset = len(faces)
            loft(obj, sections, mat, solid, caps)
            t = np.float32(faces[offset:]).astype(float)
            normal = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
            self.assertGreater(np.linalg.norm(normal, axis=1).min(), 1e-6)
            self.assertGreater(np.sum((t[:,0]-t[0,0])*normal), 0., "Inside-out casting")
            members.append(t)

        for i, pid in enumerate(build.PARTS):
            members = []
            with patch.object(Part, "loft", capture):
                model = build.make(pid)
            groups = model.mesh.triangles()
            art = survey.mesh(SOURCE/(pid+".glb"))
            np.testing.assert_array_equal(art, np.concatenate([groups[k] for k in sorted(groups)]))
            self.assertEqual(sum(map(len, members)), len(art))
            self.assertTrue(np.isfinite(art).all())
            # The warm reveal is a narrow row of recessed strips only.
            emit = groups[build.sculpt.LAMP, False]
            cross = np.cross(emit[:,1]-emit[:,0],emit[:,2]-emit[:,0])
            self.assertLess(-np.minimum(cross[:,1],0).sum()*.5, .23)
            sign = -1 if i == 0 else 1
            self.survey_pavilion(sign, members)

    def survey_pavilion(self, sign, members):
        # Compare with the actual bevelled stone, not just its bounding box.
        theta = math.radians(18.)
        c, s = math.cos(theta), math.sin(theta)
        offset = (sign*(22.+39.*c+4.5*s), -28.+39.*s-4.5*c, 17.5)
        axis = np.array([[c, -sign*s, 0.], [sign*s, c, 0.], [0.,0.,1.]])
        palace = (survey.mesh(CAPITOL)-offset)@axis
        front = palace[(np.abs(palace[:,:,1]) < .0001).all(1)]
        side = palace[(np.abs(palace[:,:,0]+sign*9.) < .0001).all(1)]
        self.assertEqual(len(front), 2)
        self.assertEqual(len(side), 2)
        np.testing.assert_allclose(np.ptp(front,axis=(0,1)), (17.36,.0,24.86), atol=.0001)
        fitted = mounted(members, front, side)
        if not fitted.all():
            self.fail(f"Detached fittings at {[members[j].mean((0,1)) for j in np.flatnonzero(~fitted)]}")

        # The three steps on the side correspond to the returning plinth,
        # spandrels and cornice of the Senate wing. All dimensions in metres.
        bounds = [([-8.60,-.76,-12.15], [8.60,-.005,12.15])]
        for z0,z1,depth in ((-12.15,-7.95,4.45),(-7.95,7.95,7.12),(7.95,12.15,3.12)):
            left,right = sorted((-sign*9.005, -sign*9.34))
            bounds.append(([left,.425,z0], [right,depth,z1]))
        for piece in members:
            lo,hi = piece.min((0,1)), piece.max((0,1))
            if hi[1] < .1:
                self.assertTrue((lo >= [-8.6,-.76,-12.15]).all() and (hi <= [8.6,.03,12.15]).all())
            else:
                self.assertTrue(np.min(-sign*piece[:,:,0]) >= 8.97)
                self.assertTrue(np.max(-sign*piece[:,:,0]) <= 9.34)
                self.assertTrue(lo[1] >= .425 and lo[2] >= -12.15 and hi[2] <= 12.15)
                for a,b in bounds[1:]:
                    if hi[2] >= a[2] and lo[2] <= b[2]:
                        self.assertLessEqual(hi[1], b[1])
        frame = (*np.add(offset,[32.32,343.28,3.5]), sign*18.)
        site = nearby(self.town, self.base, frame)
        for collision in (False, True):
            for i,t in self.town.src.query(site, [-9.35,-.77,-12.2], [9.35,7.13,12.2], collision=collision):
                low,high = t.min(1), t.max(1)
                for a,b in bounds:
                    overlap = ((high >= a) & (low <= b)).all(1)
                    self.assertFalse(overlap.any(), f"Conflict with part {i} at {a}–{b}")

    def test_contact_checker_rejects_air_gap(self):
        wall = np.array([[[0.,0.,0.],[10.,0.,0.],[10.,0.,10.]]])
        stud = wall - [0.,.0005,0.]
        self.assertFalse(contacts(stud, wall, .00004))


if __name__ == "__main__":
    unittest.main()
