#pragma once

#include <cstdint>
#include <deque>
#include <set>
#include <utility>

namespace planet {

// Each layer is already ordered from nearest to furthest. Resume after
// the last submitted cell so a field of distant grass cannot starve a
// new tree trunk or clump of reeds directly underfoot. A pass through
// the entire ring without a successful launch terminates the search.
class ScatterLaunches {
public:
    template<class TryLaunch>
    int schedule(int layerCount, int free, TryLaunch&& tryLaunch) {
        if (layerCount <= 0 || free <= 0) return 0;
        if (cursor >= layerCount) cursor = 0;
        int sent = 0;
        int checked = 0;
        while (sent < free && checked < layerCount) {
            const int index = cursor;
            if (++cursor == layerCount) cursor = 0;
            if (tryLaunch(index)) {
                ++sent;
                checked = 0;
            } else {
                ++checked;
            }
        }
        return sent;
    }

    void reset() { cursor = 0; }

private:
    int cursor = 0;
};

// Older departures take priority across all layers. A cell can leave and
// re-enter repeatedly before it reaches the front, so keep just its identity
// and cost here. The actor owns all meshes and the current view selection.
class ScatterRetirements {
public:
    static constexpr int maxComponentsPerFrame = 8;
    static constexpr int maxChecksPerFrame = 32;
    static constexpr uint64_t graceFrames = 2; // absorb brief boundary crossings

    void enqueue(uint64_t frame, int layer, uint64_t key, int components) {
        if (queued.emplace(layer, key).second) {
            pending.push_back({frame, layer, key, components});
        }
    }

    template<typename Wanted, typename Retire>
    void drain(uint64_t frame, bool fastUpload, Wanted&& wanted, Retire&& retire) {
        // The game and a showcase can both update the same actor in one frame.
        if (frame != budgetFrame) {
            budgetFrame = frame;
            checks = retiredComponents = 0;
        }
        while (!pending.empty()) {
            const auto next = pending.front();
            if (!fastUpload && (frame - next.frame < graceFrames || checks >= maxChecksPerFrame
                                || retiredComponents >= maxComponentsPerFrame)) break;

            ++checks;
            const bool keep = wanted(next.layer, next.key);
            // Retire whole cells. One oversized tree cell may use a frame by
            // itself, otherwise a single species-rich cell could block all work.
            if (!fastUpload && !keep && retiredComponents > 0
                && retiredComponents + next.components > maxComponentsPerFrame) break;
            pending.pop_front();
            queued.erase({next.layer, next.key});
            if (!keep) {
                retiredComponents += next.components;
                retire(next.layer, next.key);
            }
        }
    }

    int count() const { return static_cast<int>(pending.size()); }
    void reset() {
        pending.clear();
        queued.clear();
        checks = retiredComponents = 0;
    }

private:
    struct Departure {
        uint64_t frame;
        int layer;
        uint64_t key;
        int components;
    };
    std::deque<Departure> pending;
    std::set<std::pair<int, uint64_t>> queued;
    uint64_t budgetFrame = 0;
    int checks = 0;
    int retiredComponents = 0;
};

} // namespace planet
