#include "PlanetBiomes.h"

#include "PlanetNoise.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace planet {
namespace {

inline float clampf(float v, float lo, float hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

std::string toLowerAscii(const std::string& in) {
    std::string out = in;
    for (char& ch : out) {
        ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
    }
    return out;
}

bool readFileText(const std::string& path, std::string& out) {
    out.clear();
    std::FILE* f = std::fopen(path.c_str(), "rb");
    if (!f) {
        return false;
    }
    if (std::fseek(f, 0, SEEK_END) != 0) {
        std::fclose(f);
        return false;
    }
    const long sz = std::ftell(f);
    if (sz <= 0 || std::fseek(f, 0, SEEK_SET) != 0) {
        std::fclose(f);
        return false;
    }
    out.resize(static_cast<size_t>(sz));
    const size_t nread = std::fread(out.data(), 1, out.size(), f);
    std::fclose(f);
    return nread == out.size();
}

EPlanetBiome legacyBiomeFromString(const std::string& name) {
    if (name == "Ocean") return EPlanetBiome::Ocean;
    if (name == "CoastalBeach") return EPlanetBiome::CoastalBeach;
    if (name == "CoastalCliff") return EPlanetBiome::CoastalCliff;
    if (name == "GrasslandValley") return EPlanetBiome::GrasslandValley;
    if (name == "TemperateForest") return EPlanetBiome::TemperateForest;
    if (name == "BorealForest") return EPlanetBiome::BorealForest;
    if (name == "SavannaSteppe") return EPlanetBiome::SavannaSteppe;
    if (name == "RockyHighland") return EPlanetBiome::RockyHighland;
    if (name == "AlpineTundra") return EPlanetBiome::AlpineTundra;
    if (name == "SnowPeak") return EPlanetBiome::SnowPeak;
    if (name == "FreshwaterShore") return EPlanetBiome::FreshwaterShore;
    if (name == "DesertDunes") return EPlanetBiome::DesertDunes;
    if (name == "DesertMesa") return EPlanetBiome::DesertMesa;
    if (name == "VolcanicBasalt") return EPlanetBiome::VolcanicBasalt;
    if (name == "GlacialIce") return EPlanetBiome::GlacialIce;
    if (name == "ToxicFlats") return EPlanetBiome::ToxicFlats;
    return EPlanetBiome::GrasslandValley;
}

std::string folderSuffixFromDropFolder(const std::string& dropFolder) {
    if (dropFolder.empty()) {
        return std::string();
    }
    size_t end = dropFolder.size();
    while (end > 0 && (dropFolder[end - 1] == '/' || dropFolder[end - 1] == '\\')) {
        --end;
    }
    const size_t slash = dropFolder.find_last_of("/\\", end > 0 ? end - 1 : 0);
    if (slash == std::string::npos) {
        return dropFolder.substr(0, end);
    }
    return dropFolder.substr(slash + 1, end - slash - 1);
}

// --- Minimal no-exception JSON parser (mirrors PlanetStamps.cpp) ---------------------------

struct BiomeJsonEntry;

struct BiomeJsonNode {
    enum class Kind : uint8_t { Null, Bool, Number, String, Array, Object };
    Kind kind = Kind::Null;
    bool boolVal = false;
    double numVal = 0.0;
    std::string strVal;
    std::vector<BiomeJsonNode> arrVal;
    std::vector<BiomeJsonEntry> objVal;

    BiomeJsonNode();
    ~BiomeJsonNode();
    BiomeJsonNode(const BiomeJsonNode&);
    BiomeJsonNode& operator=(const BiomeJsonNode&);
    BiomeJsonNode(BiomeJsonNode&&) noexcept;
    BiomeJsonNode& operator=(BiomeJsonNode&&) noexcept;

    const BiomeJsonNode* find(const char* key) const;

    double numOr(const char* key, double fallback) const {
        const BiomeJsonNode* n = find(key);
        return (n && n->kind == Kind::Number) ? n->numVal : fallback;
    }

    bool boolOr(const char* key, bool fallback) const {
        const BiomeJsonNode* n = find(key);
        return (n && n->kind == Kind::Bool) ? n->boolVal : fallback;
    }

    std::string strOr(const char* key, const std::string& fallback = std::string()) const {
        const BiomeJsonNode* n = find(key);
        return (n && n->kind == Kind::String) ? n->strVal : fallback;
    }
};

struct BiomeJsonEntry {
    std::string first;
    BiomeJsonNode second;
    BiomeJsonEntry(std::string k, BiomeJsonNode v) : first(std::move(k)), second(std::move(v)) {}
};

BiomeJsonNode::BiomeJsonNode() = default;
BiomeJsonNode::~BiomeJsonNode() = default;
BiomeJsonNode::BiomeJsonNode(const BiomeJsonNode&) = default;
BiomeJsonNode& BiomeJsonNode::operator=(const BiomeJsonNode&) = default;
BiomeJsonNode::BiomeJsonNode(BiomeJsonNode&&) noexcept = default;
BiomeJsonNode& BiomeJsonNode::operator=(BiomeJsonNode&&) noexcept = default;

const BiomeJsonNode* BiomeJsonNode::find(const char* key) const {
    if (kind != Kind::Object) {
        return nullptr;
    }
    for (const auto& kv : objVal) {
        if (kv.first == key) {
            return &kv.second;
        }
    }
    return nullptr;
}

class BiomeJsonParser {
public:
    BiomeJsonParser(const char* inData, size_t inSize) : Data(inData), Size(inSize) {}

    bool parse(BiomeJsonNode& out) {
        skipWs();
        if (!parseValue(out)) {
            return false;
        }
        skipWs();
        return Pos == Size;
    }

private:
    const char* Data = nullptr;
    size_t Size = 0;
    size_t Pos = 0;

    void skipWs() {
        while (Pos < Size && (Data[Pos] == ' ' || Data[Pos] == '\t' || Data[Pos] == '\r' || Data[Pos] == '\n')) {
            ++Pos;
        }
    }

    bool parseValue(BiomeJsonNode& out) {
        skipWs();
        if (Pos >= Size) {
            return false;
        }
        const char c = Data[Pos];
        if (c == '{') return parseObject(out);
        if (c == '[') return parseArray(out);
        if (c == '"') {
            out.kind = BiomeJsonNode::Kind::String;
            return parseString(out.strVal);
        }
        if (c == 't' && Pos + 4 <= Size && std::memcmp(Data + Pos, "true", 4) == 0) {
            Pos += 4;
            out.kind = BiomeJsonNode::Kind::Bool;
            out.boolVal = true;
            return true;
        }
        if (c == 'f' && Pos + 5 <= Size && std::memcmp(Data + Pos, "false", 5) == 0) {
            Pos += 5;
            out.kind = BiomeJsonNode::Kind::Bool;
            out.boolVal = false;
            return true;
        }
        if (c == 'n' && Pos + 4 <= Size && std::memcmp(Data + Pos, "null", 4) == 0) {
            Pos += 4;
            out.kind = BiomeJsonNode::Kind::Null;
            return true;
        }
        if (c == '-' || (c >= '0' && c <= '9')) {
            return parseNumber(out);
        }
        return false;
    }

    bool parseString(std::string& out) {
        out.clear();
        if (Pos >= Size || Data[Pos] != '"') {
            return false;
        }
        ++Pos;
        while (Pos < Size) {
            const char c = Data[Pos++];
            if (c == '"') {
                return true;
            }
            if (c == '\\') {
                if (Pos >= Size) {
                    return false;
                }
                const char esc = Data[Pos++];
                switch (esc) {
                    case '"': out.push_back('"'); break;
                    case '\\': out.push_back('\\'); break;
                    case '/': out.push_back('/'); break;
                    case 'b': out.push_back('\b'); break;
                    case 'f': out.push_back('\f'); break;
                    case 'n': out.push_back('\n'); break;
                    case 'r': out.push_back('\r'); break;
                    case 't': out.push_back('\t'); break;
                    case 'u':
                        if (Pos + 4 > Size) return false;
                        Pos += 4;
                        out.push_back('?');
                        break;
                    default:
                        out.push_back(esc);
                        break;
                }
            } else {
                out.push_back(c);
            }
        }
        return false;
    }

    bool parseNumber(BiomeJsonNode& out) {
        const size_t start = Pos;
        if (Pos < Size && Data[Pos] == '-') ++Pos;
        while (Pos < Size && std::isdigit(static_cast<unsigned char>(Data[Pos]))) ++Pos;
        if (Pos < Size && Data[Pos] == '.') {
            ++Pos;
            while (Pos < Size && std::isdigit(static_cast<unsigned char>(Data[Pos]))) ++Pos;
        }
        if (Pos < Size && (Data[Pos] == 'e' || Data[Pos] == 'E')) {
            ++Pos;
            if (Pos < Size && (Data[Pos] == '+' || Data[Pos] == '-')) ++Pos;
            while (Pos < Size && std::isdigit(static_cast<unsigned char>(Data[Pos]))) ++Pos;
        }
        if (Pos == start) {
            return false;
        }
        char buf[64];
        const size_t len = Pos - start;
        if (len >= sizeof(buf)) {
            return false;
        }
        std::memcpy(buf, Data + start, len);
        buf[len] = '\0';
        char* endPtr = nullptr;
        out.kind = BiomeJsonNode::Kind::Number;
        out.numVal = std::strtod(buf, &endPtr);
        return endPtr != buf;
    }

    bool parseArray(BiomeJsonNode& out) {
        if (Pos >= Size || Data[Pos] != '[') {
            return false;
        }
        ++Pos;
        out.kind = BiomeJsonNode::Kind::Array;
        out.arrVal.clear();
        skipWs();
        if (Pos < Size && Data[Pos] == ']') {
            ++Pos;
            return true;
        }
        while (Pos < Size) {
            BiomeJsonNode elem;
            if (!parseValue(elem)) {
                return false;
            }
            out.arrVal.push_back(std::move(elem));
            skipWs();
            if (Pos < Size && Data[Pos] == ',') {
                ++Pos;
                continue;
            }
            if (Pos < Size && Data[Pos] == ']') {
                ++Pos;
                return true;
            }
            return false;
        }
        return false;
    }

    bool parseObject(BiomeJsonNode& out) {
        if (Pos >= Size || Data[Pos] != '{') {
            return false;
        }
        ++Pos;
        out.kind = BiomeJsonNode::Kind::Object;
        out.objVal.clear();
        skipWs();
        if (Pos < Size && Data[Pos] == '}') {
            ++Pos;
            return true;
        }
        while (Pos < Size) {
            skipWs();
            std::string key;
            if (!parseString(key)) {
                return false;
            }
            skipWs();
            if (Pos >= Size || Data[Pos] != ':') {
                return false;
            }
            ++Pos;
            BiomeJsonNode val;
            if (!parseValue(val)) {
                return false;
            }
            out.objVal.emplace_back(std::move(key), std::move(val));
            skipWs();
            if (Pos < Size && Data[Pos] == ',') {
                ++Pos;
                continue;
            }
            if (Pos < Size && Data[Pos] == '}') {
                ++Pos;
                return true;
            }
            return false;
        }
        return false;
    }
};

void readStringArray(const BiomeJsonNode* node, std::vector<std::string>& out) {
    out.clear();
    if (!node || node->kind != BiomeJsonNode::Kind::Array) {
        return;
    }
    out.reserve(node->arrVal.size());
    for (const BiomeJsonNode& item : node->arrVal) {
        if (item.kind == BiomeJsonNode::Kind::String) {
            out.push_back(item.strVal);
        }
    }
}

void readPairDoubles(const BiomeJsonNode* node, double& outLo, double& outHi) {
    if (!node || node->kind != BiomeJsonNode::Kind::Array || node->arrVal.size() < 2) {
        return;
    }
    if (node->arrVal[0].kind == BiomeJsonNode::Kind::Number &&
        node->arrVal[1].kind == BiomeJsonNode::Kind::Number) {
        outLo = node->arrVal[0].numVal;
        outHi = node->arrVal[1].numVal;
    }
}

// Smooth band suitability in [0, 1]: 1 inside [lo, hi], smoothly decaying outside over margin.
double bandScore(double v, double lo, double hi, double margin) {
    if (v >= lo && v <= hi) {
        return 1.0;
    }
    const double effMargin = margin > 1.0e-5 ? margin : 1.0;
    const double dist = v < lo ? (lo - v) : (v - hi);
    return std::exp(-(dist * dist) / (effMargin * effMargin));
}

// Helper to build a default BiomeDefinition cleanly when JSON is absent.
BiomeDefinition makeDefaultBiome(
    ERuntimeBiomeId rid,
    const char* id,
    const char* folderKey,
    const char* displayName,
    const char* planetId,
    EPlanetTerrainKind kind,
    int phase,
    double elevLo, double elevHi,
    double slopeLo, double slopeHi,
    double tempLo, double tempHi,
    double moistLo, double moistHi,
    double provWl, double provLo, double provHi, uint32_t provSeed,
    float affFlow, float affTalus, float affWear, float affStrata,
    bool enRocks, bool enCliffs, bool enDebris, bool enTrees, bool enBushes, bool enGrass,
    std::initializer_list<const char*> stamps,
    std::initializer_list<const char*> targets,
    std::initializer_list<EPlanetBiome> legacy) {
    BiomeDefinition b;
    b.runtimeId = rid;
    b.id = id;
    b.folderKey = folderKey;
    b.displayName = displayName;
    b.planetId = planetId;
    b.terrainKind = kind;
    b.phase = phase;
    b.placement.elevationMinM = elevLo;
    b.placement.elevationMaxM = elevHi;
    b.placement.slopeMinDeg = slopeLo;
    b.placement.slopeMaxDeg = slopeHi;
    b.placement.tempMinC = tempLo;
    b.placement.tempMaxC = tempHi;
    b.placement.moistureMin = moistLo;
    b.placement.moistureMax = moistHi;
    b.placement.provinceNoise.wavelengthM = provWl;
    b.placement.provinceNoise.rangeMin = provLo;
    b.placement.provinceNoise.rangeMax = provHi;
    b.placement.provinceNoise.seedOffset = provSeed;
    b.placement.erosionAffinity.flow = affFlow;
    b.placement.erosionAffinity.talus = affTalus;
    b.placement.erosionAffinity.wear = affWear;
    b.placement.erosionAffinity.strata = affStrata;
    for (const char* s : stamps) {
        b.placement.lidarStampIds.emplace_back(s);
    }
    for (const char* t : targets) {
        b.settlementBiomeTargets.emplace_back(t);
    }
    for (EPlanetBiome lb : legacy) {
        b.legacyCppBiomes.push_back(lb);
    }
    const bool enabledFlags[6] = {enRocks, enCliffs, enDebris, enTrees, enBushes, enGrass};
    for (size_t i = 0; i < 6; ++i) {
        b.scatterSlots[i].enabled = enabledFlags[i];
        b.scatterSlots[i].dropFolder =
            std::string(i < 3 ? "Content/Megascans/Rocks/" : "Content/Megascans/Foliage/") + folderKey;
        b.scatterSlots[i].naniteEnabled = true; // All Megascans assets (including Grass) use 100% opaque contoured Nanite meshes
        b.scatterSlots[i].castShadow = (i == 0 || i == 1 || i == 3);
        b.scatterSlots[i].solidCollision = (i == 0 || i == 1 || i == 3);
    }
    return b;
}

} // namespace

BiomeRegistry::BiomeRegistry() {
    loadBuiltinDefaults();
}

BiomeVisualProfile BiomeRegistry::defaultVisualProfileFor(ERuntimeBiomeId id) {
    BiomeVisualProfile v;
    switch (id) {
        // Arden (5) — subtle, authentic temperate regional variation
        case ERuntimeBiomeId::Arden_ConiferHighlands:
            v.groundTint = Vec3d(0.88, 0.96, 0.86);
            v.roughnessMult = 1.04f;
            v.rockTint = Vec3d(0.76, 0.82, 0.72);
            v.rockDesaturate = 0.12f;
            v.rockRoughness = 0.88f;
            v.cliffTint = Vec3d(0.86, 0.90, 0.82);
            v.cliffMossAmount = 0.92f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Arden_RiverMeadows:
            v.groundTint = Vec3d(1.04, 1.06, 0.94);
            v.roughnessMult = 0.98f;
            v.rockTint = Vec3d(0.84, 0.84, 0.80);
            v.rockDesaturate = 0.18f;
            v.rockRoughness = 0.82f;
            v.cliffTint = Vec3d(0.94, 0.94, 0.90);
            v.cliffMossAmount = 0.72f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Arden_AlpineCrags:
            v.groundTint = Vec3d(0.90, 0.94, 1.00);
            v.roughnessMult = 0.94f;
            v.rockTint = Vec3d(0.72, 0.74, 0.78);
            v.rockDesaturate = 0.42f;
            v.rockRoughness = 0.86f;
            v.cliffTint = Vec3d(0.84, 0.88, 0.94);
            v.cliffMossAmount = 0.28f;
            v.cliffSnowAmount = 0.45f;
            break;
        case ERuntimeBiomeId::Arden_FoothillFarmland:
            v.groundTint = Vec3d(1.08, 1.02, 0.86);
            v.roughnessMult = 1.06f;
            v.rockTint = Vec3d(0.90, 0.86, 0.78);
            v.rockDesaturate = 0.22f;
            v.rockRoughness = 0.92f;
            v.cliffTint = Vec3d(0.98, 0.94, 0.86);
            v.cliffMossAmount = 0.42f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Arden_CoastalMarsh:
            v.groundTint = Vec3d(0.84, 0.90, 0.88);
            v.roughnessMult = 0.82f;
            v.rockTint = Vec3d(0.46, 0.48, 0.50);
            v.rockDesaturate = 0.55f;
            v.rockRoughness = 0.62f;
            v.cliffTint = Vec3d(0.56, 0.58, 0.60);
            v.cliffMossAmount = 0.55f;
            v.cliffSnowAmount = 0.0f;
            break;

        // Kharis (4) — golden dunes vs terracotta mesas vs deep striated red canyons vs pale alkali salt-pans
        case ERuntimeBiomeId::Kharis_ErgDunes:
            v.groundTint = Vec3d(1.08, 0.98, 0.84);
            v.roughnessMult = 0.96f;
            v.rockTint = Vec3d(0.86, 0.64, 0.42);
            v.rockDesaturate = 0.14f;
            v.rockRoughness = 0.90f;
            v.cliffTint = Vec3d(1.45, 0.96, 0.64);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Kharis_BadlandsMesas:
            v.groundTint = Vec3d(1.04, 0.84, 0.72);
            v.roughnessMult = 1.02f;
            v.rockTint = Vec3d(0.76, 0.38, 0.20);
            v.rockDesaturate = 0.12f;
            v.rockRoughness = 0.88f;
            v.cliffTint = Vec3d(1.70, 0.78, 0.48);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Kharis_RiftCanyons:
            v.groundTint = Vec3d(0.96, 0.74, 0.62);
            v.roughnessMult = 1.00f;
            v.rockTint = Vec3d(0.68, 0.30, 0.16);
            v.rockDesaturate = 0.10f;
            v.rockRoughness = 0.86f;
            v.cliffTint = Vec3d(1.58, 0.68, 0.40);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Kharis_GravelSaltFlats:
            v.groundTint = Vec3d(1.12, 1.06, 0.98);
            v.roughnessMult = 1.08f;
            v.rockTint = Vec3d(0.72, 0.64, 0.54);
            v.rockDesaturate = 0.48f;
            v.rockRoughness = 0.94f;
            v.cliffTint = Vec3d(1.22, 1.06, 0.88);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;

        // Vesper (3) — blue-white glacial plains vs frost-rimed dark basalt ridges vs subarctic tundra
        case ERuntimeBiomeId::Vesper_GlacierIce:
            v.groundTint = Vec3d(0.92, 0.98, 1.08);
            v.roughnessMult = 0.74f;
            v.rockTint = Vec3d(0.72, 0.86, 1.02);
            v.rockDesaturate = 0.55f;
            v.rockRoughness = 0.42f;
            v.cliffTint = Vec3d(0.84, 0.96, 1.12);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.96f;
            break;
        case ERuntimeBiomeId::Vesper_FrostBasalt:
            v.groundTint = Vec3d(0.82, 0.88, 0.96);
            v.roughnessMult = 0.90f;
            v.rockTint = Vec3d(0.32, 0.36, 0.42);
            v.rockDesaturate = 0.74f;
            v.rockRoughness = 0.78f;
            v.cliffTint = Vec3d(0.62, 0.68, 0.78);
            v.cliffMossAmount = 0.05f;
            v.cliffSnowAmount = 0.72f;
            break;
        case ERuntimeBiomeId::Vesper_FrozenTundra:
            v.groundTint = Vec3d(0.86, 0.96, 0.88);
            v.roughnessMult = 0.96f;
            v.rockTint = Vec3d(0.54, 0.58, 0.56);
            v.rockDesaturate = 0.45f;
            v.rockRoughness = 0.86f;
            v.cliffTint = Vec3d(0.76, 0.82, 0.82);
            v.cliffMossAmount = 0.42f;
            v.cliffSnowAmount = 0.48f;
            break;

        // Cinder (3) — glossy obsidian lava vs matte charcoal ash flats vs sulfur-stained rift canyons
        case ERuntimeBiomeId::Cinder_ObsidianLava:
            v.groundTint = Vec3d(0.94, 0.82, 0.78);
            v.roughnessMult = 0.76f;
            v.rockTint = Vec3d(0.12, 0.11, 0.12);
            v.rockDesaturate = 0.90f;
            v.rockRoughness = 0.52f;
            v.cliffTint = Vec3d(0.20, 0.19, 0.22);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Cinder_BlackAshFlats:
            v.groundTint = Vec3d(0.78, 0.76, 0.78);
            v.roughnessMult = 1.12f;
            v.rockTint = Vec3d(0.18, 0.17, 0.17);
            v.rockDesaturate = 0.94f;
            v.rockRoughness = 0.94f;
            v.cliffTint = Vec3d(0.28, 0.27, 0.28);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;
        case ERuntimeBiomeId::Cinder_SulfurCanyons:
            v.groundTint = Vec3d(1.08, 0.98, 0.68);
            v.roughnessMult = 0.92f;
            v.rockTint = Vec3d(0.28, 0.26, 0.16);
            v.rockDesaturate = 0.55f;
            v.rockRoughness = 0.76f;
            v.cliffTint = Vec3d(0.42, 0.38, 0.22);
            v.cliffMossAmount = 0.0f;
            v.cliffSnowAmount = 0.0f;
            break;

        default:
            break;
    }
    return v;
}

void BiomeRegistry::loadBuiltinDefaults() {
    LoadedFromJson = false;
    Planets.clear();

    // 1. Arden (5 biomes)
    {
        PlanetBiomeSet p;
        p.planetId = "arden";
        p.displayName = "Arden";
        p.terrainKind = EPlanetTerrainKind::Earthlike;
        p.biomeMode = 0;
        p.radiusKm = 640.0;
        p.living = true;
        p.hasWater = true;
        p.surfacesDropFolder = "Content/Megascans/Surfaces/Arden";
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Arden_ConiferHighlands, "arden_conifer_highlands", "Arden_ConiferHighlands",
            "Conifer Highlands", "arden", EPlanetTerrainKind::Earthlike, 1,
            80.0, 720.0, 4.0, 28.0, 2.0, 14.0, 0.42, 1.0,
            6800.0, 0.15, 1.0, 8100u, 0.65f, 0.45f, 0.20f, 0.25f,
            true, true, true, true, true, true,
            {"arden_temperate_olympic", "arden_hills_appalachian", "arden_calm_kettle_woodland"},
            {"forest_valley"},
            {EPlanetBiome::BorealForest, EPlanetBiome::TemperateForest}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Arden_RiverMeadows, "arden_river_valley_meadows", "Arden_RiverMeadows",
            "River Valley Meadows", "arden", EPlanetTerrainKind::Earthlike, 1,
            8.0, 260.0, 0.0, 16.0, 9.0, 24.0, 0.40, 0.95,
            12000.0, -0.55, 0.25, 8110u, 0.90f, 0.25f, 0.10f, 0.05f,
            true, false, true, true, true, true,
            {"arden_valley_glacier_river", "arden_calm_braided_floodplain", "arden_gorge_columbia"},
            {"meadow", "river_gorge"},
            {EPlanetBiome::GrasslandValley, EPlanetBiome::FreshwaterShore}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Arden_AlpineCrags, "arden_alpine_crags", "Arden_AlpineCrags",
            "Alpine Crags & Cloudspire Peaks", "arden", EPlanetTerrainKind::Earthlike, 1,
            520.0, 4200.0, 18.0, 82.0, -18.0, 6.0, 0.15, 0.85,
            18000.0, 0.25, 1.0, 8120u, 0.25f, 0.90f, 0.95f, 1.0f,
            true, true, true, false, true, true,
            {"arden_alpine_matterhorn", "arden_alpine_cascades", "arden_highland_yosemite"},
            {"highland_ridge"},
            {EPlanetBiome::RockyHighland, EPlanetBiome::AlpineTundra, EPlanetBiome::SnowPeak}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Arden_FoothillFarmland, "arden_foothill_farmland", "Arden_FoothillFarmland",
            "Temperate Foothill Scrub & Cleared Farmland", "arden", EPlanetTerrainKind::Earthlike, 1,
            25.0, 340.0, 0.0, 14.0, 10.0, 26.0, 0.22, 0.52,
            14000.0, -1.0, -0.18, 8135u, 0.35f, 0.40f, 0.30f, 0.05f,
            true, false, true, true, true, true,
            {"arden_calm_palouse_meadows", "arden_plateau_ozark_karst"},
            {"meadow"},
            {EPlanetBiome::SavannaSteppe, EPlanetBiome::GrasslandValley}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Arden_CoastalMarsh, "arden_coastal_marsh", "Arden_CoastalMarsh",
            "Coastal Rocky Shore & Marsh Flats", "arden", EPlanetTerrainKind::Earthlike, 1,
            0.0, 45.0, 0.0, 68.0, 4.0, 22.0, 0.55, 1.0,
            8000.0, -1.0, 1.0, 8150u, 0.70f, 0.45f, 0.65f, 0.75f,
            true, true, true, false, false, true,
            {"arden_coastal_bigsur", "arden_cliff_acadia_coast", "arden_calm_coastal_beach_dunes"},
            {"coast", "fjord_cliff"},
            {EPlanetBiome::CoastalBeach, EPlanetBiome::CoastalCliff}));
        Planets.push_back(std::move(p));
    }

    // 2. Kharis (4 biomes)
    {
        PlanetBiomeSet p;
        p.planetId = "kharis";
        p.displayName = "Kharis";
        p.terrainKind = EPlanetTerrainKind::Desert;
        p.biomeMode = 1;
        p.radiusKm = 380.0;
        p.living = true;
        p.hasWater = false;
        p.surfacesDropFolder = "Content/Megascans/Surfaces/Kharis";
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Kharis_ErgDunes, "kharis_erg_sand_dunes", "Kharis_ErgDunes",
            "Erg Sand Dunes", "kharis", EPlanetTerrainKind::Desert, 1,
            -50.0, 520.0, 0.0, 32.0, 24.0, 54.0, 0.0, 0.14,
            22000.0, 0.35, 1.0, 8200u, 0.15f, 0.10f, 0.55f, 0.05f,
            true, false, false, false, true, false,
            {"kharis_dunes_kelso_algodones", "kharis_dunes_barchan_erg"},
            {"dune_basin"},
            {EPlanetBiome::DesertDunes}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Kharis_BadlandsMesas, "kharis_rocky_badlands_mesas", "Kharis_BadlandsMesas",
            "Rocky Badlands & Flat-Top Mesas", "kharis", EPlanetTerrainKind::Desert, 1,
            120.0, 1800.0, 8.0, 68.0, 18.0, 48.0, 0.02, 0.22,
            16000.0, -1.0, 0.35, 8215u, 0.30f, 0.85f, 0.80f, 0.90f,
            true, true, true, false, true, true,
            {"kharis_mesa_monument_valley", "kharis_badlands_shiprock", "kharis_mesa_canyonlands", "kharis_hoodoos_bryce_amphitheater"},
            {"mesa_plateau", "badlands", "red_rock_ridge"},
            {EPlanetBiome::DesertMesa, EPlanetBiome::RockyHighland}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Kharis_RiftCanyons, "kharis_rift_canyons", "Kharis_RiftCanyons",
            "Grand Canyon & Rift Gorges", "kharis", EPlanetTerrainKind::Desert, 1,
            -220.0, 950.0, 16.0, 84.0, 20.0, 50.0, 0.04, 0.28,
            18000.0, -0.65, 0.15, 8230u, 0.75f, 0.85f, 0.65f, 1.0f,
            true, true, true, false, true, false,
            {"kharis_canyon_grand_canyon", "kharis_slot_zion_canyon"},
            {"canyon_floor", "quarry_basin"},
            {EPlanetBiome::DesertMesa, EPlanetBiome::RockyHighland}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Kharis_GravelSaltFlats, "kharis_gravel_salt_flats", "Kharis_GravelSaltFlats",
            "Mixed Gravel Flats & Salt-Pan Hardpack", "kharis", EPlanetTerrainKind::Desert, 1,
            -80.0, 240.0, 0.0, 12.0, 22.0, 52.0, 0.0, 0.16,
            15000.0, -0.35, 0.35, 8245u, 0.40f, 0.55f, 0.30f, 0.10f,
            true, false, true, false, true, true,
            {"kharis_alluvial_death_valley", "kharis_playa_escarpment_badwater"},
            {"salt_flat", "dune_basin"},
            {EPlanetBiome::DesertDunes, EPlanetBiome::DesertMesa}));
        Planets.push_back(std::move(p));
    }

    // 3. Vesper (3 biomes)
    {
        PlanetBiomeSet p;
        p.planetId = "vesper";
        p.displayName = "Vesper";
        p.terrainKind = EPlanetTerrainKind::Alpine;
        p.biomeMode = 2;
        p.radiusKm = 210.0;
        p.living = true;
        p.hasWater = true;
        p.surfacesDropFolder = "Content/Megascans/Surfaces/Vesper";
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Vesper_GlacierIce, "vesper_glacier_ice_plains", "Vesper_GlacierIce",
            "Glacier Ice Plains & Crevasse Fields", "vesper", EPlanetTerrainKind::Alpine, 2,
            140.0, 2600.0, 0.0, 38.0, -32.0, -4.0, 0.30, 0.90,
            10000.0, 0.10, 1.0, 8300u, 0.50f, 0.45f, 0.70f, 0.45f,
            true, true, true, false, false, false,
            {"vesper_glacier_rainier", "vesper_moraine_aletsch_valley", "vesper_fjord_kenai_glacier", "vesper_nunatak_baker_glacier"},
            {"glacier_plain", "ice_shelf"},
            {EPlanetBiome::GlacialIce, EPlanetBiome::SnowPeak}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Vesper_FrostBasalt, "vesper_frost_basalt_ridges", "Vesper_FrostBasalt",
            "Frost-Cracked Basalt Ridges", "vesper", EPlanetTerrainKind::Alpine, 2,
            60.0, 3200.0, 22.0, 84.0, -28.0, 1.0, 0.15, 0.75,
            12000.0, -0.35, 0.75, 8315u, 0.25f, 0.90f, 0.95f, 0.95f,
            true, true, true, false, false, false,
            {"vesper_peak_denali_ruth", "vesper_cirque_jungfrau_eiger", "vesper_ridge_grand_teton", "vesper_coast_kenai_headland"},
            {"frost_ridge", "fjord_cliff"},
            {EPlanetBiome::RockyHighland, EPlanetBiome::CoastalCliff}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Vesper_FrozenTundra, "vesper_frozen_tundra", "Vesper_FrozenTundra",
            "Sub-Arctic Frozen Tundra", "vesper", EPlanetTerrainKind::Alpine, 2,
            8.0, 420.0, 0.0, 24.0, -12.0, 4.0, 0.25, 0.80,
            9000.0, -1.0, 0.25, 8330u, 0.65f, 0.45f, 0.35f, 0.15f,
            true, false, true, true, true, true,
            {"vesper_plateau_beartooth_tundra", "vesper_valley_glacier_np"},
            {"frozen_tundra", "shelter_valley"},
            {EPlanetBiome::AlpineTundra, EPlanetBiome::BorealForest}));
        Planets.push_back(std::move(p));
    }

    // 4. Cinder (3 biomes)
    {
        PlanetBiomeSet p;
        p.planetId = "cinder";
        p.displayName = "Cinder";
        p.terrainKind = EPlanetTerrainKind::Volcanic;
        p.biomeMode = 4;
        p.radiusKm = 260.0;
        p.living = false;
        p.hasWater = false;
        p.surfacesDropFolder = "Content/Megascans/Surfaces/Cinder";
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Cinder_ObsidianLava, "cinder_obsidian_lava_fields", "Cinder_ObsidianLava",
            "Obsidian Basalt Lava Fields", "cinder", EPlanetTerrainKind::Volcanic, 2,
            -100.0, 1250.0, 0.0, 34.0, 60.0, 320.0, 0.0, 0.05,
            14000.0, 0.05, 1.0, 8400u, 0.70f, 0.40f, 0.65f, 0.35f,
            true, true, true, false, false, false,
            {"cinder_plateau_newberry_obsidian", "cinder_volcano_kilauea", "cinder_spur_shasta_lava", "cinder_caldera_crater_lake"},
            {"obsidian_field", "caldera_rim"},
            {EPlanetBiome::VolcanicBasalt}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Cinder_BlackAshFlats, "cinder_black_ash_flats", "Cinder_BlackAshFlats",
            "Black Ash Dunes & Slag Flats", "cinder", EPlanetTerrainKind::Volcanic, 2,
            40.0, 1400.0, 0.0, 28.0, 45.0, 190.0, 0.0, 0.05,
            16000.0, -1.0, 0.10, 8415u, 0.35f, 0.60f, 0.35f, 0.15f,
            true, false, true, false, true, false,
            {"cinder_ash_haleakala_rift", "cinder_cones_craters_moon", "cinder_crater_barringer"},
            {"ash_flats", "slag_basin"},
            {EPlanetBiome::VolcanicBasalt}));
        p.biomes.push_back(makeDefaultBiome(
            ERuntimeBiomeId::Cinder_SulfurCanyons, "cinder_sulfurous_fissure_canyons", "Cinder_SulfurCanyons",
            "Sulfurous Fissure Canyons", "cinder", EPlanetTerrainKind::Volcanic, 2,
            -180.0, 2400.0, 22.0, 84.0, 80.0, 380.0, 0.0, 0.08,
            12000.0, -0.50, 0.50, 8430u, 0.45f, 0.90f, 0.85f, 0.95f,
            true, true, true, false, false, false,
            {"cinder_basalt_canyon_rio", "cinder_fault_steens_scarp", "cinder_caldera_st_helens"},
            {"fissure_canyon", "sulfur_rift"},
            {EPlanetBiome::VolcanicBasalt, EPlanetBiome::RockyHighland}));
        Planets.push_back(std::move(p));
    }

    for (PlanetBiomeSet& planetSet : Planets) {
        for (BiomeDefinition& biome : planetSet.biomes) {
            biome.visual = defaultVisualProfileFor(biome.runtimeId);
        }
    }
    rebuildIndex();
}

