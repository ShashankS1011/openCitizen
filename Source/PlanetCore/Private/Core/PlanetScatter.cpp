#include "PlanetScatter.h"

#include "PlanetCubeSphere.h"
#include "PlanetForest.h"
#include "PlanetNoise.h"

#include <algorithm>
#include <cmath>

namespace planet {

namespace {

constexpr int kMaxScatterCellsPerSide = 256;
constexpr double kForestSlopeLimitDeg = 22.0;

// Never spawn trees or ground-cover inside an excavated open-pit quarry (e.g., Deepvein Gorge -144 m pit).
bool isInsideExcavatedPit(const TerrainModel& terrain, const Vec3d& unitDir) {
    const double r = terrain.radiusM();
    for (const TerrainModel::Site& site : terrain.sites()) {
        if (site.pitDepthM > 0.0 && site.pitOuterHalfM > 0.0) {
            const Vec3d delta = (unitDir - site.dir) * r;
            const double cheb = std::max(std::abs(dot(delta, site.north)), std::abs(dot(delta, site.east)));
            if (cheb < site.pitOuterHalfM + 4.0) {
                return true;
            }
        }
    }
    return false;
}

// Small repeatable random stream for one candidate.
struct ScatterRandom {
    uint64_t state;

    double next() {
        state = mix64(state);
        return hashToUnit(state);
    }
};

} // namespace

int levelForEdgeLength(double radiusM, double targetEdgeM) {
    const double faceEdge = radiusM * (kPi / 2.0);
    int best = 0;
    double bestError = std::fabs(faceEdge - targetEdgeM);
    for (int level = 1; level <= kMaxQuadtreeLevel; ++level) {
        const double edge = faceEdge / static_cast<double>(1ull << level);
        const double error = std::fabs(edge - targetEdgeM);
        if (error < bestError) {
            bestError = error;
            best = level;
        }
    }
    return best;
}

ScatterLayer forestLayer() {
    ScatterLayer layer;
    layer.layerId = 1;
    layer.forest = true;
    return layer;
}

double heightAboveWaterM(const TerrainSample& sample) {
    return sample.waterHeightM > kNoWaterM * 0.5 ? sample.heightM - sample.waterHeightM : sample.heightM;
}

static double forestCover(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample,
                          double slopeDeg, double woodlandSlopeDeg, const Climate* knownClimate = nullptr,
                          const BiomeSample* knownBiome = nullptr) {
    if (isInsideExcavatedPit(terrain, unitDir)) {
        return 0.0;
    }
    const double above = heightAboveWaterM(sample);
    if (sample.heightM < 1.2 || above < 0.3 || slopeDeg >= kForestSlopeLimitDeg) {
        return 0.0;
    }
    // Foliage and native regional trees continue organically up to and through built locations;
    // individual physical buildings, landing pads, and walkways clear their tight footprints via
    // APlanetActor::AddClearing() rather than stripping a huge bald disc around the whole site.
    const Climate climate = knownClimate ? *knownClimate : terrain.climateAt(unitDir, sample.heightM);
    const bool alpineWorld = terrain.params().terrainKind == EPlanetTerrainKind::Alpine;
    // Boreal conifers on cold Alpine worlds thrive well below freezing down into snow-blanketed
    // valleys and lower mountain slopes, while Earthlike temperate treelines stay unchanged.
    const double coldMinC = alpineWorld ? -12.0 : -1.0;
    const double coldFullC = alpineWorld ? -4.5 : 5.5;
    const double suited = smoothstep(0.20, 0.50, climate.moisture) * smoothstep(coldMinC, coldFullC, climate.temperatureC) *
                          (1.0 - smoothstep(33.0, 41.0, climate.temperatureC));
    // Trees follow rivers and lakeshores into drier or open valley country.
    const double riverside = 1.0 - smoothstep(18.0, 320.0, sample.riverDistanceM);
    if (suited <= 0.0 && riverside <= 0.0) {
        return 0.0;
    }

    const BiomeSample biome = knownBiome ? *knownBiome :
        terrain.biomeAt(unitDir, sample.heightM, woodlandSlopeDeg, sample.mountain, climate);
    const double r = terrain.radiusM();
    const uint32_t seed = terrain.params().seed + 7000u;
    const double localEdge = 0.55 * gradientNoise3(unitDir * (r / 640.0), seed + 2u) +
                             0.30 * gradientNoise3(unitDir * (r / 180.0), seed + 3u) +
                             0.15 * gradientNoise3(unitDir * (r / 65.0), seed + 4u);

    // Coherent regional biome provinces: sweeping open grassland valleys stay clear (0..0.05)
    // while moist valley flanks, foothills and woodland provinces form dense cohesive forests
    // with organic treelines.
    const double provinceWood = suited * (biome.woodland * 1.38 + 0.34 * localEdge);
    const double galleryWood = riverside * (0.46 + 0.34 * suited + 0.24 * localEdge) *
                               smoothstep(coldMinC, alpineWorld ? -5.0 : 5.0, climate.temperatureC);
    // Occasional picturesque small meadow copses / hedgerow groves dotting wide open valleys.
    const double copse = suited * smoothstep(0.22, 0.41, gradientNoise3(unitDir * (r / 210.0), seed + 88u)) *
                         smoothstep(0.02, 0.27, gradientNoise3(unitDir * (r / 1550.0), seed + 92u)) * 0.88;
    // Trees also climb gently up moist Lidar hydraulic-flow ravines and swales.
    const double gullyForest =
        suited * smoothstep(0.28, 0.72, static_cast<double>(sample.flowMask)) *
        (1.0 - smoothstep(14.0, 22.0, slopeDeg)) * 0.62;
    double raw = provinceWood > galleryWood ? provinceWood : galleryWood;
    raw = raw > copse ? raw : copse;
    raw = raw > gullyForest ? raw : gullyForest;
    double cover = smoothstep(0.28, 0.78, raw);
    // Trees hug valleys, riverbanks, and gentle lower aprons, staying completely off steep rocky
    // mountainsides, active scree aprons, and wind-scoured exposed rock crests.
    cover *= 1.0 - smoothstep(13.5 + 3.0 * (1.0 - biome.highlandRock), 22.0, slopeDeg);
    cover *= 1.0 - smoothstep(0.16, 0.34, sample.mountain) * smoothstep(9.0, 17.0, slopeDeg);
    if (sample.stampWeight > 0.0f) {
        const double ridgeWear = smoothstep(0.54, 0.84, static_cast<double>(sample.wearMask)) *
                                 smoothstep(7.0, 18.0, slopeDeg);
        const double steepTalus = smoothstep(0.44, 0.78, static_cast<double>(sample.talusMask)) *
                                  smoothstep(10.0, 20.0, slopeDeg);
        cover *= (1.0 - 0.85 * ridgeWear) * (1.0 - 0.75 * steepTalus);
    }
    // Natural glades inside dense forests.
    const double gladeCountry = smoothstep(-0.15, 0.40, gradientNoise3(unitDir * (r / 2600.0), seed + 60u));
    cover *= 1.0 - 0.85 * gladeCountry * smoothstep(0.20, 0.44, gradientNoise3(unitDir * (r / 280.0), seed + 50u));
    // Bare shores and banks.
    cover *= smoothstep(1.4, 4.5, sample.heightM) * smoothstep(0.3, 1.2, above);
    // NEVER clear-cut a circular plot around settlements: native forest grows organically up to and
    // between buildings, with ONLY tight per-building/pad/walkway footprints cleared via APlanetActor::AddClearing().
    return saturate(cover);
}

double forestCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg) {
    return forestCover(terrain, unitDir, sample, slopeDeg, slopeDeg);
}

double forestCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample,
                     double slopeDeg, const Climate& climate, const BiomeSample& biome) {
    return forestCover(terrain, unitDir, sample, slopeDeg, slopeDeg, &climate, &biome);
}

// An upper bound before spending two more full terrain queries on the slope.
// In biomeAt, a 14.5 degree slope maximizes foothillBelt and zeroes valleyFloor.
// All remaining slope terms in forestCover are penalties, so evaluate them at
// zero. Testing a flat biome here would incorrectly erase real hillside stands.
static double maxForestCover(const TerrainModel& terrain, const Vec3d& dir, const TerrainSample& sample) {
    return forestCover(terrain, dir, sample, 0., 14.5);
}

// TerrainModel::slopeDegAt's 2 m finite differences, reusing the exact centre
// height. Keep the gradient for wide rooted patches. On the specialized
// forest path, the first tangent alone can rule out any accepted tree.
static double scatterSlopeDeg(const TerrainModel& terrain, const Vec3d& dir, double heightM,
                              bool fastForest, Vec3d& localNormal) {
    constexpr double stepM = 2.;
    const Vec3d helper = std::fabs(dir.z) < 0.9 ? Vec3d(0., 0., 1.) : Vec3d(1., 0., 0.);
    const Vec3d t1 = normalized(cross(helper, dir));
    const double angle = stepM / terrain.radiusM();
    const double dx = (terrain.heightAt(normalized(dir + t1 * angle)) - heightM) / stepM;
    if (fastForest && std::fabs(dx) > std::tan(kForestSlopeLimitDeg * kPi / 180.) + 1.e-9) {
        return 90.;
    }
    const Vec3d t2 = cross(dir, t1);
    const double dy = (terrain.heightAt(normalized(dir + t2 * angle)) - heightM) / stepM;
    localNormal = dir - t1 * dx - t2 * dy;
    return std::atan(std::sqrt(dx * dx + dy * dy)) * (180. / kPi);
}

double snowCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, double heightM, double slopeDeg,
                   const Climate& climate) {
    const auto kind = terrain.params().terrainKind;
    const double snowCold = (kind == EPlanetTerrainKind::Alpine)
                                ? (1.0 - smoothstep(-0.5, 3.5, climate.temperatureC))
                                : (1.0 - smoothstep(-5.0, -1.0, climate.temperatureC));
    const double snowSlope = (kind == EPlanetTerrainKind::Alpine)
                                 ? (1.0 - smoothstep(46.0, 62.0, slopeDeg))
                                 : (1.0 - smoothstep(45.0, 60.0, slopeDeg));
    double snowCover = snowCold * snowSlope;
    if (kind == EPlanetTerrainKind::Alpine) {
        const double patchNoise = gradientNoise3(unitDir * (terrain.radiusM() / 380.0), terrain.params().seed + 925u);
        const double driftNoise = gradientNoise3(unitDir * (terrain.radiusM() / 110.0), terrain.params().seed + 928u);
        const double valleyCold = 1.0 - smoothstep(0.5, 5.5, climate.temperatureC);
        const double coldSnow = saturate(snowCold + 0.35 * smoothstep(-0.1, 0.4, patchNoise) * valleyCold);
        const double elevSnow = smoothstep(160.0, 350.0, heightM + 45.0 * patchNoise + 18.0 * driftNoise);
        snowCover = (coldSnow > elevSnow ? coldSnow : elevSnow) * snowSlope;
    }
    return snowCover;
}

double scatterDensityAt(const TerrainModel& terrain, const ScatterLayer& layer, const Vec3d& unitDir,
                        const TerrainSample& sample, double slopeDeg) {
    if (isInsideExcavatedPit(terrain, unitDir)) {
        return 0.0;
    }
    if (layer.forest) {
        return saturate(layer.densityScale * forestCoverAt(terrain, unitDir, sample, slopeDeg));
    }
    const double heightM = sample.heightM;
    const double above = heightAboveWaterM(sample);
    // Beside a river or lake things grow down to the bank; the sea keeps its beach clear.
    const bool freshWater = sample.waterHeightM > 0.0;
    if (above < (freshWater ? 0.25 : layer.minAltitudeM) || heightM > layer.maxAltitudeM || slopeDeg >= layer.maxSlopeDeg) {
        return 0.0;
    }

    const Climate climate = terrain.climateAt(unitDir, heightM);
    double density = layer.densityScale;
    density *= freshWater ? smoothstep(0.25, 0.9, above) : smoothstep(layer.minAltitudeM, layer.minAltitudeM + 3.0, above);
    density *= 1.0 - smoothstep(layer.maxSlopeDeg * 0.6, layer.maxSlopeDeg, slopeDeg);
    density *= smoothstep(layer.minTempC, layer.minTempC + 4.0, climate.temperatureC);
    density *= 1.0 - smoothstep(layer.maxTempC - 4.0, layer.maxTempC, climate.temperatureC);
    density *= smoothstep(layer.minMoisture, layer.minMoisture + 0.2, climate.moisture);
    density *= 1.0 - smoothstep(layer.maxMoisture - 0.15, layer.maxMoisture, climate.moisture);
    if (layer.minSlopeDeg > 0.0) {
        density *= smoothstep(layer.minSlopeDeg * 0.7, layer.minSlopeDeg, slopeDeg);
    }

    // Ground cover continues naturally up to and through built locations, cleared strictly per-footprint
    // under physical buildings/pads/walkways via APlanetActor::AddClearing() (NEVER a bald circular plot).

    if (density > 0.0 && layer.clusterWavelengthM > 0.0) {
        const uint32_t seed = terrain.params().seed + 7000u + layer.layerId * 977u;
        const double cluster = gradientNoise3(unitDir * (terrain.radiusM() / layer.clusterWavelengthM), seed);
        density *= smoothstep(-0.25, 0.15, cluster);
    }
    if (density > 0.0 && layer.snowSensitive) {
        // The same accumulation set by the terrain details map. Fade low
        // foliage through the thaw instead of ending at an instance ring.
        const double snow = snowCoverAt(terrain, unitDir, heightM, slopeDeg, climate);
        density *= 1.0 - smoothstep(0.09, 0.77, snow);
    }
    return saturate(density);
}

