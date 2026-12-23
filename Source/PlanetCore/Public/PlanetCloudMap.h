// The weather of a whole planet as one picture: where the fronts, storms, decks and cirrus are.
//
// A few numbers per planet (its cloud climate) set up a wind field: belts of wind, wandering jets,
// lows and highs, eddies. Every point of the map then asks where its air came from, by following
// that wind backwards, and reads the moisture there. That is what draws fronts out into bands,
// winds them round the lows and combs the cirrus: the same thing that shapes real cloud.
//
// The renderer samples the map as a cube texture; the game reads the same map for rain and wind.
#pragma once

#include "PlanetSizes.h"
#include "PlanetTypes.h"

#include <atomic>
#include <cstddef>
#include <memory>
#include <vector>

namespace planet {

struct CloudClimate {
    uint32_t seed = 1;
    double radiusM = kArdenRadiusM;
    double humidity = .5;   // how much of the sky the low and middle cloud covers (0 none, 1 all)
    double fronts = 1.;     // strength of the frontal bands of the middle latitudes
    double storms = 1.;     // deep convection: tropical clusters, squall lines
    double decks = .6;      // flat stratus and stratocumulus over the cool side of the dry belts
    double fair = .6;       // scattered fair weather cumulus
    double cirrus = .6;     // high ice cloud
    double swirl = 1.;      // how far the lows have wound up
    int lows = 9;           // lows per hemisphere along the jet
    double lowSize = .17;   // radius of a low, in radii of a 640 km world (its size in km is the same on any)
    double belts = 1.;      // speed of the wind belts
    double dust = 0.;       // 0 water cloud, 1 the map draws raised dust instead (drifts, plumes, dust fronts)
    bool dustTails = true;  // the storms of dust have a steep front and long streaks behind it (false: walls all round, as before)
    Vec3d hurricane = {};   // eye of the one great tropical storm, zero for none
    double hurricaneM = 143000.;

    PLANET_API bool operator==(const CloudClimate& o) const;
    bool operator!=(const CloudClimate& o) const { return !(*this == o); }
};

struct CloudTexel {
    float cover = 0.f;  // amount of low and middle cloud
    float height = 0.f; // how high it is built: 0 flat deck, .35 fair weather cumulus, 1 storm tower
    float cirrus = 0.f; // high ice
    float rain = 0.f;   // falling out of it
};

class PLANET_API CloudMap {
public:
    explicit CloudMap(const CloudClimate& climate);

    // One texel of the map, worked out from scratch (about a microsecond or two).
    CloudTexel at(const Vec3d& unitDirection) const;
    // Optional, before any row(): follows the air on a coarse grid, which makes the rows several times faster.
    // Every slice of 0..slices-1 must have been done; threads can share them out.
    void prepare(int slice, int slices);
    // Fills one row of one face, RGBA8, in the layout every graphics interface uses for cube maps
    // (faces +X -X +Y -Y +Z -Z). Rows are independent: call it from as many threads as there are.
    void row(int face, int y, int size, uint8_t* rgba) const;
    // Large-scale wind at the ground, tangent, in planet radii per hour of the map's own time (only its shape matters).
    Vec3d wind(const Vec3d& unitDirection) const;

    const CloudClimate& climate() const { return set; }

    static Vec3d cubeDirection(int face, double s, double t); // s, t in -1..1, right and down
    static int cubeFace(const Vec3d& direction, double& s, double& t);

private:
    struct Low {
        Vec3d at;
        double radius;
        double speed;
    };
    CloudClimate set;
    float grown = 1.f; // how much bigger this world is than the one the recipe was drawn on
    std::vector<Low> lows;
    std::vector<Vec3f> flow; // six faces, on the corners of a grid
    struct Origin { Vec3f young, middle, old; }; // where the air over a place was a little, some and a long while ago
    std::vector<Origin> origins; // on a coarser grid of each face: neighbours came nearly the same way
    std::atomic<bool> followed{false};
    Origin trace(const Vec3f& here) const;
    CloudTexel paint(const Vec3f& here, const Origin& from) const;
    std::vector<float> dusty; // on a dry world: the dust over each corner of that grid, to see what lies down the wind
    float dustAt(const Origin& from) const;
    float dustNear(const Vec3f& here) const;
    void trail(const Vec3f& here, CloudTexel& texel) const;
    Vec3d windAt(const Vec3d& p) const;
    Vec3f flowAt(const Vec3f& p) const;
};

// A finished map kept in memory for the game's own questions (is it raining here?).
class PLANET_API CloudField {
public:
    CloudField(int size, std::vector<uint8_t>&& rgba);
    CloudTexel sample(const Vec3d& unitDirection) const;
    int size() const { return n; }
    const std::vector<uint8_t>& data() const { return texels; }

private:
    int n;
    std::vector<uint8_t> texels;
};

// Where the planet's great thunderstorms stand: its wettest, tallest places, those with clear air round them first, well apart from
// each other and from the hurricane. In the axes of the map (which turns with the weather).
PLANET_API std::vector<Vec3d> greatStorms(const CloudField& field, double radiusM, const Vec3d& hurricane);

// Spreads the height and the rain of a finished map (size x size x 6 faces) over some way, for storms need room. Cover and ice stay sharp.
// The hurricane, within hurricaneM of its eye, stays as drawn. Ask for the great storms first: they are found in the map as the wind made it.
PLANET_API void easeStorms(std::vector<uint8_t>& rgba, int size, double radiusM, const Vec3d& hurricane, double hurricaneM, double heightM, double rainM);

} // namespace planet
