#include "PlanetScatterRetirement.h"
#include "TestHarness.h"

using planet::ScatterRetirements;

namespace {
constexpr auto neverWanted = [](int, uint64_t) { return false; };
}

TEST(scatter_stationary_after_teleport_drains_all_layers) {
    ScatterRetirements work;
    constexpr int layers = 12;
    constexpr uint64_t cells = 64;
    // The same packed node may host both a fern and a ground cover batch.
    std::set<std::pair<int, uint64_t>> resident;
    const auto cost = [](uint64_t key) { return static_cast<int>(key % 7); };
    for (int layer = 0; layer < layers; ++layer) {
        for (uint64_t key = 0; key < cells; ++key) {
            resident.emplace(layer, key);
            work.enqueue(100, layer, key, cost(key));
        }
    }
    // There are no further selections after the jump. Multiple updates of a
    // single frame still share one budget, including the empty cells.
    for (uint64_t frame = 100; frame < 1000 && work.count(); ++frame) {
        int removed = 0;
        int components = 0;
        for (int view = 0; view < 3; ++view) {
            work.drain(frame, false, neverWanted, [&](int layer, uint64_t key) {
                CHECK(resident.erase({layer, key}) == 1);
                ++removed;
                components += cost(key);
            });
        }
        if (frame < 100 + ScatterRetirements::graceFrames) {
            CHECK(removed == 0);
        } else {
            CHECK(removed > 0);
        }
        CHECK(removed <= ScatterRetirements::maxChecksPerFrame);
        CHECK(components <= ScatterRetirements::maxComponentsPerFrame);
        CHECK(work.count() == static_cast<int>(resident.size()));
    }
    CHECK(work.count() == 0);
    CHECK(resident.empty());
}

TEST(scatter_reverse_course_keeps_reentered_cells_and_deduplicates_departures) {
    ScatterRetirements work;
    for (uint64_t frame = 0; frame < 8; ++frame) {
        work.enqueue(frame, 0, 42, 3);
        work.enqueue(frame, 1, 42, 2);
    }
    CHECK(work.count() == 2);
    int removed = 0;
    work.drain(9, false, [](int layer, uint64_t) { return layer == 0; },
        [&](int layer, uint64_t key) {
            CHECK(layer == 1 && key == 42);
            ++removed;
        });
    CHECK(work.count() == 0);
    CHECK(removed == 1);

    // The canceled cell can later leave for good.
    work.enqueue(10, 0, 42, 3);
    work.drain(12, false, neverWanted, [&](int layer, uint64_t key) {
        CHECK(layer == 0 && key == 42);
        ++removed;
    });
    CHECK(removed == 2);
    CHECK(work.count() == 0);
}

TEST(scatter_oversized_cell_is_atomic_and_cannot_starve_other_layers) {
    ScatterRetirements work;
    work.enqueue(0, 2, 10, 1);
    work.enqueue(0, 0, 11, ScatterRetirements::maxComponentsPerFrame + 1);
    work.enqueue(0, 1, 12, 1);
    for (uint64_t frame = 3; frame < 6; ++frame) {
        int removed = 0;
        work.drain(frame, false, neverWanted, [&](int, uint64_t key) {
            CHECK(key == frame + 7);
            ++removed;
        });
        CHECK(removed == 1);
    }
    CHECK(work.count() == 0);
}

TEST(scatter_empty_cells_fast_vista_and_planet_reset) {
    ScatterRetirements work;
    for (int i = 0; i < 100; ++i) work.enqueue(0, i, 23, 0);
    int removed = 0;
    const auto retire = [&](int, uint64_t) { ++removed; };
    work.drain(2, false, neverWanted, retire);
    work.drain(2, false, neverWanted, retire);
    CHECK(removed == ScatterRetirements::maxChecksPerFrame);
    work.reset();
    // A replacement world can reuse old node IDs without replaying old work.
    work.drain(3, false, neverWanted, retire);
    CHECK(removed == ScatterRetirements::maxChecksPerFrame);
    removed = 0;
    for (int i = 0; i < 100; ++i) work.enqueue(4, i, 23, 10);
    work.drain(4, true, [](int layer, uint64_t) { return layer == 2; }, retire);
    CHECK(removed == 99);
    CHECK(work.count() == 0);
}

TEST(scatter_underfoot_can_never_starve_behind_far_cells) {
    planet::ScatterLaunches work;
    constexpr int layers = 31;
    int launched[layers] = {};
    for (int frame = 0; frame < 200; ++frame) {
        const int free = 1 + (frame % 3);
        CHECK(work.schedule(layers,free,[&](int layer) {
            CHECK(layer >= 0 && layer < layers);
            ++launched[layer];
            return true;
        }) == free);
        CHECK(launched[0] - launched[layers-1] <= 1);
        if (frame == 15) CHECK(launched[layers-1] >= 1);
    }
    int empty = 0;
    CHECK(work.schedule(layers, 3, [&](int) { ++empty; return false; }) == 0);
    CHECK(empty == layers);
    CHECK(work.schedule(0, 3, [](int) { return true; }) == 0);
    CHECK(work.schedule(4, -1, [](int) { return true; }) == 0);
    CHECK(work.schedule(4, 3, [](int index) { return index == 2; }) == 3);
    work.reset();
    int resumed = -1;
    CHECK(work.schedule(layers, 1, [&](int index) { resumed = index; return true; }) == 1);
    CHECK(resumed == 0);
}
