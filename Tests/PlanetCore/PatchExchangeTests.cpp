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

namespace {
using Keys = std::unordered_set<uint64_t>;
using Leaves = std::vector<NodeId>;
constexpr double radius = 640000.;
const Vec3d valley = normalized({.878127888489217,.07035735322302682,-.4732243171107328});

LodParams arden() {
    return {radius,0.,13562.,4,16,1.18,true};
}

Leaves view(const Vec3d& dir, double agl, const LodParams& p) {
    Leaves leaves;
    constexpr double ground=337.;
    selectLeaves(dir*(p.radiusM+ground+agl),ground,p,leaves);
    orderTerrainLeaves(leaves,dir,p.maxLevel);
    CHECK(!leaves.empty());
    CHECK(leaves.front()==eyeLeaf(dir,agl,p));
    CHECK(leaves.front()==nodeContaining(dir,leaves.front().level));
    return leaves;
}

int covers(const Keys& keys, NodeId n) {
    int result=0;
    for (;;) {
        result+=int(keys.count(packNodeId(n)));
        if (n.level==0) return result;
        --n.level; n.x>>=1; n.y>>=1;
    }
}

void checkFrontier(const Keys& keys) {
    for (auto k:keys) CHECK(covers(keys,unpackNodeId(k))==1);
}

double area(uint64_t key) { return std::ldexp(1.,-2*unpackNodeId(key).level); }

struct Stream {
    Keys shown;
    Keys ready;
    TerrainPlan plan;
    size_t done=0;

    int publish(bool sameArea=false) {
        const auto count=publishTerrain(plan.exchanges,6,
            [&](uint64_t k) { return shown.count(k); },
            [&](uint64_t k) { return ready.count(k); },
            [&](const PatchExchange& change) {
                double delta=0.;
                for (auto k:change.retire) {
                    CHECK(shown.erase(k)==1);
                    delta-=area(k);
                }
                for (auto k:change.reveal) {
                    CHECK(ready.erase(k)==1);
                    CHECK(shown.insert(k).second);
                    delta+=area(k);
                }
                if (sameArea) CHECK(delta==0.);
            });
        done+=size_t(count);
        return count;
    }

    void finish(const Leaves& leaves,bool sameArea=false) {
        for (const auto& x:plan.exchanges) ready.insert(x.reveal.begin(),x.reveal.end());
        while (publish(sameArea)) {}
        CHECK(done==plan.exchanges.size());
        CHECK(ready.empty());
        CHECK(shown.size()==leaves.size());
        for (auto n:leaves) CHECK(shown.count(packNodeId(n)));
    }
};
}

TEST(terrain_retargets_depend_on_clearance_and_pending_work) {
    const Vec3d start{0.,50005.,0.};
    CHECK(!shouldRetargetTerrain(start,{12.,50005.,0.},50000.,16.,true));
    CHECK(shouldRetargetTerrain(start,{24.,50005.,0.},50000.,16.,true));
    CHECK(!shouldRetargetTerrain(start,{24.,50005.,0.},50000.,16.,false));
    CHECK(shouldRetargetTerrain(start,{40.,50005.,0.},50000.,16.,false));
    CHECK(shouldRetargetTerrain(start,{700.,50005.,0.},50000.,16.,false));
    CHECK(!shouldRetargetTerrain({0.,90000.,0.},{0.,90500.,0.},50000.,16.,true));
    CHECK(shouldRetargetTerrain({0.,90000.,0.},start,50000.,16.,false));
    CHECK(shouldRetargetTerrain({0.,55005.,0.},{50.,55005.,0.},55000.,16.,false));
}

