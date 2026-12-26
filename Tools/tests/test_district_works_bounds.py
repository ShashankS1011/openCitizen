"""Exercise the production name filters and bounds decisions for Works meshes."""

from pathlib import Path
import re
import shutil
import subprocess
import unittest


SITE = Path(__file__).resolve().parents[2] / "Source/SpaceGame/Private/SpaceSite.cpp"
WORKS = "/game/art/modular/meridianworks/"
# Real part names. Sphere radii in cm, rounded inside the measured bands.
# The final two columns are the HISM end distance and shadow eligibility.
CASES = (
    ("vault_cabinet_tea", 148, 32000, True),
    ("vault_shelf_tea", 150, 32000, True),
    ("drydock_vanebench", 272, 32000, True),
    ("drydock_compressor", 328, 32000, True),
    ("lantern_bay_solarium_yard", 1226, 1800000, True),
    ("lantern_pier_opal", 423, 32000, True),
    ("crown_row_quay", 3391, 1800000, True),
    ("crown_row_lantern", 3488, 1800000, True),
    ("crown_pier_condenser", 3592, 1800000, True),
    ("upper_lantern", 1652, 1800000, True),
    ("upper_lantern_high", 1526, 1800000, True),
    ("roof_lantern0", 381, 48000, True),
    ("roof_collector0", 376, 48000, True),
    ("roof_lantern2", 815, 200000, True),
    ("roof_radiator2", 815, 200000, True),
    ("awning_arbour", 725, 200000, True),
    ("apron_hall_lamps2", 1005, 1800000, True),
    ("lathecart", 113, 14000, False),
    ("streetgoods_bollard", 58, 120000, True),
    ("streetlife_bench", 116, 120000, True),
)


def path(stem):
    return WORKS + "sm_ub49_" + stem + ".sm_ub49_" + stem


class WorksBounds(unittest.TestCase):
    def test_exemptions_are_local(self):
        source = SITE.read_text()
        rule = source.split("const bool bUseWorksBounds =", 1)[1].split(";", 1)[0]
        roots = tuple(re.findall(r'NameLow\.StartsWith\(TEXT\("([^"]+)"\)\)', rule))
        self.assertEqual(len(roots), 9)
        # One more family, not of this city: the blocks of flats on Highport's ring.
        others = [p for p in roots if not p.startswith(WORKS + "sm_ub49_")]
        self.assertEqual(others, ["/game/art/modular/orbitaldecks/sm_od01_cabins."])
        self.assertIn("const bool bIsSmallStreetProp = !bUseWorksBounds &&", source)
        for stem in ("bin", "lamp", "bench", "lathecart", "streetlife_bench",
                     "drydock_vanebench_spares", "awning_arbour_lamp"):
            self.assertFalse(path(stem).startswith(roots), stem)

    @unittest.skipUnless(shutil.which("c++"), "requires a C++17 compiler")
    def test_actual_hism_policy(self):
        # Compile the predicates and the two branches reachable by these Works
        # packages. Omit the unrelated site-specific components between them.
        source = SITE.read_text()
        first = source.index("const bool bIsLargeLandmark =")
        end = source.index('else if (NameLow.Contains(TEXT("/starlingpost/")))', first)
        bounds = source.index("else if (bIsFoundationOrIntFloor)", end)
        stop = source.index("// Preserve imported scanned PBR", bounds)
        code = """
#include <string_view>
#define TEXT(s) s
struct Name {
    std::string_view path;
    constexpr bool Contains(std::string_view v) const { return path.find(v) != path.npos; }
    constexpr bool StartsWith(std::string_view v) const { return path.substr(0,v.size()) == v; }
};
struct Hism {
    bool nanite, shadow = true, bCastFarShadow = true, bAffectDistanceFieldLighting = true;
    int end = 0;
    constexpr void SetCullDistances(int, int v) { end = v; }
    constexpr void SetCastShadow(bool v) { shadow = v; }
    constexpr bool HasValidNaniteData() const { return nanite; }
};
constexpr bool check(Name NameLow, double Size, int end, bool shadow, bool nanite) {
    Hism state{nanite};
    Hism* Shapes = &state;
""" + source[first:end] + source[bounds:stop] + """
    // Later tower fitting restores range and shadows only. A building
    // that lost distance-field lighting here would stay unlit in that pass.
    return state.end == end && state.shadow == (nanite && shadow)
           && (Size < 550.0 || state.bAffectDistanceFieldLighting);
}
"""
        for stem, radius, end, shadow in CASES:
            for nanite in ("true", "false"):
                code += (f'static_assert(check({{"{path(stem)}"}}, {radius}, {end}, '
                         f'{str(shadow).lower()}, {nanite}), "{stem}");\n')
        result = subprocess.run(["c++", "-std=c++17", "-x", "c++", "-fsyntax-only", "-"],
                                input=code, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
