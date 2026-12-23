#include "PlanetPavement.h"
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetSurface.h"

#include <algorithm>
#include <array>

namespace planet {
namespace pavement {

constexpr int side = ChunkMeshParams{}.resolution;
constexpr int stride = 4;
constexpr int knots = side / stride + 1;
static_assert(side % stride == 0 && side * side * 2 <= 65536);

struct Draw {
    uint64_t key;
    double unit() {
        key += 0x9e3779b97f4a7c15ull;
        return hashToUnit(mix64(key));
    }
};

// Deposits vary continuously at the edges of streamed cells. Rate is in
// groups per square metre before small-scale sorting by wind and water.
struct Bed {
    double rate;
    double coarse;
    double grass;
    double cover;
};

Bed between(const Bed& a, const Bed& b, double t) {
    return {lerpd(a.rate,b.rate,t), lerpd(a.coarse,b.coarse,t),
            lerpd(a.grass,b.grass,t), lerpd(a.cover,b.cover,t)};
}

Bed depositAt(const TerrainModel& land, const Vec3d& dir, const TerrainSample& sample) {
    const auto kind = land.params().terrainKind;
    const uint32_t seed = land.params().seed;
    const Vec3d p = dir * land.radiusM();
    const double loose = smoothstep(-.24,.25,gradientNoise3(p*(1./18.7),seed+6152u));
    const double wash = saturate(.75*sample.talusMask + .44*sample.flowMask);
    const double debris = saturate(.55*loose + .72*wash + .34*sample.mountain);
    // On the dry side of a beach the sea is implicit, with kNoWaterM
    // in the vertex sample. Keep the same reference on both sides.
    const double above = heightAboveWaterM(sample);
    const double wrack = 1.-smoothstep(.36,1.75,above);
    const double river = 1.-smoothstep(.2,3.,sample.riverDistanceM);
    const double shore = std::max(wrack,river);
    Bed bed{};
    switch (kind) {
    case EPlanetTerrainKind::Desert: {
        // Leave long clean runs of sand on mobile dunes. A few stony
        // troughs collect coarser flakes and small patches of straw.
        const double erg = smoothstep(.19,.70,land.duneProvinceAt(dir)) *
                           (1.-smoothstep(.12,.34,sample.mountain));
        const double floor = smoothstep(.12,.69,loose+.38*wash);
        const double exposed = saturate(1.-erg + erg*floor*(.13+.6*wash));
        bed.rate = .156 + .40*loose + exposed*(.76+1.60*debris);
        bed.coarse = .11+.81*exposed;
        bed.grass = (.003+.078*exposed)*smoothstep(.05,.45,floor+.43*wash);
        bed.cover = .13*(1.-exposed);
        if (land.nature()) {
            // Desert pavement: fine gravel packed all over, and the coarse stones in patches of some strides, not one by one everywhere.
            const double patch = smoothstep(-.02,.30,gradientNoise3(p*(1./11.),seed+6161u)+.7*gradientNoise3(p*(1./47.),seed+6162u));
            bed.rate *= .55+1.25*patch;
            bed.coarse *= .10+1.25*patch;
            if (land.nature()->stoneHerds > 0.) {
                // Gravel lies widest, stones farther in, blocks at the heart of a field; what drifts over it leaves only its best pieces out.
                const double herd = stoneHerdAt(p,seed), wide = smoothstep(.40,.66,herd), heart = smoothstep(.62,.95,herd);
                const double sand = surfaceColourAt(land,dir,sample,0.,1.).sand, clean = smoothstep(.30,.75,sand);
                bed.rate = (.05+1.5*wide+1.5*heart)*(1.-clean*(.97-.45*heart));
                bed.coarse = .08+.55*wide*wide+.60*heart;
                bed.grass *= .5+.9*wide;
                bed.cover = .05+.22*clean;
            }
        }
        break;
    }
    case EPlanetTerrainKind::Earthlike:
    case EPlanetTerrainKind::Ocean:
    case EPlanetTerrainKind::Alpine: {
        const bool coast = kind == EPlanetTerrainKind::Ocean;
        const double snow = coast ? 0. : snowCoverAt(land,dir,sample.heightM,0.,land.climateAt(dir,sample.heightM));
        // Small chips vanish under snow first. Litter and meadow grass
        // occupy most inland soil. Bars, beaches and scree carry shingle.
        const double apron = saturate(.78*sample.mountain + .92*sample.talusMask);
        const double inland = (.038+.22*debris + .80*apron)*(coast ? 1.48 : 1.);
        bed.rate = lerpd(inland, .94+1.72*loose+.62*wash, shore) * (1.-.78*snow);
        bed.coarse = saturate(.42+.42*apron+.24*shore+.37*snow);
        bed.cover = .29*snow+.11*shore;
        break;
    }
    case EPlanetTerrainKind::Volcanic:
        bed = {1.16+1.76*debris,.95,0.,.018};
        break;
    case EPlanetTerrainKind::IceMoon:
        bed = {.29+1.08*debris,.67,0.,.16};
        break;
    case EPlanetTerrainKind::Moon:
    case EPlanetTerrainKind::Toxic:
        bed = {.85+1.7*debris,.81,0.,.043};
        break;
    }
    // Grading and foot traffic leave fines in the yard. Clear only the
    // actual structures at upload, so there is no bare ring round a site.
    if (!land.sites().empty()) {
        const double grade = land.siteBlendAt(dir);
        bed.rate *= 1.-.47*grade;
        bed.coarse *= 1.-.97*grade;
        bed.grass *= 1.-.98*grade;
        bed.cover += .15*grade;
    }
    return bed;
}

struct Vertex {
    Vec3d at;
    double water;
};

// Cache only vertices touched by a deposit or its loose fragments. The
// vertex samples, UV diagonal and minimum wavelength match buildChunkMesh.
struct Tile {
    const TerrainModel& land;
    const NodeId node;
    const NodeBounds bounds;
    const double step;
    const double wave;
    std::array<Vertex,(side+1)*(side+1)> grid{};
    std::array<Bed,knots*knots> beds{};
    std::array<bool,knots*knots> bank{};
    std::vector<const TerrainModel::Site*> pits;

