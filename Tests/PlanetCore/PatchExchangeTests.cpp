#include "PlanetPatchExchange.h"
#include "TestHarness.h"

#include <algorithm>
#include <cmath>
#include <unordered_set>

using namespace planet;

TEST(patch_mixed_refinement_and_coarsening_are_atomic) {
    const NodeId a{0, 4, 1, 2};
    const NodeId b{3, 5, 8, 6};
    const NodeId c{0, 4, 2, 2};
    const NodeId d{5, 9, 19, 38};
    const std::vector<uint64_t> shown{
        packNodeId(a), packNodeId(b), packNodeId({0, 5, 4, 4}), packNodeId({0, 6, 9, 11})};
    const std::vector<NodeId> desired{d, {0, 5, 2, 4}, c, b, {0, 7, 14, 21}, {0, 5, 2, 5}};
    const auto plan = planPatchExchanges(shown, desired);
    CHECK(plan.size() == 3);
    if (plan.size() != 3) return;
    CHECK(plan[0].reveal == std::vector<uint64_t>{packNodeId(d)});
    CHECK(plan[0].retire.empty());
    CHECK(plan[1].reveal.size() == 3);
    CHECK(plan[1].retire == std::vector<uint64_t>{packNodeId(a)});
    CHECK(plan[2].reveal == std::vector<uint64_t>{packNodeId(c)});
    CHECK(plan[2].retire.size() == 2);
}

TEST(patch_arrival_order_never_leaves_a_hole_or_overlapping_parent) {
    LodParams params;
    params.minLevel = 2;
    params.maxLevel = 10;
    params.splitDistanceFactor = 1.18;
    params.horizonCulling = false;
    std::vector<NodeId> before;
    selectLeaves({params.radiusM + 10.0, 0.0, 0.0}, 0.0, params, before);
    for (const Vec3d at : {Vec3d{0.0, -params.radiusM - 40., 0.0}, Vec3d{110000., 100., -14000.},
                           Vec3d{29300., 29300., 29300.}, Vec3d{-53100., 44., 98.}}) {
        std::vector<uint64_t> displayed;
        for (const auto& n : before) displayed.push_back(packNodeId(n));
        std::vector<NodeId> after;
        selectLeaves(at, 0., params, after);
        auto plan = planPatchExchanges(displayed, after);
        std::reverse(plan.begin(), plan.end());
        std::unordered_set<uint64_t> current(displayed.begin(), displayed.end());
        for (const auto& x : plan) {
            double area = 0.;
            for (const auto key : x.reveal) {
                CHECK(current.insert(key).second);
                area += std::ldexp(1.0, -2 * unpackNodeId(key).level);
            }
            for (const auto key : x.retire) {
                CHECK(current.erase(key) == 1);
                area -= std::ldexp(1.0, -2 * unpackNodeId(key).level);
            }
            CHECK(area == 0.);
            for (const auto key : x.reveal) {
                NodeId node = unpackNodeId(key);
                while (node.level > 0) {
                    --node.level;
                    node.x >>= 1;
                    node.y >>= 1;
                    CHECK(!current.count(packNodeId(node)));
                }
            }
        }
        CHECK(current.size() == after.size());
        for (const auto& n : after) CHECK(current.count(packNodeId(n)) == 1);
        before = after;
    }
}

TEST(terrain_retargets_only_significant_camera_moves) {
    const Vec3d surface{0., 50005., 0.};
    CHECK(!shouldRetargetTerrain(surface, {50., 50040., 18.}, 50000.));
    CHECK(shouldRetargetTerrain(surface, {40000., 30000., 0.}, 50000.));
    CHECK(!shouldRetargetTerrain({0., 90000., 0.}, {0., 90500., 0.}, 50000.));
    CHECK(shouldRetargetTerrain({0., 90000., 0.}, surface, 50000.));
}

