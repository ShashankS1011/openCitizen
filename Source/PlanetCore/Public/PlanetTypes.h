// Plain C++ maths types for the planet core.
//
// Everything in PlanetCore is engine-independent: no Unreal types, no exceptions, no RTTI.
// It builds standalone (see the Makefile) and as an Unreal module, where thin adapters convert
// to and from FVector. Coordinates are right-handed and in metres; the Unreal adapter is
// responsible for the handedness and unit conversion.
#pragma once

#include <cmath>
#include <cstdint>

#if defined(PLANETCORE_API)
#define PLANET_API PLANETCORE_API
#else
#define PLANET_API
#endif

namespace planet {

constexpr double kPi = 3.14159265358979323846;

struct Vec3d {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;

    constexpr Vec3d() = default;
    constexpr Vec3d(double inX, double inY, double inZ) : x(inX), y(inY), z(inZ) {}
};

struct Vec3f {
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
};

constexpr Vec3d operator+(const Vec3d& a, const Vec3d& b) { return Vec3d(a.x + b.x, a.y + b.y, a.z + b.z); }
constexpr Vec3d operator-(const Vec3d& a, const Vec3d& b) { return Vec3d(a.x - b.x, a.y - b.y, a.z - b.z); }
constexpr Vec3d operator-(const Vec3d& a) { return Vec3d(-a.x, -a.y, -a.z); }
constexpr Vec3d operator*(const Vec3d& a, double s) { return Vec3d(a.x * s, a.y * s, a.z * s); }
constexpr Vec3d operator*(double s, const Vec3d& a) { return Vec3d(a.x * s, a.y * s, a.z * s); }

constexpr double dot(const Vec3d& a, const Vec3d& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
constexpr Vec3d cross(const Vec3d& a, const Vec3d& b) {
    return Vec3d(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
}

inline double length(const Vec3d& a) { return std::sqrt(dot(a, a)); }

// Returns +Z for a zero vector so callers never see NaN.
inline Vec3d normalized(const Vec3d& a) {
    const double len = length(a);
    return len > 0.0 ? a * (1.0 / len) : Vec3d(0.0, 0.0, 1.0);
}

inline Vec3f toFloat(const Vec3d& a) {
    Vec3f r;
    r.x = static_cast<float>(a.x);
    r.y = static_cast<float>(a.y);
    r.z = static_cast<float>(a.z);
    return r;
}

inline Vec3d toDouble(const Vec3f& a) {
    return Vec3d(static_cast<double>(a.x), static_cast<double>(a.y), static_cast<double>(a.z));
}

constexpr double clampd(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
constexpr double saturate(double v) { return clampd(v, 0.0, 1.0); }
constexpr double lerpd(double a, double b, double t) { return a + (b - a) * t; }

// Hermite ramp from 0 at edge0 to 1 at edge1.
constexpr double smoothstep(double edge0, double edge1, double v) {
    const double t = saturate((v - edge0) / (edge1 - edge0));
    return t * t * (3.0 - 2.0 * t);
}

} // namespace planet