TEST(powered_approach_keeps_one_surface_when_the_pilot_reverses_course) {
    constexpr double ground=337., r=radius+ground, edge=15.34;
    const auto p=arden();
    const auto right=normalized(cross(valley,{0.,0.,1.}));
    const auto start=valley*(r+1300.);
    CHECK(length(projectTerrainEye(start,right*7.,r,edge)-start)==0.);
    CHECK(std::abs(length(projectTerrainEye(start,-valley*3400.,r,edge))-r-650.)<1.e-6);
    Stream s;
    auto leaves=view(valley,1300.,p);
    for (auto n:leaves) s.shown.insert(packNodeId(n));
    Vec3d eye=start;
    for (int tick=0;tick<100;++tick) {
        const auto forward=tick<40 || tick>80 ? right : -right;
        const auto v=forward*(tick<60 ? 230. : 88.)-normalized(eye)*(tick<60 ? 95. : 17.);
        eye=eye+v*.2;
        const ArrivalView forecast{projectTerrainEye(eye,v,r,edge),ground};
        CHECK(length(forecast.positionM-eye)<=.70*length(v)+1.e-6);
        CHECK(length(forecast.positionM)>=r);
        selectLeaves(eye,ground,p,leaves,&forecast);
        const auto direction=normalized(eye);
        orderTerrainLeaves(leaves,direction,p.maxLevel,&forecast);
        CHECK(leaves.front()==nodeContaining(direction,leaves.front().level));
        s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,5);
        s.done=0;
        Keys needed,queued;
        for (auto n:leaves) needed.insert(packNodeId(n));
        for (const auto& x:s.plan.exchanges) {
            needed.insert(x.retire.begin(),x.retire.end());
            queued.insert(x.reveal.begin(),x.reveal.end());
        }
        std::erase_if(s.shown,[&](auto k){ return !needed.count(k); });
        std::erase_if(s.ready,[&](auto k){ return !queued.count(k); });
        // Simulate a small, changing worker budget and delayed neighbours.
        int budget=8+tick%9;
        for (const auto& x:s.plan.exchanges) for (auto key:x.reveal) {
            if (budget && (key+tick)%5!=0 && s.ready.insert(key).second) --budget;
        }
        for (int frame=0;frame<3;++frame) {
            s.publish();
            CHECK(covers(s.shown,nodeContaining(direction,p.maxLevel))==1);
        }
        checkFrontier(s.shown);
    }
    s.finish(leaves);
}

TEST(merges_fill_missing_children_before_refining_distant_slopes) {
    const NodeId full{2,5,2,4}, partial{2,5,2,5};
    const auto a=packNodeId(full), b=packNodeId(partial);
    std::vector<uint64_t> children;
    for (uint32_t y=8;y<=9;++y) for (uint32_t x=4;x<=5;++x)
        children.push_back(packNodeId({2,6,x,y}));
    CHECK(!fillsTerrainHole({{a},children}));
    CHECK(!fillsTerrainHole({children,{a}}));
    CHECK(!fillsTerrainHole({{},children}));
    CHECK(fillsTerrainHole({{a},{}}));
    const auto corner=packNodeId({2,7,8,20});
    CHECK(fillsTerrainHole({{b},{corner}}));
    children.push_back(corner);
    // Put the fully covered merge beyond the eye ring.
    Leaves desired;
    for (uint32_t i=0;i<9;++i) {
        desired.push_back({3,5,i,9});
        children.push_back(packNodeId(desired.back()));
    }
    desired.push_back(full);
    desired.push_back(partial);
    Stream s;
    s.shown.insert(children.begin(),children.end());
    s.plan=planTerrainStream(children,desired,5);
    CHECK(s.plan.coverEnd==1);
    const auto& first=s.plan.exchanges.front();
    CHECK(first.retire==std::vector<uint64_t>{corner});
    CHECK(first.reveal==std::vector<uint64_t>{b});
    s.finish(desired);
}

TEST(arrival_on_foot_draws_the_near_ground_first_and_no_stand_in_overlaps) {
    const auto p=arden();
    for (const Vec3d& at : {valley, normalized(Vec3d{1.,1.,.98}), normalized(Vec3d{-.2,.9,.4})}) {
        const auto leaves=view(at,1.7,p);
        const size_t near=std::min<size_t>(40,leaves.size());
        for (const bool turned : {false,true}) {
            Stream s;
            // Half the ground still lies there from before a turn, or none at all.
            if (turned) for (size_t i=0;i<leaves.size();i+=2) s.shown.insert(packNodeId(leaves[i]));
            s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,5,near,4);
            // The near ground heads the plan, each patch by itself and nothing far among it.
            size_t missing=0;
            for (size_t i=0;i<near;++i) missing+=!s.shown.count(packNodeId(leaves[i]));
            for (size_t i=0,next=0;i<missing;++i,++next) {
                while (s.shown.count(packNodeId(leaves[next]))) ++next;
                CHECK(s.plan.exchanges[i].reveal==std::vector<uint64_t>{packNodeId(leaves[next])});
                CHECK(s.plan.exchanges[i].retire.empty());
            }
            // Whatever comes back from the workers, and in whatever order, no two patches lie over one another.
            std::vector<uint64_t> asked;
            for (const auto& x:s.plan.exchanges) asked.insert(asked.end(),x.reveal.begin(),x.reveal.end());
            for (size_t i=0;i<asked.size();++i) {
                s.ready.insert(asked[(i*7919)%asked.size()]);
                if (i%40==0) { while (s.publish()) {} checkFrontier(s.shown); }
            }
            s.finish(leaves);
        }
    }
}

