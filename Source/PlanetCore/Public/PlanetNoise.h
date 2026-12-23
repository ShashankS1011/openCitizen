// Seeded gradient noise. Deterministic across platforms: integer hashing only, no tables,
// no reliance on fast-math.
#pragma once

#include "PlanetTypes.h"

namespace planet {

// 3D gradient (Perlin-style) noise, roughly in [-1, 1]. The lattice is hashed with 64-bit
// integers, so it does not repeat and stays well-behaved at coordinates in the millions.
PLANET_API double gradientNoise3(const Vec3d& p, uint32_t seed);

// Stateless 64-bit mixer, used wherever the core needs repeatable pseudo-random numbers.
inline uint64_t mix64(uint64_t value) {
    uint64_t z = value + 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

// Maps the top 53 bits of a hash to [0, 1).
inline double hashToUnit(uint64_t h) {
    return static_cast<double>(h >> 11) * (1.0 / 9007199254740992.0);
}

} // namespace planet
