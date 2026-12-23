// Plan visibility changes once per view selection. The renderer can install
// an independent patch immediately, but never retire a parent before all its
// visible children have arrived. No engine objects are owned by this plan.
#pragma once

#include "PlanetQuadtree.h"
#include <cstddef>
#include <functional>

namespace planet {

struct PatchExchange {
    std::vector<uint64_t> reveal;
    std::vector<uint64_t> retire;
};

// Also true for a merge over children that occupied only part of their
// parent. A finished exchange or a split over a live parent needs no fill.
PLANET_API bool fillsTerrainHole(const PatchExchange& change);

// Both sets must be valid quadtree frontiers (no overlapping nodes in
// either set). The order of desired is the priority order for streaming.
// Leaves outside both views' intersection may be retired after the swap.
PLANET_API std::vector<PatchExchange> planPatchExchanges(
    const std::vector<uint64_t>& visible, const std::vector<NodeId>& desired);

// First return the leaf actually containing the eye. Nearest centre can
// belong to a neighbouring level or even another cube face.
PLANET_API void orderTerrainLeaves(std::vector<NodeId>& desired, const Vec3d& cameraDir, int maxLevel,
                                    const ArrivalView* arrival = nullptr);

// The same sequence drives worker dispatch and game-thread publication.
// The prefix through coverEnd fills every uncovered part of the horizon.
// Subsequent work refines an already visible surface. A negative horizon
// level requests the exact frontier directly (offline views).
// nearCount: so many of the nearest patches come before all else, each as soon as it is made.
// standsFor: a stand-in is at most so many levels coarser than what it stands for.
struct TerrainPlan {
    std::vector<PatchExchange> exchanges;
    std::size_t coverEnd = 0;
};
PLANET_API TerrainPlan planTerrainStream(const std::vector<uint64_t>& visible,
                                         const std::vector<NodeId>& nearestFirst, int horizonLevel,
                                         std::size_t nearCount = 9, int standsFor = kMaxQuadtreeLevel);

// An exchange consumes a single frame's budget atomically. A large ready
// exchange at the head of the queue must be able to run by itself.
template<class Visible, class Ready, class Publish>
int publishTerrain(std::vector<PatchExchange>& changes, int budget,
                   Visible visible, Ready ready, Publish publish) {
    int count = 0;
    for (auto& change : changes) {
        if (change.reveal.empty()) continue;
        bool complete = true;
        for (auto k : change.retire) if (!visible(k)) { complete = false; break; }
        if (!complete) continue;
        for (auto k : change.reveal) if (!ready(k)) { complete = false; break; }
        if (!complete) continue;
        const auto cost = static_cast<int>(change.reveal.size()+change.retire.size());
        if (count && cost > budget) break;
        publish(change);
        change.reveal.clear();
        ++count;
        budget -= cost;
        if (budget <= 0) break;
    }
    return count;
}

// When the requested ground hasn't arrived yet, keep its jobs alive
// twice as long, but bound drift by local cell size and flight altitude.
PLANET_API bool shouldRetargetTerrain(const Vec3d& selectedCameraM, const Vec3d& cameraM,
                                     double groundRadiusM, double finestEdgeM, bool focusVisible);

// A second selection along the flight path starts splits before crossing the
// boundary. Keep its footprint close enough to overlap the current view.
PLANET_API Vec3d projectTerrainEye(const Vec3d& cameraM, const Vec3d& velocityMps,
                                  double groundRadiusM, double finestEdgeM);

// Where a ship on its way down will touch the ground, as a second eye for the selection. Braking does not change the place, only the
// turn of its path does: so the eye there stands a tenth of the way still to go above the ground, and sinks to it as the place
// becomes sure. False when nothing says that it will land: level flight, a climb, or longer than forty seconds.
// height: the ground (or water) in a direction, in metres.
PLANET_API bool foreseenLanding(const Vec3d& cameraM, const Vec3d& velocityMps, double clearanceM, double radiusM,
                                const std::function<double(const Vec3d&)>& height, ArrivalView& out);

} // namespace planet