void BiomeRegistry::rebuildIndex() {
    for (size_t i = 0; i < static_cast<size_t>(ERuntimeBiomeId::Count); ++i) {
        ByEnum[i] = nullptr;
    }
    for (const PlanetBiomeSet& planetSet : Planets) {
        for (const BiomeDefinition& biome : planetSet.biomes) {
            const size_t idx = static_cast<size_t>(biome.runtimeId);
            if (idx < static_cast<size_t>(ERuntimeBiomeId::Count)) {
                ByEnum[idx] = &biome;
            }
        }
    }
}

bool BiomeRegistry::loadFromJsonFile(const std::string& jsonPath) {
    std::string text;
    if (!readFileText(jsonPath, text)) {
        loadBuiltinDefaults();
        return false;
    }
    return loadFromJsonString(text);
}

bool BiomeRegistry::loadFromJsonString(const std::string& jsonText) {
    BiomeJsonNode root;
    BiomeJsonParser parser(jsonText.data(), jsonText.size());
    if (!parser.parse(root) || root.kind != BiomeJsonNode::Kind::Object) {
        loadBuiltinDefaults();
        return false;
    }
    const BiomeJsonNode* planetsNode = root.find("planets");
    if (!planetsNode || planetsNode->kind != BiomeJsonNode::Kind::Object || planetsNode->objVal.empty()) {
        loadBuiltinDefaults();
        return false;
    }

    std::vector<PlanetBiomeSet> parsed;
    parsed.reserve(planetsNode->objVal.size());

    for (const auto& pEntry : planetsNode->objVal) {
        const std::string& planetKey = pEntry.first;
        const BiomeJsonNode& pObj = pEntry.second;
        if (pObj.kind != BiomeJsonNode::Kind::Object) {
            continue;
        }
        PlanetBiomeSet pset;
        pset.planetId = toLowerAscii(planetKey);
        pset.displayName = pObj.strOr("display_name", planetKey);
        pset.terrainKind = terrainKindFromString(pObj.strOr("terrain_kind", "Earthlike"));
        pset.biomeMode = static_cast<int>(pObj.numOr("biome_mode", 0.0));
        pset.radiusKm = pObj.numOr("radius_km", 640.0);
        pset.living = pObj.boolOr("living", true);
        pset.hasWater = pObj.boolOr("has_water", true);
        pset.surfacesDropFolder = pObj.strOr("surfaces_drop_folder");

        const BiomeJsonNode* biomesArr = pObj.find("biomes");
        if (!biomesArr || biomesArr->kind != BiomeJsonNode::Kind::Array) {
            continue;
        }
        for (const BiomeJsonNode& bObj : biomesArr->arrVal) {
            if (bObj.kind != BiomeJsonNode::Kind::Object) {
                continue;
            }
            BiomeDefinition def;
            def.id = bObj.strOr("id");
            def.runtimeId = parseBiomeId(def.id);
            def.displayName = bObj.strOr("display_name", def.id);
            def.planetId = pset.planetId;
            def.terrainKind = pset.terrainKind;
            def.phase = static_cast<int>(bObj.numOr("phase", 1.0));
            def.folderKey = biomeFolderKey(def.runtimeId);

            if (const BiomeJsonNode* legacyArr = bObj.find("legacy_cpp_biomes")) {
                std::vector<std::string> names;
                readStringArray(legacyArr, names);
                for (const std::string& n : names) {
                    def.legacyCppBiomes.push_back(legacyBiomeFromString(n));
                }
            }
            readStringArray(bObj.find("settlement_biome_targets"), def.settlementBiomeTargets);

            if (const BiomeJsonNode* pr = bObj.find("placement_rules"); pr && pr->kind == BiomeJsonNode::Kind::Object) {
                readPairDoubles(pr->find("elevation_m"), def.placement.elevationMinM, def.placement.elevationMaxM);
                readPairDoubles(pr->find("slope_deg"), def.placement.slopeMinDeg, def.placement.slopeMaxDeg);
                readPairDoubles(pr->find("temperature_c"), def.placement.tempMinC, def.placement.tempMaxC);
                readPairDoubles(pr->find("moisture"), def.placement.moistureMin, def.placement.moistureMax);
                if (const BiomeJsonNode* pn = pr->find("province_noise"); pn && pn->kind == BiomeJsonNode::Kind::Object) {
                    def.placement.provinceNoise.wavelengthM = pn->numOr("wavelength_m", 12000.0);
                    readPairDoubles(pn->find("range"), def.placement.provinceNoise.rangeMin, def.placement.provinceNoise.rangeMax);
                    def.placement.provinceNoise.seedOffset = static_cast<uint32_t>(pn->numOr("seed_offset", 8100.0));
                }
                if (const BiomeJsonNode* ea = pr->find("erosion_mask_affinity"); ea && ea->kind == BiomeJsonNode::Kind::Object) {
                    def.placement.erosionAffinity.flow = static_cast<float>(ea->numOr("flow", 0.5));
                    def.placement.erosionAffinity.talus = static_cast<float>(ea->numOr("talus", 0.5));
                    def.placement.erosionAffinity.wear = static_cast<float>(ea->numOr("wear", 0.5));
                    def.placement.erosionAffinity.strata = static_cast<float>(ea->numOr("strata", 0.5));
                }
                readStringArray(pr->find("lidar_stamp_ids"), def.placement.lidarStampIds);
            }

            if (const BiomeJsonNode* surfs = bObj.find("terrain_surface_layers"); surfs && surfs->kind == BiomeJsonNode::Kind::Array) {
                for (const BiomeJsonNode& sObj : surfs->arrVal) {
                    if (sObj.kind != BiomeJsonNode::Kind::Object) {
                        continue;
                    }
                    BiomeSurfaceLayerDef layer;
                    layer.slotId = sObj.strOr("slot_id");
                    layer.groundChannelHint = sObj.strOr("ground_channel_hint");
                    layer.fallbackPolyhavenLayer = sObj.strOr("fallback_polyhaven_layer");
                    layer.dropFolder = sObj.strOr("drop_folder");
                    layer.tilingM = sObj.numOr("tiling_m", 2.5);
                    layer.targetResolution = sObj.strOr("target_resolution", "2K");
                    readStringArray(sObj.find("auto_match_keywords"), layer.autoMatchKeywords);
                    layer.megascansMaterialOverride = sObj.strOr("megascans_material_override");
                    def.surfaceLayers.push_back(std::move(layer));
                }
            }

            if (const BiomeJsonNode* slotsObj = bObj.find("scatter_slots"); slotsObj && slotsObj->kind == BiomeJsonNode::Kind::Object) {
                for (const auto& sEntry : slotsObj->objVal) {
                    const EBiomeScatterSlot slotEnum = parseScatterSlot(sEntry.first);
                    if (slotEnum == EBiomeScatterSlot::Count || sEntry.second.kind != BiomeJsonNode::Kind::Object) {
                        continue;
                    }
                    const BiomeJsonNode& sObj = sEntry.second;
                    BiomeScatterSlotDef& slot = def.slot(slotEnum);
                    slot.enabled = sObj.boolOr("enabled", false);
                    slot.dropFolder = sObj.strOr("drop_folder");
                    if (def.folderKey.empty() && !slot.dropFolder.empty()) {
                        def.folderKey = folderSuffixFromDropFolder(slot.dropFolder);
                    }
                    slot.targetPackCount = static_cast<int>(sObj.numOr("target_pack_count", 0.0));
                    slot.spacingM = sObj.numOr("spacing_m", 10.0);
                    double sLo = 0.7;
                    double sHi = 1.3;
                    readPairDoubles(sObj.find("scale_range"), sLo, sHi);
                    slot.scaleMin = static_cast<float>(sLo);
                    slot.scaleMax = static_cast<float>(sHi);
                    readPairDoubles(sObj.find("slope_range_deg"), slot.slopeMinDeg, slot.slopeMaxDeg);
                    readPairDoubles(sObj.find("cull_fade_m"), slot.cullFadeStartM, slot.cullFadeEndM);
                    slot.naniteEnabled = sObj.boolOr("nanite_enabled", true);
                    slot.castShadow = sObj.boolOr("cast_shadow", true);
                    slot.solidCollision = sObj.boolOr("solid_collision", false);
                    readStringArray(sObj.find("legacy_cover_kinds"), slot.legacyCoverKinds);
                    readStringArray(sObj.find("auto_match_keywords"), slot.autoMatchKeywords);
                    readStringArray(sObj.find("megascans_mesh_overrides"), slot.megascansMeshOverrides);
                }
            }

            if (def.runtimeId == ERuntimeBiomeId::Unknown && !def.folderKey.empty()) {
                def.runtimeId = parseBiomeId(def.folderKey);
            }
            def.visual = defaultVisualProfileFor(def.runtimeId);
            pset.biomes.push_back(std::move(def));
        }

        if (!pset.biomes.empty()) {
            parsed.push_back(std::move(pset));
        }
    }

    if (parsed.empty()) {
        loadBuiltinDefaults();
        return false;
    }

    Planets = std::move(parsed);
    LoadedFromJson = true;
    rebuildIndex();
    return true;
}

