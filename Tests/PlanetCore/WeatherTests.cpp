#include "PlanetWeather.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

#include <algorithm>

using namespace planet;

TEST(weather_tiles_continuously_across_all_volume_faces) {
    for (WeatherVolume kind : {WeatherVolume::Pressure, WeatherVolume::Billow, WeatherVolume::Erosion}) {
        for (int i = 0; i < 128; ++i) {
            const Vec3d p(.0001 + i*.0937, i*.132697 - 5., .311*i);
            const auto a = weatherVoxel(kind, p);
            const auto b = weatherVoxel(kind, p + Vec3d(-17., 2., 7.));
            CHECK(std::abs(a.r-b.r) < 1.e-10);
            CHECK(std::abs(a.g-b.g) < 1.e-10);
            CHECK(std::abs(a.b-b.b) < 1.e-10);
            CHECK(std::abs(a.a-b.a) < 1.e-10);
            for (double channel : {a.r,a.g,a.b,a.a}) CHECK(channel >= 0. && channel <= 1.);
        }
        for (int i = 0; i < 128; ++i) {
            const Vec3d p(0., i*.132697, .311*i);
            const auto a = weatherVoxel(kind, p - Vec3d(.0000001, 0., 0.));
            const auto b = weatherVoxel(kind, p + Vec3d(.0000001, 0., 0.));
            CHECK(std::abs(a.r-b.r) < .00004);
            CHECK(std::abs(a.g-b.g) < .00004);
            CHECK(std::abs(a.b-b.b) < .00004);
            CHECK(std::abs(a.a-b.a) < .00004);
        }
    }
}

TEST(circulation_has_dry_breaks_and_wet_cells) {
    WeatherClimate earth;
    earth.seed = 718923;
    WeatherClimate dry = earth;
    dry.coverage = .18;
    int storms = 0, holes = 0;
    double coverage = 0., arid = 0.;
    for (int i = 0; i < 2600; ++i) {
        const double z = 1.-(2.*i+1.) / 2600.;
        const double d = std::sqrt(1. - z*z);
        const Vec3d v(std::cos(i*2.399963)*d, std::sin(i*2.399963)*d, z);
        const Vec3d p = v * earth.radiusM;
        const auto weather = weatherAt(earth, p, 223.5);
        const auto desert = weatherAt(dry, p, 223.5);
        CHECK(std::abs(dot(v, weather.windMps)) < 1.e-10);
        CHECK(weather.turbulence >= 0. && weather.turbulence <= 1.);
        CHECK(weather.shower <= 1. && weather.shower >= 0.);
        CHECK(weather.cloud >= desert.cloud);
        CHECK(length(weather.windMps) <= 24.);
        CHECK(length(weather.windMps - weatherAt(earth,p,.01+223.5).windMps) < .31);
        if (weather.shower > .68) ++storms;
        if (weather.cloud < .05) ++holes;
        arid += desert.cloud;
        coverage += weather.cloud;
    }
    CHECK(storms > 30);
    CHECK(holes > 135);
    CHECK(arid < 465.);
    CHECK(coverage > 970. && coverage < 1600.);
}

TEST(weather_has_no_longitude_seam_and_ends_in_vacuum) {
    WeatherClimate c;
    for (double z : {-1., 0., 1.}) {
        const auto west = weatherAt(c, normalized({-.01, -.000000001, z})*c.radiusM, 827.);
        const auto east = weatherAt(c, normalized({-.01,  .000000001, z})*c.radiusM, 827.);
        CHECK(std::abs(west.cloud-east.cloud) < .0001);
        CHECK(length(west.windMps - east.windMps) < .02);
        const auto pole = weatherAt(c,{0.,0.,z*c.radiusM},2.e8);
        CHECK(length(pole.windMps) == 0.);
    }
    CHECK(length(weatherAt(c, {c.radiusM+c.atmosphereTopM,0.,0.}, 94.).windMps) == 0.);
    c.density = 0.;
    const auto bare = weatherAt(c, {c.radiusM,0.,0.}, 94.);
    CHECK(length(bare.windMps) == 0.);
    CHECK(bare.cloud == 0.);
    CHECK(bare.shower == 0.);
    CHECK(bare.turbulence == 0.);
}

TEST(precipitation_follows_temperature_and_the_cloud_column) {
    WeatherClimate c;
    CHECK(snowFraction(-10.) == 1.);
    CHECK(snowFraction(11.) == 0.);
    CHECK(std::abs(snowFraction(1.) - .5) < .0001);
    CHECK(snowFraction(-20., WeatherPattern::Rain) == 0.);
    CHECK(snowFraction(11., WeatherPattern::Snow) == 1.);
    for (double t = -3.; t < 5.; t += .01) CHECK(snowFraction(t) >= snowFraction(t+.01));
    c.pattern = WeatherPattern::Rain;
    const auto air = [&](double h) { return weatherAt(c, {0., c.radiusM + h, 0.}, 22.); };
    CHECK(air(0.).shower > .9);
    CHECK(air(c.cloudFloorM).shower > .9);
    CHECK(air(c.cloudFloorM + 950.).shower < .9);
    CHECK(air(c.cloudFloorM + 4200.).shower == 0.);
    CHECK(length(air(c.cloudFloorM + 4200.).windMps) > 0.);
    CHECK(air(82000.).shower == 0.);
    c.pattern = WeatherPattern::Clear;
    CHECK(air(0.).shower == 0.);
    CHECK(air(0.).cloud == 0.);
    c.pattern = WeatherPattern::Snow;
    c.waterCycle = false;
    CHECK(air(0.).shower == 0.);
    CHECK(length(air(0.).windMps) > 0.);
    c.waterCycle = true;
    c.coverage = 0.;
    CHECK(air(0.).shower == 0.);
    c.coverage = 1.;
    c.density = 0.;
    CHECK(air(0.).shower == 0.);
}

