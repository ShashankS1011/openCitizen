#pragma once

#include "PlanetMeadowGrid.h"
#include "PlanetSizes.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>

// Only the optical continuation changes. The existing generator owns real
// trees, their transforms, allocation, collision and retirement.
namespace planet::grove {

inline constexpr int level = kArdenRadiusM > 830000. ? 11 : 10; // two above the cells trees are planted in (GroveTests)
inline constexpr int side = 1 << level;
inline constexpr double radiusM = kArdenRadiusM;
inline constexpr double transitionS = .34;
inline constexpr double guardM = 18000.;

// Expected square metres of the projected alder image at full site
// probability. The broadleaf occlusion fractions are measured on twelve
// independent alpha-tested LOD0 trees, not measured on the Black Alder kit.
// Dimensions come from each loaded alder mesh in metres, before shapeTree.
// (.8^2 + .8*1.35 + 1.35^2)/3 is E[scale²] on a dense site.
struct Area {
    double sideM2=0., topM2=0., total=0.;
    void add(double x, double y, double z, double weight) {
        if (!(x>0. && y>0. && z>0. && weight>0.)) return;
        constexpr double scale2=1.30*1.30*(.8*.8+.8*1.35+1.35*1.35)/3.;
        sideM2+=weight*scale2*.4417*.5*(x+y)*z;
        topM2+=weight*scale2*.5478*x*y;
        total+=weight;
    }
    bool valid() const {
        return total>0. && std::isfinite(sideM2) && std::isfinite(topM2)
            && sideM2>total && topM2>total && sideM2<1200.*total && topM2<1200.*total;
    }
};

namespace detail {
inline int wrap(int x) { return (x+meadow::width)%meadow::width; }

inline void put(uint8_t* map, int face, int x, int y, uint8_t shade) {
    const int col=wrap(x), row=wrap(y);
    auto* main=map+meadow::width*(face*meadow::faceRows+1+row)+col;
    *main=std::max(*main,shade);
    // Guard rows for a bilinear lookup that wraps vertically inside each face.
    if (!row) main[meadow::width*meadow::width]=*main;
    if (row==meadow::width-1) main[-meadow::width*meadow::width]=*main;
}

// A tile along a genuine cube edge also lives just OUTSIDE its adjoining
// face. Copy by exact edge index so a flight across the seam samples the
// same two neighbours from either face. Adjacent corner diagonals use a
// symmetric maximum. A 128x128 wrap is vastly wider than the live region.
inline void stamp(uint8_t* map, const NodeId& cell, uint8_t shade) {
    const int x=int(cell.x), y=int(cell.y), f=int(cell.face);
    put(map,f,x,y,shade);
    const bool xe=x==0 || x==side-1, ye=y==0 || y==side-1;
    if (!(xe || ye)) return;
    Vec3d n,u,v;
    faceAxes(f,n,u,v);
    auto copy=[&](const Vec3d& target,const Vec3d& along,int k) {
        const int plane=directionToFaceUv(target).face;
        Vec3d adjacent,a,b;
        faceAxes(plane,adjacent,a,b);
        auto position=[&](const Vec3d& axis) {
            if (dot(axis,n)<-.5) return -1;
            if (dot(axis,n)>.5) return side;
            return dot(axis,along)>0. ? k : side-1-k;
        };
        const int i=position(a), j=position(b);
        put(map,plane,i,j,shade);
        if (xe && ye) put(map,plane,i>0?side:-1,j>0?side:-1,shade);
    };
    if (xe) copy(x ? u : u*(-1.),v,y);
    if (ye) copy(y ? v : v*(-1.),u,x);
    if (xe && ye) put(map,f,x?side:-1,y?side:-1,shade);
}
} // namespace detail

// One evolving byte per *committed* cell. Empty cells correctly suppress
// optical crowns as well. Only dirty or transitioning frames need an upload.
class Ring {
    struct Entry { double phase=0.; bool here=false; };
    std::map<uint64_t,Entry> seen;
public:
    void begin() { for (auto& p:seen) p.second.here=false; }
    void mark(const NodeId& cell) {
        if (cell.face<kFaceCount && cell.level==level && cell.x<side && cell.y<side)
            seen[packNodeId(cell)].here=true;
    }
    [[nodiscard]] bool write(uint8_t* dst, const Vec3d& eyeDir, double deltaS) {
        std::fill_n(dst,meadow::count,uint8_t(0));
        // Cap wall-clock delta through pauses and hitches. A reversed
        // handoff starts at its present phase, without a visible reset.
        const double step=std::clamp(deltaS,.0,1./30.)/transitionS;
        bool changing=false;
        for (auto it=seen.begin();it!=seen.end();) {
            const auto cell=unpackNodeId(it->first);
            auto& e=it->second;
            e.phase=std::clamp(e.phase+(e.here ? step : -step),0.,1.);
            if ((!e.here && e.phase<=0.) || length(nodeCenterDirection(cell)-eyeDir)*radiusM>guardM) {
                it=seen.erase(it);
                continue;
            }
            const double opacity=e.phase*e.phase*(3.-2.*e.phase);
            detail::stamp(dst,cell,uint8_t(std::lround(255.*opacity)));
            changing|=e.here ? e.phase<1. : e.phase>0.;
            ++it;
        }
        return changing;
    }
};
} // namespace planet::grove