size_t BiomeRegistry::totalBiomeCount() const {
    size_t total = 0;
    for (const PlanetBiomeSet& p : Planets) {
        total += p.biomes.size();
    }
    return total;
}

const PlanetBiomeSet* BiomeRegistry::findPlanet(const std::string& planetId) const {
    const std::string key = toLowerAscii(planetId);
    for (const PlanetBiomeSet& p : Planets) {
        if (p.planetId == key) {
            return &p;
        }
    }
    return nullptr;
}

const PlanetBiomeSet* BiomeRegistry::findPlanet(EPlanetTerrainKind kind) const {
    for (const PlanetBiomeSet& p : Planets) {
        if (p.terrainKind == kind) {
            return &p;
        }
    }
    return nullptr;
}

const BiomeDefinition* BiomeRegistry::findBiome(ERuntimeBiomeId id) const {
    const size_t idx = static_cast<size_t>(id);
    if (idx >= static_cast<size_t>(ERuntimeBiomeId::Count)) {
        return nullptr;
    }
    return ByEnum[idx];
}

const BiomeDefinition* BiomeRegistry::findBiomeById(const std::string& idOrFolderKey) const {
    const ERuntimeBiomeId rid = parseBiomeId(idOrFolderKey);
    if (rid != ERuntimeBiomeId::Unknown) {
        return findBiome(rid);
    }
    const std::string low = toLowerAscii(idOrFolderKey);
    for (const PlanetBiomeSet& p : Planets) {
        for (const BiomeDefinition& b : p.biomes) {
            if (toLowerAscii(b.id) == low || toLowerAscii(b.folderKey) == low) {
                return &b;
            }
        }
    }
    return nullptr;
}