    Tile(const TerrainModel& terrain, NodeId id)
        : land(terrain), node(id), bounds(nodeBounds(id)), step(bounds.size/side),
          wave(chunkMinWavelengthM(node,land.radiusM(),side)) {
        const double width = nodeEdgeLengthM(node,land.radiusM());
        for (const auto& site:land.sites()) {
            if (site.pitDepthM<=0. || site.pitOuterHalfM<=0.) continue;
            const double separation = length(nodeCenterDirection(node)-site.dir)*land.radiusM();
            if (separation < width+1.5*(site.pitOuterHalfM+4.)) pits.push_back(&site);
        }
    }

    Vec3d dir(double x, double y) const {
        return faceUvToDirection(node.face,bounds.u0+x*step,bounds.v0+y*step);
    }

    const Vertex& get(int x, int y, Bed* bed = nullptr) {
        Vertex& v = grid[x+(side+1)*y];
        if (dot(v.at,v.at)==0.) {
            const Vec3d up = dir(x,y);
            const auto sample = land.sampleAt(up,wave);
            v.at = up*(land.radiusM()+sample.heightM);
            v.water = sample.waterHeightM;
            if (bed) {
                *bed = depositAt(land,up,sample);
                if (sample.waterHeightM >= .5 && sample.riverDistanceM < 6. &&
                    std::abs(sample.heightM-sample.waterHeightM) < .65)
                    bank[x/stride + knots*(y/stride)] = true;
            }
        }
        return v;
    }

