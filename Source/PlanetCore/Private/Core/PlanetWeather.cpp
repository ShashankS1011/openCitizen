#include "PlanetWeather.h"
#include "PlanetStorm.h"
#include "PlanetCloudMap.h"

#include <algorithm>

namespace planet {
namespace {

uint32_t scramble(uint32_t v) {
    v ^= v >> 16u;
    v *= 0x7feb352du;
    v ^= v >> 15u;
    v *= 0x846ca68bu;
    return v ^ (v >> 16u);
}

double unitHash(uint32_t seed) {
    return static_cast<double>(scramble(seed) >> 8u) * (1. / 16777216.);
}

double fract(double x) {
    return x - std::floor(x);
}

struct Lattice {
    uint32_t x, y, z;
    Vec3d rel;
    uint32_t mask;

    Lattice(Vec3d uv, uint32_t cells) {
        // Power-of-two wrapping also handles the negative neighbouring cells.
        const Vec3d p = Vec3d(fract(uv.x), fract(uv.y), fract(uv.z)) * static_cast<double>(cells);
        x = static_cast<uint32_t>(p.x);
        y = static_cast<uint32_t>(p.y);
        z = static_cast<uint32_t>(p.z);
        rel = Vec3d(p.x - x, p.y - y, p.z - z);
        mask = cells - 1u;
    }