TEST(jump_spool_retains_both_horizons_and_picks_the_two_camera_tiles_first) {
    const auto p=arden();
    const Vec3d corner=normalized({1.,1.,1.});
    const auto verify=[](const Leaves& requested,const Keys& joint) {
        for (const NodeId n:requested) {
            // The joint view may refine a patch but cannot remove any
            // part of it, even where the other eye clips the horizon.
            const auto descendants=[&](auto&& self,NodeId node)->bool {
                if (joint.count(packNodeId(node))) return true;
                if (node.level>=16) return false;
                for (unsigned i=0;i<4;++i) {
                    if (!self(self,{node.face,uint8_t(node.level+1),2*node.x+i%2,2*node.y+i/2})) return false;
                }
                return true;
            };
            CHECK(descendants(descendants,n));
        }
    };
    for (const Vec3d from : {valley,corner}) {
        for (const Vec3d to : {from,-from,normalized(from+Vec3d{0.,.33,.15}),normalized({-.3,.92,.77})}) {
            for (double agl:{2.,3000.,200000.}) {
                const auto here=view(from,agl,p), there=view(to,200000.,p);
                const ArrivalView arrival{to*(radius+337.+200000.),337.};
                Leaves combined;
                selectLeaves(from*(radius+337.+agl),337.,p,combined,&arrival);
                orderTerrainLeaves(combined,from,p.maxLevel,&arrival);
                Keys joint;
                for (auto n:combined) CHECK(joint.insert(packNodeId(n)).second);
                checkFrontier(joint);
                verify(here,joint);
                verify(there,joint);
                CHECK(combined.front()==nodeContaining(from,combined.front().level));
                const auto destination=combined.front()==nodeContaining(to,combined.front().level)
                    ? combined.front() : combined[1];
                CHECK(destination==nodeContaining(to,destination.level));
                Stream s;
                for (auto n:here) s.shown.insert(packNodeId(n));
                s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},combined,2);
                s.finish(combined);
            }
        }
    }
}

TEST(cold_landing_schedules_true_eye_before_any_temporary_ancestor) {
    const auto p=arden();
    std::vector<Vec3d> sites{valley,normalized({1.,1.,1.}),normalized({-.999999,1.,-1.}),{0.,0.,1.}};
    for (int j=0; j<60; ++j) {
        const double z=(j+.5)/30.-1.;
        const double r=std::sqrt(1.-z*z);
        sites.push_back({r*std::cos(j*2.39996),r*std::sin(j*2.39996),z});
    }
    for (auto dir:sites) {
        const auto leaves=view(dir,1.8,p);
        for (int option=0;option<3;++option) {
            Stream s;
            if (option==1) for (size_t i=1;i<5;++i) s.shown.insert(packNodeId(leaves[i]));
            if (option==2) s.shown.insert(packNodeId(leaves.front()));
            s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,5);
            const auto eye=packNodeId(leaves.front());
            if (!s.shown.count(eye)) {
                CHECK(s.plan.exchanges.front().retire.empty());
                CHECK(s.plan.exchanges.front().reveal==std::vector<uint64_t>{eye});
                s.ready.insert(eye);
                CHECK(s.publish()==1);
                CHECK(s.shown.count(eye));
            }
            for (int i=0;i<9;++i) {
                const auto key=packNodeId(leaves[i]);
                if (!s.shown.count(key)) s.ready.insert(key);
            }
            while (s.publish()) {}
            for (int i=0;i<9;++i) CHECK(s.shown.count(packNodeId(leaves[i])));
            s.finish(leaves);
        }
    }
}

TEST(whole_horizon_is_disjoint_during_flight_and_after_a_partial_restart) {
    for (auto dir : {valley,normalized({1.,1.,1.}),normalized({1.,-1.,0.}),Vec3d{0.,0.,1.}}) {
        for (double agl : {2.,80.,345.,1095.,1200.,3220.,8190.,8300.,26000.,150000.}) {
            const auto leaves=view(dir,agl,arden());
            for (size_t cached : {0u,1u,9u}) {
                Stream s;
                for (size_t i=0;i<cached;++i) s.shown.insert(packNodeId(leaves[i]));
                const int level=agl>.10*radius ? 2 : agl>.02*radius ? 3 : 5;
                s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,level);
                CHECK(s.plan.coverEnd>0);
                CHECK(s.plan.coverEnd<leaves.size());
                // Even children that have already finished must wait for
                // their parent before they can draw into its footprint.
                for (size_t i=s.plan.coverEnd;i<s.plan.exchanges.size();++i) {
                    for (auto k:s.plan.exchanges[i].reveal) CHECK(s.ready.insert(k).second);
                }
                CHECK(!s.publish());
                s.ready.clear();
                for (size_t i=0;i<s.plan.coverEnd;++i) {
                    const auto& seed=s.plan.exchanges[i];
                    CHECK(seed.retire.empty());
                    for (auto k:seed.reveal) CHECK(s.ready.insert(k).second);
                }
                while (s.publish()) {}
                checkFrontier(s.shown);
                for (auto n:leaves) CHECK(covers(s.shown,n)==1);
                Stream restarted;
                restarted.shown=s.shown;
                restarted.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,level);
                restarted.finish(leaves);
                s.finish(leaves);
            }
        }
    }
}

