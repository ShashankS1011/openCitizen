#include "PlanetPrecipitation.h"
#include "TestHarness.h"

using namespace planet;
using namespace planet::precipitation;

TEST(rain_moves_with_wind_and_remains_fixed_to_the_world_when_view_moves) {
    const Vec3d delta(.03, .1, -.02), wind(4., -3., 18.);
    int visible = 0;
    int sleet = 0;
    for (uint32_t i=0; i<2800; ++i) {
        Particle a(i), b(i);
        a.advance({}, wind, 74., .02, 0.);
        b.advance(delta, wind, 74., .02, 0.);
        CHECK(a.velocity.z <= -6.1 && a.velocity.z > -10.2);
        CHECK(a.velocity.x > 0. && a.velocity.y < 0.);
        CHECK(std::abs(wrap(a.position.x - b.position.x - delta.x, a.radius)) < 1.e-11);
        CHECK(std::abs(wrap(a.position.y - b.position.y - delta.y, a.radius)) < 1.e-11);
        CHECK(std::abs(wrap(a.position.z - b.position.z - delta.z, a.depth)) < 1.e-11);
        CHECK(a.opacity(0., 0.) == 0.);
        if (a.opacity(.78, .4) > .01) ++visible;
        if (b.snow(.5)) ++sleet;
        b.advance({785., -233., -930.}, wind, 74., .3, 1.);
        CHECK(b.velocity.z < 0. && b.velocity.z > -2.1);
        CHECK(std::abs(b.position.x) <= b.radius);
        CHECK(std::abs(b.position.y) <= b.radius);
        CHECK(std::abs(b.position.z) <= b.depth);
        CHECK(b.opacity(1., 1.) >= 0. && b.opacity(1., 1.) <= 1.);
        b.position = {.4, .3, .1};
        CHECK(b.opacity(1., 1.) == 0.);
    }
    CHECK(visible > 1160 && visible < 2060);
    CHECK(sleet > 1300 && sleet < 1500);
}

TEST(ground_water_response_is_framerate_independent_and_lingers_in_shade) {
    SurfaceWater a, b;
    Weather rain;
    rain.shower = .64;
    for (int i=0; i<600; ++i) a.advance(rain, 1., 1./60., false);
    for (int i=0; i<240; ++i) b.advance(rain, 1., 1./24., false);
    CHECK(std::abs(a.film-b.film) < 1.e-10);
    CHECK(a.film > .65 && a.film < .8 && a.frost == 0.);
    a.advance({}, 0., 34., false);
    b.advance({}, 1., 34., false);
    CHECK(a.film > b.film && b.film > .15);
    rain.snowFraction = 1.;
    b.advance(rain, 1., .01, true);
    CHECK(b.frost > .79 && b.film == 0.);
    a.advance({}, 1., .01, true);
    CHECK(a.film == 0. && a.frost == 0.);
}