ERuntimeBiomeId BiomeRegistry::resolveByLidarStampId(const std::string& planetId, const std::string& stampId) const {
    const std::string stampLow = toLowerAscii(stampId);
    if (!planetId.empty()) {
        if (const PlanetBiomeSet* p = findPlanet(planetId)) {
            for (const BiomeDefinition& b : p->biomes) {
                for (const std::string& sid : b.placement.lidarStampIds) {
                    if (toLowerAscii(sid) == stampLow) {
                        return b.runtimeId;
                    }
                }
            }
        }
    }
    for (const PlanetBiomeSet& p : Planets) {
        for (const BiomeDefinition& b : p.biomes) {
            for (const std::string& sid : b.placement.lidarStampIds) {
                if (toLowerAscii(sid) == stampLow) {
                    return b.runtimeId;
                }
            }
        }
    }
    return ERuntimeBiomeId::Unknown;
}

ERuntimeBiomeId BiomeRegistry::resolveBySettlementTarget(const std::string& planetId, const std::string& biomeTarget) const {
    const std::string targetLow = toLowerAscii(biomeTarget);
    const PlanetBiomeSet* p = findPlanet(planetId);
    if (!p) {
        return ERuntimeBiomeId::Unknown;
    }
    for (const BiomeDefinition& b : p->biomes) {
        for (const std::string& t : b.settlementBiomeTargets) {
            if (toLowerAscii(t) == targetLow) {
                return b.runtimeId;
            }
        }
    }
    return p->biomes.empty() ? ERuntimeBiomeId::Unknown : p->biomes.front().runtimeId;
}