double scatterDensityAt(const TerrainModel& terrain, const ScatterLayer& layer, const Vec3d& unitDir, double slopeDeg) {
    return scatterDensityAt(terrain, layer, unitDir, terrain.sampleAt(unitDir), slopeDeg);
}

GroundGrowth groundGrowthAt(const Vec3d& surfaceM, uint32_t seed, double canopy, double flow) {
    const double shade = smoothstep(0.15, 0.88, canopy);
    const double seep = smoothstep(0.12, 0.74, flow);
    const double clearing = gradientNoise3(surfaceM * (1.0 / 17.0), seed + 7021u);
    const double tuft = gradientNoise3(surfaceM * (1.0 / 3.4), seed + 7022u);
    // Soil moisture and local sun pockets break up both meadow swaths and the shade
    // under mature trees. Keep the woods traversable, with litter between fern clumps.
    const double lush = smoothstep(-0.26, 0.29, clearing + 0.70 * tuft + 0.13 * seep);
    const double light = smoothstep(-0.03, 0.36, clearing - 0.28 * tuft);
    const double shadeGap = shade * (1.0 - 0.65 * light);
    GroundGrowth result;
    result.grassChance = (0.54 + 0.46 * lush) * (1.0 - 0.94 * shadeGap);
    result.grassHeight = (0.57 + 0.56 * lush) * (1.0 - 0.46 * shadeGap);
    result.grassSpread = (0.83 + 0.21 * lush) * (1.0 - 0.29 * shadeGap);
    result.fronds = saturate((0.32 + 0.68 * shade) * smoothstep(-0.32, 0.17, tuft - clearing * 0.53 + seep * 0.30));
    result.litter = shade * (0.45 + 0.55 * (1.0 - lush));
    result.shade = saturate(0.82 * shadeGap + 0.18 * (1.0 - light));
    // World-space dot before narrowing to float. No jumps at cube edges
    // or a floating-origin shift, even on the largest planets.
    result.phase = std::remainder(dot(surfaceM, Vec3d{0.475,-0.344,0.258}) + 0.43 * tuft, 2. * kPi);
    result.senescence = saturate((1. - lush)*.54 + .32*light - .33*seep - .24*shade);
    return result;
}