    Bed at(double x, double y) const {
        const int i = static_cast<int>(x/stride), j = static_cast<int>(y/stride);
        const Bed* row = beds.data()+j*knots+i;
        const double t = x/stride-i;
        return between(between(row[0],row[1],t),between(row[knots],row[knots+1],t),y/stride-j);
    }

    bool contact(double x, double y, PavementItem& item, double* bar = nullptr) {
        if (x<0. || y<0. || x>=side || y>=side) return false;
        const int i = static_cast<int>(x), j = static_cast<int>(y);
        const double u = x-i, v = y-j;
        const bool lower = u>=v;
        const auto& a = get(i,j);
        const auto& b = get(i+1,j+1);
        const auto& c = lower ? get(i+1,j) : get(i,j+1);
        const Vec3d ab = b.at-a.at, ac = c.at-a.at;
        const Vec3d p = a.at + ab*std::min(u,v) + ac*std::abs(u-v);
        const double radius = length(p);
        if (bar) {
            // Let a crown break the water. Reject vertical falls and faces on
            // the edge of a sheet, where there is no supported water depth.
            const double low = std::min({a.water,b.water,c.water});
            if (low < .5 || std::max({a.water,b.water,c.water})-low > .08) return false;
            const double water = a.water + (b.water-a.water)*std::min(u,v) + (c.water-a.water)*std::abs(u-v);
            *bar = radius-land.radiusM()-water;
            if (*bar < -.011 || *bar > .24) return false;
        } else if (radius-land.radiusM() < std::max({a.water,b.water,c.water})+.012) return false;
        const Vec3d radial = p*(1./radius);
        const Vec3d n = normalized(lower ? cross(ac,ab) : cross(ab,ac));
        const bool tuft = item.kind==PavementKind::DryGrass;
        if (dot(n,radial)<(bar ? .93 : tuft ? .92 : .752)) return false;
        for (const auto* pit:pits) {
            const Vec3d delta = (radial-pit->dir)*land.radiusM();
            if (std::max(std::abs(dot(delta,pit->north)),std::abs(dot(delta,pit->east))) <
                pit->pitOuterHalfM+4.) return false;
        }
        item.facet = static_cast<uint16_t>(2*(j*side+i)+(lower ? 0 : 1));
        item.form.position = p;
        item.form.up = toFloat(tuft ? normalized(n*.22+radial*.78) : n);
        return true;
    }
};

// Keep stones that touch. Reject an almost coincident pair, including
// fragments from a different pocket that share a triangle. Local indices
// make each tile independent of the order in which neighbours streamed.
struct Packing {
    std::vector<PavementItem>& out;
    const size_t start;
    std::array<unsigned,side*side> head{};
    std::vector<unsigned> previous;

    explicit Packing(std::vector<PavementItem>& items) : out(items), start(items.size()) {}