TEST(orbital_to_ground_arrivals_have_bounded_gapless_first_exchange) {
    LodParams params;
    params.radiusM = 637100.;
    params.maxLevel = 16;
    params.minLevel = 4;
    params.splitDistanceFactor = 1.18;
    params.horizonCulling = false;
    for (const auto dir : {normalized({.893, .213, -.391}), normalized({0.,1.,.04}),
                           normalized({-1.,.999999,-1.}), normalized({.001, -.001, .99})}) {
        std::vector<NodeId> desired;
        selectLeaves(dir*(params.radiusM+1.75), 0., params, desired);
        std::sort(desired.begin(), desired.end(), [=](const auto& a, const auto& b) {
            return dot(nodeCenterDirection(a),dir) > dot(nodeCenterDirection(b),dir);
        });
        std::unordered_set<uint64_t> original;
        for (auto n : desired) {
            while (n.level > params.minLevel) { --n.level; n.x >>= 1; n.y >>= 1; }
            original.insert(packNodeId(n));
        }
        const std::vector<uint64_t> shown(original.begin(), original.end());
        auto plan = planPatchExchanges(shown,desired);
        const size_t full = plan.front().reveal.size();
        const auto urgent = stageNearGround(plan,desired);
        CHECK(!urgent.empty());
        CHECK(plan.front().reveal.size() < full);
        CHECK(plan.front().reveal.size() <= 60);
        auto current = original;
        std::unordered_set<uint64_t> ready;
        for (const auto n : urgent) ready.insert(packNodeId(n));
        CHECK(ready.size() == urgent.size());
        const auto apply = [&current](const PatchExchange& swap) {
            double area = 0.;
            for (auto key : swap.retire) {
                CHECK(current.erase(key) == 1);
                area -= std::ldexp(1., -2*unpackNodeId(key).level);
            }
            for (auto key : swap.reveal) {
                CHECK(current.insert(key).second);
                area += std::ldexp(1., -2*unpackNodeId(key).level);
                auto n = unpackNodeId(key);
                while (n.level > 0) {
                    --n.level;
                    n.x >>= 1;
                    n.y >>= 1;
                    CHECK(!current.count(packNodeId(n)));
                }
            }
            CHECK(area == 0.);
        };
        for (auto& change : plan) {
            const bool early = std::all_of(change.reveal.begin(), change.reveal.end(),
                                           [&](uint64_t key) { return ready.count(key); });
            if (early) { apply(change); change.reveal.clear(); }
        }
        // Even at cube corners the view's actual leaf, rather than just
        // its coarse ancestor, must be here before the horizon completes.
        CHECK(current.count(packNodeId(nodeContaining(dir,params.maxLevel))) == 1);
        // A jump during handover must remain a valid input to the planner.
        auto restart = planPatchExchanges({current.begin(), current.end()},desired);
        const auto midway = current;
        for (auto& change : restart) apply(change);
        CHECK(current.size() == desired.size());
        current = midway;
        for (auto& change : plan) if (!change.reveal.empty()) apply(change);
        CHECK(current.size() == desired.size());
        for (auto n : desired) CHECK(current.count(packNodeId(n)));
    }
}

