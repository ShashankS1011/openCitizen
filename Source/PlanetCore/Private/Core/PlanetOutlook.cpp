#include "PlanetOutlook.h"

#include <algorithm>
#include <cmath>

namespace planet {

void Outlook::look(const TerrainModel& terrain, const Vec3d& eyeM, double growthM) {
    Eye = eyeM;
    RadiusM = terrain.radiusM();
    Up = normalized(eyeM);
    North = normalized(cross(cross(Up, std::fabs(Up.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0)), Up));
    East = cross(North, Up);
    const double eye = length(eyeM), above = std::max(1.0, eye - RadiusM - terrain.heightAt(Up, 8.0));
    // As far as the highest land could still look over the rim of the world.
    const double top = std::max(500.0, terrain.maxHeightM()), high = std::max(2.0, eye - RadiusM);
    const double reach = std::min(0.6 * RadiusM, std::sqrt(2.0 * RadiusM * high) + std::sqrt(2.0 * RadiusM * top));
    FirstM = 24.0;
    Growth = std::pow(std::max(2.0, reach / FirstM), 1.0 / (Rings - 1));
    Seen.assign(static_cast<size_t>(Rays) * Rings, 0);
    for (int a = 0; a < Rays; ++a) {
        const double turn = 2.0 * kPi * a / Rays;
        const Vec3d along = North * std::cos(turn) + East * std::sin(turn);
        double ridge = -1e9, d = FirstM;
        for (int k = 0; k < Rings; ++k, d *= Growth) {
            const double arc = d / RadiusM;
            const Vec3d dir = Up * std::cos(arc) + along * std::sin(arc);
            // (Coarse heights lose the tips. A ridge then hides a little less than it does, and what is looked for gets that much added.)
            const double wave = std::max(8.0, 0.12 * d);
            const double h = std::max(terrain.heightAt(dir, wave), terrain.params().living && terrain.params().terrainKind != EPlanetTerrainKind::Desert ? 0.0 : -1e9);
            const Vec3d to = dir * (RadiusM + h) - Eye;
            const double level = std::max(1.0, dot(to, along)), rise = dot(to, Up);
            const bool seen = (rise + growthM + 0.012 * d) / level >= ridge;
            Seen[static_cast<size_t>(a) * Rings + static_cast<size_t>(k)] = seen;
            ridge = std::max(ridge, (rise - 0.02 * above) / level);
        }
    }
}

bool Outlook::hides(const NodeId& node) const {
    if (Seen.empty()) { return false; }
    const Vec3d to = nodeCenterDirection(node) * RadiusM - Up * RadiusM;
    const double half = 0.75 * nodeEdgeLengthM(node, RadiusM), flat = 2.0 * RadiusM * std::asin(std::min(1.0, 0.5 * length(to) / RadiusM));
    if (flat - half < 100.0) { return false; }
    const double nearest = std::log((flat - half) / FirstM) / std::log(Growth), farthest = std::log((flat + half) / FirstM) / std::log(Growth);
    if (farthest > Rings - 1.0) { return false; }
    const double turn = std::atan2(dot(to, East), dot(to, North)) * Rays / (2.0 * kPi), wide = std::asin(std::min(1.0, half / flat)) * Rays / (2.0 * kPi);
    const int k0 = std::max(0, static_cast<int>(std::floor(nearest))), k1 = std::min(Rings - 1, static_cast<int>(std::ceil(farthest)));
    for (int a = static_cast<int>(std::floor(turn - wide)); a <= static_cast<int>(std::ceil(turn + wide)); ++a) {
        const size_t ray = static_cast<size_t>(((a % Rays) + Rays) % Rays) * Rings;
        for (int k = k0; k <= k1; ++k) { if (Seen[ray + static_cast<size_t>(k)]) { return false; } }
    }
    return true;
}

} // namespace planet
