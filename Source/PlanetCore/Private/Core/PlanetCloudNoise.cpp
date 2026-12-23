#include "PlanetCloudNoise.h"

#include <algorithm>

namespace planet {
namespace {

inline uint32_t stirBits(uint32_t v) {
    v ^= v >> 16;
    v *= 0x7feb352du;
    v ^= v >> 15;
    v *= 0x846ca68bu;
    return v ^ (v >> 16);
}
inline uint32_t keyOf(int x, int y, int z, uint32_t seed) {
    return stirBits(static_cast<uint32_t>(x) + stirBits(static_cast<uint32_t>(y) + stirBits(static_cast<uint32_t>(z) + seed * 0x9e3779b1u)));
}
inline float part(uint32_t bits) { return static_cast<float>(bits >> 8) * (1.f / 16777216.f); }
inline int wrapped(int v, int n) { return ((v % n) + n) % n; }
inline float clip(float v) { return std::max(0.f, std::min(1.f, v)); }
inline float blend(float a, float b, float t) { return a + (b - a) * t; }
inline float stretch(float v, float a, float b) { return clip((v - a) / (b - a)); }

float tiledGradient(float x, float y, float z, int n, uint32_t seed) {
    x *= static_cast<float>(n); y *= static_cast<float>(n); z *= static_cast<float>(n);
    const float fx = std::floor(x), fy = std::floor(y), fz = std::floor(z);
    const int ix = static_cast<int>(fx), iy = static_cast<int>(fy), iz = static_cast<int>(fz);
    x -= fx; y -= fy; z -= fz;
    const auto fade = [](float t) { return t * t * t * (t * (t * 6.f - 15.f) + 10.f); };
    const float u = fade(x), v = fade(y), w = fade(z);
    float corner[8];
    for (int c = 0; c < 8; ++c) {
        const int i = c & 1, j = (c >> 1) & 1, k = c >> 2;
        const uint32_t h = keyOf(wrapped(ix + i, n), wrapped(iy + j, n), wrapped(iz + k, n), seed);
        const float a = x - static_cast<float>(i), b = y - static_cast<float>(j), d = z - static_cast<float>(k);
        const float p = (h & 8u) ? b : a, q = (h & 4u) ? d : ((h & 8u) ? a : b);
        corner[c] = ((h & 1u) ? -p : p) + ((h & 2u) ? -q : q);
    }
    const float lo = blend(blend(corner[0], corner[1], u), blend(corner[2], corner[3], u), v);
    const float hi = blend(blend(corner[4], corner[5], u), blend(corner[6], corner[7], u), v);
    return blend(lo, hi, w);
}

// Round lobes: one in the middle of each cell, falling to nought where cells meet.
float tiledLobes(float x, float y, float z, int n, uint32_t seed) {
    x *= static_cast<float>(n); y *= static_cast<float>(n); z *= static_cast<float>(n);
    const float fx = std::floor(x), fy = std::floor(y), fz = std::floor(z);
    const int ix = static_cast<int>(fx), iy = static_cast<int>(fy), iz = static_cast<int>(fz);
    x -= fx; y -= fy; z -= fz;
    float best = 9.f;
    for (int k = -1; k <= 1; ++k) {
        for (int j = -1; j <= 1; ++j) {
            for (int i = -1; i <= 1; ++i) {
                const uint32_t h = keyOf(wrapped(ix + i, n), wrapped(iy + j, n), wrapped(iz + k, n), seed);
                const float a = static_cast<float>(i) + part(h) - x, b = static_cast<float>(j) + part(stirBits(h ^ 0x9e1u)) - y,
                            c = static_cast<float>(k) + part(stirBits(h ^ 0x3c5u)) - z;
                best = std::min(best, a * a + b * b + c * c);
            }
        }
    }
    return clip(1.f - std::sqrt(best));
}

float lobes(float x, float y, float z, int n, uint32_t seed) {
    return .625f * tiledLobes(x, y, z, n, seed) + .25f * tiledLobes(x, y, z, n * 2, seed + 1u) + .125f * tiledLobes(x, y, z, n * 4, seed + 2u);
}

float soft(float x, float y, float z, int n, int octaves, uint32_t seed) {
    float sum = 0.f, amp = 1.f, norm = 0.f;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * tiledGradient(x, y, z, n << i, seed + static_cast<uint32_t>(i));
        norm += amp;
        amp *= .5f;
    }
    return clip(.5f + .62f * sum / norm);
}

// Alligator noise: in every cell a bump of its own height; the largest less the second largest. Round heads that meet in sharp creases.
float tiledAlligator(float x, float y, float z, int n, uint32_t seed) {
    x *= static_cast<float>(n); y *= static_cast<float>(n); z *= static_cast<float>(n);
    const float fx = std::floor(x), fy = std::floor(y), fz = std::floor(z);
    const int ix = static_cast<int>(fx), iy = static_cast<int>(fy), iz = static_cast<int>(fz);
    x -= fx; y -= fy; z -= fz;
    float first = 0.f, second = 0.f;
    for (int k = -1; k <= 1; ++k) {
        for (int j = -1; j <= 1; ++j) {
            for (int i = -1; i <= 1; ++i) {
                const uint32_t h = keyOf(wrapped(ix + i, n), wrapped(iy + j, n), wrapped(iz + k, n), seed);
                const float a = static_cast<float>(i) + part(h) - x, b = static_cast<float>(j) + part(stirBits(h ^ 0x9e1u)) - y,
                            c = static_cast<float>(k) + part(stirBits(h ^ 0x3c5u)) - z;
                const float d = std::sqrt(a * a + b * b + c * c);
                if (d >= 1.f) continue;
                const float t = 1.f - d, v = (.35f + .65f * part(stirBits(h ^ 0x77bu))) * t * t * (3.f - 2.f * t);
                if (v > first) { second = first; first = v; } else if (v > second) second = v;
            }
        }
    }
    return first - second;
}

float alligator(float x, float y, float z, int n, int octaves, uint32_t seed) {
    float sum = 0.f, amp = 1.f, norm = 0.f;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * tiledAlligator(x, y, z, n << i, seed + static_cast<uint32_t>(i));
        norm += amp; amp *= .5f;
    }
    return clip(sum / norm * 1.9f);
}

