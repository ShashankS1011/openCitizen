#include "PlanetStorm.h"
#include "PlanetCloudMap.h"
#include "PlanetCloudNoise.h"
#include "PlanetWeather.h"
#include "TestHarness.h"

#include <algorithm>
#include <cstdlib>

using namespace planet;

namespace {
std::vector<uint8_t> bakeMap(const CloudClimate& climate, int side) {
    CloudMap map(climate);
    map.prepare(0, 1);
    std::vector<uint8_t> out(static_cast<size_t>(24 * side * side));
    for (int y = 0; y < 6 * side; ++y) { map.row(y / side, y % side, side, &out[static_cast<size_t>(4 * side * y)]); }
    return out;
}
} // namespace

TEST(cloud_map_faces_follow_the_cube_layout_of_the_renderer) {
    for (int face = 0; face < 6; ++face) {
        for (double s = -.9; s < 1.; s += .3) {
            for (double t = -.9; t < 1.; t += .3) {
                double u = 9., v = 9.;
                CHECK(CloudMap::cubeFace(CloudMap::cubeDirection(face, s, t), u, v) == face);
                CHECK(std::abs(u - s) < 1.e-9 && std::abs(v - t) < 1.e-9);
            }
        }
    }
}

TEST(cloud_map_has_clear_air_storms_and_no_seams) {
    CloudClimate arden;
    arden.seed = 7;
    arden.hurricane = kArdenLow;
    constexpr int side = 96;
    const CloudField field(side, bakeMap(arden, side));
    double cover = 0., clear = 0., rain = 0.;
    constexpr int n = 4000;
    for (int i = 0; i < n; ++i) {
        const double z = 1. - 2. * (i + .5) / n, a = i * 2.399963229728653, r = std::sqrt(1. - z * z);
        const CloudTexel c = field.sample(Vec3d(r * std::cos(a), r * std::sin(a), z));
        cover += c.cover / n;
        clear += (c.cover < .1f ? 1. : 0.) / n;
        rain += (c.rain > .3f ? 1. : 0.) / n;
    }
    CHECK(cover > .15 && cover < .55);
    CHECK(clear > .12);
    CHECK(rain > .004 && rain < .15);
    // The map itself runs on across an edge of the cube.
    const CloudMap map(arden);
    for (double t = -.95; t < 1.; t += .1) {
        const CloudTexel a = map.at(normalized(Vec3d(1., t, .9999999))), b = map.at(normalized(Vec3d(.9999999, t, 1.)));
        CHECK(std::abs(a.cover - b.cover) < .01f && std::abs(a.rain - b.rain) < .01f);
    }
    // The eye of the great storm is calm, its wall is not.
    CHECK(map.at(kArdenLow).cover < .05f);
}

TEST(rain_falls_where_the_map_has_a_storm) {
    CloudClimate arden;
    arden.seed = 7;
    constexpr int side = 96;
    const CloudField field(side, bakeMap(arden, side));
    WeatherClimate air;
    air.radiusM = 640000.;
    air.field = &field;
    int wet = 0, wrong = 0;
    for (int i = 0; i < 3000; ++i) {
        const double z = 1. - 2. * (i + .5) / 3000, a = i * 2.399963229728653, r = std::sqrt(1. - z * z);
        const Vec3d up(r * std::cos(a), r * std::sin(a), z);
        const CloudTexel c = field.sample(up);
        const Weather w = weatherAt(air, up * (air.radiusM + 20.), 0.);
        if (w.shower > .3) { ++wet; wrong += c.rain < .1f || c.cover < .2f ? 1 : 0; }
        if (c.rain > .65f) { wrong += w.shower < .6 ? 1 : 0; }
    }
    CHECK(wet > 5);
    CHECK(wrong == 0);
    air.pattern = WeatherPattern::Clear;
    CHECK(weatherAt(air, Vec3d(0., 0., 640020.), 0.).shower == 0.);
}

TEST(great_storm_rains_behind_its_front_and_clears_the_air_round_it) {
    CloudClimate arden;
    arden.seed = 3; arden.radiusM = 640000.;
    const CloudField field(128, bakeMap(arden, 128));
    const auto storms = greatStorms(field, 640000., kArdenLow);
    CHECK(storms.size() > 6);
    for (size_t i = 1; i < storms.size(); ++i) { CHECK(length(storms[i] - storms[0]) * 640000. > 230000.); }
    WeatherClimate air;
    air.radiusM = 640000.; air.field = &field; air.outflow = true; air.greatStorm = storms[0];
    const Vec3d lee = normalized(cross(Vec3d(0., 0., 1.), storms[0]));
    auto at = [&](double km) { return weatherAt(air, normalized(storms[0] + lee * (km / 640.)) * 640020., 0.); };
    CHECK(at(0.).shower > .8);
    CHECK(at(9.5).shower < .5); // under the shelf cloud: wind, but no rain yet
    CHECK(at(26.).shower < .1);
    CHECK(length(at(11.).windMps) > length(at(60.).windMps) + 4.);
    auto rising = [&](double km, double up) { const Vec3d d = normalized(storms[0] + lee * (km / 640.)); return dot(weatherAt(air, d * (640000. + up), 0.).windMps, d); };
    CHECK(rising(6.5, 5500.) > 3.);          // up through the tower
    CHECK(rising(-1., 900.) < -3.);          // down with the rain
    CHECK(std::abs(rising(-1., 20.)) < .1);  // but not into the ground
    CHECK(std::abs(rising(60., 5500.)) < .1);
}

