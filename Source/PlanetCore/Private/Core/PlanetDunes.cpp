#include "PlanetDunes.h"

#include "PlanetNoise.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <map>
#include <mutex>

namespace planet {

namespace {
// Half as fine. The mean of two by two leaves the edge of a crest in steps of a cell where it runs aslant: a row of teeth on every distant dune.
// So each new point is the mean of four by four with the weights 1 3 3 1, and heightAt reads all of them along a smooth curve.
void halved(const std::vector<uint16_t>& from, std::vector<uint16_t>& half, int n) {
    const int wide = 2 * n, mask = wide - 1;
    constexpr uint32_t part[4] = {1u, 3u, 3u, 1u};
    std::vector<uint32_t> rows(static_cast<size_t>(n) * wide); // (halved across, not yet along)
    for (int j = 0; j < wide; ++j) {
        for (int i = 0; i < n; ++i) {
            uint32_t sum = 0u;
            for (int a = 0; a < 4; ++a) { sum += part[a] * from[static_cast<size_t>(j) * wide + static_cast<size_t>((2 * i + a - 1) & mask)]; }
            rows[static_cast<size_t>(j) * n + i] = sum;
        }
    }
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < n; ++i) {
            uint32_t sum = 32u;
            for (int a = 0; a < 4; ++a) { sum += part[a] * rows[static_cast<size_t>((2 * j + a - 1) & mask) * n + i]; }
            half[static_cast<size_t>(j) * n + i] = static_cast<uint16_t>(sum / 64u);
        }
    }
}
} // namespace

std::shared_ptr<const DuneTiles> DuneTiles::load(const std::string& path) {
    static std::mutex lock;
    static std::map<std::string, std::shared_ptr<const DuneTiles>> known;
    const std::lock_guard<std::mutex> hold(lock);
    if (const auto it = known.find(path); it != known.end()) { return it->second; }
    std::FILE* file = std::fopen(path.c_str(), "rb");
    if (!file) { return nullptr; } // (asked again next time)
    char magic[8] = {};
    uint32_t kinds = 0, size = 0;
    float cell = 0.0f, tops[kKinds] = {};
    bool ok = std::fread(magic, 8, 1, file) == 1 && (std::memcmp(magic, "PDUNES01", 8) == 0 || std::memcmp(magic, "PDUNES02", 8) == 0) && std::fread(&kinds, 4, 1, file) == 1 && kinds == kKinds
              && std::fread(&size, 4, 1, file) == 1 && size >= 64 && size <= 8192 && (size & (size - 1)) == 0 && std::fread(&cell, 4, 1, file) == 1 && cell > 0.0f
              && std::fread(tops, sizeof tops, 1, file) == 1;
    auto made = std::make_shared<DuneTiles>();
    if (ok) {
        made->Clean = magic[7] == '2';
        made->Size = static_cast<int>(size);
        made->CellM = static_cast<double>(cell);
        for (int k = 0; k < kKinds && ok; ++k) {
            made->Top[k] = static_cast<double>(tops[k]);
            std::vector<uint16_t> fine(static_cast<size_t>(size) * size);
            ok = std::fread(fine.data(), 2, fine.size(), file) == fine.size();
            made->Steps[k].push_back(std::move(fine));
            for (int n = static_cast<int>(size) / 2; n >= 8 && ok; n /= 2) {
                const std::vector<uint16_t>& from = made->Steps[k].back();
                std::vector<uint16_t> half(static_cast<size_t>(n) * n);
                if (made->Clean) { halved(from, half, n); made->Steps[k].push_back(std::move(half)); continue; }
                for (int j = 0; j < n; ++j) {
                    for (int i = 0; i < n; ++i) {
                        const size_t at = static_cast<size_t>(2 * j) * (2 * n) + 2 * i, below = at + 2 * n;
                        half[static_cast<size_t>(j) * n + i] = static_cast<uint16_t>((static_cast<uint32_t>(from[at]) + from[at + 1] + from[below] + from[below + 1] + 2u) / 4u);
                    }
                }
                made->Steps[k].push_back(std::move(half));
            }
            double sum = 0.0;
            for (const uint16_t v : made->Steps[k].back()) { sum += v; }
            made->Mean[k] = ok ? sum / static_cast<double>(made->Steps[k].back().size()) / 65535.0 * made->Top[k] : 0.0;
        }
    }
    std::fclose(file);
    if (!ok) { return nullptr; }
    known[path] = made;
    return made;
}