TEST(arden_maritime_low_follows_the_wind_without_a_pole_or_time_seam) {
    WeatherClimate c;
    c.lowCentre = kArdenLow;
    c.radiusM = 640000.;
    c.seed = 42u;
    const double wrap = c.radiusM * kPi / c.speedMps;
    for (double t : {0., 5610., wrap, wrap + .01, 83623.}) {
        const auto frame = weatherFrame(c, t);
        const double a = std::cos(frame.turn), b = std::sin(frame.turn);
        const Vec3d eye(a*kArdenLow.x-b*kArdenLow.y, b*kArdenLow.x+a*kArdenLow.y, kArdenLow.z);
        const auto centre = weatherAt(c,eye*c.radiusM,t);
        CHECK(centre.shower < .005 && centre.cloud < .01);
        CHECK(length(centre.windMps) < 12.);
        const auto east = normalized(cross(Vec3d(0.,0.,1.),eye));
        const auto north = cross(eye,east);
        double rain = 0.;
        for (int i = 0; i < 24; ++i) {
            const double angle = 2.*kPi*i/24.;
            const Vec3d up = normalized(eye+(east*std::cos(angle)+north*std::sin(angle))*(19000./c.radiusM));
            const auto air = weatherAt(c, up*c.radiusM, t);
            const auto after = weatherAt(c, up*c.radiusM, t+.01);
            CHECK(std::abs(dot(air.windMps, up)) < 1.e-9);
            CHECK(dot(air.windMps, normalized(cross(eye,up))) > 16.);
            CHECK(air.cloud > .72);
            CHECK(length(after.windMps-air.windMps) < .4);
            rain += air.shower;
        }
        CHECK(rain > 16.);
    }
    c.pattern = WeatherPattern::Clear;
    CHECK(weatherAt(c, normalized(c.lowCentre+Vec3d(0.,0.,.03))*c.radiusM,0.).cloud == 0.);
}

TEST(arden_storm_exercise_changes_the_valley_but_preserves_orbital_weather) {
    WeatherClimate c;
    c.seed = 42u;
    c.radiusM = 640000.;
    c.lowCentre = kArdenLow;
    c.showerCentre = kArdenValley;
    for (WeatherPattern pattern : {WeatherPattern::Rain, WeatherPattern::Snow}) {
        WeatherClimate forced = c;
        forced.pattern = pattern;
        for (double t : {0., 2400., 15134.}) {
            const auto valley = weatherAt(forced, c.showerCentre*c.radiusM, t);
            CHECK(valley.cloud == 1.);
            CHECK(std::abs(valley.shower - .93) < 1.e-10);
            for (auto up : {kArdenLow, kArdenValley * -1., Vec3d(0.,0.,1.)}) {
                const auto expected = weatherAt(c, up*c.radiusM, t);
                const auto actual = weatherAt(forced, up*c.radiusM, t);
                CHECK(length(actual.windMps-expected.windMps) < 1.e-9);
                CHECK(actual.shower == expected.shower && actual.cloud == expected.cloud);
            }
        }
    }
}


TEST(maritime_low_has_distinct_rainbands_and_dry_slots_across_the_clock_wrap) {
    WeatherClimate c;
    c.radiusM = 640000.;
    c.seed = 42u;
    const double wrap = c.radiusM * kPi / c.speedMps;
    for (const auto& pole : {kArdenLow, Vec3d(0.,0.,1.), Vec3d(0.,0.,-1.)}) {
        c.lowCentre = pole;
        const Vec3d centre(-pole.x, -pole.y, pole.z);
        const Vec3d east = normalized(cross(Vec3d(1.,0.,0.), centre));
        const Vec3d north = cross(centre,east);
        int wet = 0, dry = 0;
        double difference = 0.;
        for (int i = 0; i < 360; ++i) {
            const double rad = 2.*kPi*i/360.;
            const auto offset = (east*std::cos(rad)+north*std::sin(rad))*(72000./c.radiusM);
            const auto pos = normalized(centre + offset)*c.radiusM;
            const auto before = weatherAt(c, pos, wrap-.001);
            const auto after = weatherAt(c, pos, wrap+.001);
            const auto opposite = weatherAt(c, normalized(centre-offset)*c.radiusM, wrap-.001);
            CHECK(std::abs(before.cloud-after.cloud) < .01);
            CHECK(std::abs(before.shower-after.shower) < .01);
            CHECK(length(before.windMps-after.windMps) < .1);
            if (before.shower > .65) { ++wet; }
            if (before.shower < .1) { ++dry; }
            difference += std::abs(opposite.cloud-before.cloud);
        }
        CHECK(wet > 10 && dry > 35);
        CHECK(difference / 360. > .10);
    }
}
