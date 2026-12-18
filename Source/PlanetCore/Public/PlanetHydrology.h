// Rivers and lakes for one planet.
//
// Water has to run downhill all the way to the sea, which no formula evaluated at a single
// point can promise. So the planet's broad shape is sampled once onto a coarse grid over the
// six cube faces (cells a couple of kilometres across) and the drainage is worked out there:
//
//   1. Flood inward from the ocean, always expanding from the lowest shore reached so far.
//      Every land cell learns which neighbour it drains to. Hollows with no way out are
//      levelled up to their lowest rim: on real land water and silt do the same, and such
//      basins end up as plains. (Lakes are not made yet; every basin drains.)
//   2. Rain falls on every cell and is passed down the drainage tree. A cell that carries
//      enough of it is river.
//   3. Each river cell is joined to the one it drains into by a segment whose water level
//      falls monotonically toward the sea.
//
// At run time riverAt() answers, for any point, how far it is from the nearest river and what
// that river's width and water level are there, and fillAt() how much the ground there was
// raised to level a basin. The terrain function uses both, so the detailed ground always
// agrees with the coarse network. The query point is bent by noise first, which turns
// straight cell-to-cell segments into winding rivers.
#pragma once

#include <vector>

#include "PlanetTypes.h"

namespace planet {

// Water level reported where there is no water.
constexpr double kNoWaterM = -1.0e9;

struct HydrologyParams {
    double radiusM = 50000.0;
    uint32_t seed = 1;
    int cellsPerFace = 64;
    // Drainage (square kilometres of well-watered land) at which a river is full size for its
    // head; streams begin at 40% of this and grow from nothing.
    double riverHeadKm2 = 110.0;
    double headWidthM = 7.0; // width of a river at exactly riverHeadKm2

    // Bend long, shallow drainage routes between foothills. A surveyed
    // catchment can retain its existing reaches (zero direction = none).
    bool meanders = false;
    Vec3d surveyedCatchment;
    double preserveM = 0.;
    double blendM = 0.;
};

struct RiverSample {
    bool found = false;       // false: no river within reach of this point
    double distanceM = 0.0;   // to the river's centre line
    double halfWidthM = 0.0;  // of the water
    double waterHeightM = 0.0; // of the river's surface, above sea level
    double depthM = 0.0;      // of the channel at its middle
    double corridorM = 0.0;   // distance out to which the river shapes the land
};

// The true free surface is level. Its signed reach is independent of
// the buried water table used for soil moisture beyond the shore.
struct LakeSample {
    double levelM = kNoWaterM;
    double insideM = kNoWaterM;
    double groundWaterM = kNoWaterM;
};

class PLANET_API Hydrology {
public:
    // Lays out the grid. After this cellCount(), cellCenter() and cellIndex() work, which is
    // what the caller needs to sample the heights that build() takes.
    void configure(const HydrologyParams& params);

    // heightsM and rain hold one value per cell, in cellIndex() order: the broad height of the
    // land (negative under the sea) and the rainfall there (0 arid .. 1 wet).
    void build(const std::vector<float>& heightsM, const std::vector<float>& rain);

    bool isBuilt() const { return !FillM.empty(); }
    int cellsPerFace() const { return Params.cellsPerFace; }
    int cellCount() const { return 6 * Params.cellsPerFace * Params.cellsPerFace; }
    double cellSizeM() const { return CellSizeM; }

    // The direction at the middle of a cell, for sampling heights to pass to build().
    Vec3d cellCenter(int cell) const;
    int cellIndex(const Vec3d& unitDir) const;

    // The nearest river to a point, if one is within reach of it.
    // Optionally evaluate the surface drift (metres/second) along the
    // meandering channel and the normal to its free surface. Supplying
    // neither skips the additional bend derivatives.
    RiverSample riverAt(const Vec3d& unitDir, Vec3d* driftMps = nullptr, Vec3d* surfaceNormal = nullptr) const;

    // How far the land at a point is raised to level the basin it lies in; 0 on most land.
    double fillAt(const Vec3d& unitDir) const;

    // Elevation of a lake basin. The terrain sampler forms its banks
    // and distinguishes dry slopes from water inside this envelope.
    LakeSample lakeAt(const Vec3d& unitDir) const;
    double lakeWaterAt(const Vec3d& unitDir) const;

    // Counts and the raw network, for tests and tuning.
    int riverSegmentCount() const { return static_cast<int>(Segments.size()); }
    // One stretch of river: water levels at its upstream and downstream ends.
    void riverSegment(int index, double& outWaterUpM, double& outWaterDownM, double& outLengthM) const;
    int filledCellCount() const { return FilledCells; }
    int lakeCellCount() const { return LakeCells; }
    int lakeBasinCount() const { return LakeBasins; }

    // The largest corridor any river has; no point further than this from a river is affected.
    static constexpr double kMaxCorridorM = 1400.0;

private:
    struct Segment {
        Vec3d a; // upstream end, as a point on the sea-level sphere
        Vec3d b; // downstream end
        float waterA = 0.0f;
        float waterB = 0.0f;
        float halfWidthA = 0.0f;
        float halfWidthB = 0.0f;
    };

    int neighbor(int cell, int di, int dj) const;
    Vec3d bendForRivers(const Vec3d& unitDir) const;

    HydrologyParams Params;
    double CellSizeM = 0.0;
    int FilledCells = 0;
    int LakeCells = 0;
    int LakeBasins = 0;
    std::vector<float> FillM;        // per cell: how far the land is raised to level a basin
    std::vector<uint8_t> FillNear;   // per cell: whether it or any cell next to it is raised
    struct LakeAnchor {
        Vec3d centre, east, north;
        double levelM = 0.;
    };
    std::vector<LakeAnchor> LakeAnchors;
    std::vector<uint32_t> LakeFirst, CellLakes;
    std::vector<Segment> Segments;
    std::vector<uint32_t> CellFirst; // per cell: where its nearby segments start in CellSegments
    std::vector<uint32_t> CellSegments;
};

} // namespace planet
