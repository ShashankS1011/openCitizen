// Stagger the repeated crowns inside their original 2.4 m squares. Placement
// uses the same two triangles as the visible terrain. The density decision
// is made once at the original site, independent of the displaced pivot.
#pragma once
#include "PlanetGrassTiles.h"

namespace planet::grass::offsets {
struct Plan {Point2 offset; double spin;};

// Two perpendicular shears with independently stirred phases per species.
// Neighbours in the long dimension move together, avoiding empty rectangles.
// Remap the interpolation by its analytic CDF, keeping a uniform phase even
// between control points. Each coordinate stays inside the original square.
inline double shear(int along,int across,uint32_t salt) {
    const double q=along*(1./12.);
    const int k=int(std::floor(q));
    const double f=q-k;
    const double a=hashToUnit(key(k,across,salt));
    const double b=hashToUnit(key(k+1,across,salt));
    const double x=a+(b-a)*f;
    const double low=std::min(f,1.-f),high=1.-low;
    const double u=std::min(x,1.-x);
    const double cdf=u<low ? .5*u*u/(low*high) : (u-.5*low)/high;
    return std::copysign(.5-cdf,x-.5);
}

inline Plan plan(int x,int y,int type,int copy,uint64_t choice) {
    const uint32_t salt=uint32_t(type)*8278u+19u+uint32_t(copy)*93413u;
    const int turns=(int(choice&3u)+copy)&3;
    const double yaw=hashToUnit(mix64(choice^0xEC61513045ull^uint64_t(copy)))-.5;
    return {{shear(x,y,salt),shear(y,-x-123,salt)},turns*(kPi*.5)+yaw*(kPi*.15)};
}

struct Hit {
    int a,b,c;
    double wa,wb,wc;
    bool moved;
};

// Side is resolution+1. The two triangles in each row-major quad are
// (00,10,11) and (00,11,01) as in PlanetChunkMesh.cpp. The Get callback
// reads local Points[Index].Grid. No need to look up another chunk or
// displace onto a skirt. At a border, halve the shift until inside.
template<class Get>
inline Hit contact(int side,Get&& get,Hit origin,int x,int y,Point2 offset) {
    if (side < 2) return origin;
    constexpr double tolerance=1.e-8;
    const auto test=[&](int a,int b,int c,Point2 p,Hit& hit) {
        const auto u=get(a),v=get(b),w=get(c);
        const double ix=v.x-u.x,iy=v.y-u.y,jx=w.x-u.x,jy=w.y-u.y;
        const double det=ix*jy-iy*jx;
        if (std::abs(det)<1.e-12)return false;
        const double px=p.x-u.x,py=p.y-u.y;
        const double wb=(px*jy-py*jx)/det,wc=(ix*py-iy*px)/det;
        hit={a,b,c,1.-wb-wc,wb,wc,true};
        return true;
    };
    const auto inside=[&](const Hit& v){return v.wa>=-tolerance && v.wb>=-tolerance && v.wc>=-tolerance;};
    for(int retry=0;retry<3;retry++) {
        const Point2 target={x+.5+offset.x,y+.5+offset.y};
        Hit h=origin;
        if(!test(h.a,h.b,h.c,target,h))break;
        if(inside(h))return h;
        // A first-order inverse of the source triangle gives the logical
        // cell. Re-evaluate on that quad if a change in slope crossed an edge.
        for(int pass=0;pass<2;pass++) {
            const double i=(h.a%side)*h.wa+(h.b%side)*h.wb+(h.c%side)*h.wc;
            const double j=(h.a/side)*h.wa+(h.b/side)*h.wb+(h.c/side)*h.wc;
            if(i<0.||j<0.||i>=side-1||j>=side-1)break;
            const int a=int(j)*side+int(i);
            if(!test(a,a+1,a+side+1,target,h))break;
            if(inside(h))return h;
            if(!test(a,a+side+1,a+side,target,h))break;
            if(inside(h))return h;
        }
        offset.x*=.5;
        offset.y*=.5;
    }
    return origin;
}
} // namespace planet::grass::offsets