    uint32_t key(int ix, int iy, int iz) const {
        const uint32_t i = (x + static_cast<uint32_t>(ix)) & mask;
        const uint32_t j = (y + static_cast<uint32_t>(iy)) & mask;
        const uint32_t k = (z + static_cast<uint32_t>(iz)) & mask;
        return i + (j << 10u) + (k << 20u);
    }
};

double fade(double t) {
    return t * t * t * (t * (t * 6. - 15.) + 10.);
}

double value(Vec3d p, uint32_t n, uint32_t seed) {
    const Lattice cell(p, n);
    const double x = fade(cell.rel.x);
    const double y = fade(cell.rel.y);
    auto slice = [&](int k) {
        return lerpd(lerpd(unitHash(cell.key(0, 0, k) ^ seed), unitHash(cell.key(1, 0, k) ^ seed), x),
                     lerpd(unitHash(cell.key(0, 1, k) ^ seed), unitHash(cell.key(1, 1, k) ^ seed), x), y);
    };
    return lerpd(slice(0), slice(1), fade(cell.rel.z));
}

double billow(Vec3d p, uint32_t n, uint32_t seed) {
    const Lattice cell(p, n);
    double nearest = 1.;
    for (int k = -1; k <= 1; ++k) {
        for (int j = -1; j <= 1; ++j) {
            for (int i = -1; i <= 1; ++i) {
                const uint32_t h = cell.key(i, j, k) ^ seed;
                const Vec3d offset(unitHash(h), unitHash(h ^ 0x3d12dadu), unitHash(h ^ 0xa7855bau));
                const Vec3d delta = Vec3d(i + .085, j + .085, k + .085) + offset * .83 - cell.rel;
                nearest = std::min(nearest, dot(delta, delta));
            }
        }
    }
    return 1. - std::sqrt(nearest);
}

double octave(Vec3d a, uint32_t scale, uint32_t seed) {
    const Vec3d b(a.z + .478, a.x + .931, a.y + .164);
    const Vec3d c(a.y + .275, a.z + .582, a.x + .127);
    const double field = .53 * value(a, scale, seed) + .28 * value(b, scale*2u, seed + 1u)
                       + .135 * value(c, scale*4u, seed + 2u) + .055 * value(a, scale*8u, seed + 3u);
    return saturate((field - .5) * 1.44 + .5);
}

Vec3d advection(const WeatherFrame& frame, const Vec3d& unit) {
    const double c = std::cos(frame.turn);
    const double s = std::sin(frame.turn);
    return Vec3d(unit.x*c + unit.y*s, unit.y*c - unit.x*s, unit.z);
}

} // namespace

WeatherVoxel weatherVoxel(WeatherVolume kind, const Vec3d& uv) {
    switch (kind) {
    case WeatherVolume::Pressure: {
        // Two smooth displacement channels make narrow, curled fronts when
        // the pressure and lifting fields are read a second time.
        const double humidity = octave(uv, 4u, 0x396317u);
        const double lift = octave(uv, 8u, 0x7328b1u);
        return {humidity, lift, octave(uv, 4u, 0xadce38u), octave(uv, 4u, 0xcafd08u)};
    }
    case WeatherVolume::Billow: {
        const double core = octave(uv, 4u, 0x7c61b5u);
        const double lobes = billow(uv, 8u, 0x8ffd23u);
        const double tufts = billow(uv, 16u, 0x5ac1b4u);
        return {core, lobes, tufts, octave(uv, 8u, 0xbaef46u)};
    }
    default:
        return {billow(uv, 4u, 0x6aa23bu), billow(uv, 8u, 0x92e151u),
                billow(uv, 16u, 0x7ef345u), value(uv, 16u, 0x77b40eu)};
    }
}

WeatherFrame weatherFrame(const WeatherClimate& climate, double seconds) {
    const double radius = std::max(1000., climate.radiusM);
    WeatherFrame frame;
    frame.coverage = saturate(climate.coverage);
    if (climate.waterCycle && frame.coverage > 0.) {
        if (climate.pattern == WeatherPattern::Clear) frame.coverage = 0.;
        if ((climate.pattern == WeatherPattern::Rain || climate.pattern == WeatherPattern::Snow)
            && dot(climate.showerCentre,climate.showerCentre) < .5) frame.coverage = .99;
    }
    frame.scale = clampd(radius / 332000., .88, 8.);
    frame.shift = Vec3d(unitHash(climate.seed ^ 0x753f811u), unitHash(climate.seed ^ 0xb439afcu),
                        unitHash(climate.seed ^ 0x4cac1d6u));
    frame.turn = std::remainder(seconds * climate.speedMps / radius, 2. * kPi);
    frame.pulse = std::remainder(seconds * .00186 + frame.shift.z * 2. * kPi, 2. * kPi);
    return frame;
}

Vec3d weatherCoordinates(const WeatherFrame& frame, const Vec3d& unitDirection) {
    const Vec3d flow = advection(frame, unitDirection);
    const double wave = 7.5*flow.z + 2.1*flow.x + frame.pulse;
    const Vec3d position = Vec3d(flow.x, flow.y, 1.32*flow.z) * frame.scale + frame.shift
                         + Vec3d(.038*std::sin(wave), .045*std::cos(wave), .021*std::sin(wave + flow.y));
    const auto warp = weatherVoxel(WeatherVolume::Pressure, position);
    return position + Vec3d(warp.b - .5, warp.a - .5, warp.b - warp.a)*.149;
}

Weather weatherAt(const WeatherClimate& climate, const Vec3d& positionM, double seconds) {
    Weather out;
    if (climate.density <= 0. || climate.atmosphereTopM <= 0. || climate.radiusM <= 0.) return out;
    const double altitude = std::max(0., length(positionM) - climate.radiusM);
    if (altitude >= climate.atmosphereTopM) return out;
    const Vec3d up = normalized(positionM);
    const WeatherFrame frame = weatherFrame(climate, seconds);
    const Vec3d uv = weatherCoordinates(frame, up);
    const auto pressure = weatherVoxel(WeatherVolume::Pressure, uv);
    const bool wet = climate.waterCycle && frame.coverage > 0.;
    const bool forced = wet && (climate.pattern == WeatherPattern::Rain || climate.pattern == WeatherPattern::Snow);
    // In a local storm retain normal pressure and cloud fields on the
    // other side of the planet. The loose edge deforms with the weather.
    const double front = !forced ? 0. : dot(climate.showerCentre,climate.showerCentre) < .5 ? 1. :
        1.-smoothstep(66000.,146000.,length(up-climate.showerCentre)*climate.radiusM + (pressure.b-.5)*36000.);
    const double deck = saturate(pressure.r + (lerpd(frame.coverage,.99,front) - .5)*.96);
    out.cloud = smoothstep(.235, .765, deck) * smoothstep(.0, .12, frame.coverage);
    out.lift = saturate(.55*pressure.g + .45*out.cloud);
    const Vec3d flow = advection(frame, up);
    const double cells = octave(flow * (climate.radiusM / 26400.) + frame.shift, 4u, 0x7c61b5u);
    CloudTexel mapped;
    double updraft = 0.;
    if (climate.field) {
        if (climate.pattern != WeatherPattern::Clear) { mapped = climate.field->sample(flow); }
        const Vec3d great = climate.pattern == WeatherPattern::Clear ? Vec3d(0., 0., 0.) : storm::greatStormAt(flow, climate.greatStorm, climate.radiusM);
        mapped.cover = static_cast<float>(lerpd(mapped.cover * (1. - .5 * great.y), .95, great.x));
        mapped.height = static_cast<float>(lerpd(mapped.height, .97, great.x));
        mapped.rain = static_cast<float>(std::max(mapped.rain * (1. - great.y) * (1. - great.x), great.z));
        out.cloud = mapped.cover;
        out.lift = mapped.height;
        // A tower is air going up, strongest half way; rain drags the air under it down until the ground turns it aside.
        if (climate.outflow && climate.waterCycle) {
            const double base = climate.cloudFloorM;
            updraft = 21. * great.x * (1. - .8*great.z) * smoothstep(base*.5, base + 2600., altitude) * (1. - smoothstep(base + 6000., base + 10500., altitude))
                - 11. * great.z * smoothstep(60., 700., altitude) * (1. - smoothstep(base, base + 2200., altitude));
        }
    }
    Vec3d circulation;
    if (wet && dot(climate.lowCentre,climate.lowCentre) > .5) {
        const Vec3d eye = climate.lowCentre;
        const Vec3d offset = flow - eye;
        const double r = length(offset)*climate.radiusM/143000.;
        if (r < 1.) {
            // Seen from above the pole, moist air in the northern
            // hemisphere curls anticlockwise and converges at the wall.
            const Vec3d axis = std::abs(eye.z) > .9999 ? Vec3d(1.,0.,0.) : Vec3d(0.,0.,1.);
            const Vec3d localEast = normalized(cross(axis,eye));
            const double phase = std::atan2(dot(offset,cross(eye,localEast)),dot(offset,localEast)+1.e-8);
            const double spin = eye.z >= 0. ? 1. : -1.;
            // Tilt the rain shield downshear and let a drier tongue
            // intrude between the main bands. Integer turn harmonics
            // survive the angle wrap. Keep the calm centre and the
            // physical wind maximum anchored to the pressure minimum.
            const double azimuth = phase*spin;
            const double shear = std::sin(azimuth - 5.*frame.turn + 1.7*pressure.a + 2.2*r);
            const double outer = smoothstep(.132,.46,r);
            const double radius = r*(1.+outer*(.148*shear+.16*(pressure.b-.5)));
            const double spiralPhase = 10.7*std::log(1.+radius*3.4) + 3.25*(pressure.b-.5)
                + 1.02*(cells-.5) - 37.*frame.turn;
            const double phi = 2.*azimuth + spiralPhase;
            const double secondary = std::sin(3.*azimuth + 2.*spiralPhase + .61*shear);
            const double fraction = 1.-smoothstep(.54,1.,r);
            const double arc = smoothstep(-.49,.89,std::sin(phi)+.41*secondary-.42*shear);
            const double wall = 1.-smoothstep(.137,.46,radius);
            const double shield = .24+.65*arc+.73*wall+.39*(cells-.5)-.19*outer*shear;
            const double spiral = smoothstep(.044,.096,r) * saturate(shield);
            if (!climate.field) {
                out.cloud = lerpd(out.cloud,spiral,fraction);
                out.lift = lerpd(out.lift,saturate(.86*spiral+.24*cells),fraction);
            }
            const double ratio = r/.134;
            const double wind = 34.*fraction*2.*ratio/(1.+ratio*ratio);
            const double c = std::cos(frame.turn), s = std::sin(frame.turn);
            const Vec3d centre(eye.x*c-eye.y*s,eye.x*s+eye.y*c,eye.z);
            const Vec3d tangent = normalized(cross(centre,up))*spin;
            circulation = (tangent + normalized(centre-up*dot(centre,up))*.215)*wind;
        }
    }
    const double local = climate.field ? smoothstep(.10, .62, mapped.rain) : smoothstep(.58, .95, out.cloud) * smoothstep(.42, .81, .64*out.lift + .36*cells);
    const double convection = lerpd(local,.93,front);
    // Thick wide cloud lets some fine rain go, now and then, long before it is a storm; and the breeze is not the same all day.
    double drizzle = 0., breeze = 1.;
    if (climate.field && climate.outflow && climate.waterCycle && climate.pattern != WeatherPattern::Clear) {
        const double spell = octave(flow * (climate.radiusM / 21000.) + frame.shift, 4u, 0x3b9d17u);
        drizzle = .36 * smoothstep(climate.drizzleFrom, climate.drizzleFull, mapped.cover) * smoothstep(.08, .26, mapped.height) * smoothstep(.44, .60, spell);
        breeze = lerpd(.35, 2.1, smoothstep(.30, .72, octave(flow * (climate.radiusM / 64000.) + frame.shift, 4u, 0x58c2e3u)));
    }
    out.cloud = lerpd(out.cloud,1.,front);
    out.column = 1. - smoothstep(climate.atmosphereTopM*.18, climate.atmosphereTopM, altitude);
    // Precipitation builds within a cell, below its cloud top. Crossing
    // the upper deck in a ship should leave winds but no falling water.
    const double top = climate.cloudFloorM + 1250. + 2850.*out.lift;
    const double falling = 1. - smoothstep(climate.cloudFloorM, top, altitude);
    out.shower = climate.waterCycle ? std::max(convection, drizzle) * out.column * falling : 0.;
    out.turbulence = out.column * (.1 + .18*std::abs(pressure.b - pressure.a) + .68*convection);
    const Vec3d east = cross(Vec3d(0., 0., 1.), up);
    const Vec3d north = cross(up, east);
    const Vec3d gustPoint = flow * (climate.radiusM / 890.) + frame.shift;
    const double gust = (value(gustPoint, 4u, 0x1fcd9u) - .5)*1.95;
    const double speed = climate.speedMps * breeze * out.column * lerpd(.42, 1.1, smoothstep(0., 2600., altitude));
    const double shear = 1. + .42*(pressure.b-.5) + .72*convection + gust*out.turbulence;
    out.windMps = (east * shear + north * ((pressure.a-.5)*.95 + .54*gust*out.turbulence)) * speed
                  + circulation * (out.column * (1.-front));
    out.windMps = out.windMps + up * (updraft * (1. + .6*gust) * out.column);
    out.gust = saturate(.5 + gust*(.35 + out.turbulence));
    // (Counted like rain it began a kilometre behind the foot of the drawn wall: one stood right under the dust in clear air.)
    if (climate.field && climate.dusty) { out.dust = (climate.dustFoot ? smoothstep(.03, .36, mapped.rain) : local) * out.column * (1. - smoothstep(climate.cloudFloorM*.6, climate.cloudFloorM*1.3, altitude)); }
    const double low = 1. - smoothstep(700., 2100., altitude);
    if (climate.field && climate.outflow && low > 0. && climate.pattern != WeatherPattern::Clear) {
        double around[6];
        for (int i = 0; i < 6; ++i) {
            const double turn = i * kPi / 3.;
            const Vec3d there = normalized(up + (normalized(east) * std::cos(turn) + north * (std::sin(turn) / std::max(length(north), 1.e-9))) * (9000. / climate.radiusM));
            const Vec3d map = advection(frame, there), great = storm::greatStormAt(map, climate.greatStorm, climate.radiusM);
            around[i] = smoothstep(.10, .62, std::max(climate.field->sample(map).rain * (1. - great.y) * (1. - great.x), great.z));
        }
        const Vec3d burst = storm::outflow(local, around) * low;
        // It comes in pushes, not as a steady wind.
        const double push = .55 + .45*out.gust;
        out.windMps = out.windMps + (normalized(east) * burst.x + normalized(north) * burst.y) * (push * out.column);
        out.turbulence = std::max(out.turbulence, out.column * .75 * burst.z);
        out.gust = saturate(out.gust + .35*burst.z*(out.gust - .3));
    }
    return out;
}

double snowFraction(double temperatureC, WeatherPattern pattern) {
    if (pattern == WeatherPattern::Rain || pattern == WeatherPattern::Clear) return 0.;
    if (pattern == WeatherPattern::Snow) return 1.;
    return 1. - smoothstep(-1., 3., temperatureC);
}

} // namespace planet