static void scatterGrid(const TerrainModel& terrain, const NodeId& node, const ScatterLayer& layer,
                        std::vector<ScatterInstance>& outInstances, std::vector<ScatterGround>* outGround,
                        bool fastForest) {
    const double radius = terrain.radiusM();
    const NodeBounds bounds = nodeBounds(node);
    const double edge = nodeEdgeLengthM(node, radius);

    int cells = static_cast<int>(std::lround(edge / layer.spacingM));
    if (cells < 1) {
        cells = 1;
    }
    if (cells > kMaxScatterCellsPerSide) {
        cells = kMaxScatterCellsPerSide;
    }
    const double cellUv = bounds.size / static_cast<double>(cells);

    const uint64_t layerKey = (static_cast<uint64_t>(terrain.params().seed) << 32) | layer.layerId;
    const uint64_t nodeSeed = mix64(packNodeId(node) ^ mix64(layerKey));

    const double jitter = saturate(layer.jitterScale);
    int boundChecks = 0;
    int boundRejections = 0;
    for (int cy = 0; cy < cells; ++cy) {
        for (int cx = 0; cx < cells; ++cx) {
            const uint64_t cellIndex = static_cast<uint64_t>(cy) * static_cast<uint64_t>(cells) +
                                       static_cast<uint64_t>(cx);
            ScatterRandom rng{nodeSeed + cellIndex * 0x9E3779B97F4A7C15ull};

            // Draw every random number up front so the stream does not depend on which
            // tests a candidate passes.
            // The original arithmetic is preserved at full spread, including
            // rounding at cell seams. Wide patches use less centre jitter as
            // each individual blade already has a random offset within it.
            double jitterU = 0.1 + 0.8 * rng.next();
            double jitterV = 0.1 + 0.8 * rng.next();
            if (jitter < 1.) {
                jitterU = .5 + jitter * (jitterU - .5);
                jitterV = .5 + jitter * (jitterV - .5);
            }
            const double keep = rng.next();
            const double yaw = rng.next();
            const double scale = rng.next();
            const double variant = rng.next();

            // Every multiplier in both density paths is bounded by one.
            // The per-cell random sequence remains identical for surviving roots.
            if (keep >= layer.densityScale) {
                continue;
            }
            const double u = bounds.u0 + cellUv * (static_cast<double>(cx) + jitterU);
            const double v = bounds.v0 + cellUv * (static_cast<double>(cy) + jitterV);
            const Vec3d dir = faceUvToDirection(node.face, u, v);

            const TerrainSample sample = terrain.sampleAt(dir);
            const double height = sample.heightM;
            if (sample.underWater() || height > layer.maxAltitudeM) {
                continue;
            }
            // Stop paying for an unproductive bound in a dense stand. This
            // switches to the ordinary exact test and never skips a candidate.
            if (fastForest && (boundChecks < 16 || boundRejections >= 4)) {
                ++boundChecks;
                if (keep >= layer.densityScale * maxForestCover(terrain, dir, sample)) {
                    ++boundRejections;
                    continue;
                }
            }
            Vec3d localNormal{};
            const double slope = scatterSlopeDeg(terrain, dir, height, fastForest, localNormal);
            const double density = scatterDensityAt(terrain, layer, dir, sample, slope);
            if (keep >= density) {
                continue;
            }

            ScatterInstance instance;
            instance.position = dir * (radius + height);
            instance.up = toFloat(dir);
            instance.yawRad = static_cast<float>(yaw * 2.0 * kPi);
            instance.scale = static_cast<float>(
                lerpd(static_cast<double>(layer.scaleMin), static_cast<double>(layer.scaleMax), scale) *
                (layer.forest ? 0.68 + 0.32 * density : 1.0));
            const uint32_t variants = layer.variantCount > 0u ? layer.variantCount : 1u;
            const uint32_t pick = static_cast<uint32_t>(variant * static_cast<double>(variants));
            instance.variant = pick < variants ? pick : variants - 1u;
            outInstances.push_back(instance);
            if (outGround) {
                outGround->push_back({sample, slope, toFloat(normalized(localNormal))});
            }
        }
    }
}

void scatterNode(const TerrainModel& terrain, const NodeId& node, const ScatterLayer& layer,
                 std::vector<ScatterInstance>& outInstances, std::vector<ScatterGround>* outGround) {
    scatterGrid(terrain, node, layer, outInstances, outGround, false);
}

void scatterForestNode(const TerrainModel& terrain, const NodeId& node, const ScatterLayer& layer,
                       std::vector<ScatterInstance>& outInstances, std::vector<ScatterGround>* outGround) {
    const auto kind = terrain.params().terrainKind;
    const bool useBounds = layer.forest && terrain.params().living &&
                           (kind == EPlanetTerrainKind::Earthlike || kind == EPlanetTerrainKind::Alpine);
    scatterGrid(terrain, node, layer, outInstances, outGround, useBounds);
}

} // namespace planet
