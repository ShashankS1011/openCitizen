// country_grid <out.f32> <terrace field> [half side m] [step m]: the open land round Port Meridian as numbers, for whoever paints lanes and fields on it.
// The settlement as the game lays it: carried to where it stands now, its level disc, its terrace field on that (the file: width and height as int32; origin east and
// north, spacing, inner radius, blend and datum as doubles; heights as floats; weights as bytes). The grid lies on the site's own plate: rows along its north, the smallest
// first, each from the smallest east. Six floats a point: height over the sea m; depth of water m, 0 on land; stream, 1 in its bed, less beside it; damp, the lines
// where rain gathers; wood 0..1; how much of it is ground that came along with the settlements and that the wild country leaves alone (no small valleys and streams on it).
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 3) { std::printf("country_grid <out.f32> <terrace field> [half] [step]\n"); return 1; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); const std::string home = "Content/Terrain/Stamps/arden/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + "arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); const double r = p.radiusM, deg = kPi / 180;
    if (std::FILE* logged = std::fopen("Tools/planet_lab/sites_logged.txt", "r")) { // (the country keeps clear of every settlement)
        int id = 0, grade = 0; double a, b, c, radius, blend, height; char rest[512];
        while (std::fscanf(logged, "%d %lf %lf %lf %lf %lf %lf %d%511[^\n]", &id, &a, &b, &c, &radius, &blend, &height, &grade, rest) >= 8) { if (id == 2 && !std::strstr(rest, "meridian_v2")) { t.addSite(t.carried(normalized(Vec3d(a, b, c))), radius, blend); } }
        std::fclose(logged);
    } else { std::printf("no list of settlements\n"); return 1; }
    t.setNature(map, ardenNature());
    const auto num = [&](int i, double other) { return argc > i ? std::atof(argv[i]) : other; };
    const Vec3d was = normalized(Vec3d(0.848230461772, 0.041601656039, -0.527990895695)), n0(-0.247068321449, 0.912872471149, -0.32499399372);
    const Vec3d dir = t.carried(was), side = normalized(n0 - dir * dot(n0, dir));
    TerrainModel::SiteTerraceField f; std::FILE* in = std::fopen(argv[2], "rb"); int32_t wh[2]; double v[6];
    if (!in || std::fread(wh, 4, 2, in) != 2 || std::fread(v, 8, 6, in) != 6) { return 1; }
    f.gridW = wh[0]; f.gridH = wh[1]; f.originEastM = v[0]; f.originNorthM = v[1]; f.gridResM = v[2]; f.innerRadiusM = v[3]; f.blendM = v[4]; f.datumZM = v[5];
    f.heightsM.resize(static_cast<size_t>(wh[0]) * static_cast<size_t>(wh[1])); f.weights.resize(f.heightsM.size());
    if (std::fread(f.heightsM.data(), 4, f.heightsM.size(), in) != f.heightsM.size() || std::fread(f.weights.data(), 1, f.weights.size(), in) != f.weights.size()) { return 1; }
    std::fclose(in); t.addSite(dir, 4450.0, 3600.0); const TerrainModel::Site site = t.addTerracedCitySite(dir, side, f);
    const double half = num(3, 5400), step = num(4, 5), plate = r + site.heightM;
    const int n = static_cast<int>(std::lround(2 * half / step)) + 1; std::vector<float> out(static_cast<size_t>(n) * static_cast<size_t>(n) * 6);
    std::atomic<int> next{0}; std::vector<std::thread> hands;
    for (unsigned h = 0; h < std::max(1u, std::thread::hardware_concurrency() / 2); ++h) { hands.emplace_back([&] { for (int j; (j = next++) < n;) { for (int i = 0; i < n; ++i) {
        const Vec3d d = normalized(site.dir * plate + site.east * (i * step - half) + site.north * (j * step - half)); const TerrainSample s = t.sampleAt(d, step); const Landform l = t.landformAt(d, step); float* q = &out[(static_cast<size_t>(j) * static_cast<size_t>(n) + static_cast<size_t>(i)) * 6];
        const double slope = t.slopeDegAt(d, 2 * step);
        q[0] = static_cast<float>(s.heightM); q[1] = static_cast<float>(s.underWater() ? s.waterHeightM - s.heightM : 0.0); q[2] = static_cast<float>(std::max(l.cut, 0.5 * l.brook)); q[3] = static_cast<float>(l.swale);
        q[4] = static_cast<float>(s.underWater() ? 0.0 : forestCoverAt(t, d, s, slope)); q[5] = static_cast<float>(1.0 - t.wildAt(d));
    } } }); }
    for (auto& h : hands) { h.join(); }
    std::FILE* file = std::fopen(argv[1], "wb"); if (!file || std::fwrite(out.data(), sizeof(float), out.size(), file) != out.size() || std::fclose(file)) { return 1; }
    double wet = 0, run = 0, wood = 0, own = 0; for (size_t k = 0; k < out.size(); k += 6) { wet += out[k + 1] > 0; run += out[k + 2] > .5f; wood += static_cast<double>(out[k + 4]); own += static_cast<double>(out[k + 5]); }
    const double all = static_cast<double>(n) * n; std::printf("%d x %d points of %.1f m round %.5f %.5f, r %.0f km: under water %.1f %%, stream beds %.2f %%, wood %.1f %%, settlement %.1f %%\n", n, n, step, std::asin(dir.z) / deg, std::atan2(dir.y, dir.x) / deg, r / 1000, 100 * wet / all, 100 * run / all, 100 * wood / all, 100 * own / all);
}
