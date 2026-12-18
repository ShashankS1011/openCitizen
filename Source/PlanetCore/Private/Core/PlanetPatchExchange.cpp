#include "PlanetPatchExchange.h"

#include <algorithm>
#include <unordered_map>
#include <unordered_set>

namespace planet {
namespace {

// Parent lookup is bounded by tree depth. Avoid comparing every requested
// leaf to every displayed leaf on every frame of an orbit-to-ground descent.
template <typename Collection>
auto firstParent(NodeId node, const Collection& keys) {
    while (node.level > 0) {
        --node.level;
        node.x >>= 1;
        node.y >>= 1;
        const auto found = keys.find(packNodeId(node));
        if (found != keys.end()) return found;
    }
    return keys.end();
}

} // namespace

std::vector<PatchExchange> planPatchExchanges(const std::vector<uint64_t>& visible,
                                              const std::vector<NodeId>& desired) {
    std::vector<PatchExchange> exchanges;
    if (visible.empty()) {
        exchanges.reserve(desired.size());
        for (const NodeId& node : desired) exchanges.push_back({{packNodeId(node)}, {}});
        return exchanges;
    }
    const std::unordered_set<uint64_t> old(visible.begin(), visible.end());
    std::unordered_map<uint64_t, size_t> refinements;
    std::unordered_map<uint64_t, size_t> replacements;
    for (const NodeId& node : desired) {
        const auto key = packNodeId(node);
        if (old.find(key) != old.end()) continue;
        const auto parent = firstParent(node, old);
        if (parent != old.end()) {
            // Group siblings even when their arrival order or depths differ.
            const auto entry = refinements.emplace(*parent, exchanges.size());
            if (entry.second) exchanges.push_back({{}, {*parent}});
            exchanges[entry.first->second].reveal.push_back(key);
        } else {
            // Direct addition in an uncovered region, or a coarser patch.
            replacements.emplace(key, exchanges.size());
            exchanges.push_back({{key}, {}});
        }
    }
    if (!replacements.empty()) {
        for (const auto key : visible) {
            const auto coarse = firstParent(unpackNodeId(key), replacements);
            if (coarse != replacements.end()) exchanges[coarse->second].retire.push_back(key);
        }
    }
    return exchanges;
}

static std::vector<NodeId> stageBranches(std::vector<PatchExchange>& exchanges,
                                         const std::vector<uint64_t>& visible, int level, bool horizon) {
    // Restrict this to jumps with a substantial area over empty space.
    // During normal walking the frontier advances by at most a few cells.
    constexpr size_t maxGroups = 12;
    if (exchanges.size() < 48 || level < 1 || level >= kMaxQuadtreeLevel) return {};
    const auto root = [level](NodeId n) {
        if (n.level > level) {
            const auto depth = n.level - level;
            n = {n.face, static_cast<uint8_t>(level), n.x >> depth, n.y >> depth};
        }
        return packNodeId(n);
    };
    std::unordered_set<uint64_t> occupied;
    for (const auto key : visible) occupied.insert(root(unpackNodeId(key)));
    // A branch with a coarser visible parent already has dependencies
    // in the exchange plan. A visible descendant (even one outside the
    // new horizon) would overlap a stand-in, so exclude that branch too.
    std::unordered_map<uint64_t, size_t> branches;
    std::vector<std::vector<size_t>> groups;
    std::vector<NodeId> ungrouped;
    for (size_t i = 0; i < exchanges.size(); ++i) {
        const auto& swap = exchanges[i];
        if (!swap.retire.empty() || swap.reveal.size() != 1) continue;
        const NodeId n = unpackNodeId(swap.reveal.front());
        const uint64_t prefix = root(n);
        if (n.level <= level || occupied.count(prefix)) {
            if (horizon) ungrouped.push_back(n);
            continue;
        }
        if (!horizon && branches.size() >= maxGroups && !branches.count(prefix)) continue;
        const auto entry = branches.emplace(prefix, groups.size());
        if (entry.second) groups.emplace_back();
        groups[entry.first->second].push_back(i);
    }
    // A normal crossing at the edge of a moving horizon has very
    // few independent additions. Avoid introducing extra parents then.
    if (horizon) {
        size_t uncovered = ungrouped.size();
        for (const auto& group : groups) uncovered += group.size();
        if (uncovered < 32) return {};
    }
    std::vector<NodeId> first;
    std::vector<PatchExchange> seeds;
    for (const auto& group : groups) {
        if (group.size() < (horizon ? 2u : 4u)) {
            if (horizon) ungrouped.push_back(unpackNodeId(exchanges[group.front()].reveal.front()));
            continue;
        }
        auto& refine = exchanges[group.front()];
        const uint64_t prefix = root(unpackNodeId(refine.reveal.front()));
        refine.retire.push_back(prefix);
        for (size_t j = 1; j < group.size(); ++j) {
            auto& child = exchanges[group[j]];
            refine.reveal.push_back(child.reveal.front());
            child.reveal.clear();
        }
        seeds.push_back({{prefix}, {}});
        first.push_back(unpackNodeId(prefix));
    }
    if (!seeds.empty()) {
        exchanges.erase(std::remove_if(exchanges.begin(), exchanges.end(),
            [](const auto& swap) { return swap.reveal.empty(); }), exchanges.end());
        exchanges.insert(exchanges.begin(), seeds.begin(), seeds.end());
    }
    if (horizon) first.insert(first.end(), ungrouped.begin(), ungrouped.end());
    return first;
}

std::vector<NodeId> stageLandingTiles(std::vector<PatchExchange>& exchanges,
                                      const std::vector<uint64_t>& visible, int level) {
    return stageBranches(exchanges, visible, level, false);
}

std::vector<NodeId> stageHorizon(std::vector<PatchExchange>& exchanges,
                                 const std::vector<uint64_t>& visible, int level) {
    return stageBranches(exchanges, visible, level, true);
}

std::vector<NodeId> stageNearGround(std::vector<PatchExchange>& exchanges,
                                    const std::vector<NodeId>& nearestFirst) {
    constexpr size_t exactCount = 9;
    // Near a cube corner, up to four small horizon groups can all
    // delay one landing. Compact these too when the saving is >= 1/3.
    constexpr size_t minimumFanOut = 16;
    std::vector<NodeId> urgent;
    std::vector<PatchExchange> follow;
    for (auto& change : exchanges) {
        if (change.reveal.size() < minimumFanOut || change.retire.size() != 1) continue;
        const auto root = change.retire.front();
        const auto level = unpackNodeId(root).level;
        // Expand only the paths needed for the closest leaves. A path
        // contributes at most three temporary siblings at each level.
        std::unordered_set<uint64_t> expanded;
        for (size_t i=0; i<std::min(nearestFirst.size(), exactCount); ++i) {
            NodeId n = nearestFirst[i];
            if (n.level <= level) continue;
            const auto delta = n.level - level;
            if (packNodeId({n.face, level, n.x>>delta, n.y>>delta}) != root) continue;
            do {
                --n.level;
                n.x >>= 1;
                n.y >>= 1;
                if (!expanded.insert(packNodeId(n)).second) break;
            } while (n.level > level);
        }
        if (expanded.empty()) continue;
        std::unordered_map<uint64_t, size_t> pending;
        std::vector<PatchExchange> refinements;
        std::vector<uint64_t> frontier;
        for (const auto key : change.reveal) {
            auto tile = unpackNodeId(key);
            while (tile.level > level + 1) {
                const NodeId parent{tile.face, static_cast<uint8_t>(tile.level-1), tile.x>>1u, tile.y>>1u};
                if (expanded.count(packNodeId(parent))) break;
                tile = parent;
            }
            const auto interim = packNodeId(tile);
            if (interim == key) {
                frontier.push_back(key);
                continue;
            }
            const auto entry = pending.emplace(interim, refinements.size());
            if (entry.second) {
                frontier.push_back(interim);
                refinements.push_back({{}, {interim}});
            }
            refinements[entry.first->second].reveal.push_back(key);
        }
        if (frontier.size()*3 >= change.reveal.size()*2) continue;
        change.reveal.swap(frontier);
        for (const auto key : change.reveal) urgent.push_back(unpackNodeId(key));
        for (auto& next : refinements) follow.push_back(std::move(next));
    }
    for (auto& next : follow) exchanges.push_back(std::move(next));
    return urgent;
}

std::vector<NodeId> landingAccess(const std::vector<PatchExchange>& exchanges,
                                  const std::vector<NodeId>& nearestFirst) {
    // An exchange can reveal only after its parent is visible and all
    // siblings are ready. stageHorizon may have placed several landing
    // tiles beneath a newly introduced horizon ancestor. Walk back up
    // that chain, requesting the complete sibling sets in dependency
    // order; the order that asynchronous jobs actually finish is free.
    if (nearestFirst.empty()) return {};
    std::unordered_map<uint64_t,size_t> source;
    for (size_t i=0;i<exchanges.size();++i) {
        for (auto k:exchanges[i].reveal) source.emplace(k,i);
    }
    std::vector<NodeId> access;
    std::vector<bool> marked(exchanges.size());
    const auto include = [&](auto&& visit,uint64_t key) -> void {
        const auto it = source.find(key);
        if (it==source.end() || marked[it->second]) return;
        const auto& change = exchanges[it->second];
        marked[it->second]=true;
        for (auto k:change.retire) visit(visit,k);
        for (auto k:change.reveal) access.push_back(unpackNodeId(k));
    };
    for (size_t i=0;i<std::min<size_t>(9,nearestFirst.size());++i) {
        include(include,packNodeId(nearestFirst[i]));
    }
    return access;
}

bool shouldRetargetTerrain(const Vec3d& selectedCameraM, const Vec3d& cameraM, double radiusM) {
    const double lowAltitude = std::min(length(cameraM), length(selectedCameraM)) - radiusM;
    // At high altitude a large translation can remain in the same coarse
    // patch. On the surface, abandon obsolete jobs after a district jump.
    return length(cameraM - selectedCameraM) > std::max(850.0, 0.42 * lowAltitude);
}

} // namespace planet