// The same, inverted and drawn out along a curl field: threads and hooks.
float curly(float x, float y, float z, int n, int octaves, float reach, uint32_t seed) {
    const float e = 1.f / 64.f; const int c = n / 2 > 2 ? n / 2 : 2;
    const auto at = [&](float px, float py, float pz, uint32_t k) { return tiledGradient(px, py, pz, c, seed + 40u + k); };
    const float dx = (at(x, y + e, z, 2) - at(x, y - e, z, 2)) - (at(x, y, z + e, 1) - at(x, y, z - e, 1));
    const float dy = (at(x, y, z + e, 0) - at(x, y, z - e, 0)) - (at(x + e, y, z, 2) - at(x - e, y, z, 2));
    const float dz = (at(x + e, y, z, 1) - at(x - e, y, z, 1)) - (at(x, y + e, z, 0) - at(x, y - e, z, 0));
    const float k = reach / (2.f * e * static_cast<float>(c * c));
    return 1.f - alligator(x + dx * k, y + dy * k, z + dz * k, n, octaves, seed);
}

} // namespace

int cloudNoiseSize(CloudNoise kind) { return kind == CloudNoise::Detail ? kCloudDetailSize : kCloudShapeSize; }

void cloudNoiseSlice(CloudNoise kind, int slice, uint8_t* rgba) {
    const int n = cloudNoiseSize(kind);
    const float step = 1.f / static_cast<float>(n);
    const float z = (static_cast<float>(slice) + .5f) * step;
    const auto byte = [](float v) { return static_cast<uint8_t>(clip(v) * 255.f + .5f); };
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < n; ++i, rgba += 4) {
            const float x = (static_cast<float>(i) + .5f) * step, y = (static_cast<float>(j) + .5f) * step;
            if (kind == CloudNoise::Shape) {
                const float big = lobes(x, y, z, 4, 11u);
                const float air = soft(x, y, z, 4, 4, 21u);
                // Soft noise heaped up into lobes: connected masses with round tops.
                const float heap = stretch(air + .46f * (big - .5f) * 1.6f, .10f, .92f);
                rgba[0] = byte(heap);
                rgba[1] = byte(stretch(lobes(x, y, z, 8, 31u), .10f, .82f));
                rgba[2] = byte(soft(x, y, z, 3, 3, 41u));
                rgba[3] = byte(stretch(lobes(x, y, z, 16, 51u), .10f, .82f));
            } else if (kind == CloudNoise::Heads) {
                rgba[0] = byte(curly(x, y, z, 4, 3, .10f, 61u));
                rgba[1] = byte(curly(x, y, z, 9, 3, .10f, 71u));
                rgba[2] = byte(alligator(x, y, z, 4, 3, 81u));
                rgba[3] = byte(alligator(x, y, z, 9, 3, 91u));
            } else {
                const float wx = .09f * tiledGradient(x, y, z, 4, 61u), wy = .09f * tiledGradient(x, y, z, 4, 62u), wz = .09f * tiledGradient(x, y, z, 4, 63u);
                const float torn = 1.f - std::fabs(2.f * soft(x + wx, y + wy, z + wz, 5, 3, 71u) - 1.f) * 1.9f;
                rgba[0] = byte(stretch(lobes(x, y, z, 5, 81u), .10f, .82f));
                rgba[1] = byte(torn);
                rgba[2] = byte(stretch(lobes(x, y, z, 10, 91u), .10f, .82f));
                rgba[3] = byte(soft(x, y, z, 6, 3, 95u));
            }
        }
    }
}

} // namespace planet
