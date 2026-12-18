// planet_map: draws a map of part of the planet (or the whole near side) straight from the
// planet core, so terrain, rivers and forest cover can be judged without Unreal.
//
//   planet_map --out map.ppm [--radius M] [--seed N] [--site | --lat DEG --lon DEG]
//              [--span M] [--size PX] [--globe] [--stamps arden|kharis|vesper|cinder] [--relief] [--weather] [--seconds T]
//
// --span is the width of ground shown; --globe shows the whole hemisphere facing the camera
// instead. --site centres on the place the game starts at. The picture is a binary PPM, north
// up, lit from the north-west. Colours are a guide only; the game's look comes from Unreal.

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

#include "PlanetPreview.h"
#include "PlanetNoise.h"
#include "PlanetScatter.h"
#include "PlanetTerrain.h"
#include "PlanetWeather.h"
#include "PlanetStamps.h"

using namespace planet;

namespace {

struct Options {
    double radiusM = 640000.0;
    uint32_t seed = 42;
    bool site = false;
    double latitudeDeg = 20.0;
    double longitudeDeg = 0.0;
    double spanM = 60000.0;
    int size = 1024;
    bool globe = false;
    bool mountain = false;
    bool relief = false;
    bool weather = false;
    double seconds = 0.;
    bool regional = true;
    std::string bank;
    std::string out = "map.ppm";
};

Vec3d mix(const Vec3d& a, const Vec3d& b, double t) {
    return a + (b - a) * saturate(t);
}

} // namespace

