// Plan visibility changes once per view selection. The renderer can install
// an independent patch immediately, but never retire a parent before all its
// visible children have arrived. No engine objects are owned by this plan.
#pragma once

#include "PlanetQuadtree.h"

namespace planet {

struct PatchExchange {
    std::vector<uint64_t> reveal;
    std::vector<uint64_t> retire;
};

// Both sets must be valid quadtree frontiers (no overlapping nodes in
// either set). The order of desired is the priority order for streaming.
// Leaves outside both views' intersection may be retired after the swap.
PLANET_API std::vector<PatchExchange> planPatchExchanges(
    const std::vector<uint64_t>& visible, const std::vector<NodeId>& desired);

// Once the near-field plan is staged, cover every large, empty
// part of a new vista with one first surface. Their children can
// replace them atomically. Returns both the temporary ancestors and
// uncovered singleton leaves needed for a complete first surface.
PLANET_API std::vector<NodeId> stageHorizon(std::vector<PatchExchange>& exchanges,
                                         const std::vector<uint64_t>& visible, int level);

// When nothing is drawn below a new landing site, group independent
// patches under a few temporary, kilometre-scale tiles. Old overlapping
// branches are left intact. Call before stageNearGround.
PLANET_API std::vector<NodeId> stageLandingTiles(std::vector<PatchExchange>& exchanges,
                                            const std::vector<uint64_t>& visible, int level);

// A jump from orbit may put several hundred ground patches under one
// visible parent. Expose the immediate walking area together with a small
// frontier of temporary siblings, then refine those siblings independently.
// Returns patches to enqueue first (including temporary ones). Dependencies
// require each retirement to be visible before the exchange can run.
PLANET_API std::vector<NodeId> stageNearGround(std::vector<PatchExchange>& exchanges,
                                             const std::vector<NodeId>& nearestFirst);

// After the skyline and landing previews have been staged, schedule
// every intermediate exchange needed to expose the nearest ground. The
// bulk of a horizon branch can otherwise hold its first fine patch back.
PLANET_API std::vector<NodeId> landingAccess(const std::vector<PatchExchange>& exchanges,
                                          const std::vector<NodeId>& nearestFirst);

// True for an actual jump to a new scene, not ordinary ground movement.
// A newly requested set can reuse all overlapping jobs and uploaded meshes.
PLANET_API bool shouldRetargetTerrain(const Vec3d& selectedCameraM, const Vec3d& cameraM,
                                     double radiusM);

} // namespace planet
