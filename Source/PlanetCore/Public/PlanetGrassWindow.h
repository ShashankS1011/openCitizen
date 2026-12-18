// A terrain-visible set of whole grass pages for an eye with a little room
// to move. Each request holds views into immutable snapshots owned by the caller.
#pragma once
#include "PlanetGrassPages.h"
#include "PlanetGrassTiles.h"
#include <span>

namespace planet::grass {

struct PageWindow {
    Lens lens;
    double horizontalM = 0.; // allowed change along each horizontal tangent axis
    double verticalM = 0.;
    double turnRad = 0.; // maximum rotation of any frustum plane
    double nearM = 0.; // keep the nearby field behind the player too
    double crownM = 5.; // clearance on all sides for leaning plants
};

struct PageRequest {
    NodeId page;
    PageSource source;
    double distanceM;
};

// A partial frontier (e.g. one missing child), invalid data or a budget
// overrun never publishes a partial list. The caller can retain its last
// complete generation. No radius-dependent rejection or thinning is used.
enum class PageResult { Ready, Incomplete, Overflow, Invalid };

PLANET_API PageResult visiblePages(std::span<const PagePatch* const> terrain, const PageWindow& window,
                                   size_t maxPages, std::vector<PageRequest>& requests);

// When a continuous surface takes over in the distance, only the geometry
// overlapping the transition needs to be resident. Include all directions so
// looking around in place requires no generation or transfers. The range is
// measured along the eye ray to the displayed ground, including steep slopes.
struct FieldRegion {
    Vec3d eye;
    double radiusM;
    double limitM;
    double clearanceM = 6.;
};

PLANET_API PageResult nearbyPages(std::span<const PagePatch* const> terrain, const FieldRegion& region,
                                  size_t maxPages, std::vector<PageRequest>& requests);

} // namespace planet::grass
