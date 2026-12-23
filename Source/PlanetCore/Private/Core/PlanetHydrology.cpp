#include "PlanetHydrology.h"

#include <algorithm>
#include <queue>

#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"

namespace planet {

namespace {

// Each step downstream is at least this much lower, so water never has to run level or uphill.
constexpr double kMinDropM = 0.02;
// A levelled basin is left this far above its rim, so its floor stays clear of the river
// that drains it.
constexpr double kBasinMarginM = 1.2;

double riverHalfWidthM(double drainage, const HydrologyParams& params) {
    const double share = drainage / params.riverHeadKm2;
    // A stream grows from nothing between 40% and 100% of the head drainage, then with the
    // square root of what it carries, as real rivers roughly do.
    const double grown = smoothstep(0.4, 1.0, share);
    return 0.5 * params.headWidthM * grown * std::pow(share > 1.0 ? share : 1.0, 0.45);
}

// How far below the filled land surface a river of this size runs.
double riverIncisionM(double drainage, const HydrologyParams& params) {
    const double share = drainage / params.riverHeadKm2;
    return 1.5 + 3.0 * std::log2(1.0 + share);
}

double distanceToSegmentM(const Vec3d& p, const Vec3d& a, const Vec3d& b, double& outT) {
    const Vec3d ab = b - a;
    const double lengthSquared = dot(ab, ab);
    outT = lengthSquared > 0.0 ? clampd(dot(p - a, ab) / lengthSquared, 0.0, 1.0) : 0.0;
    return length(p - (a + ab * outT));
}

} // namespace

Vec3d Hydrology::cellCenter(int cell) const {
    const int n = Params.cellsPerFace;
    const int face = cell / (n * n);
    const int j = (cell / n) % n;
    const int i = cell % n;
    const double step = 2.0 / static_cast<double>(n);
    return faceUvToDirection(face, -1.0 + (static_cast<double>(i) + 0.5) * step,
                             -1.0 + (static_cast<double>(j) + 0.5) * step);
}

int Hydrology::cellIndex(const Vec3d& unitDir) const {
    const int n = Params.cellsPerFace;
    const FaceUv uv = directionToFaceUv(unitDir);
    const double scale = static_cast<double>(n) * 0.5;
    int i = static_cast<int>(std::floor((uv.u + 1.0) * scale));
    int j = static_cast<int>(std::floor((uv.v + 1.0) * scale));
    i = i < 0 ? 0 : (i >= n ? n - 1 : i);
    j = j < 0 ? 0 : (j >= n ? n - 1 : j);
    return (uv.face * n + j) * n + i;
}

int Hydrology::neighbor(int cell, int di, int dj) const {
    const int n = Params.cellsPerFace;
    const int face = cell / (n * n);
    const int j = (cell / n) % n + dj;
    const int i = cell % n + di;
    if (i >= 0 && i < n && j >= 0 && j < n) {
        return (face * n + j) * n + i;
    }
    // Over the edge of this face: the same step taken on the face's own grid lands on a
    // neighbouring face, and the direction it points in says which cell that is.
    const double step = 2.0 / static_cast<double>(n);
    return cellIndex(faceUvToDirection(face, -1.0 + (static_cast<double>(i) + 0.5) * step,
                                       -1.0 + (static_cast<double>(j) + 0.5) * step));
}

void Hydrology::configure(const HydrologyParams& params) {
    Params = params;
    CellSizeM = Params.radiusM * (kPi / 2.0) / static_cast<double>(Params.cellsPerFace);
}

void Hydrology::binSegments(const std::vector<int>& segmentCell) {
    const int count = cellCount();
    // For every cell, the segments that pass close enough to shape any point in it.
    // "Close enough" allows for the cell's own size and for how far riverAt() bends a point
    // before it looks, since it decides from the unbent point whether to look at all.
    const double reachM = kMaxCorridorM + CellSizeM * 1.6 + 850.0;
    std::vector<std::pair<uint32_t, uint32_t>> pairs; // (cell, segment)
    // Re-centre the bin stencil on the displaced head, then include the
    // possible extra cell of length at either end of a meandering segment.
    const bool natural = Params.naturalCellM > 0.;
    const int spread = natural ? static_cast<int>(std::ceil(1300.0 / CellSizeM)) + 1
                               : static_cast<int>(std::ceil(reachM / CellSizeM)) + (Params.meanders ? 3 : 2);
    for (size_t s = 0; s < Segments.size(); ++s) {
        const Segment& segment = Segments[s];
        const int home = Params.meanders ? cellIndex(segment.a * (1. / Params.radiusM)) : segmentCell[s];
        // Most of these cells are too far off, and a flat reckoning of where they lie says so at a fraction of the cost.
        const int n = Params.cellsPerFace, i = home % n, j = home / n % n;
        const bool inside = natural && i >= spread && j >= spread && i < n - spread && j < n - spread;
        Vec3d mid, right, above;
        if (inside) {
            mid = cellCenter(home) * Params.radiusM;
            right = (cellCenter(home + 1) - cellCenter(home - 1)) * (0.5 * Params.radiusM);
            above = (cellCenter(home + n) - cellCenter(home - n)) * (0.5 * Params.radiusM);
        }
        const double flatError = 3.0 * spread * spread * CellSizeM * CellSizeM / Params.radiusM + 1.0;
        for (int dj = -spread; dj <= spread; ++dj) {
            for (int di = -spread; di <= spread; ++di) {
                double t = 0.0;
                if (inside) {
                    const double most = CellSizeM * 0.78 + std::min(1300.0, 22.0 * std::max(static_cast<double>(segment.halfWidthA), static_cast<double>(segment.halfWidthB)) + 140.0);
                    if (distanceToSegmentM(mid + right * di + above * dj, segment.a, segment.b, t) > most + flatError) { continue; }
                }
                const int cell = neighbor(home, di, dj);
                // Baked rivers are looked up by the bent point itself, so only their own banks count.
                const double near = natural ? CellSizeM * 0.78 + std::min(1300.0, 22.0 * std::max(static_cast<double>(segment.halfWidthA), static_cast<double>(segment.halfWidthB)) + 140.0) : reachM;
                if (distanceToSegmentM(cellCenter(cell) * Params.radiusM, segment.a, segment.b, t) <= near) {
                    pairs.emplace_back(static_cast<uint32_t>(cell), static_cast<uint32_t>(s));
                }
            }
        }
    }
    // The pairs come in the order of their segments, so laying them out by cell needs no sorting; near a corner of the cube one may come twice.
    std::vector<uint32_t> from(static_cast<size_t>(count) + 1, 0u);
    for (const auto& pair : pairs) { ++from[static_cast<size_t>(pair.first) + 1]; }
    for (size_t c = 0; c < static_cast<size_t>(count); ++c) { from[c + 1] += from[c]; }
    std::vector<uint32_t> laid(pairs.size()), next(from.begin(), from.end() - 1);
    for (const auto& pair : pairs) { laid[next[pair.first]++] = pair.second; }
    CellFirst.assign(static_cast<size_t>(count) + 1, 0u);
    CellSegments.clear();
    CellSegments.reserve(laid.size());
    for (size_t c = 0; c < static_cast<size_t>(count); ++c) {
        for (uint32_t k = from[c]; k < from[c + 1]; ++k) {
            if (k == from[c] || laid[k] != laid[k - 1]) { CellSegments.push_back(laid[k]); }
        }
        CellFirst[c + 1] = static_cast<uint32_t>(CellSegments.size());
    }
}

void Hydrology::restore(const std::vector<RiverReach>& reaches) {
    Segments.clear();
    Segments.reserve(reaches.size());
    std::vector<int> home;
    home.reserve(reaches.size());
    for (const RiverReach& reach : reaches) {
        Segment s;
        s.a = normalized(Vec3d(static_cast<double>(reach.a[0]), static_cast<double>(reach.a[1]), static_cast<double>(reach.a[2]))) * Params.radiusM;
        s.b = normalized(Vec3d(static_cast<double>(reach.b[0]), static_cast<double>(reach.b[1]), static_cast<double>(reach.b[2]))) * Params.radiusM;
        s.waterA = reach.waterA;
        s.waterB = reach.waterB;
        s.halfWidthA = reach.halfWidthA;
        s.halfWidthB = reach.halfWidthB;
        home.push_back(cellIndex(s.a * (1.0 / Params.radiusM)));
        Segments.push_back(s);
    }
    binSegments(home);
}

void Hydrology::build(const std::vector<float>& heightsM, const std::vector<float>& rain) {
    const int n = Params.cellsPerFace;
    const int count = cellCount();
    const double cellKm2 = (CellSizeM / 1000.0) * (CellSizeM / 1000.0);

    // 1. Flood inward from the sea, lowest reached shore first.
    std::vector<float> FilledM(static_cast<size_t>(count), 0.0f);
    std::vector<int> receiver(static_cast<size_t>(count), -1);
    std::vector<int> order;
    order.reserve(static_cast<size_t>(count));
    std::vector<uint8_t> reached(static_cast<size_t>(count), 0);

    using Entry = std::pair<float, int>;
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
    for (int cell = 0; cell < count; ++cell) {
        const size_t c = static_cast<size_t>(cell);
        if (heightsM[c] <= 0.0f) {
            reached[c] = 1;
            FilledM[c] = heightsM[c];
            open.push(Entry(heightsM[c], cell));
        }
    }
    while (!open.empty()) {
        const int cell = open.top().second;
        open.pop();
        order.push_back(cell);
        const float level = FilledM[static_cast<size_t>(cell)];
        for (int dj = -1; dj <= 1; ++dj) {
            for (int di = -1; di <= 1; ++di) {
                if (di == 0 && dj == 0) {
                    continue;
                }
                const int next = neighbor(cell, di, dj);
                const size_t nx = static_cast<size_t>(next);
                if (reached[nx]) {
                    continue;
                }
                reached[nx] = 1;
                const float rim = level + static_cast<float>(kMinDropM);
                FilledM[nx] = heightsM[nx] > rim ? heightsM[nx] : rim;
                receiver[nx] = cell;
                open.push(Entry(FilledM[nx], next));
            }
        }
    }

    if (Params.meanders) {
        // Priority flood finds the spill elevation, but its first visitor
        // systematically favours the longest diagonal on open plains. Route
        // the runoff by grade on the filled surface. Retain the receiver
        // through flats. Every choice is strictly earlier in flood order.
        for (const int cell : order) {
            const size_t c = static_cast<size_t>(cell);
            const int first = receiver[c];
            if (first < 0 || FilledM[c] - FilledM[static_cast<size_t>(first)] < 0.045f) continue;
            const Vec3d axis = cellCenter(cell);
            double freedom = 1.;
            if (Params.preserveM > 0.) {
                freedom = smoothstep(Params.preserveM, Params.preserveM + Params.blendM,
                                     length(axis - Params.surveyedCatchment) * Params.radiusM);
            }
            if (freedom <= 0.) continue;
            double best = -1.;
            const uint64_t key = mix64((static_cast<uint64_t>(Params.seed) << 32) ^ c ^ 0x11388ull);
            for (int dj = -1; dj <= 1; ++dj) {
                for (int di = -1; di <= 1; ++di) {
                    if (!di && !dj) continue;
                    const int adjacent = neighbor(cell, di, dj);
                    const float drop = FilledM[c] - FilledM[static_cast<size_t>(adjacent)];
                    if (drop < .019f) continue;
                    const double ease = hashToUnit(mix64(key ^ static_cast<uint64_t>(adjacent)));
                    const double run = length(axis - cellCenter(adjacent)) * Params.radiusM;
                    const double friction = lerpd(1., (.78 + .44 * ease) * run / CellSizeM, freedom);
                    const double score = drop / friction;
                    if (score > best) {
                        receiver[c] = adjacent;
                        best = score;
                    }
                }
            }
        }
    }

    // 2. Rain runs down the drainage tree, furthest cells first.
    std::vector<float> drainage(static_cast<size_t>(count), 0.0f);
    for (int cell = 0; cell < count; ++cell) {
        const size_t c = static_cast<size_t>(cell);
        if (heightsM[c] > 0.0f) {
            drainage[c] = static_cast<float>(cellKm2) * rain[c];
        }
    }
    for (size_t k = order.size(); k-- > 0;) {
        const int cell = order[k];
        const int down = receiver[static_cast<size_t>(cell)];
        if (down >= 0) {
            drainage[static_cast<size_t>(down)] += drainage[static_cast<size_t>(cell)];
        }
    }

    // 3. Water levels along the rivers, set from the sea upward so each is above the one below.
    // Built before lake detection so lakes know exact river water levels and corridor reach and
    // never perch above an incised river valley.
    const float streamStart = static_cast<float>(Params.riverHeadKm2 * 0.4);
    std::vector<float> water(static_cast<size_t>(count), 0.0f);
    for (const int cell : order) {
        const size_t c = static_cast<size_t>(cell);
        const int down = receiver[c];
        if (down < 0) {
            continue; // sea
        }
        double level = static_cast<double>(FilledM[c]) - riverIncisionM(drainage[c], Params);
        const double below = heightsM[static_cast<size_t>(down)] <= 0.0f ? 0.0 : static_cast<double>(water[static_cast<size_t>(down)]);
        level = level > below + kMinDropM ? level : below + kMinDropM;
        water[c] = static_cast<float>(level);
    }

    // River nodes sit off-centre in their cells so the network does not show the grid.
    const auto node = [this, n, &FilledM](int cell) {
        const int face = cell / (n * n);
        const int j = (cell / n) % n;
        const int i = cell % n;
        const uint64_t h = mix64((static_cast<uint64_t>(Params.seed) << 32) ^ static_cast<uint64_t>(cell) ^ 0x51DEull);
        const double ju = 0.5 + 0.56 * (hashToUnit(h) - 0.5);
        const double jv = 0.5 + 0.56 * (hashToUnit(mix64(h)) - 0.5);
        const double step = 2.0 / static_cast<double>(n);
        const Vec3d dir = faceUvToDirection(face, -1.0 + (static_cast<double>(i) + ju) * step,
                                                -1.0 + (static_cast<double>(j) + jv) * step);
        const Vec3d centre = dir * Params.radiusM;
        if (!Params.meanders) return centre;

        // Displace each junction once per endpoint, before binning. All reaches
        // that meet there use exactly the same point, elevation and discharge.
        // High passes, shore mouths and the surveyed lake keep their courses.
        const double height = FilledM[static_cast<size_t>(cell)];
        double freedom = smoothstep(0., 16., height) * (1. - smoothstep(180., 590., height));
        if (Params.preserveM > 0.) {
            const double distance = length(dir - Params.surveyedCatchment) * Params.radiusM;
            freedom *= smoothstep(Params.preserveM, Params.preserveM + Params.blendM, distance);
        }
        if (freedom <= 0.) return centre;
        const auto bend = [this, &centre](double cells, uint32_t salt) {
            const Vec3d p = centre * (1. / (CellSizeM * cells));
            const uint32_t seed = Params.seed + salt;
            return Vec3d(gradientNoise3(p, seed), gradientNoise3(p, seed + 1u), gradientNoise3(p, seed + 2u));
        };
        const Vec3d shift = bend(13.2, 9310u) * 1.72 + bend(4.75, 9350u) * .71;
        const Vec3d lateral = shift - dir * dot(shift, dir);
        const double scale = freedom * CellSizeM / std::sqrt(1. + dot(lateral, lateral) / 1.44);
        return normalized(centre + lateral * scale) * Params.radiusM;
    };

    Segments.clear();
    std::vector<int> segmentCell;
    for (int cell = 0; cell < count; ++cell) {
        const size_t c = static_cast<size_t>(cell);
        const int down = receiver[c];
        if (down < 0 || drainage[c] < streamStart) {
            continue;
        }
        const size_t d = static_cast<size_t>(down);
        const bool intoSea = heightsM[d] <= 0.0f;
        Segment segment;
        segment.a = node(cell);
        segment.b = node(down);
        segment.waterA = water[c];
        segment.waterB = intoSea ? 0.0f : water[d];
        segment.halfWidthA = static_cast<float>(riverHalfWidthM(drainage[c], Params));
        // A river widens into its mouth.
        segment.halfWidthB = static_cast<float>(riverHalfWidthM(intoSea ? drainage[c] * 2.5f : drainage[d], Params));
        Segments.push_back(segment);
        segmentCell.push_back(cell);
    }

    if (Params.meanders) {
        // Fair the main stem through confluences. Move the shared junction
        // once, then snap every feeder to the same rounded centre. Retain the
        // original graph, discharge, spill levels and termini at the sea.
        std::vector<int> incoming(static_cast<size_t>(count), -1);
        for (size_t s = 0; s < Segments.size(); ++s) {
            const size_t c = static_cast<size_t>(segmentCell[s]);
            int& head = incoming[static_cast<size_t>(receiver[c])];
            if (head < 0 || Segments[s].halfWidthA > Segments[static_cast<size_t>(head)].halfWidthA)
                head = static_cast<int>(s);
        }
        std::vector<Vec3d> junctions;
        junctions.reserve(Segments.size());
        for (size_t s = 0; s < Segments.size(); ++s) {
            const int head = incoming[static_cast<size_t>(segmentCell[s])];
            const Segment& reach = Segments[s];
            Vec3d at = reach.a;
            if (head >= 0) {
                const Vec3d approach = Segments[static_cast<size_t>(head)].a - at;
                const Vec3d depart = reach.b - at;
                double ease = .24 * (1. - smoothstep(130., 400., reach.waterA));
                if (Params.preserveM > 0.) {
                    const double distance = length(at - Params.surveyedCatchment * Params.radiusM);
                    ease *= smoothstep(Params.preserveM - 1., Params.preserveM + Params.blendM, distance);
                }
                if (ease > 0.) {
                    const double run = std::min(length(approach), length(depart));
                    const Vec3d corner = (normalized(approach) + normalized(depart)) * (run * ease);
                    at = normalized(at + corner) * Params.radiusM;
                }
            }
            junctions.push_back(at);
        }
        // Reuse the lookup for outgoing segments.
        std::fill(incoming.begin(), incoming.end(), -1);
        for (size_t s = 0; s < Segments.size(); ++s) {
            Segments[s].a = junctions[s];
            incoming[static_cast<size_t>(segmentCell[s])] = static_cast<int>(s);
        }
        for (size_t s = 0; s < Segments.size(); ++s) {
            const int down = receiver[static_cast<size_t>(segmentCell[s])];
            const int next = incoming[static_cast<size_t>(down)];
            if (next >= 0) Segments[s].b = junctions[static_cast<size_t>(next)];
        }
    }

    binSegments(segmentCell);
    std::vector<std::pair<uint32_t, uint32_t>> pairs;

    // 4. Identify genuine inland freshwater lakes & alpine tarns in deep enclosed depressions
    // (raised >= 4.5 m, above sea level, outside active river corridors, with real catchment).
    // Shallow depressions (< 4.5 m) and basins touching carved rivers stay levelled so rivers
    // never stall and lakes never perch above an adjacent river valley.
    const float noLake = static_cast<float>(kNoWaterM);
    std::vector<float> lakeLevelM(static_cast<size_t>(count), noLake);
    LakeCells = 0;
    LakeBasins = 0;

    std::vector<uint8_t> isLakeBasin(static_cast<size_t>(count), 0);
    std::vector<uint8_t> visited(static_cast<size_t>(count), 0);
    std::vector<int> componentStamp(static_cast<size_t>(count), 0);
    int currentStamp = 0;
    std::vector<int> component;
    std::vector<int> stack;
    const double minBasinDrainageKm2 = 1.4 * cellKm2;
    for (int start = 0; start < count; ++start) {
        const size_t sc = static_cast<size_t>(start);
        if (visited[sc] || heightsM[sc] <= 2.0f || receiver[sc] < 0 || drainage[sc] >= streamStart) {
            continue;
        }
        const double startRaised = static_cast<double>(FilledM[sc]) - static_cast<double>(heightsM[sc]);
        if (startRaised <= 0.0) {
            continue;
        }
        ++currentStamp;
        component.clear();
        stack.clear();
        visited[sc] = 1;
        stack.push_back(start);
        double maxRaised = 0.0;
        double spillRimM = 1.0e30;
        double minHeightM = 1.0e30;
        double maxDrainage = 0.0;
        double rainSum = 0.0;
        while (!stack.empty()) {
            const int cur = stack.back();
            stack.pop_back();
            const size_t cc = static_cast<size_t>(cur);
            component.push_back(cur);
            componentStamp[cc] = currentStamp;
            const double h = static_cast<double>(heightsM[cc]);
            const double f = static_cast<double>(FilledM[cc]);
            const double raisedHere = f - h;
            if (raisedHere > maxRaised) {
                maxRaised = raisedHere;
            }
            if (f < spillRimM) {
                spillRimM = f;
            }
            if (h < minHeightM) {
                minHeightM = h;
            }
            if (static_cast<double>(drainage[cc]) > maxDrainage) {
                maxDrainage = static_cast<double>(drainage[cc]);
            }
            rainSum += static_cast<double>(rain[cc]);

            for (int dj = -1; dj <= 1; ++dj) {
                for (int di = -1; di <= 1; ++di) {
                    if (di == 0 && dj == 0) {
                        continue;
                    }
                    const int nb = neighbor(cur, di, dj);
                    const size_t nc = static_cast<size_t>(nb);
                    if (visited[nc] || heightsM[nc] <= 2.0f || receiver[nc] < 0 || drainage[nc] >= streamStart) {
                        continue;
                    }
                    if (FilledM[nc] > heightsM[nc]) {
                        visited[nc] = 1;
                        stack.push_back(nb);
                    }
                }
            }
        }

        // Compute the true enclosing spill rim across ALL 8 neighbours of every cell in the
        // component (including neighbours outside the component). Any neighbouring river cell
        // caps the spill rim to its incised water level so a lake can NEVER perch above a lower
        // carved river valley, while higher tributary streams remain allowed uphill.
        bool touchesSea = false;
        for (const int cur : component) {
            for (int dj = -1; dj <= 1; ++dj) {
                for (int di = -1; di <= 1; ++di) {
                    if (di == 0 && dj == 0) {
                        continue;
                    }
                    const int nb = neighbor(cur, di, dj);
                    const size_t nc = static_cast<size_t>(nb);
                    if (componentStamp[nc] == currentStamp) {
                        continue;
                    }
                    const double nbHeightM = static_cast<double>(heightsM[nc]);
                    if (nbHeightM <= 2.0 || receiver[nc] < 0) {
                        if (nbHeightM < spillRimM) {
                            spillRimM = nbHeightM;
                        }
                        touchesSea = true;
                        continue;
                    }
                    if (drainage[nc] >= streamStart) {
                        const double riverWaterM = static_cast<double>(water[nc]);
                        const double nbLow = nbHeightM < riverWaterM ? nbHeightM : riverWaterM;
                        if (nbLow < spillRimM) {
                            spillRimM = nbLow;
                        }
                        continue;
                    }
                    if (nbHeightM < spillRimM) {
                        spillRimM = nbHeightM;
                    }
                }
            }
        }

        const double avgRain = rainSum / static_cast<double>(component.size());
        if (touchesSea || maxRaised < 4.5 || maxDrainage < minBasinDrainageKm2 || avgRain < 0.30) {
            continue;
        }
        // Set lake water cleanly below the true enclosing rim and cap coarse basin depth so the
        // water sheet always rests inside its topographic bowl rather than perching over fine valleys.
        const double rimMargin = clampd(maxRaised * 0.12, 0.75, 2.5);
        double lakeM = spillRimM - rimMargin;
        if (lakeM > minHeightM + 20.0) {
            lakeM = minHeightM + 20.0;
        }
        if (lakeM <= 2.5 || lakeM - minHeightM < 3.0) {
            continue;
        }

        // Verify every submerged cell is enclosed by higher ground and never borders a deeper
        // incised river channel or sits inside a river corridor that would slice a vertical wall.
        bool rimIntact = true;
        for (const int cur : component) {
            const size_t cc = static_cast<size_t>(cur);
            if (static_cast<double>(heightsM[cc]) >= lakeM) {
                continue;
            }
            for (int dj = -1; dj <= 1 && rimIntact; ++dj) {
                for (int di = -1; di <= 1; ++di) {
                    if (di == 0 && dj == 0) {
                        continue;
                    }
                    const size_t nc = static_cast<size_t>(neighbor(cur, di, dj));
                    if (componentStamp[nc] == currentStamp) {
                        continue;
                    }
                    if (static_cast<double>(heightsM[nc]) < lakeM + 0.5) {
                        rimIntact = false;
                        break;
                    }
                    if (drainage[nc] >= streamStart && static_cast<double>(water[nc]) < lakeM + 2.0) {
                        rimIntact = false;
                        break;
                    }
                }
            }
            if (rimIntact && CellFirst[cc] < CellFirst[cc + 1]) {
                const Vec3d cellPos = cellCenter(cur) * Params.radiusM;
                for (uint32_t k = CellFirst[cc]; k < CellFirst[cc + 1]; ++k) {
                    const Segment& seg = Segments[CellSegments[k]];
                    double segT = 0.0;
                    const double segDist = distanceToSegmentM(cellPos, seg.a, seg.b, segT);
                    const double segHalfW = lerpd(static_cast<double>(seg.halfWidthA), static_cast<double>(seg.halfWidthB), segT);
                    const double segCorridor = clampd(8.0 * segHalfW + 300.0, 300.0, kMaxCorridorM);
                    const double segWater = lerpd(static_cast<double>(seg.waterA), static_cast<double>(seg.waterB), segT);
                    const double bufferM = segWater < lakeM + 4.0 ? CellSizeM * 0.55 : CellSizeM * 0.25;
                    if (segDist < segCorridor + bufferM) {
                        rimIntact = false;
                        break;
                    }
                }
            }
            if (!rimIntact) {
                break;
            }
        }
        if (!rimIntact) {
            continue;
        }

        int submerged = 0;
        for (const int cur : component) {
            const size_t cc = static_cast<size_t>(cur);
            isLakeBasin[cc] = 1;
            if (static_cast<double>(heightsM[cc]) < lakeM) {
                lakeLevelM[cc] = static_cast<float>(lakeM);
                ++submerged;
            }
        }
        if (submerged > 0) {
            LakeCells += submerged;
            ++LakeBasins;
        }
    }

    // Basins that had to be levelled (excluding preserved inland lakes), and by how much.
    FillM.assign(static_cast<size_t>(count), 0.0f);
    FilledCells = 0;
    for (int cell = 0; cell < count; ++cell) {
        const size_t c = static_cast<size_t>(cell);
        if (isLakeBasin[c]) {
            continue;
        }
        const double raised = static_cast<double>(FilledM[c]) - static_cast<double>(heightsM[c]);
        if (heightsM[c] > 0.0f && raised > 0.0) {
            FillM[c] = static_cast<float>(raised + kBasinMarginM * smoothstep(0.0, 3.0, raised));
            ++FilledCells;
        }
    }
    FillNear.assign(static_cast<size_t>(count), 0);
    for (int cell = 0; cell < count; ++cell) {
        const size_t c = static_cast<size_t>(cell);
        for (int dj = -1; dj <= 1; ++dj) {
            for (int di = -1; di <= 1; ++di) {
                const size_t nb = static_cast<size_t>(neighbor(cell, di, dj));
                if (FillM[nb] > 0.0f) {
                    FillNear[c] = 1;
                }
            }
        }
    }
    // Reconstruct each basin from overlapping compact kernels. The dual
    // tangent axes are measured on the sphere, so support stays continuous
    // on skewed cells and across all cube faces. Bin only occupied cells.
    LakeAnchors.clear();
    pairs.clear();
    for (int c = 0; c < count; ++c) {
        const double level = static_cast<double>(lakeLevelM[static_cast<size_t>(c)]);
        if (level <= 0.) continue;
        const Vec3d centre = cellCenter(c);
        const Vec3d du = (cellCenter(neighbor(c,1,0)) - cellCenter(neighbor(c,-1,0))) * .5;
        const Vec3d dv = (cellCenter(neighbor(c,0,1)) - cellCenter(neighbor(c,0,-1))) * .5;
        const Vec3d east = cross(dv,centre);
        const Vec3d north = cross(centre,du);
        const double area = dot(du,east);
        const auto anchor = static_cast<uint32_t>(LakeAnchors.size());
        LakeAnchors.push_back({centre, east*(1./area), north*(1./area), level});
        for (int dj = -3; dj <= 3; ++dj) {
            for (int di = -3; di <= 3; ++di) {
                const int cell = neighbor(c,di,dj);
                if (length(cellCenter(cell) - centre) * Params.radiusM < 2.58*CellSizeM) {
                    pairs.emplace_back(static_cast<uint32_t>(cell),anchor);
                }
            }
        }
    }
    std::sort(pairs.begin(),pairs.end());
    pairs.erase(std::unique(pairs.begin(),pairs.end()),pairs.end());
    LakeFirst.assign(static_cast<size_t>(count)+1u,0u);
    CellLakes.clear();
    CellLakes.reserve(pairs.size());
    for (const auto& entry : pairs) {
        ++LakeFirst[static_cast<size_t>(entry.first)+1u];
        CellLakes.push_back(entry.second);
    }
    for (size_t i=1; i<LakeFirst.size(); ++i) LakeFirst[i]+=LakeFirst[i-1];

}

Vec3d natureBend(const Vec3d& unitDir, double radiusM, double cellM, uint32_t seed, double minWavelengthM) {
    Vec3d offset;
    const struct { double cells, reach; } bends[] = {{7.3, 1.05}, {2.7, 0.42}, {0.95, 0.13}, {0.31, 0.035}};
    seed += 25000u;
    for (const auto& bend : bends) {
        const double wavelength = cellM * bend.cells;
        if (wavelength < 0.8 * minWavelengthM) { break; }
        const Vec3d p = unitDir * (radiusM / wavelength);
        offset = offset + Vec3d(gradientNoise3(p, seed), gradientNoise3(p, seed + 1u), gradientNoise3(p, seed + 2u)) * (bend.reach * cellM);
        seed += 10u;
    }
    return normalized(unitDir * radiusM + (offset - unitDir * dot(offset, unitDir)));
}

Vec3d Hydrology::bendForRivers(const Vec3d& unitDir) const {
    if (Params.naturalCellM > 0.) { return natureBend(unitDir, Params.radiusM, Params.naturalCellM, Params.seed); }
    // Four sizes of wander: broad swings a few cells long, loops, bends and wiggles.
    const double r = Params.radiusM;
    const struct {
        double wavelengthM;
        double amplitudeM;
    } bends[] = {{CellSizeM * 3.2, CellSizeM * 0.30}, {1700.0, 330.0}, {620.0, 120.0}, {190.0, 26.0}};
    Vec3d offset(0.0, 0.0, 0.0);
    uint32_t seed = Params.seed + 9000u;
    for (const auto& bend : bends) {
        const Vec3d p = unitDir * (r / bend.wavelengthM);
        offset = offset + Vec3d(gradientNoise3(p, seed), gradientNoise3(p, seed + 1u), gradientNoise3(p, seed + 2u)) * bend.amplitudeM;
        seed += 10u;
    }
    // Only the part along the ground matters.
    offset = offset - unitDir * dot(offset, unitDir);
    return normalized(unitDir * r + offset);
}

RiverSample Hydrology::riverAt(const Vec3d& unitDir, Vec3d* driftMps, Vec3d* surfaceNormal) const {
    if (Params.naturalCellM > 0.) { return riverAtBent(unitDir, bendForRivers(unitDir), driftMps, surfaceNormal); }
    // Skip the bending for the great majority of points, which have no river in their cell at all.
    const size_t home = Segments.empty() ? 0 : static_cast<size_t>(cellIndex(unitDir));
    if (Segments.empty() || CellFirst[home] == CellFirst[home + 1]) {
        if (surfaceNormal) *surfaceNormal = unitDir;
        if (driftMps) *driftMps = Vec3d();
        return RiverSample();
    }
    return riverAtBent(unitDir, bendForRivers(unitDir), driftMps, surfaceNormal);
}

RiverSample Hydrology::riverAtBent(const Vec3d& unitDir, const Vec3d& bent, Vec3d* driftMps, Vec3d* surfaceNormal, const GorgeSite* gorges) const {
    if (surfaceNormal) *surfaceNormal = unitDir;
    if (driftMps) *driftMps = Vec3d();
    RiverSample result;
    if (Segments.empty()) {
        return result;
    }
    const size_t cell = static_cast<size_t>(cellIndex(bent));
    const Vec3d p = bent * Params.radiusM;

    double alongReach = 0.;
    const Segment* reach = nullptr;
    double best = 1.0e30, floor = -1.0e9, clear = 1.0;
    RiverSample shape;
    for (uint32_t k = CellFirst[cell]; k < CellFirst[cell + 1]; ++k) {
        const Segment& segment = Segments[CellSegments[k]];
        double t = 0.0;
        const double distance = distanceToSegmentM(p, segment.a, segment.b, t);
        const double halfWidth = lerpd(static_cast<double>(segment.halfWidthA), static_cast<double>(segment.halfWidthB), t);
        // Nearest bank, not nearest centre line, so a broad river wins over a brook beside it.
        const double score = distance - halfWidth;
        if (Params.naturalCellM > 0.0) { // (the highest of all of them, so that it has no step where one river's ground meets another's)
            const double plain = std::min(1300.0, 2.2 * halfWidth + 70.0);
            // (Where it has become the sea it builds no banks.)
            const double level = lerpd(static_cast<double>(segment.waterA), static_cast<double>(segment.waterB), t);
            floor = std::max(floor, level - 9.0 * (1.0 - smoothstep(0.05, 1.2, level)) + 0.12 + 0.022 * clampd(score, 0.0, plain) - 0.25 * std::max(0.0, score - plain));
            const double reachM = std::min(1300.0, 22.0 * halfWidth + 140.0);
            if (halfWidth > 3.0) {
                shape.benchShare = std::max(shape.benchShare, smoothstep(3.0, 14.0, halfWidth) * (1.0 - smoothstep(0.5 * reachM, 0.92 * reachM, distance)));
                shape.benchAt = std::min(shape.benchAt, distance / (2.4 * halfWidth + 60.0));
            }
            clear = std::min(clear, smoothstep(1.3 * halfWidth + 6.0, 2.6 * halfWidth + 30.0, distance));
            if (gorges && gorges->cut > 0.0) {
                const double cut = gorges->cut * smoothstep(6.0, 40.0, level);
                const double deep = cut * std::min(95.0, 26.0 + 1.5 * halfWidth + gorges->liftM);
                const double x = distance - 1.45 * halfWidth - gorges->swayM;
                const double face = x - gorges->jointsM * (1.0 - smoothstep(0.16 * deep + 6.0, 0.16 * deep + 16.0, x));
                shape.slot = std::min(shape.slot, 0.72 * smoothstep(0.0, 0.16 * deep + 2.0, face) + 0.28 * smoothstep(0.12 * deep, 0.95 * deep + 6.0, x)); // a cliff, then a shoulder
                if (deep > 0.5) {
                    // (Easing out over most of its reach: where the land beyond lies lower, the old floor must not end as a dam.)
                    const double ease = 1.0 - smoothstep(std::min(0.35 * reachM, 1.45 * halfWidth + 0.4 * deep + 12.0), 0.97 * reachM, distance);
                    shape.rimM = std::max(shape.rimM, gorges->groundM + ease * std::max(0.0, level + deep + 0.02 * std::max(0.0, x) - gorges->groundM));
                    shape.gorge = std::max(shape.gorge, cut * (1.0 - smoothstep(0.55 * reachM, 0.95 * reachM, distance)));
                }
            }
        }
        if (score < best) {
            best = score;
            reach = &segment;
            alongReach = t;
            result.distanceM = distance;
            result.halfWidthM = halfWidth;
            result.waterHeightM = lerpd(static_cast<double>(segment.waterA), static_cast<double>(segment.waterB), t);
        }
    }
    if (best > 1.0e29) {
        return result;
    }
    result.floorM = floor;
    result.benchAt = shape.benchAt;
    result.benchShare = shape.benchShare * clear;
    result.rimM = shape.rimM;
    result.slot = shape.slot;
    result.gorge = shape.gorge;
    result.corridorM = Params.naturalCellM > 0. ? std::min(1300.0, 22.0 * result.halfWidthM + 140.0) : clampd(8.0 * result.halfWidthM + 300.0, 300.0, kMaxCorridorM);
    if (result.distanceM >= result.corridorM || result.halfWidthM <= 0.05) {
        RiverSample none = shape;
        none.benchShare = result.benchShare;
        none.floorM = floor;
        return none;
    }
    result.depthM = 0.5 + 0.22 * std::pow(2.0 * result.halfWidthM, 0.75);
    result.found = true;
    if ((driftMps || surfaceNormal) && reach && result.distanceM < result.halfWidthM + 3.) {
        // The nearest reach lives in a warped coordinate system. Find
        // the tangent in physical space by following a constant lateral
        // offset in that system. A direct reach heading cuts across bends.
        const Vec3d chord = reach->b - reach->a;
        const Vec3d along = normalized(chord-unitDir*dot(unitDir,chord));
        const Vec3d across = cross(unitDir,along);
        const Vec3d transverse = normalized(cross(bent,chord));
        const double step = 1.25 / Params.radiusM;
        const Vec3d da = bendForRivers(normalized(unitDir+along*step))-bent;
        const Vec3d db = bendForRivers(normalized(unitDir+across*step))-bent;
        const double a = dot(db,transverse) / step;
        const double b = -dot(da,transverse) / step;
        Vec3d tangent = a*a+b*b > .01 ? normalized(along*a+across*b) : along;
        if (dot(da*a+db*b,chord) < 0.) tangent = tangent * -1.;
        const double grade = (reach->waterA-reach->waterB) / std::max(1.,length(chord));
        const double run = .44 + 1.74*smoothstep(.0006,.026,grade);
        const double shore = smoothstep(.38*result.halfWidthM,result.halfWidthM+3.,result.distanceM);
        if (driftMps) *driftMps = tangent * (run * (1.-.89*shore));
        if (surfaceNormal && alongReach > 0. && alongReach < 1.) {
            // Differentiate the interpolated head through the same bend
            // map as the reach. Drift and surface grade are independent.
            const Vec3d downhill = normalized(chord);
            const Vec3d slope = (along*dot(da,downhill) + across*dot(db,downhill))*(grade/step);
            *surfaceNormal = normalized(unitDir + slope);
        }
    }
    return result;
}

void Hydrology::riverSegment(int index, double& outWaterUpM, double& outWaterDownM, double& outLengthM) const {
    const Segment& segment = Segments[static_cast<size_t>(index)];
    outWaterUpM = static_cast<double>(segment.waterA);
    outWaterDownM = static_cast<double>(segment.waterB);
    outLengthM = length(segment.b - segment.a);
}

double Hydrology::fillAt(const Vec3d& unitDir) const {
    const int home = cellIndex(unitDir);
    if (FillNear.empty() || !FillNear[static_cast<size_t>(home)]) {
        return 0.0;
    }
    // A smooth blend of the cells around the point, each weighted by how close its middle is.
    // The weight reaches zero one cell out, so the nine cells looked at are all that can count.
    double sum = 0.0;
    double total = 0.0;
    const double reach = CellSizeM / Params.radiusM;
    for (int dj = -1; dj <= 1; ++dj) {
        for (int di = -1; di <= 1; ++di) {
            const int cell = neighbor(home, di, dj);
            const double apart = length(cellCenter(cell) - unitDir) / reach;
            if (apart < 1.0) {
                const double falloff = 1.0 - apart * apart;
                const double weight = falloff * falloff;
                sum += weight * static_cast<double>(FillM[static_cast<size_t>(cell)]);
                total += weight;
            }
        }
    }
    return total > 0.0 ? sum / total : 0.0;
}

LakeSample Hydrology::lakeAt(const Vec3d& unitDir) const {
    LakeSample result;
    if (LakeFirst.empty()) return result;
    const size_t home = static_cast<size_t>(cellIndex(unitDir));
    const uint32_t first = LakeFirst[home], end = LakeFirst[home+1];
    if (first == end) return result;

    // A round kernel leaves coves between neighbouring soundings. Blend
    // only anchors on the same free surface, never across two spillways.
    const double scale = Params.radiusM / CellSizeM;
    double nearest = 1.e9;
    double density = 0.;
    for (uint32_t k=first; k<end; ++k) {
        const auto& a = LakeAnchors[CellLakes[k]];
        const Vec3d d = unitDir - a.centre;
        const double dsq = dot(d,d);
        if (dsq < nearest) {
            nearest = dsq;
            result.levelM = a.levelM;
        }
    }
    const double distance = std::sqrt(nearest)*scale;
    if (distance > 1.54) return LakeSample();
    for (uint32_t k=first; k<end; ++k) {
        const auto& a = LakeAnchors[CellLakes[k]];
        if (a.levelM != result.levelM) continue;
        const Vec3d d = unitDir - a.centre;
        const double x = dot(d,a.east), y = dot(d,a.north);
        const double t = 1. - (x*x+y*y)*(1./(1.19*1.19));
        if (t > 0.) density += (t*t)*(t*t);
    }
    if (distance <= .62) {
        // Preserve the buried aquifer on dry slopes, including surveyed
        // meadow sites. This datum never determines a visible water slope.
        result.groundWaterM = result.levelM - 20.*smoothstep(.50,.62,distance);
    }
    double margin = (density-.605)*.53;
    if (margin > -.24 && margin < .22) {
        const Vec3d p = unitDir*scale;
        const double bend = .163*gradientNoise3(p*2.86,Params.seed+15270u) +
                            .044*gradientNoise3(p*9.61,Params.seed+15271u) +
                            .010*gradientNoise3(p*34.2,Params.seed+15272u);
        margin += bend * smoothstep(-.24,-.11,margin) * (1.-smoothstep(.09,.22,margin));
    }
    result.insideM = margin*CellSizeM;
    return result;
}

double Hydrology::lakeWaterAt(const Vec3d& unitDir) const {
    const LakeSample lake = lakeAt(unitDir);
    return lake.insideM >= 0. ? lake.levelM : kNoWaterM;
}

} // namespace planet