double BiomeRegistry::dryWorldDatumOffsetM(const TerrainParams& params) {
    // Non-ocean dry worlds (Desert, Volcanic) lift all terrain above 0 m via baseLiftM + high seaBias.
    // Subtracting the broad mean floor aligns sample.heightM cleanly with planet_biomes.json's
    // relative elevation bands (e.g. -80..240 m for Kharis salt flats, -100..1250 m for Cinder lava).
    if (params.terrainKind == EPlanetTerrainKind::Desert) {
        return params.baseLiftM + params.landScaleM * 2.15;
    }
    if (params.terrainKind == EPlanetTerrainKind::Volcanic) {
        return params.baseLiftM + params.landScaleM * 2.25;
    }
    return 0.0;
}

Vec3d BiomeRegistry::latLonToUnitDir(double latDeg, double lonDeg) {
    const double latRad = latDeg * (kPi / 180.0);
    const double lonRad = lonDeg * (kPi / 180.0);
    const double cosLat = std::cos(latRad);
    return normalized(Vec3d(cosLat * std::cos(lonRad), cosLat * std::sin(lonRad), std::sin(latRad)));
}

ResolvedBiome BiomeRegistry::resolveAtLatLon(const TerrainModel& terrain, double latDeg, double lonDeg) const {
    const Vec3d dir = latLonToUnitDir(latDeg, lonDeg);
    const TerrainSample sample = terrain.sampleAt(dir);
    const double slopeDeg = terrain.slopeDegAt(dir);
    return resolveAt(terrain, dir, sample, slopeDeg);
}

