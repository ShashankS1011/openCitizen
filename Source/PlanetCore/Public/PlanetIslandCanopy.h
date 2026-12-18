// The Ocean tree scatter and the optical continuation use the same ecology.
#pragma once

#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"
#include "PlanetScatter.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace planet::island {
inline constexpr double spacingM = 8.4;
constexpr double lowWaterLimitM(double slopeDeg) { return slopeDeg < 10. ? 1.15 : .95; }
struct Grove {
    double chance = 0.;
    double suitability = 0.;
};

// The caller already knows the ground and its slope. No elevation samples here.
// Keep the precise operation order of the native tree accept/reject decision.
inline Grove grove(const TerrainModel& terrain, const Vec3d& dir, const TerrainSample& sample, double slopeDeg) {
    if (sample.underWater() || slopeDeg >= 30.) return {};
    const double above = heightAboveWaterM(sample);
    const double low = lowWaterLimitM(slopeDeg);
    if (above < low) return {};
    const auto climate = terrain.climateAt(dir, sample.heightM);
    const double warm = smoothstep(2.,9.,climate.temperatureC);
    if (warm <= .01) return {};
    const double coast = .30 + .70 * smoothstep(low,low+1.45,above);
    const double mild = 1. - smoothstep(22.,30.,slopeDeg);
    const uint32_t seed = terrain.params().seed + 8353u;
    const double r = terrain.radiusM();
    const double broad = gradientNoise3(dir*(r/135.),seed);
    const double fine = gradientNoise3(dir*(r/26.),seed+41u);
    const double cay = .38 + .52*smoothstep(-.28,.34,fine);
    const double island = .62 + .34*smoothstep(-.30,.28,broad*.60+fine*.40);
    const double cluster = lerpd(cay,island,smoothstep(4.5,16.,above));
    return {std::clamp(cluster*coast*mild*warm,0.,.94),mild*warm};
}

// Project each clearing onto the faces it intersects. This is game-thread
// data, rebuilt in a single pass only when building or landing footprints change.
// Angular coordinates are independent of the visible LOD and the world origin.
struct Point { double x, y; };
struct Quad {
    std::array<Point,4> p{};
    double x0=2., y0=2., x1=-2., y1=-2.;
    void extend(Point a) {
        x0=std::min(x0,a.x); y0=std::min(y0,a.y);
        x1=std::max(x1,a.x); y1=std::max(y1,a.y);
    }
    bool overlaps(const NodeBounds& b) const {
        return x1>=b.u0 && y1>=b.v0 && x0<=b.u0+b.size && y0<=b.v0+b.size;
    }
};
struct CutMap {
    int side=0;
    // (UV3 - origin) * scale indexes a square crop in this patch.
    float x=0.f,y=0.f,scale=0.f;
    std::vector<uint8_t> pixels;
};

struct Clearings {
    std::array<std::vector<Quad>,6> faces;
    void reset() { for(auto& face:faces) face.clear(); }

    void add(const std::array<Vec3d,4>& corners) {
        for(int face=0;face<6;++face) {
            Vec3d n,u,v;
            faceAxes(face,n,u,v);
            Quad q;
            bool valid=true;
            for (int i=0;i<4;++i) {
                const double d=dot(corners[i],n);
                if (d<=0.) { valid=false; break; }
                q.p[i]={std::atan2(dot(corners[i],u),d)*(4./kPi),
                        std::atan2(dot(corners[i],v),d)*(4./kPi)};
                q.extend(q.p[i]);
            }
            if (valid && q.x1>=-1. && q.y1>=-1. && q.x0<=1. && q.y0<=1.)
                faces[face].push_back(q);
        }
    }

    // No map on an unobstructed patch. Keep small pads intact within a big
    // patch by cropping to the occupied rectangle. Bound uploads to 256 KiB.
    CutMap raster(NodeId node, double radiusM) const {
        CutMap out;
        const NodeBounds b=nodeBounds(node);
        Quad bounds;
        for (const auto& q:faces[node.face]) {
            if (!q.overlaps(b)) continue;
            bounds.extend({q.x0,q.y0});
            bounds.extend({q.x1,q.y1});
        }
        if (bounds.x0>bounds.x1) return out;
        const double m=b.size/nodeEdgeLengthM(node,radiusM);
        const double x0=std::max(b.u0,bounds.x0)-3.*m, y0=std::max(b.v0,bounds.y0)-3.*m;
        const double x1=std::min(b.u0+b.size,bounds.x1)+3.*m, y1=std::min(b.v0+b.size,bounds.y1)+3.*m;
        const double span=std::max(x1-x0,y1-y0);
        out.side=8;
        while (out.side<512 && span>out.side*m*1.8) out.side*=2;
        out.x=float((x0-b.u0)/b.size);out.y=float((y0-b.v0)/b.size);out.scale=float(b.size/span);
        const int n=out.side;
        const double step=span/n;
        out.pixels.resize(size_t(n*n));
        auto clamp=[n](double at){return int(std::clamp(at,0.,double(n-1)));};
        for (const auto& q:faces[node.face]) {
            if (!q.overlaps(b)) continue;
            const int lx=clamp((q.x0-x0)/step),ly=clamp((q.y0-y0)/step);
            const int hx=clamp((q.x1-x0)/step),hy=clamp((q.y1-y0)/step);
            // Separating axes for an oriented rectangle and a square texel.
            // Mark any overlap, including a subpixel landing ramp.
            for (int y=ly;y<=hy;++y) for (int x=lx;x<=hx;++x) {
                const double px=x0+(x+.5)*step,py=y0+(y+.5)*step;
                bool left=false,right=false;
                for (int i=0;i<4;++i) {
                    const auto &a=q.p[i], &v=q.p[(i+1)&3];
                    const double dx=v.x-a.x,dy=v.y-a.y;
                    const double e=dx*(py-a.y)-dy*(px-a.x);
                    const double half=.5*step*(std::abs(dx)+std::abs(dy));
                    left|=e>half;right|=e< -half;
                }
                if (!(left && right)) out.pixels[size_t(y*n+x)]=255;
            }
        }
        return out;
    }
};
} // namespace planet::island
