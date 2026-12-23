#include "PlanetStamps.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>
#include <memory>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace planet {
namespace {

std::atomic<bool> GLidarStampsEnabled{true};

constexpr double kTwoPi = 2.0 * kPi;
constexpr uint8_t kKindEarthlike = 0;
constexpr uint8_t kKindVolcanic = 2;
constexpr uint8_t kKindDesert = 4;
constexpr uint8_t kKindAlpine = 5;

inline float clampf(float v, float lo, float hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

inline double quintic(double t) {
    const double c = saturate(t);
    return c * c * c * (c * (c * 6.0 - 15.0) + 10.0);
}

inline uint64_t mix64(uint64_t x) {
    x += 0x9E3779B97F4A7C15ull;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBull;
    return x ^ (x >> 31);
}

inline double hashToUnit(uint64_t h) {
    return static_cast<double>(h >> 11) * (1.0 / 9007199254740992.0);
}

// Reads an entire binary or text file without exceptions.
bool readFileBytes(const std::string& path, std::vector<uint8_t>& out) {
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

std::string parentDirOf(const std::string& path) {
    const size_t pos = path.find_last_of("/\\");
    return pos == std::string::npos ? std::string() : path.substr(0, pos + 1);
}

std::string stemOf(const std::string& path) {
    const size_t slash = path.find_last_of("/\\");
    const size_t start = slash == std::string::npos ? 0 : slash + 1;
    const size_t dot = path.find_last_of('.');
    const size_t end = (dot == std::string::npos || dot < start) ? path.size() : dot;
    return path.substr(start, end - start);
}

int biomeIndexFromName(const std::string& name) {
    if (name == "Ocean") return 0;
    if (name == "CoastalBeach") return 1;
    if (name == "CoastalCliff") return 2;
    if (name == "GrasslandValley") return 3;
    if (name == "TemperateForest") return 4;
    if (name == "BorealForest") return 5;
    if (name == "SavannaSteppe") return 6;
    if (name == "RockyHighland") return 7;
    if (name == "AlpineTundra") return 8;
    if (name == "SnowPeak") return 9;
    if (name == "FreshwaterShore") return 10;
    if (name == "DesertDunes") return 11;
    if (name == "DesertMesa") return 12;
    if (name == "VolcanicBasalt") return 13;
    if (name == "GlacialIce") return 14;
    if (name == "ToxicFlats") return 15;
    return -1;
}

// --- Minimal no-exception JSON parser for stamp manifest metadata --------------------------

struct JsonEntry;

struct JsonNode {
    enum class Kind : uint8_t { Null, Bool, Number, String, Array, Object };
    Kind kind = Kind::Null;
    bool boolVal = false;
    double numVal = 0.0;
    std::string strVal;
    std::vector<JsonNode> arrVal;
    std::vector<JsonEntry> objVal;

    JsonNode();
    ~JsonNode();
    JsonNode(const JsonNode&);
    JsonNode& operator=(const JsonNode&);
    JsonNode(JsonNode&&) noexcept;
    JsonNode& operator=(JsonNode&&) noexcept;

    const JsonNode* find(const char* key) const;
};

struct JsonEntry {
    std::string first;
    JsonNode second;
    JsonEntry(std::string k, JsonNode v) : first(std::move(k)), second(std::move(v)) {}
};

JsonNode::JsonNode() = default;
JsonNode::~JsonNode() = default;
JsonNode::JsonNode(const JsonNode&) = default;
JsonNode& JsonNode::operator=(const JsonNode&) = default;
JsonNode::JsonNode(JsonNode&&) noexcept = default;
JsonNode& JsonNode::operator=(JsonNode&&) noexcept = default;

const JsonNode* JsonNode::find(const char* key) const {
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

class JsonParser {
public:
    JsonParser(const char* inData, size_t inSize) : Data(inData), Size(inSize) {}

    bool parse(JsonNode& out) {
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

    bool parseValue(JsonNode& out) {
        skipWs();
        if (Pos >= Size) {
            return false;
        }
        const char c = Data[Pos];
        if (c == '{') return parseObject(out);
        if (c == '[') return parseArray(out);
        if (c == '"') {
            out.kind = JsonNode::Kind::String;
            return parseString(out.strVal);
        }
        if (c == 't' && Pos + 4 <= Size && std::memcmp(Data + Pos, "true", 4) == 0) {
            Pos += 4;
            out.kind = JsonNode::Kind::Bool;
            out.boolVal = true;
            return true;
        }
        if (c == 'f' && Pos + 5 <= Size && std::memcmp(Data + Pos, "false", 5) == 0) {
            Pos += 5;
            out.kind = JsonNode::Kind::Bool;
            out.boolVal = false;
            return true;
        }
        if (c == 'n' && Pos + 4 <= Size && std::memcmp(Data + Pos, "null", 4) == 0) {
            Pos += 4;
            out.kind = JsonNode::Kind::Null;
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

    bool parseNumber(JsonNode& out) {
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
        out.kind = JsonNode::Kind::Number;
        out.numVal = std::strtod(buf, &endPtr);
        return endPtr != buf;
    }

    bool parseArray(JsonNode& out) {
        out.kind = JsonNode::Kind::Array;
        out.arrVal.clear();
        ++Pos; // '['
        skipWs();
        if (Pos < Size && Data[Pos] == ']') {
            ++Pos;
            return true;
        }
        while (Pos < Size) {
            JsonNode elem;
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

    bool parseObject(JsonNode& out) {
        out.kind = JsonNode::Kind::Object;
        out.objVal.clear();
        ++Pos; // '{'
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
            JsonNode val;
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

// Bilinear fetch from one square mip level of a StampAsset.
void sampleMipBilinear(
    const StampMipLevel& mip,
    double u,
    double v,
    double minDeltaM,
    double deltaRangeM,
    double& outH,
    float& outFlow,
    float& outTalus,
    float& outWear,
    float& outStrata) {
    const uint32_t s = mip.size;
    if (s == 0 || mip.heightQ16.empty() || mip.masksRGBA.empty()) {
        outH = 0.0;
        outFlow = outTalus = outWear = outStrata = 0.0f;
        return;
    }
    const double maxCoord = static_cast<double>(s - 1u);
    const double fx = clampd(u * maxCoord, 0.0, maxCoord);
    const double fy = clampd(v * maxCoord, 0.0, maxCoord);
    const uint32_t x0 = static_cast<uint32_t>(fx);
    const uint32_t y0 = static_cast<uint32_t>(fy);
    const uint32_t x1 = x0 + 1u < s ? x0 + 1u : x0;
    const uint32_t y1 = y0 + 1u < s ? y0 + 1u : y0;
    const double tx = fx - static_cast<double>(x0);
    const double ty = fy - static_cast<double>(y0);

    const size_t i00 = static_cast<size_t>(y0) * s + x0;
    const size_t i10 = static_cast<size_t>(y0) * s + x1;
    const size_t i01 = static_cast<size_t>(y1) * s + x0;
    const size_t i11 = static_cast<size_t>(y1) * s + x1;

    const double w00 = (1.0 - tx) * (1.0 - ty);
    const double w10 = tx * (1.0 - ty);
    const double w01 = (1.0 - tx) * ty;
    const double w11 = tx * ty;

    const double hQ =
        w00 * static_cast<double>(mip.heightQ16[i00]) +
        w10 * static_cast<double>(mip.heightQ16[i10]) +
        w01 * static_cast<double>(mip.heightQ16[i01]) +
        w11 * static_cast<double>(mip.heightQ16[i11]);
    outH = minDeltaM + (hQ * (1.0 / 65535.0)) * deltaRangeM;

    const uint8_t* m00 = &mip.masksRGBA[i00 * 4u];
    const uint8_t* m10 = &mip.masksRGBA[i10 * 4u];
    const uint8_t* m01 = &mip.masksRGBA[i01 * 4u];
    const uint8_t* m11 = &mip.masksRGBA[i11 * 4u];
    const float fw00 = static_cast<float>(w00 * (1.0 / 255.0));
    const float fw10 = static_cast<float>(w10 * (1.0 / 255.0));
    const float fw01 = static_cast<float>(w01 * (1.0 / 255.0));
    const float fw11 = static_cast<float>(w11 * (1.0 / 255.0));

    outFlow   = fw00 * m00[0] + fw10 * m10[0] + fw01 * m01[0] + fw11 * m11[0];
    outTalus  = fw00 * m00[1] + fw10 * m10[1] + fw01 * m01[1] + fw11 * m11[1];
    outWear   = fw00 * m00[2] + fw10 * m10[2] + fw01 * m01[2] + fw11 * m11[2];
    outStrata = fw00 * m00[3] + fw10 * m10[3] + fw01 * m01[3] + fw11 * m11[3];
}

// Computes a smooth C2-continuous 16-biome weight profile from macro terrain context (zero extra noise).
void computeBiomeProfile(const StampEvalContext& ctx, double outProfile[16]) {
    for (int i = 0; i < 16; ++i) {
        outProfile[i] = 0.0;
    }

    const double highland = saturate(ctx.province > ctx.mountain ? ctx.province : ctx.mountain);

    if (ctx.terrainKind == kKindDesert) {
        const double dune = smoothstep(0.24, 0.62, ctx.duneProvince) * (1.0 - smoothstep(0.22, 0.58, highland));
        const double mesa = 1.0 - dune;
        outProfile[11] = dune;                             // DesertDunes
        outProfile[12] = mesa;                             // DesertMesa
        outProfile[7]  = mesa * (0.50 + 0.50 * highland);  // RockyHighland
        return;
    }

    if (ctx.terrainKind == kKindVolcanic) {
        outProfile[13] = 1.0;                        // VolcanicBasalt
        outProfile[7]  = 0.55 + 0.45 * highland;     // RockyHighland
        return;
    }

    if (ctx.terrainKind == kKindAlpine) {
        const double coastBand = (1.0 - smoothstep(0.06, 0.34, ctx.landness)) * (1.0 - smoothstep(40.0, 220.0, ctx.baseHeightM));
        const double snow = saturate(
            smoothstep(420.0, 950.0, ctx.baseHeightM) +
            0.55 * smoothstep(0.35, 0.82, highland) +
            0.40 * smoothstep(0.55, 0.88, ctx.latitude));
        const double alpine = saturate(smoothstep(180.0, 620.0, ctx.baseHeightM) + 0.55 * highland);
        outProfile[9]  = snow;                                 // SnowPeak
        outProfile[14] = saturate(0.50 + 0.50 * snow);         // GlacialIce
        outProfile[8]  = saturate(0.45 + 0.55 * alpine);       // AlpineTundra
        outProfile[7]  = saturate(0.45 + 0.55 * highland);     // RockyHighland
        outProfile[2]  = coastBand * (0.45 + 0.55 * ctx.coastalCliff); // CoastalCliff
        outProfile[5]  = (1.0 - snow) * (1.0 - smoothstep(320.0, 750.0, ctx.baseHeightM)); // BorealForest
        return;
    }

    // Earthlike (Arden) and default living world smooth biome profile.
    const double coastBand = (1.0 - smoothstep(0.08, 0.38, ctx.landness)) * (1.0 - smoothstep(32.0, 150.0, ctx.baseHeightM));
    const double coastCliff = coastBand * smoothstep(0.22, 0.66, ctx.coastalCliff);
    const double coastBeach = coastBand * (1.0 - smoothstep(0.22, 0.66, ctx.coastalCliff));
    const double snow = saturate(
        smoothstep(520.0, 1050.0, ctx.baseHeightM) +
        0.65 * smoothstep(0.48, 0.88, highland) +
        0.45 * smoothstep(0.70, 0.92, ctx.latitude) * smoothstep(180.0, 620.0, ctx.baseHeightM));
    const double alpine = saturate(smoothstep(320.0, 780.0, ctx.baseHeightM) + 0.70 * smoothstep(0.30, 0.78, highland)) * (1.0 - 0.25 * snow);
    const double rocky = saturate(smoothstep(0.16, 0.56, highland) * 0.95 + smoothstep(240.0, 660.0, ctx.baseHeightM) * 0.55);
    const double lowland = (1.0 - smoothstep(0.14, 0.46, highland)) *
                           (1.0 - smoothstep(240.0, 560.0, ctx.baseHeightM)) *
                           (1.0 - 0.65 * coastBand);
    const double borealLat = smoothstep(0.42, 0.78, ctx.latitude);
    const double tropicalLat = 1.0 - smoothstep(0.15, 0.52, ctx.latitude);

    outProfile[1]  = coastBeach;                                             // CoastalBeach
    outProfile[2]  = coastCliff;                                             // CoastalCliff
    outProfile[3]  = lowland * (1.0 - 0.35 * ctx.roughness);                 // GrasslandValley
    outProfile[4]  = lowland * (0.45 + 0.55 * ctx.roughness) * (1.0 - 0.65 * borealLat); // TemperateForest
    outProfile[5]  = lowland * (0.20 + 0.80 * borealLat);                    // BorealForest
    outProfile[6]  = lowland * tropicalLat * 0.50;                           // SavannaSteppe
    outProfile[7]  = rocky;                                                  // RockyHighland
    outProfile[8]  = alpine;                                                 // AlpineTundra
    outProfile[9]  = snow;                                                   // SnowPeak
    outProfile[10] = lowland * 0.55;                                         // FreshwaterShore
}

// Smooth stamp biome affinity in [0.42, 1.0]: strongly prefers biome-matching stamps in overlaps
// without starving coverage weight on single-stamp regions.
double stampBiomeAffinity(const StampAsset& stamp, const double profile[16]) {
    double match = 0.0;
    double best = 0.0;
    for (int i = 0; i < 16; ++i) {
        const double bw = static_cast<double>(stamp.biomeWeights[i]);
        if (bw > 0.0 && profile[i] > 0.0) {
            const double prod = bw * profile[i];
            match += prod;
            if (prod > best) {
                best = prod;
            }
        }
    }
    const double score = saturate(best * 0.72 + match * 0.42);
    return 0.42 + 0.58 * score;
}

struct StampCandidate {
    uint32_t stampIndex = 0;
    Vec3d centre;
    double radiusM = 1.0;
    Vec3d t1, t2;
    double flipU = 1.0;
    double wRad = 0.0;
};

struct StampCells {
    uint64_t serial = 0, salt = 0;
    const void* pool = nullptr;
    double x = 0.0, y = 0.0, z = 0.0, radiusM = 0.0, spacingM = 0.0;
    int count = 0;
    StampCandidate places[27];
};
// (On the heap, with only a pointer in each thread: what a thread keeps in itself comes off its stack, and the engine starts threads
// with 128 KB of it. The tables once made that block larger, no such thread could begin, and the game ended before its first line.)
StampCells* stampCellsKept() {
    static thread_local std::unique_ptr<StampCells[]> kept;
    if (!kept) { kept.reset(new StampCells[16]); }
    return kept.get();
}
std::atomic<uint64_t> stampSerials{0};

} // namespace

void setLidarStampsEnabled(bool enabled) {
    GLidarStampsEnabled.store(enabled, std::memory_order_relaxed);
}

bool isLidarStampsEnabled() {
    return GLidarStampsEnabled.load(std::memory_order_relaxed);
}

bool StampAsset::buildMipPyramid() {
    if (mips.empty()) {
        return false;
    }
    uint32_t curSize = mips[0].size;
    if (curSize < 4u || (curSize & (curSize - 1u)) != 0u) {
        return false;
    }
    mips.resize(1);
    while (curSize > 4u) {
        const StampMipLevel& prev = mips.back();
        const uint32_t nextSize = curSize >> 1;
        StampMipLevel next;
        next.size = nextSize;
        next.heightQ16.resize(static_cast<size_t>(nextSize) * nextSize);
        next.masksRGBA.resize(static_cast<size_t>(nextSize) * nextSize * 4u);

        for (uint32_t y = 0; y < nextSize; ++y) {
            const uint32_t sy0 = y * 2u;
            const uint32_t sy1 = sy0 + 1u;
            for (uint32_t x = 0; x < nextSize; ++x) {
                const uint32_t sx0 = x * 2u;
                const uint32_t sx1 = sx0 + 1u;
                const size_t i00 = static_cast<size_t>(sy0) * curSize + sx0;
                const size_t i10 = static_cast<size_t>(sy0) * curSize + sx1;
                const size_t i01 = static_cast<size_t>(sy1) * curSize + sx0;
                const size_t i11 = static_cast<size_t>(sy1) * curSize + sx1;

                const uint32_t hSum =
                    static_cast<uint32_t>(prev.heightQ16[i00]) +
                    static_cast<uint32_t>(prev.heightQ16[i10]) +
                    static_cast<uint32_t>(prev.heightQ16[i01]) +
                    static_cast<uint32_t>(prev.heightQ16[i11]);
                const size_t dst = static_cast<size_t>(y) * nextSize + x;
                next.heightQ16[dst] = static_cast<uint16_t>((hSum + 2u) >> 2);

                const uint8_t* m00 = &prev.masksRGBA[i00 * 4u];
                const uint8_t* m10 = &prev.masksRGBA[i10 * 4u];
                const uint8_t* m01 = &prev.masksRGBA[i01 * 4u];
                const uint8_t* m11 = &prev.masksRGBA[i11 * 4u];
                uint8_t* dstM = &next.masksRGBA[dst * 4u];
                for (int ch = 0; ch < 4; ++ch) {
                    const uint32_t mSum =
                        static_cast<uint32_t>(m00[ch]) +
                        static_cast<uint32_t>(m10[ch]) +
                        static_cast<uint32_t>(m01[ch]) +
                        static_cast<uint32_t>(m11[ch]);
                    dstM[ch] = static_cast<uint8_t>((mSum + 2u) >> 2);
                }
            }
        }
        mips.push_back(std::move(next));
        curSize = nextSize;
    }
    return true;
}

size_t StampAsset::memoryBytes() const {
    size_t total = 0;
    for (const StampMipLevel& mip : mips) {
        total += mip.heightQ16.size() * sizeof(uint16_t);
        total += mip.masksRGBA.size() * sizeof(uint8_t);
    }
    return total;
}

StampSample StampAsset::sampleTrilinear(double u, double v, double stampDiameterM, double minWavelengthM) const {
    StampSample out;
    if (mips.empty() || width == 0u) {
        return out;
    }
    const double minD = static_cast<double>(minDeltaM);
    const double rangeD = static_cast<double>(maxDeltaM) - minD;

    double mipFloat = 0.0;
    if (minWavelengthM > 0.0 && stampDiameterM > 0.0) {
        const double texelSpanM = stampDiameterM / static_cast<double>(width);
        const double ratio = (minWavelengthM * 0.5) / (texelSpanM > 1.0e-3 ? texelSpanM : 1.0e-3);
        if (ratio > 1.0) {
            mipFloat = std::log2(ratio);
        }
    }
    const double maxMip = static_cast<double>(mips.size() - 1u);
    mipFloat = clampd(mipFloat, 0.0, maxMip);
    const size_t mip0 = static_cast<size_t>(mipFloat);
    const size_t mip1 = mip0 + 1u < mips.size() ? mip0 + 1u : mip0;
    const double frac = mipFloat - static_cast<double>(mip0);

    double h0 = 0.0;
    float f0 = 0.0f, t0 = 0.0f, w0 = 0.0f, s0 = 0.0f;
    sampleMipBilinear(mips[mip0], u, v, minD, rangeD, h0, f0, t0, w0, s0);

    if (mip1 == mip0 || frac < 1.0e-4) {
        out.deltaHeightM = h0;
        out.flowMask = f0;
        out.talusMask = t0;
        out.wearMask = w0;
        out.strataMask = s0;
        out.weight = 1.0f;
        return out;
    }

    double h1 = 0.0;
    float f1 = 0.0f, t1 = 0.0f, w1 = 0.0f, s1 = 0.0f;
    sampleMipBilinear(mips[mip1], u, v, minD, rangeD, h1, f1, t1, w1, s1);

    const float ff = static_cast<float>(frac);
    out.deltaHeightM = h0 + (h1 - h0) * frac;
    out.flowMask = f0 + (f1 - f0) * ff;
    out.talusMask = t0 + (t1 - t0) * ff;
    out.wearMask = w0 + (w1 - w0) * ff;
    out.strataMask = s0 + (s1 - s0) * ff;
    out.weight = 1.0f;
    return out;
}

bool StampBank::loadStampFile(const std::string& pstampPath, const std::string& overrideId) {
    std::vector<uint8_t> raw;
    if (!readFileBytes(pstampPath, raw) || raw.size() < sizeof(StampFileHeader)) {
        return false;
    }

    StampFileHeader hdr{};
    std::memcpy(&hdr, raw.data(), sizeof(StampFileHeader));
    if (std::memcmp(hdr.magic, "PSTAMP01", 8) != 0) {
        return false;
    }
    if (hdr.width < 4u || hdr.width != hdr.height || (hdr.width & (hdr.width - 1u)) != 0u) {
        return false;
    }
    if (!std::isfinite(hdr.physicalSpanM) || hdr.physicalSpanM <= 0.0f ||
        !std::isfinite(hdr.minDeltaM) || !std::isfinite(hdr.maxDeltaM) || hdr.maxDeltaM < hdr.minDeltaM) {
        return false;
    }
    const size_t texels = static_cast<size_t>(hdr.width) * hdr.height;
    const size_t expectedBytes = sizeof(StampFileHeader) + texels * sizeof(uint16_t) + texels * 4u;
    if (raw.size() < expectedBytes) {
        return false;
    }

    StampAsset asset;
    asset.id = overrideId.empty() ? stemOf(pstampPath) : overrideId;
    asset.width = hdr.width;
    asset.height = hdr.height;
    asset.physicalSpanM = hdr.physicalSpanM;
    asset.minDeltaM = hdr.minDeltaM;
    asset.maxDeltaM = hdr.maxDeltaM;
    asset.biomeMask = hdr.biomeMask;
    asset.flags = hdr.flags;

    // Default biome weights from header bitmask (overridden by manifest biome_weights if present).
    for (int i = 0; i < 16; ++i) {
        asset.biomeWeights[i] = ((hdr.biomeMask & (1u << static_cast<uint32_t>(i))) != 0u) ? 0.85f : 0.0f;
    }
    // Auto-detect calm lowland stamps from id or gentle lowland relief bounds.
    const bool idCalm = asset.id.find("_calm_") != std::string::npos;
    const float reliefM = hdr.maxDeltaM - hdr.minDeltaM;
    constexpr uint32_t kLowlandMask = (1u << 1) | (1u << 3) | (1u << 4) | (1u << 5) | (1u << 6) | (1u << 10);
    if (idCalm || (reliefM < 85.0f && (hdr.biomeMask & ~kLowlandMask) == 0u && hdr.biomeMask != 0u)) {
        asset.reliefClass = EStampReliefClass::CalmLowland;
    } else {
        asset.reliefClass = EStampReliefClass::DramaticHighland;
    }

    StampMipLevel base;
    base.size = hdr.width;
    base.heightQ16.resize(texels);
    base.masksRGBA.resize(texels * 4u);
    const uint8_t* hSrc = raw.data() + sizeof(StampFileHeader);
    const uint8_t* mSrc = hSrc + texels * sizeof(uint16_t);
    std::memcpy(base.heightQ16.data(), hSrc, texels * sizeof(uint16_t));
    std::memcpy(base.masksRGBA.data(), mSrc, texels * 4u);

    asset.mips.push_back(std::move(base));
    if (!asset.buildMipPyramid()) {
        return false;
    }

    Stamps.push_back(std::move(asset));
    Serial = ++stampSerials;
    return true;
}

bool StampBank::loadManifest(const std::string& manifestJsonPath) {
    Stamps.clear();
    DramaticPool.clear();
    CalmPool.clear();
    DunePool.clear();
    MesaPool.clear();
    MaxPosDeltaM = 0.0;
    MaxNegDeltaM = 0.0;

    std::vector<uint8_t> bytes;
    if (!readFileBytes(manifestJsonPath, bytes) || bytes.empty()) {
        return false;
    }
    JsonNode root;
    JsonParser parser(reinterpret_cast<const char*>(bytes.data()), bytes.size());
    if (!parser.parse(root)) {
        return false;
    }
    const JsonNode* stampsArr = root.find("stamps");
    if (!stampsArr || stampsArr->kind != JsonNode::Kind::Array || stampsArr->arrVal.empty()) {
        return false;
    }

    const std::string baseDir = parentDirOf(manifestJsonPath);
    for (const JsonNode& entry : stampsArr->arrVal) {
        if (entry.kind != JsonNode::Kind::Object) {
            continue;
        }
        const JsonNode* fileNode = entry.find("file");
        if (!fileNode || fileNode->kind != JsonNode::Kind::String || fileNode->strVal.empty()) {
            continue;
        }
        const JsonNode* idNode = entry.find("id");
        const std::string idStr = (idNode && idNode->kind == JsonNode::Kind::String) ? idNode->strVal : std::string();
        if (!loadStampFile(baseDir + fileNode->strVal, idStr)) {
            continue;
        }

        StampAsset& asset = Stamps.back();
        const JsonNode* placement = entry.find("arden_placement");
        if (!placement) {
            placement = entry.find("placement");
        }

        // Relief class (top-level or inside placement).
        const JsonNode* rcNode = entry.find("relief_class");
        if (!rcNode && placement) {
            rcNode = placement->find("relief_class");
        }
        if (rcNode && rcNode->kind == JsonNode::Kind::String) {
            if (rcNode->strVal == "calm_lowland") {
                asset.reliefClass = EStampReliefClass::CalmLowland;
            } else if (rcNode->strVal == "dramatic_highland") {
                asset.reliefClass = EStampReliefClass::DramaticHighland;
            }
        }

        if (placement && placement->kind == JsonNode::Kind::Object) {
            if (const JsonNode* bw = placement->find("biome_weights"); bw && bw->kind == JsonNode::Kind::Object && !bw->objVal.empty()) {
                for (int i = 0; i < 16; ++i) {
                    asset.biomeWeights[i] = 0.0f;
                }
                for (const auto& kv : bw->objVal) {
                    const int idx = biomeIndexFromName(kv.first);
                    if (idx >= 0 && idx < 16 && kv.second.kind == JsonNode::Kind::Number) {
                        asset.biomeWeights[idx] = clampf(static_cast<float>(kv.second.numVal), 0.0f, 1.0f);
                    }
                }
            }
            if (const JsonNode* sr = placement->find("recommended_scale_range");
                sr && sr->kind == JsonNode::Kind::Array && sr->arrVal.size() >= 2 &&
                sr->arrVal[0].kind == JsonNode::Kind::Number && sr->arrVal[1].kind == JsonNode::Kind::Number) {
                const float lo = clampf(static_cast<float>(sr->arrVal[0].numVal), 0.35f, 2.5f);
                const float hi = clampf(static_cast<float>(sr->arrVal[1].numVal), lo, 2.5f);
                asset.minScale = lo;
                asset.maxScale = hi;
            }
            if (const JsonNode* hg = placement->find("recommended_height_gain");
                hg && hg->kind == JsonNode::Kind::Number) {
                asset.heightGain = clampf(static_cast<float>(hg->numVal), 0.1f, 2.5f);
            }
        }
    }

    rebuildPools();
    return !Stamps.empty();
}

void StampBank::rebuildPools() {
    Serial = ++stampSerials;
    DramaticPool.clear();
    AlpinePeakPool.clear();
    CoastCliffPool.clear();
    FoothillPool.clear();
    CalmPool.clear();
    DunePool.clear();
    MesaPool.clear();
    MaxPosDeltaM = 0.0;
    MaxNegDeltaM = 0.0;

    for (size_t i = 0; i < Stamps.size(); ++i) {
        const StampAsset& s = Stamps[i];
        const uint32_t idx = static_cast<uint32_t>(i);
        const double gain = static_cast<double>(s.heightGain);
        if (static_cast<double>(s.maxDeltaM) * gain > MaxPosDeltaM) {
            MaxPosDeltaM = static_cast<double>(s.maxDeltaM) * gain;
        }
        if (static_cast<double>(s.minDeltaM) * gain < MaxNegDeltaM) {
            MaxNegDeltaM = static_cast<double>(s.minDeltaM) * gain;
        }

        if (s.reliefClass == EStampReliefClass::CalmLowland) {
            CalmPool.push_back(idx);
        } else {
            DramaticPool.push_back(idx);
            const bool isAlpinePeak = (s.biomeWeights[9] >= 0.50f) || (s.biomeWeights[8] >= 0.50f);
            const bool isCoastCliff = (s.biomeWeights[2] >= 0.50f);
            if (isAlpinePeak) {
                AlpinePeakPool.push_back(idx);
            }
            if (isCoastCliff) {
                CoastCliffPool.push_back(idx);
            }
            if (!isAlpinePeak && !isCoastCliff) {
                FoothillPool.push_back(idx);
            }
        }

        const bool isDune = (s.biomeWeights[11] > 0.3f) || ((s.biomeMask & (1u << 11)) != 0u);
        const bool isMesa = (s.biomeWeights[12] > 0.3f) || (s.biomeWeights[7] > 0.3f) ||
                            ((s.biomeMask & ((1u << 12) | (1u << 7))) != 0u);
        if (isDune && !isMesa) {
            DunePool.push_back(idx);
        }
        if (isMesa) {
            MesaPool.push_back(idx);
        }
    }
    if (FoothillPool.empty()) {
        FoothillPool = DramaticPool;
    }
    // Ensure desert dune pool falls back cleanly if a manifest only marks mixed dune/mesa stamps.
    if (DunePool.empty()) {
        for (size_t i = 0; i < Stamps.size(); ++i) {
            if ((Stamps[i].biomeMask & (1u << 11)) != 0u || Stamps[i].biomeWeights[11] > 0.2f) {
                DunePool.push_back(static_cast<uint32_t>(i));
            }
        }
    }
}

size_t StampBank::memoryBytes() const {
    size_t total = 0;
    for (const StampAsset& s : Stamps) {
        total += s.memoryBytes();
    }
    return total;
}

StampSample StampBank::evaluateAt(
    const Vec3d& unitDir,
    double planetRadiusM,
    uint32_t seed,
    double minWavelengthM,
    const StampEvalContext& ctx,
    const StampPlacementParams& placement, double broadWavelengthM, double* broadHeightM) const {
    StampSample out;
    if (broadHeightM) { *broadHeightM = 0.0; }
    if (Stamps.empty() || placement.strength <= 0.0 || planetRadiusM <= 0.0 || placement.cellSpacingM <= 1.0) {
        return out;
    }

    // Smoothly fade to zero over open ocean on worlds with sea level.
    double landGate = 1.0;
    if (ctx.hasOcean) {
        if (ctx.landness <= 0.0 && ctx.baseHeightM < -12.0) {
            return out;
        }
        const double shoreLift = smoothstep(-2.0, 12.0, ctx.baseHeightM);
        landGate = saturate(smoothstep(0.0, 0.14, ctx.landness) * 0.70 + shoreLift * 0.30);
        if (landGate <= 1.0e-4) {
            return out;
        }
    }

    double profile[16];
    computeBiomeProfile(ctx, profile);

    // Choose smooth biome-routed pool shares depending on planet archetype and available pools.
    struct PoolDispatch {
        const std::vector<uint32_t>* pool = nullptr;
        double share = 0.0;
        double gain = 1.0;
        uint64_t salt = 0u;
    };
    PoolDispatch dispatches[4];
    int dispatchCount = 0;

    const double highland = saturate(ctx.province > ctx.mountain ? ctx.province : ctx.mountain);
    // Per-archetype soft vertical relief ceiling per individual stamp so extreme real-Lidar peaks
    // (Matterhorn +1334 m, Half Dome +952 m, Denali +1280 m) preserve true 1:1 alpine stature.
    double maxStampReliefM = 950.0;

    if (ctx.terrainKind == kKindDesert && !DunePool.empty() && !MesaPool.empty()) {
        const double duneShare = smoothstep(0.24, 0.62, ctx.duneProvince) * (1.0 - smoothstep(0.22, 0.58, highland));
        // Full Monument Valley / Grand Canyon / Zion / Canyonlands vertical sandstone relief.
        dispatches[dispatchCount++] = PoolDispatch{&MesaPool, 1.0 - duneShare, placement.dramaticGain * 1.12, 0x51A7BEEFull};
        // Real Great Sand Dunes & Barchan Erg relief (preserves natural ~26..33 deg angle of repose).
        dispatches[dispatchCount++] = PoolDispatch{&DunePool, duneShare, placement.calmGain * 1.08, 0xC41A1077ull};
        maxStampReliefM = 680.0;
    } else if (!CalmPool.empty() && !DramaticPool.empty()) {
        // Arden-style 4-way geomorphological routing:
        //   - High alpine ranges  -> AlpinePeakPool ONLY (Matterhorn, Mt. Shuksan, Yosemite Half Dome!)
        //   - Exposed sea cliffs  -> CoastCliffPool ONLY (Big Sur, Acadia!)
        //   - Uplands & foothills -> FoothillPool (Olympic ridges, Columbia Gorge, Glacier River)
        //   - Open valleys/towns  -> CalmPool ONLY (Palouse, Floodplain, Beach Dunes, Kettle Woodland)
        const double coastCliff = (1.0 - smoothstep(0.08, 0.35, ctx.landness)) * smoothstep(0.22, 0.62, ctx.coastalCliff);
        const double dramaticTotal = saturate(
            smoothstep(0.10, 0.42, highland) +
            0.92 * coastCliff +
            0.65 * smoothstep(220.0, 520.0, ctx.baseHeightM));
        const double alpineShare = (!AlpinePeakPool.empty())
            ? saturate(smoothstep(0.30, 0.64, highland) + 0.85 * smoothstep(460.0, 920.0, ctx.baseHeightM)) * (1.0 - coastCliff) * dramaticTotal
            : 0.0;
        const double coastShare = (!CoastCliffPool.empty())
            ? coastCliff * dramaticTotal
            : 0.0;
        const double foothillShare = saturate(dramaticTotal - alpineShare - coastShare);
        const double calmShare = saturate(1.0 - dramaticTotal);

        if (alpineShare > 0.002) {
            dispatches[dispatchCount++] = PoolDispatch{
                &AlpinePeakPool, alpineShare, placement.dramaticGain * (0.96 + 0.28 * alpineShare), 0xA1B2C3D5ull};
        }
        if (coastShare > 0.002) {
            dispatches[dispatchCount++] = PoolDispatch{
                &CoastCliffPool, coastShare, placement.dramaticGain * 1.15, 0xC0A57C1Full};
        }
        if (foothillShare > 0.002) {
            dispatches[dispatchCount++] = PoolDispatch{
                &FoothillPool, foothillShare, placement.dramaticGain * (0.76 + 0.28 * dramaticTotal), 0x51A7BEEFull};
        }
        if (calmShare > 0.002) {
            dispatches[dispatchCount++] = PoolDispatch{
                &CalmPool, calmShare, placement.calmGain, 0xC41A1077ull};
        }
        maxStampReliefM = 1380.0;
    } else if (!DramaticPool.empty()) {
        double gainA = placement.dramaticGain;
        if (ctx.terrainKind == kKindAlpine) {
            // Vesper: full Denali / Jungfrau / Grand Teton / Rainier / Kenai Fjords glacial relief.
            const double alpineScale = 0.80 + 0.35 * smoothstep(0.10, 0.62, highland);
            gainA = placement.dramaticGain * alpineScale;
            maxStampReliefM = 1320.0;
        } else if (ctx.terrainKind == kKindVolcanic) {
            // Cinder: full St. Helens / Crater Lake / Steens Scarp / Shasta caldera & rift relief.
            const double volcScale = 0.90 + 0.30 * smoothstep(0.10, 0.62, highland);
            gainA = placement.dramaticGain * volcScale;
            maxStampReliefM = 780.0;
        } else if (ctx.terrainKind == kKindEarthlike) {
            gainA = placement.dramaticGain * (0.68 + 0.48 * smoothstep(0.12, 0.58, highland));
            maxStampReliefM = 1380.0;
        }
        dispatches[dispatchCount++] = PoolDispatch{&DramaticPool, 1.0, gainA, 0x51A7BEEFull};
    } else if (!CalmPool.empty()) {
        dispatches[dispatchCount++] = PoolDispatch{&CalmPool, 1.0, placement.calmGain, 0xC41A1077ull};
    }

    const double cellSpacingM = placement.cellSpacingM;
    const double invSpacing = planetRadiusM / cellSpacingM;
    const double invRadius = 1.0 / planetRadiusM;
    // Sphere-shell early reject bounds for cell centre (cx+0.5, cy+0.5, cz+0.5):
    // any corner of cell [cx,cx+1]^3 is within sqrt(3)/2 < 0.87 of the cell centre, so any cell
    // intersecting the sphere of radius invSpacing satisfies |len(c+0.5) - invSpacing| <= 0.90.
    const double shellMin = invSpacing > 0.95 ? (invSpacing - 0.95) : 0.0;
    const double shellMax = invSpacing + 0.95;
    const double shellMinSq = shellMin * shellMin;
    const double shellMaxSq = shellMax * shellMax;
    // Strict no-seam radius cap for 3x3x3 lattice walk with jitter in [0.20, 0.80]:
    // minimum distance from any point in cell 0 to any center in cell +/-2 is 1.20 * cellSpacingM,
    // so clamping stamp radius to [0.86, 1.15] * cellSpacingM guarantees 100% continuous seamless
    // Real-Lidar coverage across land with zero dead gaps and zero cell-border seams!
    const double minCovRadiusM = 0.86 * cellSpacingM;
    const double maxSafeRadiusM = 1.15 * cellSpacingM;

    const Vec3d at = unitDir * invSpacing;
    const double fx = std::floor(at.x);
    const double fy = std::floor(at.y);
    const double fz = std::floor(at.z);
    const uint64_t seedMix = (static_cast<uint64_t>(seed) << 23) ^ static_cast<uint64_t>(placement.seedOffset);

    double sumW = 0.0;
    double sumH = 0.0, sumBroad = 0.0;
    double sumFlow = 0.0, sumFlowSq = 0.0;
    double sumTalus = 0.0, sumTalusSq = 0.0;
    double sumWear = 0.0, sumWearSq = 0.0;
    double sumStrata = 0.0, sumStrataSq = 0.0;

    auto evalPool = [&](const std::vector<uint32_t>* pool, double poolShare, double poolGain, uint64_t poolSalt) {
        if (!pool || pool->empty() || poolShare <= 0.002) {
            return;
        }
        const size_t poolSize = pool->size();

        // Keep the nearest/strongest 4 overlapping stamp cells plus the 5th radial weight as a
        // continuous rank-swap cutoff so <= 4 trilinear fetches ever execute with zero pop seams.
        StampCandidate top4[4];
        int topCount = 0;
        double wCut5 = 0.0;

        // Which stamps stand in the 27 cells around is the same for thousands of neighbouring points, so each thread keeps the last few.
        StampCells& near = stampCellsKept()[(static_cast<uint64_t>(static_cast<int64_t>(fx) * 73856093 ^ static_cast<int64_t>(fy) * 19349663 ^ static_cast<int64_t>(fz) * 83492791) ^ (poolSalt >> 5)) % 16u];
        if (near.serial != Serial || near.pool != pool || near.x != fx || near.y != fy || near.z != fz || near.salt != seedMix + poolSalt
            || near.radiusM != planetRadiusM || near.spacingM != cellSpacingM) {
            near.serial = Serial; near.pool = pool; near.x = fx; near.y = fy; near.z = fz; near.salt = seedMix + poolSalt;
            near.radiusM = planetRadiusM; near.spacingM = cellSpacingM; near.count = 0;
            for (int dz = -1; dz <= 1; ++dz) {
                for (int dy = -1; dy <= 1; ++dy) {
                    for (int dx = -1; dx <= 1; ++dx) {
                        const double cx = fx + static_cast<double>(dx);
                        const double cy = fy + static_cast<double>(dy);
                        const double cz = fz + static_cast<double>(dz);

                        // Fast sphere-shell early reject (~65% of the 27 cells miss the sphere shell entirely).
                        const double mx = cx + 0.5;
                        const double my = cy + 0.5;
                        const double mz = cz + 0.5;
                        const double mSq = mx * mx + my * my + mz * mz;
                        if (mSq < shellMinSq || mSq > shellMaxSq) {
                            continue;
                        }

                        uint64_t h = mix64(
                            static_cast<uint64_t>(static_cast<int64_t>(cx)) * 0x9E3779B97F4A7C15ull +
                            mix64(static_cast<uint64_t>(static_cast<int64_t>(cy)) * 0xC2B2AE3D27D4EB4Full +
                                  mix64(static_cast<uint64_t>(static_cast<int64_t>(cz)) + seedMix + poolSalt)));

                        const double ox = 0.20 + 0.60 * hashToUnit(h);
                        h = mix64(h);
                        const double oy = 0.20 + 0.60 * hashToUnit(h);
                        h = mix64(h);
                        const double oz = 0.20 + 0.60 * hashToUnit(h);

                        const Vec3d raw{cx + ox, cy + oy, cz + oz};
                        const double rawLen = length(raw);
                        if (rawLen < 1.0e-9) {
                            continue;
                        }
                        const Vec3d centre = raw * (1.0 / rawLen);
                        const Vec3d proj = centre * invSpacing;
                        // Seam-free deduplication guard (identical to craterField / calderaField).
                        if (std::floor(proj.x) != cx || std::floor(proj.y) != cy || std::floor(proj.z) != cz) {
                            continue;
                        }

                        h = mix64(h);
                        const uint32_t stampIdx = (*pool)[static_cast<size_t>(h % poolSize)];
                        const StampAsset& asset = Stamps[stampIdx];

                        h = mix64(h);
                        const double scale =
                            static_cast<double>(asset.minScale) +
                            static_cast<double>(asset.maxScale - asset.minScale) * hashToUnit(h);
                        double radiusM = 0.5 * static_cast<double>(asset.physicalSpanM) * scale;
                        radiusM = clampd(radiusM, minCovRadiusM, maxSafeRadiusM);

                        h = mix64(h);
                        const double angleRad = kTwoPi * hashToUnit(h);
                        h = mix64(h);
                        const double flipU = (h & 1ull) != 0ull ? -1.0 : 1.0;

                        // Fixed cell-local tangent frame around the centre (constant across the whole stamp -> zero polar seams).
                        const Vec3d refAxis = std::fabs(centre.z) < 0.95 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
                        const Vec3d baseT1 = normalized(cross(refAxis, centre));
                        const Vec3d baseT2 = cross(centre, baseT1);
                        const double cosA = std::cos(angleRad);
                        const double sinA = std::sin(angleRad);
                        near.places[near.count++] = StampCandidate{stampIdx, centre, radiusM, baseT1 * cosA + baseT2 * sinA, baseT2 * cosA - baseT1 * sinA, flipU, 0.0};
                    }
                }
            }
        }
        for (int which = 0; which < near.count; ++which) {
            StampCandidate place = near.places[which];
            const Vec3d diffDir = unitDir - place.centre;
            const double maxChordUnit = 0.98 * place.radiusM * invRadius;
            const double chordUnitSq = dot(diffDir, diffDir);
            if (chordUnitSq >= maxChordUnit * maxChordUnit) {
                continue;
            }
            const double chordM = std::sqrt(chordUnitSq) * planetRadiusM;

            const double rNorm = chordM / place.radiusM;
            const double wRad = rNorm <= 0.68 ? 1.0 : (1.0 - quintic((rNorm - 0.68) / 0.30));
            if (wRad <= 1.0e-5) {
                continue;
            }
            place.wRad = wRad;

            if (topCount < 4) {
                top4[topCount++] = place;
            } else {
                int minIdx = 0;
                for (int k = 1; k < 4; ++k) {
                    if (top4[k].wRad < top4[minIdx].wRad) {
                        minIdx = k;
                    }
                }
                if (wRad > top4[minIdx].wRad) {
                    if (top4[minIdx].wRad > wCut5) {
                        wCut5 = top4[minIdx].wRad;
                    }
                    top4[minIdx] = place;
                } else if (wRad > wCut5) {
                    wCut5 = wRad;
                }
            }
        }

        for (int k = 0; k < topCount; ++k) {
            const StampCandidate& c = top4[k];
            const double wSmooth = c.wRad - wCut5;
            if (wSmooth <= 1.0e-5) {
                continue;
            }
            const StampAsset& asset = Stamps[c.stampIndex];

            const Vec3d offsetM = (unitDir - c.centre) * planetRadiusM;
            const double localX = dot(offsetM, c.t1) * c.flipU;
            const double localY = dot(offsetM, c.t2);
            const double invDiam = 0.5 / c.radiusM;
            const double u = 0.5 + localX * invDiam;
            const double v = 0.5 + localY * invDiam;
            if (u <= 0.0 || u >= 1.0 || v <= 0.0 || v >= 1.0) {
                continue;
            }

            const StampSample smp = asset.sampleTrilinear(u, v, c.radiusM * 2.0, minWavelengthM);
            const double affinity = stampBiomeAffinity(asset, profile);
            // Squared radial prominence (wSmooth^2) is C1-smooth even at the rank-4/5 boundary
            // while giving primary peak cells ~95% dominance so adjacent overlaps never blunt
            // razor alpine horns or sheer Yosemite granite walls!
            const double w = (wSmooth * wSmooth) * affinity * poolShare;
            double gain = poolGain * static_cast<double>(asset.heightGain);
            // Cap individual stamp peak amplitude smoothly so 1.3 km horns never exceed natural alpine proportions.
            const double peakAbsM = std::max(std::fabs(static_cast<double>(asset.maxDeltaM)),
                                             std::fabs(static_cast<double>(asset.minDeltaM)));
            if (asset.reliefClass != EStampReliefClass::CalmLowland && peakAbsM * gain > maxStampReliefM) {
                gain = maxStampReliefM / peakAbsM;
            }

            const double fm = static_cast<double>(smp.flowMask);
            const double tm = static_cast<double>(smp.talusMask);
            const double wm = static_cast<double>(smp.wearMask);
            const double sm = static_cast<double>(smp.strataMask);

            sumW += w;
            sumH += w * smp.deltaHeightM * gain;
            if (broadHeightM) { sumBroad += w * asset.sampleTrilinear(u, v, c.radiusM * 2.0, broadWavelengthM).deltaHeightM * gain; }
            sumFlow += w * fm;     sumFlowSq += w * fm * fm;
            sumTalus += w * tm;    sumTalusSq += w * tm * tm;
            sumWear += w * wm;     sumWearSq += w * wm * wm;
            sumStrata += w * sm;   sumStrataSq += w * sm * sm;
        }
    };

    for (int d = 0; d < dispatchCount; ++d) {
        evalPool(dispatches[d].pool, dispatches[d].share, dispatches[d].gain, dispatches[d].salt);
    }

    if (sumW <= 1.0e-5) {
        return out;
    }

    // C-infinity smooth soft-max denominator prevents double-stacking peaks in overlap zones
    // while delivering near-100% full Real-Lidar relief even on single-stamp regions (floor 0.36).
    constexpr double kWeightFloor = 0.36;
    const double diff = sumW - kWeightFloor;
    const double denom = 0.5 * (kWeightFloor + sumW + std::sqrt(diff * diff + 0.04));


    const auto relief = [&](double sum) {
        double deltaH = (sum / denom) * placement.strength * landGate;
        // On worlds with oceans, prevent strong negative stamp relief from punching dry inland
        // coastal terrain deep below sea level.
        if (ctx.hasOcean && ctx.baseHeightM > 1.5 && deltaH < 0.0) {
            const double floorNeg = -0.82 * (ctx.baseHeightM - 1.5);
            if (deltaH < floorNeg) {
                const double over = floorNeg - deltaH;
                deltaH = floorNeg - over / (1.0 + over * 0.25);
            }
        }
        return deltaH;
    };
    if (broadHeightM) { *broadHeightM = relief(sumBroad); }

    // Contrast-preserving C-infinity smooth mask aggregation (50% linear mean + 50% weighted RMS):
    // keeps main Lidar drainage channels, talus fans, worn ridges & strata crisp across overlaps
    // without letting faint neighbor micro-lines crisscross across valleys.
    const double invDenom = 1.0 / denom;
    auto combineMask = [invDenom, landGate](double sumLin, double sumSq, double boost) -> float {
        if (sumLin <= 1.0e-7) {
            return 0.0f;
        }
        const double avg = sumLin * invDenom;
        const double rms = std::sqrt(sumSq * invDenom + 1.0e-8) - 1.0e-4;
        const double blended = 0.50 * avg + 0.50 * (rms > 0.0 ? rms : 0.0);
        const double scaled = blended * boost * landGate;
        // Soft shoulder saturation into [0, 1] keeps crisp peak separation without flat clipping.
        const double soft = scaled / (1.0 + 0.20 * scaled);
        return clampf(static_cast<float>(soft), 0.0f, 1.0f);
    };

    out.deltaHeightM = relief(sumH);
    out.flowMask   = combineMask(sumFlow,   sumFlowSq,   1.42);
    out.talusMask  = combineMask(sumTalus,  sumTalusSq,  1.32);
    out.wearMask   = combineMask(sumWear,   sumWearSq,   1.45);
    out.strataMask = combineMask(sumStrata, sumStrataSq, 1.38);
    out.weight     = clampf(static_cast<float>((sumW / denom) * landGate), 0.0f, 1.0f);
    return out;
}

} // namespace planet