ResolvedBiome BiomeRegistry::resolveAt(
    const TerrainModel& terrain,
    const Vec3d& unitDir,
    const TerrainSample& sample,
    double slopeDeg) const {
    const TerrainParams& params = terrain.params();
    const std::string planetId = planetIdForTerrainKind(params.terrainKind);
    const Climate clim = terrain.climateAt(unitDir, sample.heightM);
    const double relHeightM = sample.heightM - dryWorldDatumOffsetM(params);
    const double coastalCliff = (params.terrainKind == EPlanetTerrainKind::Earthlike ||
                                 params.terrainKind == EPlanetTerrainKind::Alpine)
                                    ? terrain.coastalCliffMaskAt(unitDir, sample.mountain)
                                    : 0.0;
    const double duneProv = (params.terrainKind == EPlanetTerrainKind::Desert)
                                ? terrain.duneProvinceAt(unitDir)
                                : 0.0;
    return resolveAtPoint(
        planetId,
        unitDir,
        relHeightM,
        slopeDeg,
        clim.temperatureC,
        clim.moisture,
        sample.mountain,
        coastalCliff,
        duneProv,
        sample.flowMask,
        sample.talusMask,
        sample.wearMask,
        sample.strataMask,
        params.seed,
        params.radiusM);
}

ResolvedBiome BiomeRegistry::resolveAtPoint(
    const std::string& planetId,
    const Vec3d& unitDir,
    double relativeHeightM,
    double slopeDeg,
    double temperatureC,
    double moisture,
    double mountain,
    double coastalCliff,
    double duneProvince,
    float flowMask,
    float talusMask,
    float wearMask,
    float strataMask,
    uint32_t seed,
    double radiusM) const {
    ResolvedBiome result;
    const PlanetBiomeSet* pset = findPlanet(planetId);
    if (!pset || pset->biomes.empty()) {
        return result;
    }

    const Vec3d dir = normalized(unitDir);
    const double effRadiusM = radiusM > 1000.0 ? radiusM : (pset->radiusKm * 1000.0);

    // Multi-scale organic edge-blend noise so biome boundaries feather naturally without straight contours.
    const double edgeCoarse = gradientNoise3(dir * (effRadiusM / 1450.0), seed + 8891u);
    const double edgeFine = gradientNoise3(dir * (effRadiusM / 420.0), seed + 8923u);
    const double edgeNoise = clampd(0.68 * edgeCoarse + 0.32 * edgeFine, -1.0, 1.0);
    result.edgeNoise = static_cast<float>(edgeNoise);

    const bool hasErosion = (flowMask + talusMask + wearMask + strataMask) > 0.02f;
    const double effElev = relativeHeightM + edgeNoise * 14.0;
    const double effSlope = clampd(slopeDeg + edgeNoise * 2.2, 0.0, 89.0);

    double bestScore = -1.0e9;
    double secondScore = -1.0e9;
    int bestIdx = 0;
    int secondIdx = 0;

    for (size_t i = 0; i < pset->biomes.size(); ++i) {
        const BiomeDefinition& b = pset->biomes[i];
        const BiomePlacementRules& r = b.placement;

        const double elevSpan = std::max(40.0, (r.elevationMaxM - r.elevationMinM) * 0.35);
        const double slopeSpan = std::max(6.0, (r.slopeMaxDeg - r.slopeMinDeg) * 0.35);
        const double tempSpan = std::max(5.0, (r.tempMaxC - r.tempMinC) * 0.45);
        const double moistSpan = std::max(0.18, (r.moistureMax - r.moistureMin) * 0.45);

        const double sElev = bandScore(effElev, r.elevationMinM, r.elevationMaxM, elevSpan);
        const double sSlope = bandScore(effSlope, r.slopeMinDeg, r.slopeMaxDeg, slopeSpan);
        const double sTemp = bandScore(temperatureC, r.tempMinC, r.tempMaxC, tempSpan);
        const double sMoist = bandScore(moisture, r.moistureMin, r.moistureMax, moistSpan);

        const double wl = r.provinceNoise.wavelengthM > 100.0 ? r.provinceNoise.wavelengthM : 12000.0;
        const double pNoise = gradientNoise3(dir * (effRadiusM / wl), seed + r.provinceNoise.seedOffset) + 0.14 * edgeNoise;
        const double sProv = bandScore(pNoise, r.provinceNoise.rangeMin, r.provinceNoise.rangeMax, 0.35);

        double sErosion = 0.0;
        if (hasErosion) {
            sErosion = static_cast<double>(
                flowMask * r.erosionAffinity.flow +
                talusMask * r.erosionAffinity.talus +
                wearMask * r.erosionAffinity.wear +
                strataMask * r.erosionAffinity.strata) * 0.18;
        }

        // Base placement-rule score shared across all 15 biomes.
        double score = 0.28 * sElev + 0.22 * sSlope + 0.12 * sTemp + 0.14 * sMoist + 0.24 * sProv + sErosion;

        // Geomorphological specialization so each sub-biome occupies its unmistakable planetary niche.
        switch (b.runtimeId) {
            case ERuntimeBiomeId::Arden_CoastalMarsh: {
                const double nearSea = 1.0 - smoothstep(14.0, 52.0, effElev);
                const double headlandBoost = coastalCliff * (1.0 - smoothstep(25.0, 80.0, effElev)) * 0.32;
                score += 0.58 * nearSea + headlandBoost - 0.55 * smoothstep(42.0, 95.0, effElev);
                break;
            }
            case ERuntimeBiomeId::Arden_AlpineCrags: {
                const double highPeak = smoothstep(380.0, 780.0, effElev);
                const double steepCrag = smoothstep(21.0, 35.0, effSlope);
                const double coldAlpine = 1.0 - smoothstep(0.0, 6.0, temperatureC);
                score += 0.52 * std::max(highPeak, std::max(steepCrag * 0.92, coldAlpine * 0.85))
                         + 0.26 * smoothstep(0.32, 0.72, mountain);
                break;
            }
            case ERuntimeBiomeId::Arden_ConiferHighlands: {
                const double highlandBand = smoothstep(45.0, 140.0, effElev) * (1.0 - smoothstep(560.0, 920.0, effElev));
                const double moistWood = smoothstep(0.34, 0.62, moisture);
                const double woodProv = smoothstep(-0.08, 0.36, pNoise);
                score += 0.36 * highlandBand * (0.45 + 0.55 * moistWood) + 0.28 * woodProv
                         - 0.35 * smoothstep(26.0, 38.0, effSlope);
                break;
            }
            case ERuntimeBiomeId::Arden_FoothillFarmland: {
                const double gentleFoothill = (1.0 - smoothstep(11.0, 22.0, effSlope)) *
                                              smoothstep(95.0, 165.0, effElev) *
                                              (1.0 - smoothstep(320.0, 500.0, effElev));
                const double dryOpen = smoothstep(0.12, 0.50, -pNoise) * (1.0 - smoothstep(0.38, 0.65, moisture));
                score += 0.36 * gentleFoothill + 0.36 * dryOpen - 0.18 * (1.0 - smoothstep(55.0, 120.0, effElev));
                break;
            }
            case ERuntimeBiomeId::Arden_RiverMeadows: {
                const double lowValley = smoothstep(10.0, 42.0, effElev) *
                                         (1.0 - smoothstep(210.0, 360.0, effElev)) *
                                         (1.0 - smoothstep(12.0, 22.0, effSlope));
                const double lushMoist = smoothstep(0.28, 0.62, moisture);
                score += 0.44 * lowValley + 0.24 * lushMoist + 0.14 * static_cast<double>(flowMask);
                break;
            }

            case ERuntimeBiomeId::Kharis_ErgDunes: {
                const double ergCore = smoothstep(0.34, 0.68, duneProvince) * (1.0 - smoothstep(0.16, 0.38, mountain));
                const double duneSlopeOk = 1.0 - smoothstep(28.0, 42.0, effSlope);
                score += 0.72 * ergCore * duneSlopeOk - 0.42 * smoothstep(34.0, 50.0, effSlope);
                break;
            }
            case ERuntimeBiomeId::Kharis_GravelSaltFlats: {
                const double flatHardpack = (1.0 - smoothstep(7.5, 16.5, effSlope)) *
                                            (1.0 - smoothstep(220.0, 620.0, effElev));
                const double nonErg = 1.0 - smoothstep(0.40, 0.74, duneProvince);
                const double playaPatch = smoothstep(-0.18, 0.36, pNoise);
                score += 0.56 * flatHardpack * (0.45 + 0.55 * nonErg) + 0.26 * playaPatch;
                break;
            }
            case ERuntimeBiomeId::Kharis_BadlandsMesas: {
                const double mesaRelief = smoothstep(8.0, 24.0, effSlope) * (1.0 - smoothstep(42.0, 68.0, effSlope));
                const double mesaHigh = smoothstep(80.0, 520.0, effElev) + 0.40 * smoothstep(0.18, 0.58, mountain);
                const double nonErg = 1.0 - smoothstep(0.32, 0.62, duneProvince);
                score += 0.44 * nonErg * (0.55 * mesaRelief + 0.45 * saturate(mesaHigh)) + 0.20 * sProv;
                break;
            }
            case ERuntimeBiomeId::Kharis_RiftCanyons: {
                const double steepCanyon = smoothstep(18.0, 36.0, effSlope);
                const double canyonBasin = 1.0 - smoothstep(320.0, 980.0, effElev);
                const double nonErg = 1.0 - smoothstep(0.34, 0.64, duneProvince);
                const double riftBand = smoothstep(-0.50, 0.20, pNoise);
                score += 0.58 * steepCanyon * nonErg + 0.24 * canyonBasin * riftBand + 0.16 * static_cast<double>(strataMask);
                break;
            }

            case ERuntimeBiomeId::Vesper_GlacierIce: {
                const double coldGlacier = 1.0 - smoothstep(-6.0, 1.5, temperatureC);
                const double glacierPlane = (1.0 - smoothstep(24.0, 40.0, effSlope)) * smoothstep(90.0, 340.0, effElev);
                score += 0.46 * coldGlacier + 0.36 * glacierPlane + 0.18 * smoothstep(-0.05, 0.45, pNoise);
                break;
            }
            case ERuntimeBiomeId::Vesper_FrostBasalt: {
                const double steepRidge = smoothstep(19.0, 34.0, effSlope);
                const double mountainHorn = smoothstep(0.28, 0.72, mountain);
                score += 0.64 * steepRidge + 0.26 * mountainHorn + 0.14 * static_cast<double>(wearMask);
                break;
            }
            case ERuntimeBiomeId::Vesper_FrozenTundra: {
                const double lowValley = (1.0 - smoothstep(220.0, 520.0, effElev)) *
                                         (1.0 - smoothstep(16.0, 28.0, effSlope));
                const double mildSubarctic = smoothstep(-14.0, -2.0, temperatureC);
                score += 0.52 * lowValley + 0.32 * mildSubarctic + 0.18 * smoothstep(-0.15, 0.35, -pNoise);
                break;
            }

            case ERuntimeBiomeId::Cinder_ObsidianLava: {
                const double lavaFlow = (1.0 - smoothstep(20.0, 36.0, effSlope)) *
                                        smoothstep(-0.10, 0.35, pNoise);
                const double lowPlate = 1.0 - smoothstep(650.0, 1450.0, effElev);
                score += 0.46 * lavaFlow + 0.24 * lowPlate;
                break;
            }
            case ERuntimeBiomeId::Cinder_BlackAshFlats: {
                const double flatAsh = 1.0 - smoothstep(14.0, 28.0, effSlope);
                const double ashProvince = smoothstep(-0.05, 0.42, -pNoise);
                score += 0.44 * flatAsh + 0.38 * ashProvince;
                break;
            }
            case ERuntimeBiomeId::Cinder_SulfurCanyons: {
                const double steepFissure = smoothstep(18.0, 34.0, effSlope);
                const double highScarp = smoothstep(0.25, 0.68, mountain);
                score += 0.66 * steepFissure + 0.26 * highScarp + 0.16 * static_cast<double>(strataMask);
                break;
            }

            default:
                break;
        }

        if (score > bestScore) {
            secondScore = bestScore;
            secondIdx = bestIdx;
            bestScore = score;
            bestIdx = static_cast<int>(i);
        } else if (score > secondScore) {
            secondScore = score;
            secondIdx = static_cast<int>(i);
        }
    }

    result.primaryIndex = bestIdx;
    result.secondaryIndex = pset->biomes.size() > 1 ? secondIdx : bestIdx;
    result.primary = pset->biomes[static_cast<size_t>(bestIdx)].runtimeId;
    result.secondary = pset->biomes[static_cast<size_t>(result.secondaryIndex)].runtimeId;

    if (pset->biomes.size() > 1 && bestIdx != secondIdx) {
        const double margin = bestScore - secondScore;
        const double t = smoothstep(0.0, 0.22, margin);
        result.primaryWeight = clampf(static_cast<float>(0.5 + 0.5 * t), 0.5f, 1.0f);
        result.secondaryWeight = 1.0f - result.primaryWeight;
    } else {
        result.primaryWeight = 1.0f;
        result.secondaryWeight = 0.0f;
    }
    return result;
}

