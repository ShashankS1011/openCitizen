// Real grass groups for measuring the complete field at a fixed camera.
// Geometry is in metres. Only the cube-sphere scatter grid changes the
// number of candidate sites per unit area. Distance never enters that rule.
#pragma once

#include "PlanetNoise.h"
#include "PlanetScatter.h"
#include <algorithm>
#include <array>

namespace planet::grass {

inline constexpr double pitch = 2.4;
inline constexpr int roots[] = {0,12,24,36,48,61,73,85,97};
inline constexpr double nominalSitesM2 = 13964./(28.8*28.8);

struct Lens {
    Vec3d eye, forward, right, up;
    double tx, ty, nx, ny;

    Lens(Vec3d origin, Vec3d x, Vec3d y, Vec3d z, double fov, double aspect)
        : eye(origin), forward(x), right(y), up(z) {
        tx = std::tan(fov*kPi/360.);
        ty = tx/aspect;
        nx = std::sqrt(1.+tx*tx);
        ny = std::sqrt(1.+ty*ty);
    }
    Vec3d camera(Vec3d p) const {
        p = p-eye;
        return {dot(p,forward),dot(p,right),dot(p,up)};
    }
    bool intersects(Vec3d p, double radius) const {
        const auto d = camera(p);
        return d.x >= -radius && std::abs(d.y) <= d.x*tx+radius*nx &&
               std::abs(d.z) <= d.x*ty+radius*ny;
    }
};

// A site on the displayed mesh owns the sum of the three interleaved
// layers, less any layers whose original cell is already resident. Use
// the same rounding as scatterCell, including the cubemap grid correction.
inline std::array<double,3> layerWeights(double radius) {
    const double spacingM[] = {.30,.48,.85};
    std::array<double,3> weights{};
    double total = 0.;
    for (int k=0; k<3; ++k) {
        const int level = levelForEdgeLength(radius,8.*(1<<k));
        const double edge = radius*kPi*.5/double(uint64_t(1)<<level);
        const double perM = std::max(1.,std::round(edge/spacingM[k]))/edge;
        weights[k] = perM*perM;
        total += weights[k];
    }
    for (double& w : weights) w /= total;
    return weights;
}

inline uint64_t key(int32_t x, int32_t y, uint32_t seed) {
    return mix64((uint64_t(uint32_t(x))<<32 | uint32_t(y)) ^ mix64(seed));
}

// Stochastic rounding is unbiased at all densities, including below the
// smallest mesh. A tile can require more than 97 tufts on a compressed
// cube face. Every full group is placed before rounding the remainder.
template <typename Emit>
inline void groups(double wanted, uint64_t hash, Emit emit) {
    int n=0;
    while (wanted >= roots[8]) {
        emit(8,n++);
        wanted -= roots[8];
    }
    if (!(wanted>0.)) return;
    int hi=1;
    while (roots[hi]<wanted) ++hi;
    const double part=(wanted-roots[hi-1])/(roots[hi]-roots[hi-1]);
    const int level = hi-int(hashToUnit(mix64(hash))>=part);
    if (level) emit(level,n);
}

struct Point2 { double x, y; };

// Horizontal projection of a displayed triangle, in units of tile pitch.
// Centre tests include shared edges. The caller owns the addressed-cell
// bitset, which also covers coincident boundaries between two terrain LODs.
template <typename Emit>
inline void raster(Point2 a, Point2 b, Point2 c, int halfExtent, Emit emit) {
    const int x0 = std::max(-halfExtent,int(std::ceil(std::min({a.x,b.x,c.x})-.5000001)));
    const int x1 = std::min(halfExtent,int(std::floor(std::max({a.x,b.x,c.x})-.4999999)));
    const int y0 = std::max(-halfExtent,int(std::ceil(std::min({a.y,b.y,c.y})-.5000001)));
    const int y1 = std::min(halfExtent,int(std::floor(std::max({a.y,b.y,c.y})-.4999999)));
    if (x0>x1 || y0>y1) return;
    const double bx=b.x-a.x, by=b.y-a.y, cx=c.x-a.x, cy=c.y-a.y;
    const double det=bx*cy-by*cx;
    if (std::abs(det)<1.e-12) return;
    const double inv=1./det;
    for (int y=y0; y<=y1; ++y) {
        const double py=y+.5-a.y;
        for (int x=x0; x<=x1; ++x) {
            const double px=x+.5-a.x;
            const double wb=(px*cy-py*cx)*inv, wc=(py*bx-px*by)*inv;
            const double wa=1.-wb-wc;
            if (std::min({wa,wb,wc})>=-1.e-8) emit(x,y,wa,wb,wc);
        }
    }
}

} // namespace planet::grass
