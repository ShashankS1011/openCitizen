#include "PlanetWoodland.h"

#include "PlanetStands.h"
#include "PlanetSurface.h"
#include "PlanetChunkMesh.h"
#include "PlanetBiomes.h"
#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"

#include <algorithm>
#include <array>

namespace planet {
namespace {

struct ForestDraw {
    uint64_t next;
    double get() {
        next += 0x9e3779b97f4a7c15ull;
        return hashToUnit(mix64(next));
    }
};

constexpr int side = ChunkMeshParams{}.resolution;

double colonyAt(const Vec3d& surfaceM, uint32_t seed) {
    return gradientNoise3(surfaceM*(1./7.9),seed+7151u);
}

double pocketAt(double colony, double shade) {
    return smoothstep(-.24,.21,colony+.25*shade-.06);
}

// The normal from the height field is too smooth for fallen leaves. Sample
// the three vertices *as tessellated*, including the minimum wavelength,
// and use the same 00–11 diagonal as buildChunkMesh. Caching grid points
// avoids re-evaluating terrain under adjacent groups.
struct WoodlandTile {
    const TerrainModel& terrain;
    NodeId cell;
    NodeBounds bounds;
    double spacing;
    double minWave;
    std::array<Vec3d, (side+1)*(side+1)> cache{};

    explicit WoodlandTile(const TerrainModel& land, const NodeId& node)
        : terrain(land), cell(node), bounds(nodeBounds(node)), spacing(bounds.size/side),
          minWave(chunkMinWavelengthM(node,land.radiusM(),side)) {}

    Vec3d direction(double u, double v) const {
        return faceUvToDirection(cell.face, bounds.u0 + spacing*u, bounds.v0 + spacing*v);
    }

