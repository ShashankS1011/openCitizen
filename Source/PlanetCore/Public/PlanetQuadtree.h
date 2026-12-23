// Quadtree level-of-detail over the six cube faces.
//
// A node is a square patch of one face. Level 0 is a whole face; each level halves the edge.
// selectLeaves() picks the set of patches to draw for a camera position: small patches near
// the camera, large ones far away, nothing behind the horizon.
#pragma once

#include <vector>

#include "PlanetTypes.h"

namespace planet {

constexpr int kMaxQuadtreeLevel = 28;

struct NodeId {
    uint8_t face = 0;
    uint8_t level = 0;
    uint32_t x = 0; // 0 .. 2^level - 1 along the face's U axis
    uint32_t y = 0; // 0 .. 2^level - 1 along the face's V axis
};

inline bool operator==(const NodeId& a, const NodeId& b) {
    return a.face == b.face && a.level == b.level && a.x == b.x && a.y == b.y;
}

// Stable 64-bit key, usable in hash maps and as a random seed for per-node content.
PLANET_API uint64_t packNodeId(const NodeId& node);
PLANET_API NodeId unpackNodeId(uint64_t key);

struct NodeBounds {
    double u0 = -1.0;
    double v0 = -1.0;
    double size = 2.0; // extent in both u and v
};

PLANET_API NodeBounds nodeBounds(const NodeId& node);
PLANET_API Vec3d nodeCenterDirection(const NodeId& node);

// Approximate ground length of one edge of the node, at sea level.
PLANET_API double nodeEdgeLengthM(const NodeId& node, double radiusM);

// The node at the given level whose patch contains unitDir.
PLANET_API NodeId nodeContaining(const Vec3d& unitDir, int level);

// All quadtree nodes at the given level whose centre lies within rangeM (plus a node-edge margin)
// of unitDir, crossing cube-face edges and 3-face corners seamlessly without duplicates.
PLANET_API void nodesWithinRange(const Vec3d& unitDir, double radiusM, int level, double rangeM,
                                 std::vector<NodeId>& outNodes);

struct LodParams {
    double radiusM = 50000.0;
    // Height bounds of the visible surface, used by horizon culling. On a planet with oceans
    // the lowest visible surface is the sea, so pass 0 for minHeightM, not the sea-floor depth.
    double minHeightM = 0.0;
    double maxHeightM = 0.0;
    int minLevel = 1;
    int maxLevel = 12;
    // A node splits while the camera is closer than this many node-edge-lengths.
    double splitDistanceFactor = 2.0;
    bool horizonCulling = true;
};

// Optional second eye while spooling a jump. Select one non-overlapping
// frontier that covers both views, including when their horizons intersect.
struct ArrivalView {
    Vec3d positionM;
    double groundHeightM = 0.;
};

// Positions are planet-local. Ground height is measured directly under each
// eye, so that detail follows height above ground and not height above sea level.
PLANET_API void selectLeaves(const Vec3d& cameraPos, double cameraGroundHeightM, const LodParams& params,
                             std::vector<NodeId>& outLeaves, const ArrivalView* arrival = nullptr);

// Follow just the radial camera ray. Useful for comparing the current
// view against a stream request selected before the camera moved.
PLANET_API NodeId eyeLeaf(const Vec3d& cameraDir, double altitudeM, const LodParams& params);

} // namespace planet
