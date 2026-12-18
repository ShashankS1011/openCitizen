// Local rain and snow in a surface tangent frame, in metres. Particle
// positions are relative to the viewer but velocities are ground-relative.
#pragma once

#include "PlanetWeather.h"

namespace planet::precipitation {

inline double unit(uint32_t bits) {
    bits ^= bits >> 16;
    bits *= 0x7feb352du;
    bits ^= bits >> 15;
    bits *= 0x846ca68bu;
    bits ^= bits >> 16;
    return static_cast<double>(bits >> 8) / 16777216.;
}

inline double wrap(double x, double radius) {
    return x - (2.*radius) * std::floor(.5 + x / (2.*radius));
}

struct Particle {
    Vec3d position;
    Vec3d velocity;
    double radius = 0.;
    double depth = 0.;
    double speed = 0.;
    double phase = 0.;
    double scale = 0.;
    double phaseRank = 0.;
    double densityRank = 0.;

    explicit Particle(uint32_t index = 0u) {
        // The wider layer carries larger flecks that read in front of a
        // distant hillside. Near particles have more parallax and finer tips.
        const bool far = (index % 5u) < 2u;
        radius = far ? 17. : 7.8;
        depth = far ? 12. : 6.;
        const auto u = [index](uint32_t id) { return unit(0x3191u + index*11u + id); };
        position = Vec3d((2.*u(0)-1.)*radius, (2.*u(1)-1.)*radius, (2.*u(2)-1.)*depth);
        speed = u(3);
        phase = kPi * 2. * u(4);
        scale = (.67 + .64*u(5)) * (far ? 1.68 : 1.);
        phaseRank = u(6);
        densityRank = u(7);
    }

    bool snow(double fraction) const { return phaseRank < fraction; }
    // Ramp the density over a short range of ranks. A change in rain
    // intensity should not make the entire volume blink in unison.
    double opacity(double shower, double snowPart) const {
        const double weight = smoothstep(densityRank*.88, densityRank*.88+.12, std::sqrt(saturate(shower)));
        const double edge = dot(position, position) / (radius*radius);
        const double fade = (1. - smoothstep(.56, 1., edge)) *
                            (1. - smoothstep(.72, 1., std::abs(position.z) / depth));
        const double focus = smoothstep(.36, 2.56, dot(position, position));
        const double change = (snowPart <= .0 || snowPart >= 1.) ? 1. :
            smoothstep(0., .025, std::abs(phaseRank - snowPart));
        return weight * focus * fade * change * std::sqrt(saturate(shower));
    }

    void advance(const Vec3d& moved, const Vec3d& windMps, double time, double dt, double snowPart) {
        const bool flake = snow(snowPart);
        const double drift = flake ? .39 + .18*speed : .25 + .16*speed;
        const double fall = flake ? .67 + 1.23*speed : 6.1 + 4.1*speed;
        velocity = {windMps.x*drift, windMps.y*drift, -fall};
        if (flake) {
            const double f = phase + time*(1.4 + 2.6*speed);
            velocity.x += .55*std::sin(f);
            velocity.y += .41*std::cos(f*.83);
            velocity.z += .17*std::sin(f*1.86);
        }
        position = position + velocity*dt - moved;
        position.x = wrap(position.x, radius);
        position.y = wrap(position.y, radius);
        position.z = wrap(position.z, depth);
    }
};

struct SurfaceWater {
    double film = 0.;
    double frost = 0.;
    // On arrival, initialise to the conditions already at the site.
    // Long dry-down and shorter wet-up are independent of frame time.
    void advance(const Weather& air, double day, double dt, bool reset) {
        const double rain = saturate(air.shower * (1. - air.snowFraction));
        const double snow = saturate(air.shower * air.snowFraction);
        const double wet = std::sqrt(rain);
        const double frozen = std::sqrt(snow);
        const double dryingTime = 90. - 62.*saturate(day);
        film = reset ? wet : lerpd(film, wet, 1.-std::exp(-dt/(wet > film ? 5. : dryingTime)));
        frost = reset ? frozen : lerpd(frost, frozen, 1.-std::exp(-dt/(frozen > frost ? 37. : dryingTime*4.)));
    }
};

} // namespace planet::precipitation
