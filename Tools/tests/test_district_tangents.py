"""Physical strip seams must supply MikkTSpace with a non-acute neighbour."""
import unittest

import numpy as np

from Tools.sites.city_gen_v2.civic.finish import dressed, projected
from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.sites.city_gen_v2.urban_blocks import precision


def ribbon(width=.05, height=.003):
    p = np.array([[-105., 0., height], [100., 0., height],
                  [100., width, height], [-105., width, height]])
    return p[[[0, 1, 2], [0, 2, 3]]]


class RibbonFrames(unittest.TestCase):
    def test_two_acute_tips_share_a_wide_corner_without_moving_the_material(self):
        for faces in (ribbon(), ribbon()[::-1], ribbon()[:, ::-1], ribbon()[:, :, [2, 0, 1]]):
            before = projected(faces)
            after = precision.mapped(faces)
            np.testing.assert_array_equal(after[:, :6], before[:, :6])
            self.assertEqual(len(np.unique(before, axis=0)), 6)
            self.assertEqual(len(np.unique(after, axis=0)), 4)

            uv = after[:, 6:].reshape(-1, 3, 2).astype(float)
            old = before[:, 6:].reshape(-1, 3, 2).astype(float)
            delta = uv - old
            self.assertLessEqual(np.abs(delta - np.rint(delta[:, :1])).max(), 2.e-6)
            self.assertFalse(precision.thin(uv).any())
            np.testing.assert_allclose(precision.det(uv), precision.det(old), rtol=.001)
            # Each sharp corner has a co-located vertex with a substantial
            # angle. A zero angle weight therefore cannot zero the frame.
            p = after[:, :3].reshape(-1, 3, 3)
            edge = np.roll(p, -1, axis=1) - p
            unit = edge / np.linalg.norm(edge, axis=2, keepdims=True)
            cosine = (-unit * np.roll(unit, 1, axis=1)).sum(2).ravel()
            tips = np.flatnonzero(cosine > 1. - 2.e-7)
            self.assertEqual(len(tips), 2)
            for tip in tips:
                self.assertTrue((cosine[(after == after[tip]).all(1)] < .5).any())

    def test_dressed_writes_one_indexed_chart(self):
        doc = _GLB('strip')
        # Order both crosses so their zero normal components have identical
        # sign bits. The GLB writer deduplicates bytewise, unlike MikkTSpace.
        faces = np.roll(ribbon(), -1, axis=1)
        dressed(doc, faces, ('test', (.1, .2, .3)), project=precision.mapped)
        part = doc.doc['meshes'][0]['primitives'][0]
        self.assertEqual(doc.doc['accessors'][part['indices']]['count'], 6)
        for stream in part['attributes'].values():
            self.assertEqual(doc.doc['accessors'][stream]['count'], 4)

    def test_disconnected_folded_and_ambiguous_edges_keep_original_mapping(self):
        p = ribbon()
        raised = p.copy()
        raised[1, 2, 2] += .5
        for faces in (p[:1], raised, ribbon(2.), np.concatenate((p, p[:1]))):
            np.testing.assert_array_equal(precision.mapped(faces), projected(faces))

    def test_never_rebase_a_precision_override_or_collapse_a_packed_uv(self):
        data = projected(ribbon())
        p = data[:, :3].reshape(-1, 3, 3)
        normals = data[::3, 3:6]
        uv = data[:, 6:].reshape(-1, 3, 2)
        old = uv.copy()
        precision._join_ribbons(p, normals, uv, np.array([True, False]))
        np.testing.assert_array_equal(old, uv)
        # At V + 20 half precision would distort the 5 cm strip by 25%.
        other = uv[1, [1, 0]] + np.float32([0., 20.])
        self.assertFalse(precision._move_origin(p, normals[0], uv, 0, 2, other))
        np.testing.assert_array_equal(old, uv)
