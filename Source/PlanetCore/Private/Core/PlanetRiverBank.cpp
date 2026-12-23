#include "PlanetRiverBank.h"

#include <algorithm>

#include "PlanetHydrology.h"
#include "PlanetTerrain.h"

namespace planet {

bool findFlowingBank(const TerrainModel& terrain, const Vec3d& from, RiverBank& out, double maxTravelM) {
    const auto& hydro = terrain; // the nearest land's rivers
    if (!hydro.hasWaterways(from) || maxTravelM <= 0.) return false;
    const double radius = terrain.radiusM();
    const Vec3d pole = std::abs(from.z) < .98 ? Vec3d(0.,0.,1.) : Vec3d(1.,0.,0.);
    const Vec3d east = normalized(cross(pole,from));
    const Vec3d north = cross(from,east);
    const auto offset = [radius](const Vec3d& dir,const Vec3d& axis,double span) {
        return normalized(dir+axis*(span/radius));
    };
    double best = 0.;
    // The drainage bins reject upland and open-water probes before any
    // expensive terrain query. Stagger successive bearings on each ring.
    for (double ring = 60.; ring <= maxTravelM+60.; ring+=120.) {
        const double r = std::min(ring,maxTravelM);
        for (int i=0; i<72; ++i) {
            const double angle = static_cast<double>(i)*(kPi/36.) + ring*.00027777;
            Vec3d q = offset(from,east*std::cos(angle) + north*std::sin(angle),r);
            RiverSample channel = hydro.riverAt(q);
            if (!channel.found || channel.halfWidthM<4.5 || channel.waterHeightM<4. ||
                channel.distanceM>channel.halfWidthM+85.) continue;

            // The stream centre is warped relative to its drainage line.
            // Follow the local gradient of distance to it, keeping every
            // correction in ground metres even near a bend.
            for (int step=0; step<5 && channel.found && channel.distanceM>channel.halfWidthM*.30; ++step) {
                const Vec3d x = normalized(cross(pole,q));
                const Vec3d y = cross(q,x);
                const auto delta = [&](const Vec3d& axis) {
                    const auto a=hydro.riverAt(offset(q,axis,.5));
                    const auto b=hydro.riverAt(offset(q,axis,-.5));
                    return a.found && b.found ? a.distanceM-b.distanceM : 0.;
                };
                const Vec3d g = x*delta(x)+y*delta(y);
                if (dot(g,g)<.025) break;
                q=offset(q,normalized(g),-std::min(48.,channel.distanceM/length(g)));
                channel=hydro.riverAt(q);
            }
            if (!channel.found || channel.distanceM>channel.halfWidthM*.45) continue;
            Vec3d drift;
            hydro.riverAt(q,&drift);
            const double speed = length(drift);
            if (speed < .40) continue;
            const auto wet=terrain.sampleAt(q);
            if (!wet.underWater() || std::abs(wet.waterHeightM-channel.waterHeightM)>.05) continue;

            for (const double direction : {-1.,1.}) {
                const Vec3d side = normalized(cross(q,drift))*direction;
                double edge=1.;
                for (;edge<158.;edge+=1.) {
                    if (!terrain.sampleAt(offset(q,side,edge)).underWater()) break;
                }
                if (edge<4. || edge>=158.) continue;
                const Vec3d dry = offset(q,side,edge+2.);
                if (length(dry-from)*radius>maxTravelM) continue;
                const auto bank = terrain.sampleAt(dry);
                if (bank.underWater() || bank.heightM-bank.waterHeightM>1.45 ||
                    bank.heightM-bank.waterHeightM<.035) continue;
                const double slope=terrain.slopeDegAt(dry,1.);
                if (slope>24.) continue;
                const Vec3d shallow = offset(q,side,edge-2.);
                Vec3d flow;
                const auto river = hydro.riverAt(shallow,&flow);
                const auto water = terrain.sampleAt(shallow);
                if (!river.found || !water.underWater() || length(flow)<.15 ||
                    std::abs(water.waterHeightM-river.waterHeightM)>.05) continue;
                const double score = speed + std::min(1.,edge/20.) + std::min(.5,length(flow)*.4) - .018*slope;
                if (score>best) {
                    out = {dry,normalized(q-dry*dot(q,dry)),flow,water.waterHeightM,slope};
                    best = score;
                }
            }
        }
        if (best>2.24) break;
    }
    return best>0.;
}

} // namespace planet
