// Prototype for native-lattice ground noise, independent of engine APIs.
// The cache records four scalar hashes in each plane of every requested
// cell, before any interpolation, wetness, LOD or texture calculations.
#pragma once
#include "PlanetTypes.h"
#include <array>
#include <cstdint>
#include <vector>

namespace ground_page {
using V = planet::Vec3d;
using Texel = std::array<float, 4>;
constexpr uint32_t width = 64;
constexpr uint32_t pageLimit = 64 * 1024;
constexpr uint32_t maxEntries = pageLimit / sizeof(Texel);
constexpr uint32_t tileCM = 307200;
constexpr uint32_t addressBits = 12;

// The optional offset covers the full analytical domain warp before wrapping.
// Never assign a slot to a coordinate with a larger possible displacement.
struct Field {
    int centimetres;
    int salt;
    V warpM{};
    constexpr int cells() const { return (tileCM + centimetres / 2) / centimetres; }
};
constexpr Field fields[] = {
    {2400,0}, {34000,18}, {6200,13}, {1500,7}, {1400,3},   // Drift and Grass
    {2600,41}, {27000,286}, {5140,288},                       // edge / canopy
    {7200,134}, {9500,140,{16.,11.2,8.}}, {1400,144},       // meadow trail and pockets
    {3148,266}, {3500,0}, {6000,0}, {1800,203},              // bedrock, forest, erosion
    {1100,21}, {6000,22}, {1800,113},                        // dry soil and bank
    {3800,110}, {1100,111}, {26000,50}, {6200,52},           // sand transition / rock tint
    {420,42}, {682,264}, {260,147},                          // close-range breakup
    {174,5}, {146,265}                                       // fine study only
};

enum class Coverage : uint8_t { Direct = 0, Broad = 22, Near = 25, Study = 27 };
constexpr int count = int(sizeof(fields) / sizeof(fields[0]));
static_assert(count == int(Coverage::Study) && count <= int(width));
static_assert(sizeof(Texel) == 16 && maxEntries <= (1u << addressBits));

struct Bounds {
    // The same planet-local axes as the material uses, including any handedness conversion.
    V lo, hi;
};
struct Page {
    Coverage coverage = Coverage::Direct;
    std::vector<Texel> pixels;
    uint32_t height() const { return uint32_t(pixels.size()) / width; }
    uint32_t sizeBytes() const { return uint32_t(pixels.size() * sizeof(Texel)); }
};

// Called once in the worker that owns the immutable geometry. No material
// data, heap allocation or GPU upload required for a rejected patch.
uint32_t estimate(const Bounds& bounds, Coverage requested);
bool build(const Bounds& bounds, Coverage requested, Page& out, uint32_t budget = pageLimit);
float scalarHash(int x, int y, int z);
} // namespace ground_page
