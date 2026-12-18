"""Regression against the forty-one measured views of each grass distribution."""
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import unittest

from Tools.unreal.import_meadow import masks

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "SourceAssets/generated/meadow"


def layers():
    shader = (ROOT / "Tools/unreal/build_content.py").read_text()
    pairs = re.findall(r"Leaves\.Evaluate\(.*?float4\(([^()]+)\), float3\(([^()]+)\),\s*float3\(([^()]+)\)",shader,re.S)
    assert len(pairs) == 2
    for key, vectors in zip(("Meadow","Pasture"),pairs):
        yield key, [tuple(map(float,v.split(","))) for v in vectors]


def predict(fit, p, mu, aspect=1., area=None):
    fraction=min(p,1.)
    depth=fraction*(fit[0]+(1.-fraction)*fit[2])
    occupancy=1.-2.**depth
    leaf=1.-2.**fit[0]
    if area is None:
        area=leaf
    local=area*min(1.,occupancy/leaf)
    k=aspect*(fit[1]+(1.-fraction)*fit[3])
    path=math.sqrt(1.+k*k*max(0.,1./max(.000625,mu*mu)-1.))
    return 1.-(1.-local)*2.**(depth*max(0.,path*max(1.,p)-1.))


class MeadowProjection(unittest.TestCase):
    def test_full_and_empty_support_and_monotonicity(self):
        for _,(fit,_,_) in layers():
            for mu in (0.,.02,.12,.4,.7,1.):
                for area in (0.,.14,.51,.87,1.):
                    values=[predict(fit,p/64.,mu,area=area) for p in range(111)]
                    self.assertAlmostEqual(values[0],0.)
                    self.assertTrue(all(0. <= a <= b+1.e-9 and b<=1. for a,b in zip(values,values[1:])))
                    # A single mipmapped texel must equal the mean of its
                    # constituent visibility samples, even at grazing angles.
                    a=predict(fit,.44,mu,area=area)
                    b=predict(fit,.44,mu,area=1.-area)
                    self.assertAlmostEqual(.5*(a+b),predict(fit,.44,mu,area=.5))
                    if mu == 1.:
                        self.assertAlmostEqual(values[64],area)

    @unittest.skipUnless((ART/"manifest.json").exists(),"Run the independent mask bake first")
    def test_installed_moments_and_oblique_response(self):
        manifest=json.loads((ART/"manifest.json").read_text())
        self.assertEqual(len(masks(ART)),2)
        for name,(fit,means,pigment) in layers():
            m=manifest[name]
            self.assertEqual(len(m["views"]),41)
            for left,right in zip((*means,*pigment),(m["visible_height_m"]/m["max_height_m"],
                    m["occlusion"],m["luma"],*m["fresh_rgb"])):
                self.assertAlmostEqual(left,right,places=5)
            errors=[predict(fit,row["p"],mu)-cover for row in m["survival"] for mu,cover in row["mu_coverage"]]
            self.assertLess(max(map(abs,errors)),.014)
            self.assertLess(math.sqrt(sum(e*e for e in errors)/len(errors)),.0051)

    @unittest.skipUnless((ART/"manifest.json").exists(),"Run the independent mask bake first")
    def test_partial_transfer_rejected_even_if_the_file_hash_is_updated(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            manifest=json.loads((ART/"manifest.json").read_text())
            (folder/"shader_inputs.json").write_bytes((ART/"shader_inputs.json").read_bytes())
            for name in ("Meadow","Pasture"):
                row=manifest[name]
                raw=(ART/row["file"]).read_bytes()
                if name=="Meadow":
                    raw=raw[:25]+b"\x02"+raw[26:]
                    row["sha256"]=hashlib.sha256(raw).hexdigest()
                (folder/row["file"]).write_bytes(raw)
            (folder/"manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,"RGBA"):
                masks(folder)

