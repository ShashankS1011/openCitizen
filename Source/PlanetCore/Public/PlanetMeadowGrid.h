// Camera-local ring of grass residency addresses on each cube face.
// One linear byte per finest live cell. Never move instances for the transition.
#pragma once

#include "PlanetCubeSphere.h"
#include "PlanetQuadtree.h"
#include <cmath>
#include <cstdint>

namespace planet::meadow {

inline constexpr int width = 128;
inline constexpr int faceRows = width + 2;
inline constexpr int height = kFaceCount * faceRows;
inline constexpr int count = width * height;

struct Grid {
    float x, y, span;
};

// The MID packs the face in the integer part of y / width, WITHOUT gutters.
// Add the gutters only after wrapping the sample's cell within its own face.
// Finer terrain tiles may occupy a fraction of one live cell. Reduce modulo
// in double before narrowing so subcell offsets survive a long trip.
inline Grid address(const NodeId& tile, int liveLevel) {
    if (tile.face >= kFaceCount || tile.level > kMaxQuadtreeLevel ||
        liveLevel < 0 || liveLevel > kMaxQuadtreeLevel) return {};
    const double span = std::ldexp(1., liveLevel - int(tile.level));
    return {float(std::fmod(tile.x * span, double(width))),
            float(int(tile.face) * width + std::fmod(tile.y * span, double(width))),
            float(span)};
}

// tier 0 = near, 1 = middle, 2 = far. The three contributions have unique
// subset sums. Idempotence matters when two batches finish on the same tick.
inline void set(uint8_t* pixels, const NodeId& cell, int liveLevel, int tier, bool active) {
    if (!pixels || cell.face >= kFaceCount || liveLevel < cell.level ||
        liveLevel > kMaxQuadtreeLevel || tier < 0 || tier >= 3) return;
    constexpr int weights[] = {143, 74, 38};
    static_assert(weights[0] > weights[1] + weights[2] && weights[1] > weights[2] &&
                  weights[0] + weights[1] + weights[2] == 255);
    const int size = 1 << (liveLevel - cell.level);
    const int span = size < width ? size : width;
    const int x0 = int((cell.x * uint32_t(size)) % width);
    const int y0 = int((cell.y * uint32_t(size)) % width);
    const int top = int(cell.face) * faceRows;
    for (int j = 0; j < span; ++j) {
        const int y = (y0 + j) % width;
        for (int i = 0; i < span; ++i) {
            const int x = (x0 + i) % width;
            const int index = (top + 1 + y) * width + x;
            const int prev = pixels[index];
            int remaining = prev;
            for (int k = 0; k < tier; ++k) {
                if (remaining >= weights[k]) remaining -= weights[k];
            }
            const bool present = remaining >= weights[tier];
            const int value = prev + (int(active) - int(present)) * weights[tier];
            pixels[index] = uint8_t(value);
            // Horizontal wrap uses the texture sampler. Duplicate vertical
            // neighbours so bilinear filtering cannot read the next face.
            if (y == 0) pixels[index + width * width] = uint8_t(value);
            if (y == width - 1) pixels[index - width * width] = uint8_t(value);
        }
    }
}

inline void stamp(uint8_t* pixels, const NodeId& cell, int liveLevel, int tier) {
    set(pixels, cell, liveLevel, tier, true);
}

} // namespace planet::meadow
