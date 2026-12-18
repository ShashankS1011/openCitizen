// Exclude rooted vegetation and large stones from the same traffic corridors
// painted by Wayfield. Input coordinates are metres in the local survey frame.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace planet {

class TrackBed {
    struct Stroke {
        double x, y, dx, dy, invLength2, halfWidth;
    };
    // Tight index for a 3584 m square. One query touches a single bin
    // regardless of the number of routes or yards in the survey.
    static constexpr int side = 112;
    static constexpr double pitch = 32.;
    static constexpr double maxShoulder = 6.;
    std::vector<std::vector<uint32_t>> bins{side*side};
    std::vector<Stroke> strokes;

    static int cell(double metres) {
        return static_cast<int>(std::floor(metres / pitch)) + side/2;
    }

public:
    bool add(double x, double y, double endX, double endY, double halfWidth) {
        const double dx = endX-x, dy = endY-y;
        const double length2 = dx*dx+dy*dy;
        if (!(std::abs(x)<=1750. && std::abs(y)<=1750. && std::abs(endX)<=1750. &&
              std::abs(endY)<=1750. && length2>=.01 && length2<256. &&
              halfWidth>0. && halfWidth<=12.)) {
            return false;
        }
        const auto index = static_cast<uint32_t>(strokes.size());
        strokes.push_back({x,y,dx,dy,1./length2,halfWidth});
        const double reach = halfWidth+maxShoulder;
        for (int j=cell(std::min(y,endY)-reach); j<=cell(std::max(y,endY)+reach); ++j)
            for (int i=cell(std::min(x,endX)-reach); i<=cell(std::max(x,endX)+reach); ++i)
                bins[j*side+i].push_back(index);
        return true;
    }

    bool swept(double x, double y, double shoulder) const {
        if (!(std::abs(x)<1660. && std::abs(y)<1660. && shoulder>=0.)) return false;
        const auto& bin = bins[cell(y)*side+cell(x)];
        if (bin.empty()) return false;
        // Match the route field's falloff into the open erg.
        const double t = std::min(1.,(1660.-std::max(std::abs(x),std::abs(y)))/468.);
        const double edge = t*t*(3.-2.*t);
        for (uint32_t raw : bin) {
            const auto& s = strokes[raw];
            const double px=x-s.x, py=y-s.y;
            const double at=std::clamp((px*s.dx+py*s.dy)*s.invLength2,0.,1.);
            const double dx=px-at*s.dx, dy=py-at*s.dy;
            const double radius=(s.halfWidth+std::min(shoulder,maxShoulder))*edge;
            if (dx*dx+dy*dy<radius*radius) return true;
        }
        return false;
    }
};

} // namespace planet
