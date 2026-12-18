"""Arden QA derivatives for the existing ascending grass survey.

Preserve the original scene, gradients, source textures and triplanar response.
The two Field-only derivatives report an invalid domain as hot magenta. They
are not substitutes for the general material on a moving camera.
"""
from hashlib import sha256
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_flight_ground as flight

BLEND = "_AirBlend27"
FIELD = "_AirField27"
NEAR = "_AirNear27"
MODES = (BLEND, FIELD, NEAR)
one = flight.sg.replace_once
NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?"
RAMP = re.compile(r"\bsmoothstep\(\s*("+NUMBER+r")\s*,\s*("+NUMBER+r")\s*,\s*(?:Dist|distanceCm)\s*\)")
TEST = re.compile(r"\bDist\s*([<>])\s*("+NUMBER+r")(?![\w.]|\s*[-+*/])")


def fold(code, low, high):
    # Fold only literal bounds in centimetres. Do not alter nested ramps,
    # height masks or operands such as Dist*.01. The exact original formula
    # remains where either bound intersects the interval.
    if not high > low >= 0.:
        raise ValueError("Invalid distance interval")

    def ramp(m):
        a, b = map(float, m.groups())
        if b > a:
            if low >= b:
                return "1."
            if high <= a:
                return "0."
        return m[0]

    def test(m):
        op, num = m.groups()
        n = float(num)
        if op == "<":
            if high < n:
                return "(1.>0.)"
            if low >= n:
                return "(1.<0.)"
        if op == ">":
            if high <= n:
                return "(1.<0.)"
            if low > n:
                return "(1.>0.)"
        return m[0]

    return TEST.sub(test, RAMP.sub(ramp, code))


def guard(condition):
    # Invalidates the measurement. Never approve a frame with this signal.
    return """
[branch] if (!(""" + condition + """))
{
    Normal = N;
    Rough = .6;
    SpecularLevel = 0.;
    AO = 1.;
    Emissive = float3(100000.,0.,100000.);
    return float3(1.,0.,1.);
}
"""


def transform(arden, suffix):
    if suffix not in MODES:
        raise ValueError("Unknown air derivative")
    mode = flight.INTERIOR if suffix == BLEND else flight.FOOTHILLS
    parent = flight.transform(arden, mode)
    # The QA reference has -PriorGrassCanopy. Its leaf meshes, native
    # density and the independent terrain meadowGrain pass stay unchanged.
    code = one(parent, "float meadow = MeadowView.x > .01 ? grassOnly : 0.;", "float meadow = 0.;")
    code = one(code, "float resolveField = CanopyStrength *", "float resolveField = 0. *")
    # A new use of Trace with a length other than Dist cannot silently
    # inherit a bound inferred from the camera distance.
    if code.count("float nearTrace = 1.-smoothstep(260.,1650.,distanceCm);") != 1:
        raise ValueError("Revalidate the relief domain")
    check = "CanopyStrength==0. && MeadowView.x<=.01 && "
    if suffix == BLEND:
        # Uphill, rocky or mixed. The plain, survey, full and cover
        # calculations remain dynamic. Both full and compact scans end
        # at 168m and near relief at 16.5m, well before this interval.
        code = fold(code, 22000., 1.e30)
        code = one(code, flight.FIELD_WEIGHT, guard(check + "Dist>=22000.") + flight.FIELD_WEIGHT)
    else:
        # Require exact fieldFade. In particular keep the real pixel rate
        # and slope test even after the CPU has screened an entire patch.
        if code.count(flight.FULL) != 1:
            raise ValueError("Revalidate the full-shading fallback")
        code = code[:code.index(flight.FULL)]
        code = one(code, "[branch] if (fieldFade > 0.)", "")
        code = one(code, "[branch] if (fieldFade >= 1.)", "")
        check += "fieldFade>=1. && "
        if suffix == NEAR:
            # Plain=1 and D<490m imply survey=0. Retain both exposed
            # physical scans and the entire dynamic weather response.
            code = one(code, "survey = max(survey,room*smoothstep(.115,.28,pixelMetres)*(1.-plain));",
                       "survey = 0.;")
            code = fold(code, 3600., 48900.)
            check += "Dist>=3600. && Dist<=48900."
        else:
            # Preserve the full survey, its secondary projection, every
            # measured transition and the original steep relief.
            code = fold(code, 22000., 1.e30)
            check += "Dist>=22000."
        code = one(code, "#define ROCK_PAIR(", guard(check)+"#define ROCK_PAIR(")
    tag = flight.TAG + suffix[1:] + " from " + sha256(parent.encode()).hexdigest() + "\n"
    return tag + code


def install(ue):
    _, _, arden = flight.sg.graph(ue, flight.sg.ARDEN)
    for name in (flight.INTERIOR, flight.FOOTHILLS):
        _, _, current = flight.sg.graph(ue, flight.sg.ARDEN + name)
        if current != flight.transform(arden, name):
            raise RuntimeError("Refresh " + name + " with install_flight_ground.py")
    flight.install(ue, MODES, transform)


if __name__ == "__main__":
    import unreal
    install(unreal)
