"""Surveyed upper storeys and structural returns of Meridian's retained towers."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math

import numpy as np

from ...chunk_mesh import _GLB
from ...civic.finish import dressed
from ...quarters import survey
from ...quarters.fittings import limits
from ...urban_blocks import kit
from ...urban_blocks.finish import finish
from ...urban_blocks.precision import mapped
from ...viaduct.kit import write_visual
from ...windward import panes, sweep, towers
from . import airfoil, collar, courts, daylight, drum, machinery, tenement


UPPER = "ub49_upper_"
RISER = "ub49_riser_"
PREFIXES = UPPER, RISER, "ub49_crown_"
RECIPES = {
    tenement.HOST: ("tenement", tenement.build, None),
    courts.HOSTS["balcony"]: ("balcony", courts.balcony, None),
    "mc6_cornice_pilaster_tower_175m": ("crown", towers.crown, collar.build),
    "mc6_cornice_pilaster_slim_145m": ("sister", towers.sister, machinery.sister),
    "mc6_hooded_slate_slab_155m": ("slate", towers.slate, machinery.slate),
    "mc6_bevel_hood_monolith_130m": ("cape", towers.cape, machinery.cape),
    "mc6_curved_louver_wing_92m": ("wing", sweep.wing, machinery.wing),
    airfoil.KEY: ("blade", airfoil.gallery, airfoil.fins),
    drum.KEY: ("drum", drum.drums, None),
    courts.HOSTS["lantern"]: ("lantern", courts.lantern, None),
    courts.HOSTS["woven"]: ("woven", courts.woven, None),
    courts.HOSTS["terrace"]: ("terrace", courts.terrace, None),
    daylight.HOSTS["archive"]: ("archive", daylight.archive, None),
    daylight.HOSTS["cascade"]: ("cascade", daylight.cascade, None),
}

# Hulls built after Windward. Each source variant has its own nine-ray fit.
# Values give total samples and the minimum and maximum backing depth in mm.
PROBES = {
    tenement.HOST: {
        "5345a93f87e86718abe3591e8387da7e9a451a11514aeaf108b1ff093a354b93": (270, 132, 132),
        "55b58831d09dacf628782715a5014e10bbe952ae529b628301cff7ede6d57f5c": (270, 132, 132),
    },
    courts.HOSTS["balcony"]: {
        "57efdedf357fb9299481ffbba9bc21ba61245905a8ca7b30f6862a0aa0512e69": (1080, 47, 236),
        "87e6bdacf2d497f3c85820477cf71418003d780e00a2d88c19e4f4f5ca552c96": (1080, 47, 236),
    },
    airfoil.KEY: {
        "9aacb5e9c512dab54ed63fe559f8b06df521ecced1fe2ced72e460707fde5615": (8604, 165, 315),
        "37b71d5d0f19519a5ab25f7d25f899d6180ad716ff0b2a457ab5f7a266955b52": (8604, 165, 315),
    },
    drum.KEY: {
        "e46443627208ac8c52f135c6c13dea26753ff8395d2fdce9f96b53797a6306a8": (1602, 44, 44),
        "daefa0109edd379953248f874b1d841baf56e511a954bba8109ec042a8d770c3": (1602, 104, 104),
    },
    courts.HOSTS["lantern"]: {
        "192d3a5e015e8ab4522ac0f7fecc9f339a1a5c8a55e412aecc004f1cb3132ddf": (162, 132, 132),
        "13435d965c2d8a4a2a1e6733122b9c98e68ad770932434acbce8b0972a9e0463": (162, 132, 132),
    },
    courts.HOSTS["woven"]: {
        "1f2d27e0abc56471d82d5a288d618bbdf56fa7e1a748fce448f09cfeba94436f": (990, 91, 91),
        "752345dbd76bc6756b5c37381c5e9bfaf19b655f5c7d824b8747fd55aa948fa2": (990, 91, 91),
    },
    courts.HOSTS["terrace"]: {
        "f42e7f0d12376f8cc44c1a578d778d6beda356d4ce76cbee0ed392446b241b1b": (1152, 132, 132),
    },
    daylight.HOSTS["archive"]: {
        "bdb7924d5daf0b472493c250d34813232ba74b770fed2324b8c69ad59d9a81ab": (522, 132, 132),
        "84b10316ed668403d85f1658080e7a2e55815819f2ecd555a2f0be8bda6ef51a": (522, 132, 132),
    },
    daylight.HOSTS["cascade"]: {
        "af5aad7e45d5c510f35259460cf4f3712a7591ea56e22ca9c1c5512757beb282": (1107, 132, 132),
        "145b665ad5c121c866c3be1d27d1cdc1092db9921ffa981fb69c31658e4a706d": (1107, 132, 132),
    },
}

# Transfer landings and close party walls can reserve one or both lower
# elevations. These variants use the same bearing surveys as the full set.
HIGH_PROBES = {
    tenement.HOST: {
        "5345a93f87e86718abe3591e8387da7e9a451a11514aeaf108b1ff093a354b93": (162, 132, 132),
        "55b58831d09dacf628782715a5014e10bbe952ae529b628301cff7ede6d57f5c": (162, 132, 132),
    },
    courts.HOSTS["balcony"]: {
        "57efdedf357fb9299481ffbba9bc21ba61245905a8ca7b30f6862a0aa0512e69": (351, 47, 234),
        "87e6bdacf2d497f3c85820477cf71418003d780e00a2d88c19e4f4f5ca552c96": (351, 47, 234),
    },
    courts.HOSTS["lantern"]: {
        "192d3a5e015e8ab4522ac0f7fecc9f339a1a5c8a55e412aecc004f1cb3132ddf": (72, 132, 132),
        "13435d965c2d8a4a2a1e6733122b9c98e68ad770932434acbce8b0972a9e0463": (72, 132, 132),
    },
    courts.HOSTS["terrace"]: {
        "f42e7f0d12376f8cc44c1a578d778d6beda356d4ce76cbee0ed392446b241b1b": (513, 132, 132),
    },
    daylight.HOSTS["archive"]: {
        "bdb7924d5daf0b472493c250d34813232ba74b770fed2324b8c69ad59d9a81ab": (72, 132, 132),
        "84b10316ed668403d85f1658080e7a2e55815819f2ecd555a2f0be8bda6ef51a": (72, 132, 132),
    },
    daylight.HOSTS["cascade"]: {
        "af5aad7e45d5c510f35259460cf4f3712a7591ea56e22ca9c1c5512757beb282": (468, 132, 132),
        "145b665ad5c121c866c3be1d27d1cdc1092db9921ffa981fb69c31658e4a706d": (468, 132, 132),
    },
}


def survey_receipts():
    """Only attach to an export at which all nine witness rays per bay were supported."""
    path = survey.ASSETS / "loc_kit/meridian_windward/meridian_windward.json"
    doc = json.loads(path.read_bytes())
    if doc["schema"] != "meridian_windward_v1":
        raise ValueError("Changed Windward survey")
    parts = {entry["host"]: entry for entry in doc["parts"]}
    receipts = {}
    for key, (tag, _, _) in RECIPES.items():
        if key in PROBES:
            if key in HIGH_PROBES and HIGH_PROBES[key].keys() != PROBES[key].keys():
                raise ValueError("Incomplete upper wall alternatives on " + key)
            receipts[key] = set(PROBES[key])
            continue
        entry = parts[key]
        if entry["id"] != "mw37_" + tag:
            raise ValueError("Incorrect Windward host " + key)
        data = doc["hosts"][tag]["loc_kit/megacity_v6/" + key + ".glb"]
        receipts[key] = {
            digest
            for digest, record in data.items()
            if record["rays"] == 9 * entry["bays"] and 1 <= record["min_mm"] <= record["max_mm"] <= 1000
        }
    return receipts


def pane_faces(bays):
    vertices = np.asarray([a for a, _, _ in bays], dtype="<f4")
    return vertices[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 3)


@dataclass
class Profile:
    name: str
    faces: dict
    bays: list
    t: np.ndarray

    @classmethod
    def model(cls, key, scale, *, glazing, high=False):
        """The runtime placement is a yaw and origin. Bake any uniform refit once."""
        if not math.isfinite(scale) or not 0.0 < scale <= 2.0:
            raise ValueError("Invalid building scale")
        tag, facade, brace = RECIPES[key]
        if high:
            if key not in HIGH_PROBES or not glazing:
                raise ValueError("No transfer variant on " + key)
            tag += "_high"
        if scale != 1.0:
            tag += "_s" + hashlib.sha256(float(scale).hex().encode()).hexdigest()[:10]
        p = panes.start()
        if glazing and key in PROBES:
            if high:
                facade(p, high=True)
            else:
                facade(p)
            records = (HIGH_PROBES if high else PROBES)[key]
            model_rays = 9 * len(p.mesh.bays)
            if any(n != model_rays or not 1 <= lo <= hi <= 1000 for n, lo, hi in records.values()):
                raise ValueError("Changed upper bay survey " + key)
        elif glazing:
            facade(p, street=False)
        elif brace:
            brace(p)
        else:
            raise ValueError("No separate machinery on " + key)
        if bool(p.mesh.bays) != glazing:
            raise ValueError("Incorrect opaque room assignment " + tag)
        groups = {}
        for (slot, solid), t in sorted(p.mesh.triangles().items()):
            if solid or slot < 0:
                raise ValueError("The original host owns collision")
            groups[p.mesh.materials[slot]] = (t.astype(float) * scale).astype("<f4")
        bays = [
            ((np.asarray(v, dtype=float) * scale).tolist(), room, blind) for v, room, blind in p.mesh.bays
        ]
        pieces = list(groups.values())
        if bays:
            pieces.append(pane_faces(bays))
        t = np.concatenate(pieces)
        if not np.isfinite(t).all() or t[:, :, 2].min() < 10.0 * scale:
            raise ValueError("Non-finite or ground floor geometry in " + tag)
        return cls((UPPER if glazing else RISER) + tag, groups, bays, t)

    def export(self, folder):
        """Apply Works PBR wear to the casings, then add the dedicated room charts."""
        doc = _GLB(self.name)
        for material, tri in self.faces.items():
            dressed(doc, tri, material, project=mapped)
        finish(doc)
        if self.bays:
            panes.glazing(doc, self.bays)
        part = write_visual(doc, folder)
        if part["triangles"] != len(self.t):
            raise ValueError("Export changed the upper mesh " + self.name)
        lo, hi = limits(self.t)
        return dict(
            part,
            path=f"{kit.FOLDER}/SM_{self.name}.SM_{self.name}",
            bounds_min=lo,
            bounds_max=hi,
            lights=[],
            collision_triangles=0,
        )