int main(int argc, char** argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        const bool more = i + 1 < argc;
        if (arg == "--radius" && more) {
            o.radiusM = std::atof(argv[++i]);
        } else if (arg == "--seed" && more) {
            o.seed = static_cast<uint32_t>(std::strtoul(argv[++i], nullptr, 10));
        } else if (arg == "--lat" && more) {
            o.latitudeDeg = std::atof(argv[++i]);
        } else if (arg == "--lon" && more) {
            o.longitudeDeg = std::atof(argv[++i]);
        } else if (arg == "--span" && more) {
            o.spanM = std::atof(argv[++i]);
        } else if (arg == "--size" && more) {
            o.size = std::atoi(argv[++i]);
        } else if (arg == "--out" && more) {
            o.out = argv[++i];
        } else if (arg == "--stamps" && more) {
            o.bank = argv[++i];
        } else if (arg == "--relief") {
            o.relief = true;
        } else if (arg == "--classic") {
            o.regional = false;
        } else if (arg == "--site") {
            o.site = true;
        } else if (arg == "--mountain") {
            o.mountain = true;
        } else if (arg == "--weather") {
            o.weather = true;
        } else if (arg == "--seconds" && more) {
            o.seconds = std::atof(argv[++i]);
        } else if (arg == "--globe") {
            o.globe = true;
        } else {
            std::fprintf(stderr, "unknown or incomplete option: %s\n", arg.c_str());
            return 2;
        }
    }

    const auto start = std::chrono::steady_clock::now();
    auto params = makeEarthlikeParams(o.radiusM, o.seed);
    if (!o.bank.empty()) {
        if (o.bank == "vesper") { params = makeAlpineParams(o.radiusM, o.seed); }
        else if (o.bank == "kharis") { params = makeDesertParams(o.radiusM, o.seed); }
        else if (o.bank == "cinder") { params = makeCinderParams(o.radiusM, o.seed); }
        else if (o.bank != "arden") {
            std::fprintf(stderr, "unknown world %s\n", o.bank.c_str());
            return 2;
        }
        auto bank = std::make_shared<StampBank>();
        const auto manifest = "Content/Terrain/Stamps/" + o.bank + "/" + o.bank + "_stamps_manifest.json";
        if (!bank->loadManifest(manifest)) {
            std::fprintf(stderr, "missing or invalid stamp bank %s\n", manifest.c_str());
            return 1;
        }
        params.stampBank = bank;
    }
    if (o.size < 2 || o.size > 8192 || !(o.spanM > 0. && o.radiusM > 1000.)) { return 2; }
    params.regionalRelief = o.regional;
    const TerrainModel terrain(params);
    const double setupSeconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    const double radius = terrain.radiusM();
    std::printf("planet set up in %.1f s: %d river segments, %d of %d drainage cells levelled, cells %.0f m across\n", setupSeconds,
                terrain.hydrology().riverSegmentCount(), terrain.hydrology().filledCellCount(), terrain.hydrology().cellCount(),
                terrain.hydrology().cellSizeM());

    Vec3d centre;
    if (o.mountain) {
        // The mountain country the game's pictures are taken in (the same search).
        uint64_t state = 0xC0FFEEull + terrain.params().seed;
        for (int attempt = 0; attempt < 400000; ++attempt) {
            state = mix64(state);
            const double z = hashToUnit(state) * 1.2 - 0.6;
            state = mix64(state);
            const double phi = hashToUnit(state) * 2.0 * kPi;
            const double ring = std::sqrt(1.0 - z * z);
            const Vec3d dir(ring * std::cos(phi), ring * std::sin(phi), z);
            const TerrainSample at = terrain.sampleAt(dir);
            if (at.underWater() || at.heightM < 5.0) {
                continue;
            }
            const Climate climate = terrain.climateAt(dir, at.heightM);
            if (at.mountain > 0.45 && climate.temperatureC > 2.0 && climate.moisture > 0.45 && terrain.slopeDegAt(dir, 30.0) < 25.0) {
                centre = dir;
                break;
            }
        }
        std::printf("mountains at latitude %.2f, longitude %.2f, height %.0f m\n", std::asin(centre.z) * 180.0 / kPi,
                    std::atan2(centre.y, centre.x) * 180.0 / kPi, terrain.heightAt(centre));
    } else if (o.site) {
        centre = findScenicSite(terrain);
        std::printf("site at latitude %.12f, longitude %.12f\n", std::asin(centre.z) * 180.0 / kPi,
                    std::atan2(centre.y, centre.x) * 180.0 / kPi);
    } else {
        const double lat = o.latitudeDeg * kPi / 180.0;
        const double lon = o.longitudeDeg * kPi / 180.0;
        centre = Vec3d(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat));
    }
    const auto atCentre = terrain.sampleAt(centre);
    std::printf("centre (%.16g, %.16g, %.16g): elevation %.2fm, slope %.2f degrees, water %.2fm, river %.1fm, relief %.3f, cover %.2f\n",
                centre.x, centre.y, centre.z, atCentre.heightM, terrain.slopeDegAt(centre, 20.), atCentre.waterHeightM,
                atCentre.riverDistanceM, atCentre.mountain, forestCoverAt(terrain, centre, atCentre, terrain.slopeDegAt(centre, 20.)));
    const Vec3d pole = std::fabs(centre.z) < 0.999 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
    const Vec3d east = normalized(cross(pole, centre));
    const Vec3d north = cross(centre, east);

    const int size = o.size;
    const double pixelM = (o.globe ? 2.0 * radius : o.spanM) / static_cast<double>(size);
    std::vector<double> heights(static_cast<size_t>(size) * static_cast<size_t>(size), 0.0);
    std::vector<Vec3d> colours(heights.size());
    std::vector<float> clouds(o.weather ? heights.size() : 0, 0.f);
    WeatherClimate climate;
    climate.radiusM = radius;
    climate.seed = o.seed;
    if (o.bank == "arden" && o.seed == 42u && radius == 640000.) climate.lowCentre = kArdenLow;
    std::vector<uint8_t> flat(heights.size(), 0); // water or off the globe: no hill shading
    double highest = 0.0;
    int water = 0;
    int woods = 0;
    int land = 0;

    for (int y = 0; y < size; ++y) {
        for (int x = 0; x < size; ++x) {
            const size_t index = static_cast<size_t>(y) * static_cast<size_t>(size) + static_cast<size_t>(x);
            const double dx = (static_cast<double>(x) + 0.5 - size * 0.5) * pixelM;
            const double dy = (size * 0.5 - static_cast<double>(y) - 0.5) * pixelM;
            Vec3d dir;
            if (o.globe) {
                const double sx = dx / radius;
                const double sy = dy / radius;
                const double rr = sx * sx + sy * sy;
                if (rr >= 1.0) {
                    colours[index] = Vec3d(0.0, 0.0, 0.0);
                    flat[index] = 1;
                    continue;
                }
                dir = normalized(east * sx + north * sy + centre * std::sqrt(1.0 - rr));
            } else {
                dir = normalized(centre + (east * dx + north * dy) * (1.0 / radius));
            }

            if (o.weather) {
                const auto air = weatherAt(climate, dir * radius, o.seconds);
                clouds[index] = static_cast<float>(air.cloud * (.67 + .33 * air.lift));
            }
            const TerrainSample sample = terrain.sampleAt(dir, pixelM * 2.0);
            heights[index] = sample.heightM;
            if (sample.underWater()) {
                const double depth = sample.waterHeightM - sample.heightM;
                const bool fresh = sample.waterHeightM > 0.0;
                colours[index] = fresh ? mix(Vec3d(0.30, 0.62, 0.80), Vec3d(0.10, 0.32, 0.60), depth / 6.0)
                                       : mix(Vec3d(0.16, 0.42, 0.58), Vec3d(0.02, 0.07, 0.20), depth / 400.0);
                flat[index] = 1;
                heights[index] = sample.waterHeightM;
                ++water;
                continue;
            }
            ++land;
            highest = sample.heightM > highest ? sample.heightM : highest;
            if (o.relief) {
                // Compare topographic continuity at the same sampling scale as
                // the mesh. Skip the extra high-frequency slope/climate lookups.
                const Vec3d low = mix(Vec3d(.19, .37, .34), Vec3d(.57, .54, .34), sample.heightM / 820.);
                colours[index] = mix(low, Vec3d(.92,.91,.86), (sample.heightM - 820.) / 1830.);
                continue;
            }
            const double slope = terrain.slopeDegAt(dir, pixelM > 4.0 ? pixelM : 4.0);
            const GroundMix ground = groundMixAt(terrain, dir, sample, slope);
            const Vec3d grass = mix(Vec3d(0.36, 0.50, 0.20), Vec3d(0.62, 0.58, 0.34), ground.dryness);
            Vec3d c = mix(grass, Vec3d(0.10, 0.24, 0.09), ground.forest);
            c = mix(c, Vec3d(0.80, 0.74, 0.55), ground.sand);
            c = mix(c, Vec3d(0.45, 0.42, 0.40), ground.rock);
            c = mix(c, Vec3d(0.95, 0.96, 0.98), ground.snow);
            colours[index] = c;
            woods += ground.forest > 0.5 ? 1 : 0;
        }
    }

    std::FILE* file = std::fopen(o.out.c_str(), "wb");
    if (!file) {
        std::fprintf(stderr, "could not write %s\n", o.out.c_str());
        return 1;
    }
    std::fprintf(file, "P6\n%d %d\n255\n", size, size);
    const Vec3d light = normalized(Vec3d(-0.55, 0.55, 0.63)); // from the north-west, map axes
    for (int y = 0; y < size; ++y) {
        for (int x = 0; x < size; ++x) {
            const size_t index = static_cast<size_t>(y) * static_cast<size_t>(size) + static_cast<size_t>(x);
            double shade = 1.0;
            if (!flat[index] && x > 0 && x + 1 < size && y > 0 && y + 1 < size) {
                const double eastward = (heights[index + 1] - heights[index - 1]) / (2.0 * pixelM);
                const double northward = (heights[index - static_cast<size_t>(size)] - heights[index + static_cast<size_t>(size)]) / (2.0 * pixelM);
                const Vec3d normal = normalized(Vec3d(-eastward, -northward, 1.0));
                shade = 0.35 + 0.95 * saturate(dot(normal, light));
            }
            Vec3d c = colours[index] * shade;
            if (o.weather) c = mix(c, Vec3d(1., .99, .96), clouds[index]);
            const unsigned char rgb[3] = {static_cast<unsigned char>(saturate(c.x) * 255.0), static_cast<unsigned char>(saturate(c.y) * 255.0),
                                          static_cast<unsigned char>(saturate(c.z) * 255.0)};
            std::fwrite(rgb, 1, 3, file);
        }
    }
    std::fclose(file);
    if (o.relief) {
        std::printf("%s at %.1f m per pixel, %.1f%% water, highest %.0f m\n", o.out.c_str(), pixelM,
                    100.0 * water / static_cast<double>(size * size), highest);
        return 0;
    }
    std::printf("%s: %.0f m a pixel, %.0f%% water, %.0f%% of the land wooded, highest point %.0f m\n", o.out.c_str(), pixelM,
                100.0 * water / static_cast<double>(size * size), land > 0 ? 100.0 * woods / land : 0.0, highest);
    return 0;
}
