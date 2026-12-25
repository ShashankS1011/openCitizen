#pragma once

#include "PlanetScatter.h"

#include <vector>

// Rock on the steep faces of the open country. A height field can only draw a wall as a smooth slope; its beds, overhangs and
// breaks are scanned slabs set into it, course upon course from the lip down, and what fell from it lies below.
namespace planet {

// One scan, upright, looking out of the wall.
struct CragForm {
    double widthM, heightM;
    double frontM;      // from its origin to its foremost point
    bool slab;          // open at the back, only for walls; else a loose block, whole from all sides
    // A slab scanned standing on the ground ends below in an open rim, this far out in front. In a wall that rim has to be
    // buried, so the slab is tipped over by its own lean until its front stands as steep as the wall. (0: closed below.)
    double rimM = 0.0, leanDeg = 0.0;
};

// The scans for a kind of country, in a fixed order; the game looks up its meshes in the same order.
PLANET_API const std::vector<CragForm>& cragForms(bool desert);

struct CragPiece {
    Vec3d position;     // of the scan's origin, planet-local
    Vec3d up, out;      // unit; out is where its front looks
    double scale = 1.0;
    int form = 0;       // index into cragForms
    Vec3d asks;         // where the ground is asked what it wears, when not at its own place: the pieces of one outcrop are one rock
};

// All pieces whose wall belongs to this node, the same every time. The slabs of walls from 18 m up are a set of their own (great),
// because they are drawn as far as mountains are; low walls and all that fell belong to the other.
PLANET_API void scatterCrags(const TerrainModel& terrain, const NodeId& node, std::vector<CragPiece>& pieces, bool great = false);
constexpr double kCragNodeM = 128.0, kGreatCragNodeM = 512.0; // the node that holds one cell of them

// Rock on open slopes, too gentle for a wall and too steep or too stony for a meadow: beds that stand out as ledges along the
// contour, blocks strewn below them, scree in the hollows of steep ground, boulders lying in fields. The same land says where.
enum class FieldRock : uint8_t { Ledge, Outcrop, Block, Pillar, Body, Bank }; // open behind; open below; whole from all sides; the like, fallen from an outcrop; the outcrop itself; earth and chips at its foot
struct FieldForm {
    double widthM, heightM;
    double frontM, backM; // from its origin along the way it looks
    FieldRock kind;
    double tipDeg = 0.0;  // forward, so that a leaning face stands up
    // A ledge is a shell, open behind. Its upper rim at -42, -21, 0, 21 and 42 % of its width, measured from the scan: height and
    // depth of the edge the ground has to reach, or one looks into it from above.
    double rimM[5] = {}, rimAtM[5] = {};
};
PLANET_API const std::vector<FieldForm>& fieldForms(bool desert);

// By size, because each is drawn as far as it can be seen: great ones from 4 m, middle ones from 1.5 m, small ones; and whole outcrops.
enum class FieldSize : uint8_t { Great, Middle, Small, Body };
PLANET_API double fieldNodeEdgeM(FieldSize size); // the node that holds one cell of them
// Where outcrops are drawn by lot: one lot to each tile of this level. A band of rock crosses the more tiles the narrower they are, so the chance goes with their width, and a
// kilometre of it has as many on a world of any size (OutcropSites tests). even false: as it was, the tile next to 170 m whatever that comes to.
struct OutcropSites { int level = 0; double often = 1.0; };
PLANET_API OutcropSites outcropSites(double radiusM, bool even = true);
PLANET_API void scatterFieldRocks(const TerrainModel& terrain, const NodeId& node, FieldSize size, std::vector<CragPiece>& pieces);

// What the ground carries where a placed rock stands, and so what the rock has to carry: moss, sand and snow, each 0..1. The same questions
// that colour the ground, at the same place, slope and height: bare rock stands on bare rock.
struct RockCover { double moss = 0.0, sand = 0.0, snow = 0.0; Vec3d stone; bool bare = false; }; // (stone: the ground's own colour there, where it is rock)
// ofWall: a piece set into a wall or fallen from it (scatterCrags). In a desert with carved walls it is of the wall's rock, whatever the ground below it is.
PLANET_API RockCover rockCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, const CragPiece* ofWall = nullptr);

// What the wind has dropped behind such a rock: sand in a desert, snow in the cold. A long low back, highest at the rock and running
// out to a point down the wind. False where none would lie: behind small or buried rocks, on steep ground, in water, in warm country.
struct DriftPiece {
    Vec3d position;     // on the ground, at the middle of the rock's foot
    Vec3d up, along;    // unit; along points down the wind, both follow the ground
    double lengthM = 0.0, widthM = 0.0, heightM = 0.0;
};
PLANET_API bool driftBehind(const TerrainModel& terrain, const CragPiece& rock, DriftPiece& out);

} // namespace planet
