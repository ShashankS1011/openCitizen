// What may grow in the light gaps of a wood: cover by the map, light under the trees that really stand, and the grass each allows. glade [lat lon] [edge m]
#include "PlanetBiomes.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    const double lat = (argc > 2 ? std::atof(argv[1]) : 22.01119) * kPi / 180, lon = (argc > 2 ? std::atof(argv[2]) : 55.97909) * kPi / 180, edge = argc > 3 ? std::atof(argv[3]) : 80.0; const std::string root = "Content/Terrain/Stamps/arden/";
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up)), no = cross(up, e);
    double n[5] = {}, cover[5] = {}, flora[5] = {}, grows[5] = {}, open[5] = {};
    for (int j = 0; j < 40; ++j) { for (int i = 0; i < 40; ++i) {
        const Vec3d d = normalized(up + (e * ((i / 39. - .5) * edge) + no * ((j / 39. - .5) * edge)) * (1. / p.radiusM)); const TerrainSample s = t.sampleAt(d); const double slope = t.slopeDegAt(d, 2.0);
        const FloorLight l = floorLightAt(t, d); const int k = l.wood < 0.5 ? 4 : std::min(3, static_cast<int>(l.light * 4)); const double c = forestCoverAt(t, d, s, slope);
        const Flora f = wildFlora(t, d, s, slope, t.climateAt(d, s.heightM), t.natureAt(d, 0.).flow, 0.); GroundGrowth g = groundGrowthAt(d * p.radiusM, 42, coverOnGrass(c, l), s.flowMask); const double free = g.grassChance; shelterForestFloor(g, d * p.radiusM, 42, coverOnGrass(c, l));
        n[k] += 1; cover[k] += c; flora[k] += f.grass(); grows[k] += g.grassChance; open[k] += free; } }
    static const char* const name[] = {"light 0-.25", ".25-.5", ".5-.75", ".75-1", "outside"};
    for (int k = 0; k < 5; ++k) { if (n[k] > 0) { std::printf("%-12s %4.0f  cover %.2f  flora's grass %.2f  chance %.3f, without shelter %.3f\n", name[k], n[k], cover[k] / n[k], flora[k] / n[k], grows[k] / n[k], open[k] / n[k]); } }
}