std::string BiomeRegistry::planetIdForTerrainKind(EPlanetTerrainKind kind) {
    switch (kind) {
        case EPlanetTerrainKind::Earthlike: return "arden";
        case EPlanetTerrainKind::Desert:    return "kharis";
        case EPlanetTerrainKind::Alpine:    return "vesper";
        case EPlanetTerrainKind::Volcanic:  return "cinder";
        default:                            return std::string();
    }
}

EPlanetTerrainKind BiomeRegistry::terrainKindFromString(const std::string& name) {
    const std::string low = toLowerAscii(name);
    if (low == "earthlike" || low == "arden") return EPlanetTerrainKind::Earthlike;
    if (low == "desert" || low == "kharis") return EPlanetTerrainKind::Desert;
    if (low == "alpine" || low == "vesper") return EPlanetTerrainKind::Alpine;
    if (low == "volcanic" || low == "cinder") return EPlanetTerrainKind::Volcanic;
    if (low == "moon") return EPlanetTerrainKind::Moon;
    if (low == "icemoon") return EPlanetTerrainKind::IceMoon;
    if (low == "ocean") return EPlanetTerrainKind::Ocean;
    if (low == "toxic") return EPlanetTerrainKind::Toxic;
    return EPlanetTerrainKind::Earthlike;
}