    Vec3d point(int i, int j) {
        auto& p = cache[static_cast<size_t>(i + j*(side+1))];
        if (dot(p,p) == 0.) {
            const auto up = direction(i,j);
            p = up * (terrain.radiusM()+terrain.sampleAt(up,minWave).heightM);
        }
        return p;
    }
};


// Conditional means of the actual groundGrowthAt and shelterForestFloor.
// 131072 independent surface points on Arden per cell (seed 42, R=640 km).
// Height/spread weighted by projected area. Forest knots from 1/8 through 7/8 at step 1/16.
// Interpolate in seep rather than unfiltered flowMask.
struct MeadowMean { double density, aspect; };
MeadowMean meanMeadow(double forest, double flow, bool shelter) {
    struct Pair { double dryDensity, wetDensity, dryAspect, wetAspect; };
    static constexpr Pair WithoutShelter[] = {
        {0.696795, 0.797768, 0.955436, 0.999060},
        {0.690731, 0.790721, 0.954756, 0.998256},
        {0.656835, 0.751342, 0.950890, 0.993675},
        {0.600512, 0.685933, 0.944238, 0.985733},
        {0.530626, 0.604823, 0.935626, 0.975311},
        {0.455417, 0.517612, 0.926069, 0.963480},
        {0.381710, 0.432236, 0.916849, 0.951598},
        {0.314543, 0.354534, 0.909521, 0.941349},
        {0.257163, 0.288252, 0.905744, 0.934597},
        {0.211309, 0.235366, 0.906753, 0.932877},
        {0.177688, 0.196649, 0.912336, 0.936317},
        {0.156576, 0.172368, 0.919691, 0.942361},
        {0.148499, 0.163086, 0.923693, 0.945899},
    };
    static constexpr Pair Sheltered[] = {
        {0.696795, 0.797768, 0.955436, 0.999060},
        {0.690358, 0.790294, 0.954685, 0.998182},
        {0.627894, 0.718245, 0.945083, 0.987557},
        {0.512656, 0.585794, 0.924287, 0.964685},
        {0.377530, 0.431021, 0.893912, 0.931231},
        {0.251513, 0.287124, 0.855961, 0.889246},
        {0.153173, 0.174851, 0.813230, 0.841831},
        {0.087353, 0.099640, 0.770720, 0.794491},
        {0.048775, 0.055603, 0.736025, 0.755454},
        {0.028794, 0.032814, 0.715485, 0.731620},
        {0.020171, 0.022945, 0.708062, 0.722495},
        {0.017300, 0.019609, 0.706483, 0.720558},
        {0.016296, 0.018444, 0.706099, 0.720090},
    };
    const auto* table = shelter ? Sheltered : WithoutShelter;
    const double index = std::clamp(16.*forest-2.,0.,12.);
    const int i = std::min(static_cast<int>(index),11);
    const double f = index - i;
    const double wet = smoothstep(.12,.74,flow);
    const auto& a = table[i];
    const auto& b = table[i+1];
    return {
        lerpd(lerpd(a.dryDensity,a.wetDensity,wet), lerpd(b.dryDensity,b.wetDensity,wet), f),
        lerpd(lerpd(a.dryAspect,a.wetAspect,wet), lerpd(b.dryAspect,b.wetAspect,wet), f)
    };
}

// Number of candidate roots in the real rounded scatter grids per
// nominal square metre, relative to one periodic projected sample.
double gridCorrection(double radius) {
    double roots = 0.;
    for (int i=0; i!=3; ++i) {
        const int level = levelForEdgeLength(radius, 8. * (1<<i));
        const double edge = (kPi*.5*radius) / double(1ull << level);
        const double cellsPerEdge = std::max(1.,std::round(edge / meadowLayer(10u+i).spacingM));
        roots += (cellsPerEdge*cellsPerEdge)/(edge*edge);
    }
    return roots * (28.8*28.8/13964.);
}

} // namespace

double meadowSiteCorrection(const Vec3d& unitDir, double radius, double height) {
    // A uniform face-angle grid covers less area at the sides of a cube
    // face. This is the reciprocal Jacobian of faceUvToDirection relative
    // to the face centre, symmetric so there is no preferred seam.
    const double x=unitDir.x*unitDir.x, y=unitDir.y*unitDir.y, z=unitDir.z*unitDir.z;
    const double m=std::max({x,y,z});
    const double angular=2.*m*std::sqrt(m)/((m+x)*(m+y)*(m+z));
    const double radial=radius/(radius+height);
    static const double nominal = gridCorrection(kArdenRadiusM);
    return angular * radial * radial * (radius == kArdenRadiusM ? nominal : gridCorrection(radius));
}

ScatterLayer meadowLayer(uint32_t layerId) {
    // IDs also seed the scatter and must survive a change of cell size.
    ScatterLayer layer;
    layer.layerId = layerId;
    layer.spacingM = layerId == 10 ? .30 : layerId == 11 ? .48 : .85;
    layer.minAltitudeM = layerId == 10 ? .75 : layerId == 11 ? .95 : 1.25;
    layer.minTempC = 1.;
    layer.maxTempC = 45.;
    layer.minMoisture = .12;
    layer.clusterWavelengthM = 0.;
    layer.scaleMin = layerId == 10 ? .78f : layerId == 11 ? .72f : .75f;
    layer.scaleMax = layerId == 10 ? 1.18f : layerId == 11 ? 1.12f : 1.15f;
    layer.snowSensitive = true;
    return layer;
}

MeadowSite meadowSiteAt(const TerrainModel& terrain, const BiomeRegistry* biomes,
        const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg) {
    static const ScatterLayer low = meadowLayer(10), middle = meadowLayer(11), high = meadowLayer(12);
    double suitable = scatterDensityAt(terrain, low, unitDir, sample, slopeDeg);
    if (suitable <= 0.) return {};
    // The only difference between strata in scatterDensityAt is the
    // saltwater exclusion. Inside its transition count each root once.
    if (sample.waterHeightM <= 0. && heightAboveWaterM(sample) < high.minAltitudeM+3.) {
        const double a = 1./(low.spacingM*low.spacingM), b = 1./(middle.spacingM*middle.spacingM);
        const double c = 1./(high.spacingM*high.spacingM);
        suitable = (suitable*a + b*scatterDensityAt(terrain,middle,unitDir,sample,slopeDeg)
                             + c*scatterDensityAt(terrain,high,unitDir,sample,slopeDeg)) / (a+b+c);
    }
    double tall = 0.;
    // The open country has its own plants (PlanetSurface.h); the table of biomes is for the older, built one.
    const double wild = terrain.nature() && terrain.params().living ? terrain.wildAt(unitDir) : 0.;
    double wildGrass = 0., wildTall = 0.;
    if (wild > 0.) {
        const Flora f = wildFlora(terrain, unitDir, sample, slopeDeg, terrain.climateAt(unitDir, sample.heightM), terrain.natureAt(unitDir, 0.).flow, 0.);
        wildGrass = f.grass() * (1. - smoothstep(.55, .95, std::tan(std::min(slopeDeg, 60.) * kPi / 180.)));
        wildTall = f.grass() > 0. ? saturate(f.tall() / f.grass()) : 0.;
        if (wild >= 1.) { return {suitable*wildGrass*meadowSiteCorrection(unitDir,terrain.radiusM(),sample.heightM),wildTall}; }
    }
    if (biomes) {
        const ResolvedBiome biome = biomes->resolveAt(terrain,unitDir,sample,slopeDeg);
        double enabled = 0.;
        auto contribute = [&](ERuntimeBiomeId id, double weight) {
            if (weight <= 0.) return;
            const auto* def = biomes->findBiome(id);
            if (def && !def->slot(EBiomeScatterSlot::Grass).enabled) return;
            enabled += weight;
            if (id == ERuntimeBiomeId::Arden_FoothillFarmland) tall += weight;
        };
        contribute(biome.primary,biome.primaryWeight);
        contribute(biome.secondary,1.-biome.primaryWeight);
        if (enabled <= 0. && wild <= 0.) return {};
        suitable *= lerpd(enabled, wildGrass, wild);
        tall = lerpd(enabled > 0. ? tall / enabled : wildTall, wildTall, wild);
    }
    return {suitable*meadowSiteCorrection(unitDir,terrain.radiusM(),sample.heightM),tall};
}

MeadowFootprint meadowFootprintAt(const TerrainModel& terrain, const BiomeRegistry* biomes,
        const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg, double forest, double gridM, bool shelter) {
    const auto sites = meadowSiteAt(terrain,biomes,unitDir,sample,slopeDeg);
    return meadowFootprintForSite(terrain,sites,unitDir,sample,forest,gridM,shelter);
}

MeadowFootprint meadowFootprintForSite(const TerrainModel& terrain, const MeadowSite& sites,
        const Vec3d& unitDir, const TerrainSample& sample, double forest, double gridM, bool shelter) {
    if (sites.density <= 0.) return {};
    // A distant vertex represents an area. Stop undersampling the 3.4 m
    // growth noise, keeping the conditional mean at this flow and cover.
    const double broad = smoothstep(1.2,7.5,gridM);
    auto field = meanMeadow(forest,sample.flowMask,shelter);
    if (broad < 1.) {
        const Vec3d point = unitDir*terrain.radiusM();
        auto growth = groundGrowthAt(point,terrain.params().seed,forest,sample.flowMask);
        if (shelter) shelterForestFloor(growth,point,terrain.params().seed,forest);
        const double local = growth.grassChance*growth.grassSpread*growth.grassSpread;
        const double aspect = growth.grassHeight/growth.grassSpread;
        // The projected leaf area sets the weight of the corresponding
        // height. Interpolating the aspect directly overweights gaps.
        const double density = lerpd(local,field.density,broad);
        field.aspect = lerpd(local*aspect,field.density*field.aspect,broad) / std::max(1.e-8,density);
        field.density = density;
    }
    return {sites.density*field.density,sites.pasture,field.aspect};
}

void shelterForestFloor(GroundGrowth& growth, const Vec3d& surfaceM, uint32_t seed, double cover) {
    if (cover <= .18) return;
    const double canopy = smoothstep(.18,.76,cover);
    const double drift = pocketAt(colonyAt(surfaceM,seed),growth.shade);
    // Short wood sedge survives under the mat of needles. Retain tall
    // clumps at breaks in the canopy and on the edges of sunny glades.
    const double bed = canopy * saturate(.38 + .44*drift + .33*growth.litter + .12*growth.shade);
    growth.grassChance *= 1. - .903*bed;
    growth.grassHeight *= 1. - .694*bed;
    growth.grassSpread *= 1. - .444*bed;
}

namespace {
// The crowns over a node and close by, and what they drop.
struct Crown { Vec3d at; double reachM; bool needles; };

std::vector<Crown> crownsOver(const TerrainModel& terrain, const NodeId& node) {
    std::vector<Crown> all;
    std::vector<NodeId> asked;
    std::vector<StandTree> trees;
    const NodeBounds box = nodeBounds(node);
    for (int j = -1; j <= 1; ++j) { for (int i = -1; i <= 1; ++i) {
        // (By direction, so that it holds across the edges of the cube's faces too.)
        const NodeId next = nodeContaining(faceUvToDirection(node.face, box.u0 + (0.5 + i) * box.size, box.v0 + (0.5 + j) * box.size), node.level);
        if (std::any_of(asked.begin(), asked.end(), [&](const NodeId& k) { return packNodeId(k) == packNodeId(next); })) { continue; }
        asked.push_back(next);
        trees.clear();
        scatterStands(terrain, next, trees);
        for (const StandTree& t : trees) {
            // Leaves drift further than needles; a dead tree has dropped its own long ago, and bark and twigs lie in their place.
            const bool needles = t.wood == Wood::Spruce || t.wood == Wood::Juniper;
            all.push_back({t.at.position, std::max(0.6, habitOf(t.wood).crownShare * t.heightM) * (needles ? 1.25 : 1.7), needles});
        }
    } }
    return all;
}
} // namespace

void scatterForestFloor(const TerrainModel& terrain, const NodeId& node, bool conifers,
                        std::vector<ForestFloorItem>& out, bool stands) {
    if (terrain.params().terrainKind != EPlanetTerrainKind::Earthlike) return;
    const double r = terrain.radiusM();
    const bool fallen = stands && terrain.wildAt(nodeCenterDirection(node)) >= 1.0;
    const std::vector<Crown> crowns = fallen ? crownsOver(terrain,node) : std::vector<Crown>{};
    if (fallen && crowns.empty()) return;
    const uint32_t seed = terrain.params().seed;
    const uint64_t root = mix64(packNodeId(node) ^ mix64(seed ^ 0x178ab642u));
    WoodlandTile tile(terrain,node);
    constexpr int group = 4;
    static_assert(side%group==0 && side*side*2<=65536);
    for (int j=0;j<side;j+=group) {
        for (int i=0;i<side;i+=group) {
            const Vec3d up = tile.direction(i+.5*group,j+.5*group);
            const auto at = terrain.sampleAt(up,tile.minWave);
            if (heightAboveWaterM(at)<.5 || at.heightM<2. || terrain.siteAt(up)>.3) continue;
            const double cover = fallen ? 1. : forestCoverAt(terrain,up,at,0.);
            if (cover < .145) continue;
            const auto climate = terrain.climateAt(up,at.heightM);
            const auto growth = groundGrowthAt(up*r,seed,cover,at.flowMask);
            const double moist = smoothstep(.39,.79,climate.moisture);
            const double canopy = smoothstep(.14,.70,cover);
            const double colony = colonyAt(up*r,seed);
            const double pocket = pocketAt(colony,growth.shade);
            const double chance = canopy*(.18+.39*growth.litter+.29*pocket+.14*growth.fronds);
            double needled = 0., leaved = 0.;
            if (fallen) {
                for (const Crown& c : crowns) {
                    const Vec3d d = c.at-up*(r+at.heightM);
                    const double near = 1.-smoothstep(.45,1.,std::sqrt(dot(d,d))/c.reachM);
                    (c.needles ? needled : leaved) += near;
                }
                if (needled+leaved < .02) continue;
            }
            const double lying = fallen ? saturate(needled+leaved)*(.55+.45*pocket) : chance;
            // Sweep dry leaves together into drifts, with a few strays in the gaps.
            const double prevailing = 7.*gradientNoise3(up*(r/25.),seed+7152u);
            for (int y=j;y<j+group;++y) {
                for (int x=i;x<i+group;++x) {
                    ForestDraw dice{mix64(root+static_cast<uint64_t>(x+y*side))};
                    if (dice.get() >= lying) continue;
                    const double u = .09+.82*dice.get();
                    const double v = .09+.82*dice.get();
                    const bool lower = u>=v;
                    const Vec3d a = tile.point(x,y);
                    const Vec3d b = tile.point(x+1,y+1);
                    const Vec3d c = lower ? tile.point(x+1,y) : tile.point(x,y+1);
                    const Vec3d p = a+(b-a)*std::min(u,v)+(c-a)*std::abs(u-v);
                    const Vec3d normal = normalized(lower ? cross(c-a,b-a) : cross(b-a,c-a));
                    const double level = dot(normal,up);
                    if (level < .934 || length(p)-r < at.waterHeightM+.12 || level < .989-.055*dice.get()) continue;
                    const double draw = dice.get();
                    const bool needle = dice.get() < (fallen ? needled/(needled+leaved) : conifers ? .81 : .16);
                    FloorSpecies species;
                    if (draw < (.042+.34*growth.fronds)*moist) species = Sorrel;
                    else if (needle) species = dice.get() < .114 ? FallenCone : Needles;
                    else species = dice.get() < .69 ? OakLeaves : MapleLeaves;
                    const double age = saturate(.29*growth.senescence+.23*pocket+.76*dice.get());
                    const double scale = species==Sorrel ? .7+.75*dice.get() : .71+.52*dice.get();
                    const double spread = dice.get()<.41 ? 2.*kPi : 1.8;
                    const double yaw = (dice.get()-.5)*spread + prevailing;
                    ForestFloorItem f{};
                    f.form.position = p;
                    f.form.up = toFloat(normal);
                    f.form.yawRad = static_cast<float>(yaw);
                    f.form.scale = static_cast<float>(scale);
                    f.form.variant = static_cast<uint32_t>(species);
                    f.facet = static_cast<uint16_t>(2*(y*side+x)+(lower ? 0 : 1));
                    f.dryness = static_cast<float>(saturate(1.-.69*moist-.19*growth.shade+.21*(dice.get()-.5)));
                    f.shade = static_cast<float>(growth.shade);
                    f.phase = static_cast<float>(growth.phase+.27*(dice.get()-.5));
                    f.age = static_cast<float>(age);
                    out.push_back(f);
                }
            }
        }
    }
}

void scatterSaplings(const TerrainModel& terrain, const NodeId& node, bool conifers,
                     std::vector<ScatterInstance>& out) {
    if (terrain.params().terrainKind!=EPlanetTerrainKind::Earthlike) return;
    auto layer = forestLayer();
    layer.layerId = 0x6702u;
    layer.spacingM = 4.1;
    layer.variantCount = 3;
    layer.scaleMin = .45f;
    layer.scaleMax = 1.42f;
    std::vector<ScatterInstance> candidates;
    scatterNode(terrain,node,layer,candidates);
    for (auto young : candidates) {
        const auto dir = normalized(young.position);
        if (terrain.siteAt(dir)>.095) continue;
        const Vec3d p = dir*terrain.radiusM();
        const uint32_t seed = terrain.params().seed+7298u;
        const double gap = gradientNoise3(p*(1./17.),seed);
        const double group = gradientNoise3(p*(1./5.7),seed+1u);
        const double stand = smoothstep(-.047,.296,.71*gap+.43*group);
        const double survival = (.06+.79*stand)*(conifers ? 1. : .17);
        const double chance = hashToUnit(mix64(static_cast<uint64_t>(young.yawRad*1.e7) ^ seed));
        if (chance>survival) continue;
        young.scale = static_cast<float>((.53+1.38*stand)*young.scale);
        out.push_back(young);
    }
}

} // namespace planet
