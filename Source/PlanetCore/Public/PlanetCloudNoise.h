// The two tiling noise volumes the cloud shader carves its shapes from. Made at start-up, not stored.
#pragma once

#include "PlanetTypes.h"

namespace planet {

enum class CloudNoise : uint8_t {
    Shape, // r heaped lobes, g finer lobes, b soft broad variation, a finest lobes
    Detail, // r small lobes, g torn wisps, b fine lobes, a soft
    Heads // r wisps, g finer wisps, b creases between round heads, a finer creases
};

constexpr int kCloudShapeSize = 128;
constexpr int kCloudDetailSize = 64;
PLANET_API int cloudNoiseSize(CloudNoise kind);

// One z slice of a volume, size * size RGBA8 texels. Slices are independent of each other.
PLANET_API void cloudNoiseSlice(CloudNoise kind, int z, uint8_t* rgba);

} // namespace planet
