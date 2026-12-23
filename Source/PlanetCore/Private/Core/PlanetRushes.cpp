#include "PlanetRushes.h"

#include <algorithm>

#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"

namespace planet {

void scatterRushes(const TerrainModel& terrain, const NodeId& node, std::vector<BankPlant>& out) {
    const auto& hydro = terrain;
    if (!hydro.hasWaterways(nodeCenterDirection(node)) || terrain.params().terrainKind != EPlanetTerrainKind::Earthlike) return;
    const double r = terrain.radiusM();
    const double side = nodeEdgeLengthM(node, r);
    const Vec3d centre = nodeCenterDirection(node);
    // Avoid terrain sampling in most cells. A low water table under
    // a meadow must never give the appearance of a surface drainage line.
    const auto lake = hydro.lakeAt(centre);
    if (lake.levelM < .5 || lake.insideM < -side * 1.25) {
        const auto stream = hydro.riverAt(centre);
        if (!stream.found || stream.distanceM > stream.halfWidthM + side * 1.25) return;
    }
    const auto bounds = nodeBounds(node);
    const int cells = std::clamp(static_cast<int>(std::lround(side / 3.1)), 1, 64);
    const double step = bounds.size / static_cast<double>(cells);
    const uint32_t salt = terrain.params().seed ^ 0x7da0128du;
    const uint64_t root = mix64(packNodeId(node) ^ mix64(salt));
    for (int j = 0; j < cells; ++j) {
        for (int i = 0; i < cells; ++i) {
            uint64_t state = mix64(root + static_cast<uint64_t>(j*cells+i));
            const auto draw = [&state]() { state += 0x9e3779b97f4a7c15ull; return hashToUnit(mix64(state)); };
            const double u = bounds.u0 + step * (i + .07 + .86 * draw());
            const double v = bounds.v0 + step * (j + .07 + .86 * draw());
            const Vec3d q = faceUvToDirection(node.face, u, v);
            const double shelter = .78 * gradientNoise3(q * (r/18.), salt) +
                                   .22 * gradientNoise3(q * (r/4.6), salt+1u);
            if (draw() > .10 + .85 * smoothstep(-.15, .18, shelter)) continue;
            const auto soil = terrain.sampleAt(q);
            const double h = soil.heightM - soil.waterHeightM;
            if (soil.waterHeightM < .5 || h < -.4 || h > .78 || soil.riverDistanceM > 8.5) continue;
            if (h > .28 && draw() < .74*smoothstep(.28,.70,h)) continue;
            if (terrain.climateAt(q,soil.heightM).temperatureC < 1.5 || terrain.siteAt(q) > .05) continue;
            // Grow laterally along the contour. Use two tangential
            // samples to avoid asking the full terrain model for a normal
            // for each blade cluster. The local height test is per root.
            const Vec3d ex = normalized(cross(std::abs(q.z)<.95 ? Vec3d(0.,0.,1.) : Vec3d(1.,0.,0.),q));
            const Vec3d ey = cross(q,ex);
            const double dx = terrain.heightAt(normalized(q+ex*(1./r))) - soil.heightM;
            const double dy = terrain.heightAt(normalized(q+ey*(1./r))) - soil.heightM;
            if (dx*dx+dy*dy > .29) continue;
            const double bearing = std::atan2(dx,-dy) + .90 * (draw()-.5);
            const Vec3d along = ex*std::cos(bearing)+ey*std::sin(bearing);
            const Vec3d across = cross(q,along);
            const double spacing = .44 + .32 * draw();
            const double bend = (draw()-.5)*.54;
            const int clumps = 2 + static_cast<int>(draw()*5.);
            const double maturity = .2 + .6 * draw();
            const double tint = draw();
            for (int n = 0; n < clumps; ++n) {
                const double t = (n%2==0 ? 1. : -1.) * static_cast<double>((n+1)/2) * spacing;
                const double s = bend*t*t + .58*(draw()-.5);
                const Vec3d dir = normalized(q + (along*t+across*s)*(1./r));
                const auto sample = terrain.sampleAt(dir);
                const double bank = sample.heightM - sample.waterHeightM;
                if (sample.waterHeightM < .5 || bank < -.38 || bank > .70 || sample.riverDistanceM>9. ||
                    std::abs(sample.waterHeightM - soil.waterHeightM)>.40 || terrain.siteAt(dir)>.05) continue;
                const double dry = smoothstep(-.20,.65,bank);
                const bool tall = bank < -.025 || draw() > smoothstep(-.035,.40,bank);
                BankPlant plant{};
                auto& item = plant.form;
                item.position = dir * (r + sample.heightM);
                item.up = toFloat(dir);
                item.variant = tall ? static_cast<uint32_t>(draw()*2.) : 2u+static_cast<uint32_t>(draw()*3.);
                item.scale = static_cast<float>((.81 + .38*draw()) * (1.03 - .13*std::abs(t)));
                item.yawRad = static_cast<float>(draw()*2.*kPi);
                plant.dry = static_cast<float>(dry);
                plant.shade = static_cast<float>(.60*tint+.4*draw());
                plant.phase = static_cast<float>(groundGrowthAt(item.position,terrain.params().seed,0.,1.).phase);
                plant.age = static_cast<float>(maturity+.32*(draw()-.5));
                out.push_back(plant);
            }
        }
    }
}

} // namespace planet