double DuneTiles::level(int kind, int step, double xM, double yM, bool smooth) const {
    const std::vector<uint16_t>& h = Steps[kind][static_cast<size_t>(step)];
    const int n = Size >> step, mask = n - 1;
    const double cell = CellM * (1 << step);
    const double x = xM / cell - 0.5, y = yM / cell - 0.5, fx = std::floor(x), fy = std::floor(y), u = x - fx, v = y - fy;
    const int64_t i = static_cast<int64_t>(fx), j = static_cast<int64_t>(fy);
    const auto at = [&](int a, int b) { return static_cast<double>(h[static_cast<size_t>((j + b) & mask) * n + static_cast<size_t>((i + a) & mask)]); };
    if (Clean) { // Quadratic B-spline: nine points, no kink, never above the highest of them. (A curve through every point keeps the steps of the grid.)
        const double p = xM / cell - 0.5, q = yM / cell - 0.5, ci = std::floor(p + 0.5), cj = std::floor(q + 0.5), a = p - ci, b = q - cj;
        const double wx[3] = {0.5 * (0.5 - a) * (0.5 - a), 0.75 - a * a, 0.5 * (0.5 + a) * (0.5 + a)}, wy[3] = {0.5 * (0.5 - b) * (0.5 - b), 0.75 - b * b, 0.5 * (0.5 + b) * (0.5 + b)};
        const int64_t mi = static_cast<int64_t>(ci), mj = static_cast<int64_t>(cj);
        double sum = 0.0;
        for (int d = 0; d < 3; ++d) {
            const size_t row = static_cast<size_t>((mj + d - 1) & mask) * n;
            for (int e = 0; e < 3; ++e) { sum += wy[d] * wx[e] * h[row + static_cast<size_t>((mi + e - 1) & mask)]; }
        }
        return sum / 65535.0 * Top[kind];
    }
    if (!smooth) { return lerpd(lerpd(at(0, 0), at(1, 0), u), lerpd(at(0, 1), at(1, 1), u), v) / 65535.0 * Top[kind]; }
    // Through every point of the field without a kink between them, so that a crest is a line and not a row of facets.
    const auto through = [](double a, double b, double c, double d, double t) { return b + 0.5 * t * (c - a + t * (2.0 * a - 5.0 * b + 4.0 * c - d + t * (3.0 * (b - c) + d - a))); };
    double row[4];
    for (int b = 0; b < 4; ++b) { row[b] = through(at(-1, b - 1), at(0, b - 1), at(1, b - 1), at(2, b - 1), u); }
    return std::max(0.0, through(row[0], row[1], row[2], row[3], v)) / 65535.0 * Top[kind];
}

double DuneTiles::heightAt(DuneKind kind, double xM, double yM, double minWavelengthM) const {
    const int k = static_cast<int>(kind), last = static_cast<int>(Steps[k].size()) - 1;
    const double step = std::max(0.0, std::log2(std::max(minWavelengthM, 1.0) / (2.0 * CellM)));
    if (step <= 0.0) { return level(k, 0, xM, yM, true); }
    if (step >= last) { return Mean[k]; }
    const int whole = static_cast<int>(step);
    return lerpd(level(k, whole, xM, yM, whole == 0), level(k, whole + 1, xM, yM, false), step - whole);
}