ERuntimeBiomeId BiomeRegistry::parseBiomeId(const std::string& idOrFolderKey) {
    const std::string low = toLowerAscii(idOrFolderKey);
    if (low == "arden_conifer_highlands" || low == "arden_coniferhighlands") return ERuntimeBiomeId::Arden_ConiferHighlands;
    if (low == "arden_river_valley_meadows" || low == "arden_rivermeadows") return ERuntimeBiomeId::Arden_RiverMeadows;
    if (low == "arden_alpine_crags" || low == "arden_alpinecrags") return ERuntimeBiomeId::Arden_AlpineCrags;
    if (low == "arden_foothill_farmland" || low == "arden_foothillfarmland") return ERuntimeBiomeId::Arden_FoothillFarmland;
    if (low == "arden_coastal_marsh" || low == "arden_coastalmarsh") return ERuntimeBiomeId::Arden_CoastalMarsh;

    if (low == "kharis_erg_sand_dunes" || low == "kharis_ergdunes") return ERuntimeBiomeId::Kharis_ErgDunes;
    if (low == "kharis_rocky_badlands_mesas" || low == "kharis_badlandsmesas") return ERuntimeBiomeId::Kharis_BadlandsMesas;
    if (low == "kharis_rift_canyons" || low == "kharis_riftcanyons") return ERuntimeBiomeId::Kharis_RiftCanyons;
    if (low == "kharis_gravel_salt_flats" || low == "kharis_gravelsaltflats") return ERuntimeBiomeId::Kharis_GravelSaltFlats;

    if (low == "vesper_glacier_ice_plains" || low == "vesper_glacierice") return ERuntimeBiomeId::Vesper_GlacierIce;
    if (low == "vesper_frost_basalt_ridges" || low == "vesper_frostbasalt") return ERuntimeBiomeId::Vesper_FrostBasalt;
    if (low == "vesper_frozen_tundra" || low == "vesper_frozentundra") return ERuntimeBiomeId::Vesper_FrozenTundra;

    if (low == "cinder_obsidian_lava_fields" || low == "cinder_obsidianlava") return ERuntimeBiomeId::Cinder_ObsidianLava;
    if (low == "cinder_black_ash_flats" || low == "cinder_blackashflats") return ERuntimeBiomeId::Cinder_BlackAshFlats;
    if (low == "cinder_sulfurous_fissure_canyons" || low == "cinder_sulfurcanyons") return ERuntimeBiomeId::Cinder_SulfurCanyons;
    return ERuntimeBiomeId::Unknown;
}

const char* BiomeRegistry::biomeIdToString(ERuntimeBiomeId id) {
    switch (id) {
        case ERuntimeBiomeId::Arden_ConiferHighlands: return "arden_conifer_highlands";
        case ERuntimeBiomeId::Arden_RiverMeadows:     return "arden_river_valley_meadows";
        case ERuntimeBiomeId::Arden_AlpineCrags:      return "arden_alpine_crags";
        case ERuntimeBiomeId::Arden_FoothillFarmland: return "arden_foothill_farmland";
        case ERuntimeBiomeId::Arden_CoastalMarsh:     return "arden_coastal_marsh";
        case ERuntimeBiomeId::Kharis_ErgDunes:        return "kharis_erg_sand_dunes";
        case ERuntimeBiomeId::Kharis_BadlandsMesas:   return "kharis_rocky_badlands_mesas";
        case ERuntimeBiomeId::Kharis_RiftCanyons:     return "kharis_rift_canyons";
        case ERuntimeBiomeId::Kharis_GravelSaltFlats: return "kharis_gravel_salt_flats";
        case ERuntimeBiomeId::Vesper_GlacierIce:      return "vesper_glacier_ice_plains";
        case ERuntimeBiomeId::Vesper_FrostBasalt:     return "vesper_frost_basalt_ridges";
        case ERuntimeBiomeId::Vesper_FrozenTundra:    return "vesper_frozen_tundra";
        case ERuntimeBiomeId::Cinder_ObsidianLava:    return "cinder_obsidian_lava_fields";
        case ERuntimeBiomeId::Cinder_BlackAshFlats:   return "cinder_black_ash_flats";
        case ERuntimeBiomeId::Cinder_SulfurCanyons:   return "cinder_sulfurous_fissure_canyons";
        default:                                      return "unknown";
    }
}

const char* BiomeRegistry::biomeFolderKey(ERuntimeBiomeId id) {
    switch (id) {
        case ERuntimeBiomeId::Arden_ConiferHighlands: return "Arden_ConiferHighlands";
        case ERuntimeBiomeId::Arden_RiverMeadows:     return "Arden_RiverMeadows";
        case ERuntimeBiomeId::Arden_AlpineCrags:      return "Arden_AlpineCrags";
        case ERuntimeBiomeId::Arden_FoothillFarmland: return "Arden_FoothillFarmland";
        case ERuntimeBiomeId::Arden_CoastalMarsh:     return "Arden_CoastalMarsh";
        case ERuntimeBiomeId::Kharis_ErgDunes:        return "Kharis_ErgDunes";
        case ERuntimeBiomeId::Kharis_BadlandsMesas:   return "Kharis_BadlandsMesas";
        case ERuntimeBiomeId::Kharis_RiftCanyons:     return "Kharis_RiftCanyons";
        case ERuntimeBiomeId::Kharis_GravelSaltFlats: return "Kharis_GravelSaltFlats";
        case ERuntimeBiomeId::Vesper_GlacierIce:      return "Vesper_GlacierIce";
        case ERuntimeBiomeId::Vesper_FrostBasalt:     return "Vesper_FrostBasalt";
        case ERuntimeBiomeId::Vesper_FrozenTundra:    return "Vesper_FrozenTundra";
        case ERuntimeBiomeId::Cinder_ObsidianLava:    return "Cinder_ObsidianLava";
        case ERuntimeBiomeId::Cinder_BlackAshFlats:   return "Cinder_BlackAshFlats";
        case ERuntimeBiomeId::Cinder_SulfurCanyons:   return "Cinder_SulfurCanyons";
        default:                                      return "";
    }
}

EBiomeScatterSlot BiomeRegistry::parseScatterSlot(const std::string& slotName) {
    const std::string low = toLowerAscii(slotName);
    if (low == "rocks")  return EBiomeScatterSlot::Rocks;
    if (low == "cliffs") return EBiomeScatterSlot::Cliffs;
    if (low == "debris") return EBiomeScatterSlot::Debris;
    if (low == "trees")  return EBiomeScatterSlot::Trees;
    if (low == "bushes") return EBiomeScatterSlot::Bushes;
    if (low == "grass")  return EBiomeScatterSlot::Grass;
    return EBiomeScatterSlot::Count;
}

const char* BiomeRegistry::scatterSlotToString(EBiomeScatterSlot slot) {
    switch (slot) {
        case EBiomeScatterSlot::Rocks:  return "rocks";
        case EBiomeScatterSlot::Cliffs: return "cliffs";
        case EBiomeScatterSlot::Debris: return "debris";
        case EBiomeScatterSlot::Trees:  return "trees";
        case EBiomeScatterSlot::Bushes: return "bushes";
        case EBiomeScatterSlot::Grass:  return "grass";
        default:                        return "unknown";
    }
}

} // namespace planet