    bool add(const PavementItem& item, bool accent = false) {
        const int square = item.facet/2;
        const int x = square%side, y = square/side;
        const int reach = accent || item.form.scale>.28f ? 2 : 1;
        for (int j=std::max(0,y-reach);j<=std::min(side-1,y+reach);++j) {
            for (int i=std::max(0,x-reach);i<=std::min(side-1,x+reach);++i) {
                for (unsigned n=head[j*side+i];n;n=previous[n-1]) {
                    const auto& other = out[start+n-1].form;
                    const auto delta = item.form.position-other.position;
                    const double gap = (accent ? .62 : .314)*(item.form.scale+other.scale);
                    if (dot(delta,delta)<gap*gap) return false;
                }
            }
        }
        previous.push_back(head[square]);
        head[square] = static_cast<unsigned>(previous.size());
        out.push_back(item);
        return true;
    }
};

// Reflect tails that would otherwise be discarded along every tile boundary.
double folded(double x) {
    return x<0. ? -x : x>=side ? side*2.-x : x;
}

void dimensions(PavementItem& item, Draw& draw, const Bed& bed, double width) {
    const bool tuft = item.kind==PavementKind::DryGrass;
    item.form.variant = static_cast<uint32_t>(mix64(draw.key ^ 0x972cb113e1c2d381ull));
    item.form.yawRad = static_cast<float>(2.*kPi*draw.unit());
    item.form.scale = static_cast<float>(width);
    item.depthScale = static_cast<float>(.69+.44*draw.unit());
    item.heightScale = static_cast<float>(tuft ? .83+.48*draw.unit() : .54+.67*draw.unit());
    item.sink = static_cast<float>(tuft ? .035+.064*draw.unit() : std::min(.67,.15+.18*draw.unit()+bed.cover));
}

// Occasional larger stones exposed along a broken wash line. Use the
// existing terrain knots so there is no extra sampling on inland tiles.
void riverBars(Tile& tile, Packing& packing, uint64_t root, double area) {
    const auto seed = tile.land.params().seed;
    for (int j=0;j<side;++j) for (int i=0;i<side;++i) {
        const auto* bank = tile.bank.data() + i/stride + (j/stride)*knots;
        if (!(bank[0] || bank[1] || bank[knots] || bank[knots+1])) continue;
        Draw draw{mix64(root ^ 0xa18136afda230785ull ^ static_cast<uint64_t>(j*side+i))};
        const double x = i+.03+.94*draw.unit(), y = j+.03+.94*draw.unit();
        const double keep = draw.unit();
        if (keep >= area*2.70) continue;
        PavementItem stone{};
        double height;
        if (!tile.contact(x,y,stone,&height)) continue;
        const auto& p = stone.form.position;
        const double bend = gradientNoise3(p*(1./3.7),seed+6631u);
        const double fold = 1.-smoothstep(.018,.124,std::abs(height-.054-.184*bend));
        const double pocket = smoothstep(-.22,.28,gradientNoise3(p*(1./1.42),seed+6632u));
        const double rate = (.32+2.*fold)*(.52+.64*pocket)*(1.-smoothstep(.14,.24,height));
        if (keep >= rate*area) continue;
        if (!tile.land.sites().empty() && tile.land.siteAt(normalized(p))>.05) continue;
        // The three local scans are 50–55% as tall as their long axis.
        // Embed the lower third, leaving a 2.2–5 cm crown among the relief.
        const double s = draw.unit();
        stone.kind = PavementKind::Stone;
        stone.form.variant = static_cast<uint32_t>(mix64(draw.key));
        stone.form.yawRad = static_cast<float>(draw.unit()*2.*kPi);
        stone.form.scale = static_cast<float>(.132+.075*s*s);
        stone.depthScale = static_cast<float>(.77+.25*draw.unit());
        stone.heightScale = static_cast<float>(.61+.13*draw.unit());
        stone.sink = static_cast<float>(.33+.10*draw.unit());
        packing.add(stone,true);
    }
}

} // namespace pavement

void scatterPavement(const TerrainModel& terrain, const NodeId& node, std::vector<PavementItem>& out,
                     bool riverStones) {
    using pavement::Bed;
    using pavement::Draw;
    using pavement::Tile;
    using pavement::side;
    using pavement::stride;
    using pavement::knots;
    const double radius = terrain.radiusM();
    const Vec3d centre = nodeCenterDirection(node);
    const uint32_t seed = terrain.params().seed;
    const bool desert = terrain.params().terrainKind == EPlanetTerrainKind::Desert;
    Tile tile(terrain,node);
    bool land = false;
    for (int j=0;j<knots;++j) {
        for (int i=0;i<knots;++i) {
            const auto& v = tile.get(i*stride,j*stride,&tile.beds[j*knots+i]);
            land |= length(v.at)-radius>v.water-.12;
        }
    }
    if (!land) return;

    // Convert physical widths and group density to the local tangent
    // grid. A cube corner covers less ground than a face centre.
    const Vec3d dx = (tile.dir(side*.5+1.,side*.5)-centre)*radius;
    const Vec3d dy = (tile.dir(side*.5,side*.5+1.)-centre)*radius;
    const double area = length(cross(dx,dy));
    const double stepX = length(dx), stepY = area/stepX;
    const double skew = dot(dx,dy)/(stepX*stepX);
    const uint64_t root = mix64(packNodeId(node)^mix64(seed^0xf212573au));
    const Vec3d wind{.77,-.60,.21};
    pavement::Packing packing(out);
    for (int j=0;j<side;++j) {
        for (int i=0;i<side;++i) {
            Draw draw{mix64(root+static_cast<uint64_t>(i+j*side))};
            const double x = i+.015+.97*draw.unit();
            const double y = j+.015+.97*draw.unit();
            const Bed bed = tile.at(x,y);
            const double keep = draw.unit();
            if (keep>=area*bed.rate*3.6) continue;
            const Vec3d p = tile.dir(x,y)*radius;
            // Long streaks intersect pockets on a much shorter wavelength.
            // All coordinates are fixed to the planet, including the wind.
            const double seam = gradientNoise3((p-wind*(.69*dot(p,wind)))*(1./3.2),seed+6251u);
            const double pocket = gradientNoise3(p*(1./1.13),seed+6252u);
            const double ridge = 1.-smoothstep(.024,.224,std::abs(seam+.25*pocket));
            const double rich = smoothstep(-.10,.30,pocket+.4*seam);
            const double deposit = .04+.33*rich+.72*ridge+1.75*ridge*rich+.74*rich*rich*rich;
            if (keep>=area*bed.rate*deposit) continue;

            const double drawSize = draw.unit();
            const double coarse = bed.coarse*(.72+.40*rich+.12*ridge);
            const double s = draw.unit();
            PavementItem lead{};
            double width;
            if (draw.unit()<bed.grass*(.35+1.25*rich)) {
                lead.kind = PavementKind::DryGrass;
                width = .12+.26*s;
            } else if (drawSize<.043*coarse) {
                lead.kind = PavementKind::Block;
                width = .211+.188*s*s+(desert && terrain.nature() ? .22*s*s*s*s*s*s : 0.);
            } else if (drawSize<.46*coarse) {
                lead.kind = PavementKind::Stone;
                width = .089+.161*s*s;
            } else {
                lead.kind = PavementKind::Chip;
                width = .029+.059*s*s;
            }
            if (!tile.contact(x,y,lead)) continue;
            dimensions(lead,draw,bed,width);
            if (!packing.add(lead)) continue;

            // A larger clast catches a tail of smaller fragments. Some
            // groups have just one stray chip, others are a dense pocket.
            const double spread = draw.unit();
            const int count = static_cast<int>(spread*spread*(3.4+4.6*rich+2.6*ridge)+
                              (lead.kind==PavementKind::Block ? 3. : 0.));
            const double phase = draw.unit()*2.*kPi;
            for (int k=0;k<count;++k) {
                const double size = draw.unit();
                const bool pebble = (lead.kind==PavementKind::Block || lead.kind==PavementKind::Stone) && size>.84;
                const double chip = pebble ? .089+.054*(size-.84)/.16 : .025+.063*size*size;
                const double range = .51*width+.59*chip+.022+.19*draw.unit();
                const double angle = phase+2.39996*k+.47*draw.unit();
                const double oy = range*std::sin(angle)/stepY;
                const double ox = range*std::cos(angle)/stepX-skew*oy;
                PavementItem flake{};
                flake.kind = pebble ? PavementKind::Stone : PavementKind::Chip;
                dimensions(flake,draw,bed,chip);
                if (tile.contact(pavement::folded(x+ox),pavement::folded(y+oy),flake)) packing.add(flake);
            }
        }
    }

    if (riverStones && terrain.params().terrainKind==EPlanetTerrainKind::Earthlike)
        pavement::riverBars(tile,packing,root,area);
}

} // namespace planet
