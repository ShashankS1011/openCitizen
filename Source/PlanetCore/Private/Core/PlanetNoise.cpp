#include "PlanetNoise.h"

namespace planet {

namespace {

uint32_t hashLattice(int64_t x, int64_t y, int64_t z, uint32_t seed) {
    uint64_t h = static_cast<uint64_t>(x) * 0x9E3779B97F4A7C15ull;
    h ^= static_cast<uint64_t>(y) * 0xC2B2AE3D27D4EB4Full;
    h ^= static_cast<uint64_t>(z) * 0x165667B19E3779F9ull;
    h ^= static_cast<uint64_t>(seed) * 0xD6E8FEB86659FD93ull;
    h ^= h >> 32;
    h *= 0xD6E8FEB86659FD93ull;
    h ^= h >> 32;
    h *= 0xD6E8FEB86659FD93ull;
    h ^= h >> 32;
    return static_cast<uint32_t>(h);
}

// The twelve edge directions of a cube (Perlin's "improved noise" gradient set).
double latticeGradient(uint32_t h, double x, double y, double z) {
    // One bit per hash nibble. Preserve the order and signs of the two
    // terms, including the repeated directions in slots 12 through 15.
    // Selects avoid eight unpredictable switch jumps per noise sample.
    const uint32_t bit = 1u << (h & 15u);
    const double a = (bit & 0xaf00u) ? y : x;
    const double b = (bit & 0x500fu) ? y : z;
    return ((bit & 0xeaaau) ? -a : a) + ((bit & 0x8cccu) ? -b : b);
}

double quinticFade(double t) {
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
}

} // namespace

uint64_t mix64(uint64_t value) {
    uint64_t z = value + 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

double gradientNoise3(const Vec3d& p, uint32_t seed) {
    const double fx = std::floor(p.x);
    const double fy = std::floor(p.y);
    const double fz = std::floor(p.z);
    const int64_t ix = static_cast<int64_t>(fx);
    const int64_t iy = static_cast<int64_t>(fy);
    const int64_t iz = static_cast<int64_t>(fz);
    const double x = p.x - fx;
    const double y = p.y - fy;
    const double z = p.z - fz;

    const double u = quinticFade(x);
    const double v = quinticFade(y);
    const double w = quinticFade(z);

    const double n000 = latticeGradient(hashLattice(ix, iy, iz, seed), x, y, z);
    const double n100 = latticeGradient(hashLattice(ix + 1, iy, iz, seed), x - 1.0, y, z);
    const double n010 = latticeGradient(hashLattice(ix, iy + 1, iz, seed), x, y - 1.0, z);
    const double n110 = latticeGradient(hashLattice(ix + 1, iy + 1, iz, seed), x - 1.0, y - 1.0, z);
    const double n001 = latticeGradient(hashLattice(ix, iy, iz + 1, seed), x, y, z - 1.0);
    const double n101 = latticeGradient(hashLattice(ix + 1, iy, iz + 1, seed), x - 1.0, y, z - 1.0);
    const double n011 = latticeGradient(hashLattice(ix, iy + 1, iz + 1, seed), x, y - 1.0, z - 1.0);
    const double n111 = latticeGradient(hashLattice(ix + 1, iy + 1, iz + 1, seed), x - 1.0, y - 1.0, z - 1.0);

    const double nx00 = lerpd(n000, n100, u);
    const double nx10 = lerpd(n010, n110, u);
    const double nx01 = lerpd(n001, n101, u);
    const double nx11 = lerpd(n011, n111, u);
    const double nxy0 = lerpd(nx00, nx10, v);
    const double nxy1 = lerpd(nx01, nx11, v);
    return lerpd(nxy0, nxy1, w);
}

} // namespace planet