TEST(storm_wind_blows_out_ahead_of_the_rain) {
    // Rain to the east only: the wind comes from there, and is strongest while it is still dry here.
    const double east[6] = {1., .6, 0., 0., 0., .6};
    const Vec3d before = storm::outflow(0., east), under = storm::outflow(1., east);
    CHECK(before.x < -8. && std::abs(before.y) < .01);
    CHECK(std::abs(under.x) < std::abs(before.x) * .5);
    const double none[6] = {};
    CHECK(length(storm::outflow(0., none)) == 0.);
}

TEST(thunder_follows_the_flash_and_dulls_with_distance) {
    const auto bolt = storm::stroke(7, 1700.);
    double foot = 1.e9;
    for (const storm::Piece& p : bolt) { foot = std::min(foot, length(p.b)); }
    CHECK(bolt.size() > 200 && foot < 1.e-6);
    const auto near = storm::thunder(bolt, Vec3d(200., 0., 0.), 24000, 3), far = storm::thunder(bolt, Vec3d(9000., 0., 0.), 24000, 3);
    CHECK(near.delay < .7 && far.delay > 8. && far.delay < 27.);
    CHECK(near.loudness > 2. * far.loudness && far.loudness > .02);
    auto edge = [](const std::vector<float>& s) {
        double change = 0., all = 0.;
        for (size_t i = 1; i < s.size(); ++i) { change += (s[i] - s[i-1]) * (s[i] - s[i-1]); all += s[i] * s[i]; }
        return change / all;
    };
    CHECK(edge(near.sound) > 4. * edge(far.sound));
    CHECK(storm::thunder(bolt, Vec3d(40000., 0., 0.), 24000, 3).sound.empty());
}

TEST(land_keeps_water_and_dust_after_the_weather) {
    storm::Land land;
    Weather rain, dry, dust;
    rain.shower = .9; dry.windMps = Vec3d(5., 0., 0.); dust.dust = 1.;
    for (int i = 0; i < 600; ++i) { land.advance(rain, .5, 1., false); }
    CHECK(land.puddle > .95);
    for (int i = 0; i < 300; ++i) { land.advance(dry, .5, 1., false); }
    CHECK(land.puddle > .6);
    for (int i = 0; i < 7200; ++i) { land.advance(dry, .5, 1., false); }
    CHECK(land.puddle == 0.);
    for (int i = 0; i < 300; ++i) { land.advance(dust, .5, 1., false); }
    CHECK(land.dust > .95);
    for (int i = 0; i < 120; ++i) { land.advance(rain, .5, 1., false); }
    CHECK(land.dust == 0.);
}

TEST(cloud_noise_tiles) {
    std::vector<uint8_t> first(4 * kCloudDetailSize * kCloudDetailSize), last(first.size());
    cloudNoiseSlice(CloudNoise::Detail, 0, first.data());
    cloudNoiseSlice(CloudNoise::Detail, kCloudDetailSize - 1, last.data());
    double across = 0.;
    for (size_t i = 0; i < first.size(); ++i) { across += std::abs(first[i] - last[i]); }
    CHECK(across / static_cast<double>(first.size()) < 22.);
}

TEST(storms_have_room_in_the_weather_map) {
    constexpr int size = 1024;
    std::vector<uint8_t> map(24ull * size * size, 60);
    auto at = [&](int x, int y) { return &map[4ull * (static_cast<size_t>(y) * size + static_cast<size_t>(x))]; };
    for (int y = 0; y < size; ++y) {
        at(300, y)[1] = 255; // a hairline of towers, and a deck with a razor edge
        for (int x = 600; x < size; ++x) { at(x, y)[1] = 220; }
    }
    const Vec3d eye = CloudMap::cubeDirection(3, 0., 0.);
    for (int c = 0; c < 4; ++c) { map[4ull * (3ull * size * size + size / 2 * size + size / 2) + static_cast<size_t>(c)] = 200; }
    easeStorms(map, size, 640000., eye, 143000., 8000., 3500.);
    CHECK(at(300, 500)[1] < 90);
    CHECK(at(300, 500)[0] == 60);
    int steepest = 0;
    for (int x = 560; x < 640; ++x) { steepest = std::max(steepest, std::abs(at(x + 1, 500)[1] - at(x, 500)[1])); }
    CHECK(steepest < 16);
    CHECK(at(900, 500)[1] == 220);
    CHECK(map[4ull * (3ull * size * size + size / 2 * size + size / 2) + 1] == 200);
}