TEST(new_ground_fills_the_landing_neighbourhood_before_foot_detail) {
    LodParams params;
    params.radiusM = 637100.;
    params.maxLevel = 16;
    params.minLevel = 4;
    params.maxHeightM = 3800.;
    params.splitDistanceFactor = 1.18;
    for (const auto dir : {normalized({.893, .213, -.391}), normalized({0.,1.,.04}),
                           normalized({-1.,.999999,-1.}), normalized({.001,-.001,.99})}) {
        std::vector<NodeId> desired;
        selectLeaves(dir*(params.radiusM+12.),0.,params,desired);
        std::sort(desired.begin(),desired.end(),[=](const auto& a,const auto& b) {
            return dot(nodeCenterDirection(a),dir)>dot(nodeCenterDirection(b),dir);
        });
        for (const bool partial : {false, true}) {
            std::vector<uint64_t> visible;
            if (partial) {
                visible.push_back(packNodeId(desired.front()));
                visible.push_back(packNodeId(desired.back()));
            }
            auto plan = planPatchExchanges(visible,desired);
            const auto landing = stageLandingTiles(plan,visible,9);
            CHECK(landing.size() <= 12);
            if (!partial) {
                CHECK(!landing.empty());
                CHECK(std::find(landing.begin(),landing.end(),nodeContaining(dir,9))!=landing.end());
            }
            auto near = stageNearGround(plan,desired);
            std::unordered_set<uint64_t> current(visible.begin(),visible.end());
            std::unordered_set<uint64_t> ready;
            for (const auto n : landing) CHECK(ready.insert(packNodeId(n)).second);
            for (const auto n : near) CHECK(ready.insert(packNodeId(n)).second);
            const auto checkFrontier = [&current]() {
                for (auto key : current) {
                    auto n=unpackNodeId(key);
                    while (n.level > 0) {
                        --n.level; n.x>>=1; n.y>>=1;
                        CHECK(!current.count(packNodeId(n)));
                    }
                }
            };
            // Dependent leaves may have finished before their parent.
            std::reverse(plan.begin(),plan.end());
            for (int wave=0; wave<6; ++wave) {
                for (auto& swap : plan) {
                    if (swap.reveal.empty()) continue;
                    if (!swap.retire.empty() && !current.count(swap.retire.front())) continue;
                    if (wave < 2 && !std::all_of(swap.reveal.begin(),swap.reveal.end(),
                        [&](uint64_t key) { return ready.count(key); })) continue;
                    for (const auto key : swap.retire) CHECK(current.erase(key)==1);
                    for (const auto key : swap.reveal) CHECK(current.insert(key).second);
                    swap.reveal.clear();
                }
                checkFrontier();
                if (wave==0) {
                    for (auto seed : landing) CHECK(current.count(packNodeId(seed))==1);
                    // A new destination can arrive while the low-resolution
                    // terrain is displayed. Its planner must consume that state.
                    const auto restart = planPatchExchanges({current.begin(),current.end()},desired);
                    auto reset = current;
                    for (const auto& swap : restart) {
                        for (auto key : swap.retire) CHECK(reset.erase(key)==1);
                        for (auto key : swap.reveal) CHECK(reset.insert(key).second);
                    }
                    CHECK(reset.size()==desired.size());
                    for (auto leaf : desired) CHECK(reset.count(packNodeId(leaf))==1);
                }
            }
            CHECK(current.size()==desired.size());
            for (const auto n : desired) CHECK(current.count(packNodeId(n))==1);
        }
    }
}

TEST(arrival_first_wave_covers_the_skyline_before_surface_map_detail) {
    LodParams p;
    p.radiusM = 640000.;
    p.maxLevel = 16;
    p.minLevel = 4;
    p.maxHeightM = 3800.;
    p.splitDistanceFactor = 1.18;
    const auto valley = normalized({.878127888489217,.07035735322302682,-.4732243171107328});
    const auto east = normalized(cross({0.,0.,1.},valley));
    const auto hill = normalized(valley*p.radiusM + cross(valley,east)*3250. + east*1250.);
    for (const auto& dir : {hill, normalized({-.999999,1.,-1.}),normalized({0.,0.,1.})}) {
        for (const double altitude : {12.,1095.,7856.,26000.,117000.}) {
            std::vector<NodeId> leaves;
            selectLeaves(dir*(p.radiusM+altitude),0.,p,leaves);
            std::sort(leaves.begin(),leaves.end(),[&](const auto& a,const auto& b) {
                return dot(nodeCenterDirection(a),dir)>dot(nodeCenterDirection(b),dir);
            });
            for (const size_t count : {0u, 1u, 9u}) {
                std::vector<uint64_t> shown;
                for (size_t i=0; i<count; ++i) shown.push_back(packNodeId(leaves[i]));
                auto changes = planPatchExchanges(shown,leaves);
                if (altitude<1200.) {
                    stageLandingTiles(changes,shown,p.maxLevel-7);
                    stageNearGround(changes,leaves);
                }
                const auto initial = stageHorizon(changes,shown,altitude>.1*p.radiusM?2:altitude>.02*p.radiusM?3:5);
                std::unordered_set<uint64_t> visible(shown.begin(),shown.end());
                for (const auto& n : initial) CHECK(visible.insert(packNodeId(n)).second);
                if (count==0 && dot(dir,hill)>.999) {
                    std::printf("Arden height %.0fm, first %zu, target %zu\n",altitude,initial.size(),leaves.size());
                }
                CHECK(!initial.empty());
                if (count==0) CHECK(initial.size()*2 < leaves.size());
                for (const auto& leaf : leaves) {
                    auto n = leaf;
                    int layers = 0;
                    for (;;) {
                        if (visible.count(packNodeId(n))) ++layers;
                        if (!n.level) break;
                        --n.level;
                        n.x >>= 1; n.y >>= 1;
                    }
                    CHECK(layers==1);
                }
                // Any turn or retarget must be legal during the very first wave.
                auto retarget = planPatchExchanges({visible.begin(),visible.end()},leaves);
                for (const auto& c : retarget) {
                    for (auto k : c.retire) CHECK(visible.erase(k)==1);
                    for (auto k : c.reveal) CHECK(visible.insert(k).second);
                }
                CHECK(visible.size()==leaves.size());
                visible = {shown.begin(),shown.end()};
                for (const auto& c : changes) {
                    for (auto k : c.retire) CHECK(visible.erase(k)==1);
                    for (auto k : c.reveal) CHECK(visible.insert(k).second);
                }
                CHECK(visible.size()==leaves.size());
                for (const auto& leaf : leaves) CHECK(visible.count(packNodeId(leaf))==1);
            }
        }
    }
}