DuneLie dunesAt(const DuneTiles& tiles, const Vec3d& unitDir, double radiusM, uint32_t seed, double sandM, double minWavelengthM, double flats) {
    DuneLie out;
    if (sandM <= 0.2) { return out; }
    constexpr double kStretchM = 6800.0, kBorder = 0.17; // (of a stretch)
    const double scale = radiusM / kStretchM;
    // The borders wander, so no line of them is straight.
    const Vec3d q = unitDir * scale + Vec3d(gradientNoise3(unitDir * (radiusM / 1900.0), seed + 31u), gradientNoise3(unitDir * (radiusM / 1900.0), seed + 32u),
                                            gradientNoise3(unitDir * (radiusM / 1900.0), seed + 33u)) * 0.16;
    const double x0 = std::floor(q.x), y0 = std::floor(q.y), z0 = std::floor(q.z);
    struct Stretch { Vec3d middle; uint64_t lots; double far; } all[27];
    int count = 0;
    double nearest = 1.0e9;
    for (int k = -1; k <= 1; ++k) { for (int j = -1; j <= 1; ++j) { for (int i = -1; i <= 1; ++i) {
        const double x = x0 + i, y = y0 + j, z = z0 + k;
        const uint64_t id = mix64(static_cast<uint64_t>(static_cast<int64_t>(x)) * 0x9E3779B97F4A7C15ull ^ mix64(static_cast<uint64_t>(static_cast<int64_t>(y)) * 0xC2B2AE3D27D4EB4Full
                                  ^ mix64(static_cast<uint64_t>(static_cast<int64_t>(z)) + seed)));
        const auto lot = [id](int from) { return static_cast<double>((id >> from) & 1023u) / 1023.0; };
        const Vec3d middle(x + 0.2 + 0.6 * lot(0), y + 0.2 + 0.6 * lot(10), z + 0.2 + 0.6 * lot(20));
        const double far = length(q - middle);
        nearest = std::min(nearest, far);
        all[count++] = {middle, mix64(id + 1u), far};
    } } }
    const double deep = smoothstep(7.0, 26.0, sandM); // thin sand gathers into single dunes, much of it makes a sea
    const double tall = 0.35 + 0.65 * smoothstep(20.0, 90.0, sandM);
    double sum = 0.0;
    for (int s = 0; s < count; ++s) {
        const double share = 1.0 - (all[s].far - nearest) / kBorder;
        if (share <= 0.0) { continue; }
        const double much = share * share * (3.0 - 2.0 * share);
        const Vec3d at = normalized(all[s].middle);
        // The wind over this stretch: trade winds along the latitudes, turned by the great basins.
        const Vec3d pole = normalized(Vec3d(0.18, -0.11, 0.977));
        Vec3d along = cross(at, pole);
        along = length(along) > 1.0e-3 ? normalized(along) : normalized(cross(at, Vec3d(1.0, 0.0, 0.0)));
        const double turn = 0.75 * gradientNoise3(at * (radiusM / 60000.0), seed + 41u) + 0.10 * (static_cast<double>(all[s].lots & 1023u) / 1023.0 - 0.5);
        const Vec3d down = along * std::cos(turn) + cross(at, along) * std::sin(turn), side = cross(at, down);
        const Vec3d off = unitDir - at;
        const double x = dot(off, down) * radiusM + 4096.0 * (static_cast<double>((all[s].lots >> 10) & 4095u) / 4096.0);
        const double y = dot(off, side) * radiusM + 4096.0 * (static_cast<double>((all[s].lots >> 22) & 4095u) / 4096.0);
        double h = 0.0, mean = 0.0;
        if (deep < 1.0) {
            // Toward the rim less and less of them stands clear of the ground: chains, then crescents, then nothing.
            const double sunk = 13.0 * (1.0 - smoothstep(0.2, 8.0, sandM)), above = tiles.heightAt(DuneKind::Barchan, x, y, minWavelengthM) - sunk;
            // (They run out in a low skirt: cut off level they lay on the ground like spilled plaster.)
            const double skirt = 0.40 * sunk, stands = 0.5 * (above + std::sqrt(above * above + skirt * skirt)) - 0.5 * (std::sqrt(sunk * sunk + skirt * skirt) - sunk);
            // (And they are lower for it. Drawn out to their old height they stood at 46 degrees; sand slides at 33.)
            h += (1.0 - deep) * stands;
            mean += (1.0 - deep) * tiles.meanM(DuneKind::Barchan);
        }
        if (deep > 0.0) {
            // Which of the great kinds belongs to the wind of a region: steady, from two sides, or from everywhere.
            const double wind = gradientNoise3(at * (radiusM / 48000.0), seed + 42u) + 0.12 * (static_cast<double>((all[s].lots >> 40) & 1023u) / 1023.0 - 0.5);
            // (Star seas are the rare ones; most of the sand of a desert lies in long ridges and rows.)
            const DuneKind kind = wind < (flats > 0.0 ? -0.05 : -0.10) ? DuneKind::Linear : wind < (flats > 0.0 ? 0.26 : 0.18) ? DuneKind::Transverse : DuneKind::Star;
            // A dune keeps its shape at any size. Drawn this large a field is as wide as the stretch, so no part of it comes twice.
            const bool giants = kind == DuneKind::Star && flats > 0.0;
            const double size = (kind == DuneKind::Linear ? 1.75 : giants ? 1.50 : 1.25) + 0.35 * static_cast<double>((all[s].lots >> 50) & 1023u) / 1023.0;
            double a = x, b = y;
            if (giants) { // (The winds come from everywhere there: each stretch lies turned its own way, and no group of peaks is met again.)
                const double way = 2.0 * kPi * static_cast<double>((all[s].lots >> 34) & 1023u) / 1024.0, c = std::cos(way), e = std::sin(way);
                a = c * x - e * y; b = e * x + c * y;
            }
            h += deep * tall * size * tiles.heightAt(kind, a / size, b / size, minWavelengthM / size);
            mean += deep * tall * size * tiles.meanM(kind);
            if (kind == DuneKind::Linear) { // (young dunes cross the flanks of the long ones)
                constexpr double small = 0.30;
                h += deep * tall * 0.30 * small * tiles.heightAt(DuneKind::Transverse, x / small, y / small, minWavelengthM / small);
                mean += deep * tall * 0.30 * small * tiles.meanM(DuneKind::Transverse);
            }
        }
        out.sandM += much * h;
        out.levelM += much * mean;
        sum += much;
    }
    out.sandM /= sum;
    out.levelM /= sum;
    out.thin = 1.0 - deep;
    if (flats > 0.0 && deep > 0.0) {
        // In some seas the wind has less sand than room: the dunes stand in chains and leave stretches of the hard floor between them, a kilometre or three
        // across. The low half of the field goes under there, by the depth of its own troughs, so that no slope gets steeper.
        const auto field = [&](double wide, uint32_t salt) { return gradientNoise3(unitDir * (radiusM / wide), seed + salt); };
        out.flats = deep * smoothstep(-0.06, 0.10, field(52000.0, 51u) + 0.35 * field(15000.0, 52u) + 0.60 * (flats - 0.5));
        if (out.flats > 0.0) {
            const double open = smoothstep(-0.22, 0.20, field(3300.0, 53u) + 0.45 * field(1250.0, 54u)), sunk = out.flats * out.levelM * (0.12 + 1.05 * open);
            const double above = out.sandM - sunk, skirt = 0.16 * sunk + 0.05;
            out.sandM = std::max(0.0, 0.5 * (above + std::sqrt(above * above + skirt * skirt)) - 0.02 * skirt);
            out.bare = out.flats * (1.0 - smoothstep(0.02 * out.levelM + 0.15, 0.10 * out.levelM + 0.6, out.sandM));
        }
    }
    return out;
}

} // namespace planet
