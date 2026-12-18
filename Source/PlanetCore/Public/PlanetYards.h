// Grading outside the city heightfield. Units are metres on the site's
// east/north tangent plane. Built once, then shared by terrain readers.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace planet {

struct YardFooting {
    double east, north, floor;
    double halfX, halfY, cosYaw, sinYaw;
    double slopeE, slopeN;
    double apron, blend;
};

struct YardLevel {
    double floor = 0.;
    double share = 0.;
};

class YardGrading {
    // A compact index avoids testing all the yards at every vertex. At
    // one cell per 24 m the populated cells usually cover a single yard.
    static constexpr int side = 104;
    static constexpr double pitch = 24.;
    std::vector<std::vector<uint32_t>> bins;
    std::vector<YardFooting> planes;
    double reachM = 0.;

    static int cell(double metres) {
        return static_cast<int>(std::floor(metres / pitch)) + side/2;
    }

public:
    YardGrading() : bins(side*side) {}

    bool add(const YardFooting& p) {
        const double radius = std::hypot(p.halfX,p.halfY) + p.apron + p.blend;
        if (!(radius < pitch*side/2 && p.halfX>0. && p.halfY>0. && p.apron>=0. && p.blend>0. &&
              std::abs(p.east)+radius<pitch*side/2 && std::abs(p.north)+radius<pitch*side/2 &&
              std::abs(p.cosYaw*p.cosYaw+p.sinYaw*p.sinYaw-1.)<1.e-5 &&
              std::isfinite(p.floor) && std::isfinite(p.slopeE) && std::isfinite(p.slopeN))) return false;
        const uint32_t id = static_cast<uint32_t>(planes.size());
        planes.push_back(p);
        for (int j=cell(p.north-radius);j<=cell(p.north+radius);++j) {
            for (int i=cell(p.east-radius);i<=cell(p.east+radius);++i) {
                bins[j*side+i].push_back(id);
            }
        }
        reachM = std::max(reachM,std::hypot(p.east,p.north)+radius);
        return true;
    }

    double reach() const { return reachM; }
    size_t count() const { return planes.size(); }

    YardLevel sample(double e, double n) const {
        if (!(std::abs(e)<pitch*side/2 && std::abs(n)<pitch*side/2)) return {};
        const auto& near = bins[cell(n)*side+cell(e)];
        double floor = 0., total = 0., share = 0.;
        for (const auto id : near) {
            const auto& p = planes[id];
            const double de = e-p.east, dn = n-p.north;
            const double a = std::max(0.,std::abs(de*p.cosYaw+dn*p.sinYaw)-p.halfX);
            const double b = std::max(0.,std::abs(dn*p.cosYaw-de*p.sinYaw)-p.halfY);
            const double q = a*a+b*b;
            if (q>=(p.apron+p.blend)*(p.apron+p.blend)) continue;
            const double u = 1.-std::max(0.,(std::sqrt(q)-p.apron)/p.blend);
            const double w = u*u*(3.-2.*u);
            const double h = p.floor+de*p.slopeE+dn*p.slopeN;
            // Adjacent blend skirts must not pull a pole out of its bed.
            // A smooth union through the exact parts of overlapping patches
            // favours the higher footing, with no row-order dependence.
            if (w>=1.) {
                floor = share==1. ? std::max(floor,h) : h;
                share = 1.;
                total = 1.;
            } else if (share<1.) {
                const double weight = w*w/(1.-w);
                floor += weight*h;
                total += weight;
                share = std::max(share,w);
            }
        }
        return {total>0. ? floor/total : 0.,share};
    }
};

} // namespace planet
