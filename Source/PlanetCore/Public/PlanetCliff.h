// Steep rock as a body. The land is a height to every place, and a height knows no ledge that juts out, no notch under a hard bed and
// no block with an upright side: drawn from it, a wall is a smooth ramp. So every patch with steep ground carries a skin besides: the
// land cut into the layers of its beds, and each point then moved out or in along the wall by what bedding, joints, wind and falling
// stones made of it. (After "Terrain Amplification with Implicit 3D Features", Paris and others 2019.) The land itself stays as it is,
// for whoever walks or lands. Everything is a function of the place alone, so that neighbouring patches agree.
#pragma once

#include "PlanetChunkMesh.h"
#include "PlanetTypes.h"

#include <cstdint>
#include <vector>

namespace planet {

struct CliffStyle {
    double bedM = 11.0;       // thickness of the great beds, on average
    double reachM = 3.4;      // how far hard beds stand out before soft ones
    double lamina = 0.35;     // the thin layers within a bed, in metres of relief
    double stand = 0.8;       // 1: hard beds upright, with a ledge above each
    double blocks = 1.0;      // how much joints cut the hard beds into blocks
    double wind = 1.0;        // rounding, hollows and flutes, 0 in wet country
    double dip = 0.02;        // slope of the beds
    double foldM = 0.0;       // old mountains: their beds are thrown into folds this high, a kilometre or two from crest to crest
    double screeM = 15.0;     // how high the cones of fallen rock and blown sand lean against the foot
    double from = 0.52, full = 0.85; // slope of the land (rise over run) where rock begins to show its own form, and where it has it whole
};
PLANET_API CliffStyle cliffStyleOf(const TerrainParams& world);

struct CliffTouch {
    double outM = 0.0;        // outward (to the open side), in metres
    double hard = 0.5;        // of the bed, 0 soft .. 1 hard
    double hollow = 0.0;      // how deep inside a notch or a hollow, for its shade
    double bed = 0.0;         // a number of the bed's own, 0..1, for its colour
    double rubble = 0.0;      // fallen rock lies here
};

// Heights along the beds: they lie level over kilometres, tilt a little and swell a little. place: from the planet's middle, in metres.
PLANET_API double cliffLie(const Vec3d& place, double heightM, const CliffStyle& style, uint32_t seed);
struct CliffAsk {
    Vec3d place, outward;     // outward: level, to the open side
    double heightM = 0.0, lie = 0.0, slope = 1.0; // slope of the land there, rise over run
    double footM = 1e9;       // how high over the ground at the wall's foot
    double acrossM = 0.0, alongM = 0.0; // the finest thing the asking mesh can carry, level and up the wall
};
// The great bed at a height of the stack, for what is set into it. (Heights are those of cliffLie.)
struct CliffBed { double lo = 0.0, hi = 0.0, hard = 0.0, massive = 0.0; uint64_t id = 0; };
PLANET_API CliffBed cliffBedAt(double lie, const CliffStyle& style, uint32_t seed);
// The colour number (CliffTouch::bed) of the bed at a height, for pieces set into the wall there.
PLANET_API double cliffBedToneAt(const Vec3d& place, double heightM, const CliffStyle& style, uint32_t seed);
PLANET_API uint32_t cliffSeed(const TerrainParams& world);
PLANET_API CliffTouch cliffTouch(const CliffAsk& ask, const CliffStyle& style, uint32_t seed);

struct CliffSkin {
    std::vector<Vec3f> positions, normals; // relative to the chunk's origin, as the chunk's own
    std::vector<float> marks;              // four a vertex: hard, hollow, bed, rubble
    std::vector<float> uvs;                // two a vertex: the place on the patch, 0..1, a little past it at the border
    std::vector<float> heights;            // over the radius, of the point itself
    std::vector<float> shares;             // how much of its own form the rock has here, 0 at the rim .. 1
    std::vector<uint32_t> indices;
    std::vector<float> sinkM;              // per surface vertex of the drawn chunk: how far it goes down to stay behind the skin
    // One a triangle of the drawn chunk's surface: 1 where it hangs from the rim of an upright wall down to its sunken corners. The skin covers it whole, but
    // where the rock is hollowed out under the rim it would stand before it as a flat sandy board: it is left out.
    std::vector<uint8_t> hangs;
};
// Empty where the patch has no steep ground of the natural country, or is so large that the forms would be smaller than a pixel.
PLANET_API void buildCliffSkin(const TerrainModel& terrain, const NodeId& node, const ChunkMesh& drawn, CliffSkin& out, std::vector<float>* pushedFrom = nullptr); // (pushedFrom: the places on the patch before the rock was pushed out, two to a corner)

// One place on the rock, for what lies on it: where the skin stands there, and what the rock is like. False where the ground is as the
// height function has it.
struct CliffSpot { Vec3d position, outward; double share = 0.0, slope = 0.0, footM = 0.0; CliffTouch touch; };
PLANET_API bool cliffSpotAt(const TerrainModel& terrain, const Vec3d& unitDir, CliffSpot& out);

} // namespace planet
