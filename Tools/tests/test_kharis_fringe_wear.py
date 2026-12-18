"""Check the optional yard texture and exercise the installer with an in-memory graph."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from ..sites.city_gen_v2.kharis_fringe import build, wear
from ..unreal import install_kharis_fringe_wear as install


class YardSurvey(unittest.TestCase):
    def test_registered_rgba_and_replay(self):
        doc = json.loads(build.OUT.read_text())
        texture = wear.read(wear.OUTPUT)
        prior = wear.read(wear.ORIGINAL)
        self.assertEqual(install.stamp(wear.OUTPUT, build.OUT), sha256(wear.OUTPUT.read_bytes()).hexdigest())
        with self.assertRaises(ValueError):
            install.stamp(wear.OUTPUT, wear.ORIGINAL)
        self.assertEqual(
            sha256(texture).hexdigest(), "ed6683532730d24c8273c14e58a3c7634dfc329af17bafdc9d7afc33122fe444"
        )
        self.assertTrue(np.array_equal(texture, wear.bake(prior, build.fit(build.KIT))))
        self.assertTrue(np.array_equal(prior[:, :, :3], texture[:, :, :3]))
        y, x = np.nonzero(texture[:, :, 3] != prior[:, :, 3])
        self.assertEqual(len(y), 64137)
        self.assertTrue(np.all(texture[y, x, 3] > prior[y, x, 3]))
        radial = np.hypot(y + 0.5 - 2048, x + 0.5 - 2048) * 0.875
        self.assertGreater(radial.min(), 338.0)
        self.assertLess(radial.max(), 524.0)

        # Keep all occupied 4 by 4 blocks from the old map. Very faint wind in G
        # is below the activation threshold of the original relief term.
        i, j = np.unique(np.stack((y // 4, x // 4), axis=1), axis=0).T
        extended = prior.reshape(1024, 4, 1024, 4, 4)[i, :, j, :, :]
        self.assertFalse(extended[:, :, :, [0, 2, 3]].any())
        self.assertLessEqual(extended[:, :, :, 1].max(), 22)
        for index, _, xx, yy, *_ in doc["instances"]:
            key = doc["block_part_ids"][index]
            if key in ("kf01_dewcomb", "kf01_gallery", "kf01_derrick", "kf01_exchange"):
                self.assertGreater(texture[int(yy / 0.875 + 2048), int(xx / 0.875 + 2048), 3], 100, key)


class Node:
    def __init__(self, path, **attrs):
        self.path = path
        self.attrs = attrs
        self.tags = {}

    def get_editor_property(self, k):
        return self.attrs.get(k)

    def set_editor_property(self, k, v):
        self.attrs[k] = v

    def get_path_name(self):
        return self.path + ".Obj"

    def get_class(self):
        return SimpleNamespace(get_name=lambda: type(self).__name__)


class Fixed(Node):
    pass


class Parameter(Fixed):
    pass


def mask(path):
    return Node(
        path, compression_settings="linear", srgb=False, never_stream=True, virtual_texture_streaming=False
    )


class InstallGraph(unittest.TestCase):
    def setUp(self):
        self.assets = {}
        self.compiled = []
        self.imports = []
        self.ue = SimpleNamespace(
            EditorAssetLibrary=SimpleNamespace(
                does_asset_exist=self.assets.__contains__,
                load_asset=self.assets.get,
                duplicate_asset=self.duplicate,
                set_metadata_tag=lambda n, k, v: n.tags.update({k: v}),
                get_metadata_tag=lambda n, k: n.tags.get(k),
                save_asset=lambda path, only_if_is_dirty: bool(self.assets[path]),
            ),
            MaterialEditingLibrary=SimpleNamespace(
                create_material_expression=lambda obj, cls, x, y: cls(obj.path),
                connect_material_expressions=self.connect,
                recompile_material=lambda obj: self.compiled.append(obj.path),
            ),
            MaterialExpressionTextureObject=Fixed,
            MaterialExpressionTextureObjectParameter=Parameter,
            MaterialExpressionScalarParameter=type(None),
            MaterialExpressionVectorParameter=type(None),
            MaterialExpressionCollectionParameter=type(None),
            MaterialExpressionTextureCoordinate=type(None),
            MaterialSamplerType=SimpleNamespace(SAMPLERTYPE_MASKS="mask"),
            TextureCompressionSettings=SimpleNamespace(TC_MASKS="linear"),
            log=lambda t: None,
        )
        for path in (install.UNIVERSAL, install.DESERT):
            code = (
                "// Terrain climate 34 Desert " if path == install.DESERT else ""
            ) + "Texture2DSampleGrad(TWayfield,TGrassDSampler,.5+displaced/3584.,du,dv)"
            shader = self.assets[path] = Node(path, code=code)
            shader.links = {install.PIN: Fixed(path, sampler_type="mask", texture=mask(install.ROUTES))}
            shader.links.update({k: Node(path) for k in ("WayAcross", "TTrackBed", "WayLocal", "WayForward")})

    def graph(self, ue, path):
        shader = self.assets[path]
        return (shader, shader.links, shader.attrs["code"])

    def duplicate(self, p, dest):
        shader = self.assets[dest] = deepcopy(self.assets[p])
        shader.path = dest
        return shader

    def connect(self, binding, name, shader, pin):
        shader.links[pin] = binding
        return True

    def import_texture(self, source, folder, name, kind):
        path = folder + "/" + name
        self.assertEqual(path, install.MAP)
        self.assertEqual(kind, "data")
        self.imports.append(path)
        self.assets[path] = mask(path)
        return self.assets[path]

    def run_editor(self):
        fake = SimpleNamespace(PROJECT=".", import_texture=self.import_texture)
        with (
            patch.dict(sys.modules, {"build_content": fake}),
            patch.object(install, "stamp", return_value="pixels"),
            patch.object(install.ground, "graph", self.graph),
        ):
            install.install(self.ue)

    def test_independent_unchanged_parents_and_idempotent_install(self):
        parents = list(self.assets)
        self.run_editor()
        self.run_editor()
        self.assertEqual(self.imports, [install.MAP])
        self.assertEqual(self.compiled, [install.derivative(p) for p in parents])
        for p in parents:
            base = self.assets[p]
            child = self.assets[install.derivative(p)]
            self.assertIsNot(base, child)
            self.assertEqual(base.attrs["code"], child.attrs["code"])
            self.assertEqual(base.links[install.PIN].attrs["texture"].path, install.ROUTES)
            self.assertEqual(child.links[install.PIN].attrs["texture"].path, install.MAP)
            self.assertEqual(child.links[install.PIN].attrs["parameter_name"], install.PARAM)
            self.assertFalse(base.tags)

    def test_optional_desert_and_unowned_change(self):
        del self.assets[install.DESERT]
        self.run_editor()
        self.assertEqual(self.compiled, [install.derivative(install.UNIVERSAL)])
        self.assets[self.compiled[0]].attrs["code"] += " foreign"
        with self.assertRaises(RuntimeError):
            self.run_editor()
        self.assertEqual(len(self.compiled), 1)

    def test_reject_unexpected_parent_before_import(self):
        bad = self.assets[install.DESERT]
        bad.links[install.PIN].attrs["texture"].attrs["srgb"] = True
        with self.assertRaises(RuntimeError):
            self.run_editor()
        bad.links[install.PIN].attrs["texture"].attrs["srgb"] = False
        del bad.links["WayLocal"]
        with self.assertRaises(RuntimeError):
            self.run_editor()
        self.assertEqual(self.imports, [])
        self.assertEqual(self.compiled, [])