TEST(horizon_siblings_cannot_strand_arriving_walkers) {
    LodParams p;
    p.radiusM=640000.;
    p.maxLevel=16;
    p.minLevel=4;
    p.maxHeightM=3800.;
    p.splitDistanceFactor=1.18;
    std::vector<size_t> costs;
    size_t previouslyBlocked=0;
    // Include the Arden trail, exact and near cube seams and a spiral of
    // landings on both hemispheres. Results depend on the sibling counts.
    std::vector<Vec3d> sites{
        normalized({.878127888489217,.07035735322302682,-.4732243171107328}),
        normalized({1.,1.,1.}), normalized({-.999999,1.,-1.}), {0.,0.,1.}};
    for (int j=0; j<60; ++j) {
        const double z=(j+.5)/30.-1.;
        const double r=std::sqrt(1.-z*z);
        sites.push_back({r*std::cos(j*2.39996),r*std::sin(j*2.39996),z});
    }
    for (auto dir:sites) {
        std::vector<NodeId> leaves;
        selectLeaves(dir*(p.radiusM+338.),337.,p,leaves);
        std::sort(leaves.begin(),leaves.end(),[&](auto a,auto b) {
            return dot(nodeCenterDirection(a),dir)>dot(nodeCenterDirection(b),dir);
        });
        CHECK(leaves.size()>100);
        for (int option=0; option<3; ++option) {
            std::vector<uint64_t> visible;
            if (option==1) {
                for (int i=0; i<4; ++i) visible.push_back(packNodeId(leaves[i]));
            }
            if (option==2) {
                NodeId n=leaves.front();
                while (n.level>5) { --n.level; n.x>>=1; n.y>>=1; }
                visible.push_back(packNodeId(n));
            }
            auto plan=planPatchExchanges(visible,leaves);
            auto local=stageLandingTiles(plan,visible,9);
            auto prior=plan;
            const auto oldPath=stageNearGround(prior,leaves);
            const auto oldHorizon=stageHorizon(prior,visible,5);
            const auto seedCount=local.size();
            auto horizon=stageHorizon(plan,visible,5);
            auto path=stageNearGround(plan,leaves);
            local.insert(local.end(),path.begin(),path.end());
            const auto first=landingAccess(plan,leaves);
            costs.push_back(first.size());
            std::unordered_set<uint64_t> ready;
            for (auto n:first) CHECK(ready.insert(packNodeId(n)).second);
            const auto insertions=[&](const auto& list) {
                for (auto n:list) ready.insert(packNodeId(n));
            };
            const auto advance=[&](std::vector<PatchExchange> changes,bool complete) {
                std::unordered_set<uint64_t> shown(visible.begin(),visible.end());
                // Jobs finish out of order. No child can be displayed
                // before the coarse ancestor it retires exists.
                bool moved;
                do {
                    moved=false;
                    for (auto it=changes.rbegin(); it!=changes.rend(); ++it) {
                        auto& c=*it;
                        if (c.reveal.empty()) continue;
                        if (!std::all_of(c.retire.begin(),c.retire.end(),
                            [&](uint64_t k) { return shown.count(k); })) continue;
                        if (!complete && !std::all_of(c.reveal.begin(),c.reveal.end(),
                            [&](uint64_t k) { return ready.count(k); })) continue;
                        for (auto k:c.retire) CHECK(shown.erase(k)==1);
                        for (auto k:c.reveal) CHECK(shown.insert(k).second);
                        c.reveal.clear();
                        moved=true;
                    }
                } while (moved);
                for (auto k:shown) {
                    NodeId n=unpackNodeId(k);
                    while (n.level) {
                        --n.level; n.x>>=1; n.y>>=1;
                        CHECK(shown.count(packNodeId(n))==0);
                    }
                }
                return shown;
            };
            const auto nearest=[&](const auto& shown) {
                for (int i=0; i<9; ++i) if (!shown.count(packNodeId(leaves[i]))) return false;
                return true;
            };
            CHECK(nearest(advance(plan,false)));
            insertions(local);
            insertions(horizon);
            CHECK(nearest(advance(plan,false)));
            ready.clear();
            for (size_t i=0;i<seedCount;++i) ready.insert(packNodeId(local[i]));
            insertions(oldPath);
            insertions(oldHorizon);
            if (!nearest(advance(prior,false))) ++previouslyBlocked;
            auto all=advance(plan,true);
            CHECK(all.size()==leaves.size());
            for (auto leaf:leaves) CHECK(all.count(packNodeId(leaf))==1);
        }
    }
    std::sort(costs.begin(),costs.end());
    std::printf("Footing %zu landings, old order blocked %zu, priority median %zu max %zu\n",
                costs.size(),previouslyBlocked,costs[costs.size()/2],costs.back());
    CHECK(previouslyBlocked>0);
    CHECK(costs[costs.size()/2]<64);
    CHECK(costs.back()<=160);
}


