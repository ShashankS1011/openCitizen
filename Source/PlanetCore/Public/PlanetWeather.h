// Spherical, seam-free circulation in planet space. The renderer bakes the
// same functions into wrap-addressed 3D textures for the cloud ray marcher.
#pragma once

#include "PlanetTypes.h"

namespace planet {

class CloudField;

enum class WeatherPattern : uint8_t { Natural, Clear, Rain, Snow };

struct WeatherClimate {
    double radiusM = 637100.;
    double coverage = .5;
    double density = 1.;
    double speedMps = 13.;
    double atmosphereTopM = 57000.;
    uint32_t seed = 0;
    double cloudFloorM = 2500.;
    bool waterCycle = true; // dry convective worlds can still have gusts
    WeatherPattern pattern = WeatherPattern::Natural;
    Vec3d showerCentre = {}; // Optional unit vector for a local rain or snow override
    Vec3d lowCentre = {};    // Centre of a rotating low in the advected air mass
    bool outflow = false; // cold air runs out from under the storms of the map, ahead of their rain
    double drizzleFrom = .60, drizzleFull = .86; // share of the sky covered: fine rain does not fall from blue gaps
    bool dusty = false;   // the storms of the map carry dust, not water
    bool dustFoot = false; // its thin foot counts as well: the dust in the air begins where the wall is drawn
    Vec3d greatStorm = {};  // the great thunderstorm in play, in the axes of the map; its length is its strength, 0..1
    const CloudField* field = nullptr; // The planet's weather map, once worked out: cloud and rain are read from it (see PlanetCloudMap.h)
};

// The broad tropical basin to the west of Arden's northern island chain.
constexpr Vec3d kArdenLow(.8818042466894012, -.3562720417153323, .3090169943749474);

struct WeatherFrame {
    Vec3d shift;       // phase in the periodic pressure volume
    double turn = 0.;  // advected longitude in radians
    double scale = 1.; // pressure volumes per planetary radius
    double pulse = 0.;
    double coverage = 0.;
};

struct Weather {
    Vec3d windMps;
    double cloud = 0.;       // fraction of cloud at synoptic scale
    double lift = 0.;        // convective potential, controls cloud tops
    double shower = 0.;      // precipitation below an active cell
    double turbulence = 0.;
    double column = 0.;      // remaining local atmosphere (0 in vacuum)
    double snowFraction = 0.; // part of the shower falling as snow
    double dust = 0.;        // blown dust or sand in the air, 1 in the thick of a storm
    double gust = 0.;        // how far the wind stands above or below its mean just now, 0..1, a half when it is steady
};

struct WeatherVoxel {
    double r, g, b, a;
};

enum class WeatherVolume : uint8_t { Pressure, Billow, Erosion };

PLANET_API WeatherVoxel weatherVoxel(WeatherVolume kind, const Vec3d& uv);
PLANET_API WeatherFrame weatherFrame(const WeatherClimate& climate, double seconds);
PLANET_API Vec3d weatherCoordinates(const WeatherFrame& frame, const Vec3d& unitDirection);
PLANET_API Weather weatherAt(const WeatherClimate& climate, const Vec3d& positionM, double seconds);
PLANET_API double snowFraction(double temperatureC, WeatherPattern pattern = WeatherPattern::Natural);

} // namespace planet
