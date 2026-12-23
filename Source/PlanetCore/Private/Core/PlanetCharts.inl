// The land round every settlement as it was when they were built, on a world that has since grown.
// Part of PlanetTerrain.cpp. All relief is noise in metres, so at a new radius each direction shows another
// piece of it: without charts every town would stand on strange ground. A chart lays the older globe round the
// middle of a group of places, metre for metre, and lets it pass into the new country farther out.

namespace {

struct ChartRow { EPlanetTerrainKind kind; uint32_t seed; double x, y, z, reachM; };
// Drawn up by Tools/planet_lab/charts.py from the places the game logs ([planet-site]). reachM: how far from
// the middle anything of the group is built.
constexpr ChartRow kCharts[] = {
#include "PlanetChartTable.inl"
};
constexpr double kChartClearM = 4000.0, kChartEaseM = 18000.0; // untouched beyond the built ground, then passing over

struct BuiltWorld { EPlanetTerrainKind kind; uint32_t seed; double radiusM, nowM; };
constexpr BuiltWorld kBuiltWorlds[] = {
    {EPlanetTerrainKind::Earthlike, 42u, 640000.0, kArdenRadiusM}, {EPlanetTerrainKind::Desert, 73u, 380000.0 - kDesertDropM, kKharisGroundM},
    {EPlanetTerrainKind::Ocean, 89u, 510000.0, kPelagosRadiusM},   {EPlanetTerrainKind::Alpine, 79u, 210000.0, kVesperRadiusM},
    {EPlanetTerrainKind::Volcanic, 53u, 260000.0 - kVolcanicDropM, kCinderGroundM},
};

// Which of many round pieces of ground could matter in each part of the globe.
struct Neighbours {
    static constexpr int kSpan = 24;
    std::vector<std::vector<uint16_t>> near = std::vector<std::vector<uint16_t>>(static_cast<size_t>(6 * kSpan * kSpan)); // (a world with no such piece asks too)
    static size_t part(const Vec3d& dir) {
        const FaceUv uv = directionToFaceUv(dir);
        const auto step = [](double v) { return std::clamp(static_cast<int>((v + 1.0) * 0.5 * kSpan), 0, kSpan - 1); };
        return static_cast<size_t>((uv.face * kSpan + step(uv.v)) * kSpan + step(uv.u));
    }
    void add(const Vec3d& dir, double farAngle, size_t index) {
        for (size_t p = 0; p < near.size(); ++p) {
            const int at = static_cast<int>(p), k = kSpan;
            const Vec3d mid = faceUvToDirection(at / (k * k), -1.0 + 2.0 * (at % k + 0.5) / k, -1.0 + 2.0 * (at / k % k + 0.5) / k);
            // (No corner of a part is farther from its middle than this.)
            if (length(mid - dir) < farAngle + 1.6 * kPi / (4.0 * k)) { near[p].push_back(static_cast<uint16_t>(index)); }
        }
    }
    const std::vector<uint16_t>& at(const Vec3d& dir) const { return near[part(dir)]; }
};

// The point as far from the middle, the same way, on a globe of another size.
Vec3d carry(const Vec3d& middle, const Vec3d& dir, double scale) {
    const Vec3d side = dir - middle * dot(dir, middle);
    const double sine = length(side);
    if (sine < 1.0e-14) { return middle; }
    const double angle = std::atan2(sine, dot(dir, middle)) * scale;
    return normalized(middle * std::cos(angle) + side * (std::sin(angle) / sine));
}

} // namespace

struct TerrainModel::Charts {
    using Chart = ChartArea;
    std::shared_ptr<const TerrainModel> land; // the older globe
    std::vector<Chart> list;
    Neighbours near;
};

double builtRadiusM(const TerrainParams& p) {
    for (const BuiltWorld& w : kBuiltWorlds) {
        if (w.kind == p.terrainKind && w.seed == p.seed && std::fabs(w.nowM - p.radiusM) < 1.0) { return w.radiusM; }
    }
    return p.radiusM;
}

namespace {
TerrainParams makeWorld(EPlanetTerrainKind kind, double radiusM, uint32_t seed) {
    switch (kind) {
        case EPlanetTerrainKind::Moon: return makeMoonParams(radiusM, seed);
        case EPlanetTerrainKind::Volcanic: return makeCinderParams(radiusM, seed);
        case EPlanetTerrainKind::IceMoon: return makeIceMoonParams(radiusM, seed);
        case EPlanetTerrainKind::Desert: return makeDesertParams(radiusM, seed);
        case EPlanetTerrainKind::Alpine: return makeAlpineParams(radiusM, seed);
        case EPlanetTerrainKind::Ocean: return makeOceanParams(radiusM, seed);
        case EPlanetTerrainKind::Toxic: return makeToxicParams(radiusM, seed);
        default: return makeEarthlikeParams(radiusM, seed);
    }
}
} // namespace