TEST(first_flyby_keeps_both_bay_detail_and_the_horizon_ring) {
    LodParams p;
    p.radiusM=640000.;
    p.maxLevel=16;
    p.minLevel=4;
    p.maxHeightM=3800.;
    p.splitDistanceFactor=1.18;
    const auto valley=normalized({.878127888489217,.07035735322302682,-.4732243171107328});
    const auto east=normalized(cross({0.,0.,1.},valley));
    const auto inlet=normalized(valley*p.radiusM+cross(valley,east)*3250.+east*1250.);
    for (auto dir : {inlet,normalized({1.,1.,1.}),normalized({1.,-1.,0.}),Vec3d{0.,0.,1.}}) {
        for (double agl : {1200.,1640.,1995.,3220.,5500.,8190.}) {
            std::vector<NodeId> leaves;
            selectLeaves(dir*(p.radiusM+agl),0.,p,leaves);
            std::sort(leaves.begin(),leaves.end(),[&](auto a,auto b) {
                return dot(nodeCenterDirection(a),dir)>dot(nodeCenterDirection(b),dir);
            });
            auto plan=planPatchExchanges({},leaves);
            const auto far=stageHorizon(plan,{},5);
            CHECK(!far.empty());
            const auto near=stageNearGround(plan,leaves);
            const auto priority=landingAccess(plan,leaves);
            std::unordered_set<uint64_t> ready,shown;
            CHECK(priority.size()<leaves.size()/2);
            for (auto n:priority) CHECK(ready.insert(packNodeId(n)).second);
            // The first part of the actual job queue, before adding any
            // distant parent. Then the stand-ins and finally all details.
            for (int wave=0;wave<3;++wave) {
                if (wave==1) {
                    for (auto n:far) ready.insert(packNodeId(n));
                    for (auto n:near) ready.insert(packNodeId(n));
                }
                if (wave==2) for (auto leaf:leaves) ready.insert(packNodeId(leaf));
                for (auto& c:plan) {
                    if (c.reveal.empty()) continue;
                    if (!std::all_of(c.reveal.begin(),c.reveal.end(),
                        [&](uint64_t k){ return ready.count(k); })) continue;
                    for (auto k:c.retire) CHECK(shown.erase(k)==1);
                    for (auto k:c.reveal) CHECK(shown.insert(k).second);
                    c.reveal.clear();
                }
                for (size_t i=0; i<9; ++i) CHECK(shown.count(packNodeId(leaves[i]))==1);
                if (wave==1) {
                    for (auto leaf:leaves) {
                        int count=0;
                        for (;;) {
                            if (shown.count(packNodeId(leaf))) ++count;
                            if (leaf.level==0) break;
                            --leaf.level; leaf.x>>=1; leaf.y>>=1;
                        }
                        CHECK(count==1);
                    }
                }
            }
            CHECK(shown.size()==leaves.size());
            for (auto n:leaves) CHECK(shown.count(packNodeId(n))==1);
            if (dot(dir,inlet)>.999999) std::printf("Coast at %.0fm AGL, L%d after %zu, skyline %zu of %zu tiles\n",
                agl,int(leaves[0].level),priority.size(),far.size(),leaves.size());
        }
    }
}

