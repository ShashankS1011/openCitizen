#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"
#include "TestHarness.h"

using namespace planet;

TEST(cube_face_centres_are_the_face_normals) {
    for (int face = 0; face < kFaceCount; ++face) {
        Vec3d n, u, v;
        faceAxes(face, n, u, v);
        const Vec3d centre = faceUvToDirection(face, 0.0, 0.0);
        CHECK_NEAR(length(centre - n), 0.0, 1e-15);
        // U x V = N keeps counter-clockwise triangles facing outward.
        CHECK_NEAR(length(cross(u, v) - n), 0.0, 1e-15);
    }
}

TEST(cube_direction_round_trips_through_face_uv) {
    TestRandom rng(11);
    for (int i = 0; i < 20000; ++i) {
        const Vec3d dir = rng.direction();
        const FaceUv fuv = directionToFaceUv(dir);
        CHECK(fuv.face >= 0 && fuv.face < kFaceCount);
        CHECK(std::fabs(fuv.u) <= 1.0 + 1e-12);
        CHECK(std::fabs(fuv.v) <= 1.0 + 1e-12);
        const Vec3d back = faceUvToDirection(fuv.face, fuv.u, fuv.v);
        CHECK_NEAR(length(back - dir), 0.0, 1e-12);
    }
}

TEST(cube_mapping_points_outward_everywhere) {
    TestRandom rng(12);
    for (int i = 0; i < 2000; ++i) {
        const int face = static_cast<int>(rng.unit() * 6.0) % kFaceCount;
        const double u = rng.range(-0.99, 0.99);
        const double v = rng.range(-0.99, 0.99);
        const double h = 1e-5;
        const Vec3d p = faceUvToDirection(face, u, v);
        const Vec3d du = faceUvToDirection(face, u + h, v) - p;
        const Vec3d dv = faceUvToDirection(face, u, v + h) - p;
        CHECK(dot(cross(du, dv), p) > 0.0);
    }
}

TEST(cube_shared_edges_match_exactly) {
    // The +X face's u = 1 edge is the +Y face's v = 1 edge, parameter for parameter.
    for (int i = 0; i <= 64; ++i) {
        const double t = -1.0 + 2.0 * static_cast<double>(i) / 64.0;
        const Vec3d a = faceUvToDirection(0, 1.0, t);
        const Vec3d b = faceUvToDirection(2, t, 1.0);
        CHECK(a.x == b.x && a.y == b.y && a.z == b.z);
    }
}

TEST(noise_is_deterministic_and_seeded) {
    const Vec3d p(12.345, -6.789, 101.5);
    CHECK(gradientNoise3(p, 7) == gradientNoise3(p, 7));
    CHECK(gradientNoise3(p, 7) != gradientNoise3(p, 8));
}

TEST(noise_stays_in_range_and_is_centred) {
    TestRandom rng(13);
    double sum = 0.0;
    double lo = 0.0;
    double hi = 0.0;
    const int count = 200000;
    for (int i = 0; i < count; ++i) {
        const Vec3d p(rng.range(-500.0, 500.0), rng.range(-500.0, 500.0), rng.range(-500.0, 500.0));
        const double n = gradientNoise3(p, 3);
        sum += n;
        lo = n < lo ? n : lo;
        hi = n > hi ? n : hi;
    }
    CHECK(lo >= -1.2 && hi <= 1.2);
    CHECK(lo < -0.5 && hi > 0.5); // actually uses its range
    CHECK(std::fabs(sum / count) < 0.02);
}

TEST(noise_is_continuous_and_zero_on_the_lattice) {
    TestRandom rng(14);
    for (int i = 0; i < 2000; ++i) {
        const Vec3d p(rng.range(-50.0, 50.0), rng.range(-50.0, 50.0), rng.range(-50.0, 50.0));
        const Vec3d q = p + Vec3d(1e-6, -1e-6, 1e-6);
        CHECK(std::fabs(gradientNoise3(p, 5) - gradientNoise3(q, 5)) < 1e-4);
    }
    CHECK_NEAR(gradientNoise3(Vec3d(3.0, -7.0, 12.0), 5), 0.0, 1e-12);
}

TEST(noise_works_at_planet_scale_coordinates) {
    // An Earth-sized planet sampled at metre wavelengths puts coordinates in the millions.
    TestRandom rng(15);
    double lo = 0.0;
    double hi = 0.0;
    for (int i = 0; i < 20000; ++i) {
        const Vec3d p(6.0e6 + rng.range(0.0, 100.0), -4.0e6 + rng.range(0.0, 100.0), rng.range(0.0, 100.0));
        const double n = gradientNoise3(p, 9);
        lo = n < lo ? n : lo;
        hi = n > hi ? n : hi;
    }
    CHECK(lo < -0.5 && hi > 0.5);
    CHECK(lo >= -1.2 && hi <= 1.2);
}