TerrainParams asBuilt(const TerrainParams& now) {
    const double r = builtRadiusM(now);
    if (r == now.radiusM) { return now; }
    TerrainParams p = makeWorld(now.terrainKind, r, now.seed);
    // Many lengths follow the radius. Whatever was set by hand since stays as it was set.
    const TerrainParams usual = makeWorld(now.terrainKind, now.radiusM, now.seed);
    using P = TerrainParams;
    for (double P::*const v : {&P::continentWavelengthM, &P::seaBias, &P::landScaleM, &P::oceanScaleM, &P::mountainMaskWavelengthM, &P::mountainWavelengthM,
            &P::mountainAmplitudeM, &P::gullyWavelengthM, &P::gullyDepth, &P::gullyCrowding, &P::gullyGentleSlope, &P::gullyGain, &P::hillWavelengthM,
            &P::hillAmplitudeMinM, &P::hillAmplitudeMaxM, &P::roughnessWavelengthM, &P::moundWavelengthM, &P::moundAmplitudeM, &P::detailWavelengthM,
            &P::detailAmplitudeM, &P::microWavelengthM, &P::microAmplitudeM, &P::duneAmplitudeM, &P::duneWavelengthM, &P::mesaStrength, &P::mesaStepM,
            &P::canyonDepthM, &P::canyonWavelengthM, &P::fractureAmplitudeM, &P::fractureWavelengthM, &P::calderaDepthM, &P::calderaWavelengthM,
            &P::spireAmplitudeM, &P::spireWavelengthM, &P::mesoRidgeWavelengthM, &P::mesoRidgeAmplitudeM, &P::escarpmentStrength, &P::escarpmentStepM,
            &P::coastalCliffStrength, &P::rilleDepthM, &P::rilleWavelengthM, &P::riverCellM, &P::equatorTempC, &P::poleTempC, &P::lapseRateCPerKm,
            &P::moistureBias, &P::craterDensity, &P::craterLargestM, &P::baseLiftM}) {
        if (now.*v != usual.*v) { p.*v = now.*v; }
    }
    p.gullyOctaves = now.gullyOctaves;
    p.craterSizes = now.craterSizes;
    p.living = now.living;
    p.rivers = now.rivers;
    p.stampBank = now.stampBank;
    p.stampParams = now.stampParams;
    p.enableLidarStamps = now.enableLidarStamps;
    p.regionalRelief = now.regionalRelief;
    return p;
}

void TerrainModel::drawCharts(SurveyBatches survey) {
    const double was = builtRadiusM(Params);
    if (std::fabs(was - Params.radiusM) < 1.0) { return; }
    auto charts = std::make_shared<Charts>();
    for (const ChartRow& row : kCharts) {
        if (row.kind != Params.terrainKind || row.seed != Params.seed) { continue; }
        const double nearM = row.reachM + kChartClearM, farM = nearM + kChartEaseM;
        charts->near.add(normalized(Vec3d(row.x, row.y, row.z)), farM * 1.02 / Params.radiusM, charts->list.size());
        charts->list.push_back({normalized(Vec3d(row.x, row.y, row.z)), nearM, farM});
    }
    if (charts->list.empty()) { return; }
    charts->land = std::make_shared<const TerrainModel>(asBuilt(Params), survey);
    MinHeightM = std::min(MinHeightM, charts->land->minHeightM());
    MaxHeightM = std::max(MaxHeightM, charts->land->maxHeightM());
    Built = std::move(charts);
}

double TerrainModel::chartAt(const Vec3d& unitDir, Vec3d& then) const {
    if (!Built) { return 0.0; }
    for (const uint16_t k : Built->near.at(unitDir)) {
        const Charts::Chart& c = Built->list[k];
        const double apart = length(unitDir - c.dir);
        const double s = 2.0 * std::asin(std::min(1.0, 0.5 * apart)) * Params.radiusM;
        if (s >= c.farM * 1.01) { continue; }
        then = carry(c.dir, unitDir, Params.radiusM / Built->land->radiusM());
        // Where the baked country lies, it does the passing over, and wants the older land whole.
        return Nature ? 1.0 : 1.0 - smoothstep(c.nearM, c.farM, s);
    }
    return 0.0;
}

Vec3d TerrainModel::carried(const Vec3d& builtDir) const {
    if (!Built) { return builtDir; }
    const double was = Built->land->radiusM();
    for (const Charts::Chart& c : Built->list) {
        if (2.0 * std::asin(std::min(1.0, 0.5 * length(builtDir - c.dir))) * was < c.farM) { return carry(c.dir, builtDir, was / Params.radiusM); }
    }
    return builtDir;
}

std::vector<TerrainModel::ChartArea> TerrainModel::chartAreas() const { return Built ? Built->list : std::vector<ChartArea>(); }

double TerrainModel::chartNoise(const Vec3d& unitDir, const Vec3d& then, double share, double wavelengthM, uint32_t seed) const {
    const double here = share < 1.0 ? gradientNoise3(unitDir * (Params.radiusM / wavelengthM), seed) : 0.0;
    return share > 0.0 ? lerpd(here, gradientNoise3(then * (Built->land->radiusM() / wavelengthM), seed), share) : here;
}
