// Where the places of the smaller world lie on the full one (FULL=1): carried <list of "name x y z"> [<name> <metres north> <metres west> of that site's own north...]
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 2) { return 1; }
    const double deg = 180.0 / 3.14159265358979;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q);
    std::ifstream in(argv[1]); std::string name; Vec3d d;
    while (in >> name >> d.x >> d.y >> d.z) {
        const Vec3d c = t.carried(d);
        std::printf("%-28s was %9.4f %9.4f  now %9.4f %9.4f  land %7.1f m\n", name.c_str(), std::asin(d.z) * deg, std::atan2(d.y, d.x) * deg, std::asin(c.z) * deg, std::atan2(c.y, c.x) * deg, t.heightAt(c));
        if (name != "arden/meridian") { continue; }
        Vec3d north(-0.247068321449, 0.912872471149, -0.32499399372); north = normalized(north - c * dot(north, c));
        const Vec3d west = cross(c, north);
        for (int i = 2; i + 1 < argc; i += 2) {
            const Vec3d at = normalized(c + (north * std::atof(argv[i]) + west * std::atof(argv[i + 1])) * (1.0 / kArdenRadiusM));
            std::printf("    north %6s west %6s: %9.4f %9.4f  land %7.1f m\n", argv[i], argv[i + 1], std::asin(at.z) * deg, std::atan2(at.y, at.x) * deg, t.heightAt(at));
        }
    }
}