TEST(orbital_parent_refines_in_bounded_steps_without_holes_or_overlap) {
    auto p=arden();
    p.horizonCulling=false;
    for (auto dir : {valley,normalized({.893,.213,-.391}),normalized({0.,1.,.04}),
                     normalized({-1.,.999999,-1.}),normalized({.001,-.001,.99})}) {
        const auto leaves=view(dir,1.75,p);
        Stream s;
        for (auto n:leaves) {
            while (n.level>p.minLevel) { --n.level; n.x>>=1; n.y>>=1; }
            s.shown.insert(packNodeId(n));
        }
        s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,5);
        const auto eye=packNodeId(leaves.front());
        int uploads=0;
        for (auto& c:s.plan.exchanges) {
            if (s.shown.count(eye)) break;
            CHECK(c.reveal.size()<=8);
            for (auto k:c.reveal) { CHECK(s.ready.insert(k).second); ++uploads; }
            CHECK(s.publish(true)==1);
            CHECK(covers(s.shown,leaves.front())==1);
            checkFrontier(s.shown);
        }
        CHECK(s.shown.count(eye));
        CHECK(uploads<=48);
        s.finish(leaves,true);
    }
}

TEST(ready_large_split_wins_before_unrelated_horizon_seeds) {
    const auto leaves=view(valley,2.,arden());
    Stream s;
    s.shown.insert(packNodeId(nodeContaining(valley,5)));
    s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,5);
    const auto first=s.plan.exchanges.front();
    CHECK(first.retire.size()==1);
    CHECK(first.reveal.size()+first.retire.size()>6);
    for (const auto& x:s.plan.exchanges) if (x.retire.empty()) s.ready.insert(x.reveal.front());
    CHECK(!s.ready.empty());
    for (auto k:first.reveal) s.ready.insert(k);
    CHECK(s.publish()==1);
    for (auto k:first.reveal) CHECK(s.shown.count(k));
    s.finish(leaves);
}

TEST(shuffled_worker_completion_and_rapid_turns_converge) {
    const auto p=arden();
    Stream s;
    for (auto dir : {valley,normalized({1.,1.,1.}),normalized({-1.,.1,-.3})}) {
        const auto leaves=view(dir,35.,p);
        s.plan=planTerrainStream({s.shown.begin(),s.shown.end()},leaves,5);
        Keys inUse;
        for (auto n:leaves) inUse.insert(packNodeId(n));
        for (auto& c:s.plan.exchanges) inUse.insert(c.retire.begin(),c.retire.end());
        std::erase_if(s.shown,[&](auto k) { return !inUse.count(k); });
        s.ready.clear();
        s.done=0;
        for (const auto& x:s.plan.exchanges) for (auto k:x.reveal) CHECK(s.ready.insert(k).second);
        std::reverse(s.plan.exchanges.begin(),s.plan.exchanges.end());
        for (int frame=0;frame<18;++frame) {
            CHECK(s.publish()>0);
            checkFrontier(s.shown);
        }
    }
    s.finish(view(normalized({-1.,.1,-.3}),35.,p));
}

// Down along a straight path the foreseen place is the same from the first moment to the last, over sloping ground too, and nothing is
// foreseen where no landing is under way.
TEST(ForeseenLandingHoldsStillAndIsTrue) {
    const double r=640000.;
    const Vec3d foot=normalized(Vec3d(.4,-.6,.5)), side=normalized(cross(foot,{0.,0.,1.}));
    const auto height=[&](const Vec3d& d) { return 200.+.12*r*dot(d-foot,side); };
    const Vec3d down=normalized(side*.8-foot*.6), end=foot*(r+200.);
    for (double togo=6000.; togo>60.; togo*=.7) {
        const Vec3d eye=end-down*togo;
        const double clear=length(eye)-r-height(normalized(eye));
        ArrivalView at;
        CHECK(foreseenLanding(eye,down*std::max(20.,togo*.06),clear,r,height,at));
        const double off=length(normalized(at.positionM)-foot)*r;
        CHECK(off<.03*togo+1.);
        CHECK(std::abs(at.groundHeightM-height(normalized(at.positionM)))<1.e-6);
        CHECK(length(at.positionM)>r+at.groundHeightM+1.9);
    }
    ArrivalView none;
    const Vec3d high=foot*(r+1200.);
    CHECK(!foreseenLanding(high,side*300.,1000.,r,height,none));
    CHECK(!foreseenLanding(high,foot*80.,1000.,r,height,none));
    CHECK(!foreseenLanding(foot*(r+90200.),foot*-900.,90000.,r,height,none));
    CHECK(!foreseenLanding(high,Vec3d(0.,0.,0.),1000.,r,height,none));
}
