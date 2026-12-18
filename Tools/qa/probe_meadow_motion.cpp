// Offline depth and grass masks for meadow_motion.py, using the same Arden
// stamps, leaf selection and terrain triangles as the game. No Unreal runtime.
#include "PlanetBiomes.h"
#include "PlanetChunkMesh.h"
#include "PlanetPreview.h"
#include "PlanetStamps.h"
#include "PlanetWoodland.h"

#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace {
using namespace planet;
using V = Vec3d;
constexpr double degree = kPi / 180.;
static_assert(std::endian::native == std::endian::little);

struct Vertex {
    V p;
    V normal;
    float den, tall, aspect, forest, dry;
    Vertex interp(const Vertex& b, double f) const {
        auto t = [&](float a, float z) { return float(a + (z - a) * f); };
        return {p + (b.p - p) * f,   normal + (b.normal - normal) * f,
                t(den, b.den),       t(tall, b.tall),
                t(aspect, b.aspect), t(forest, b.forest),
                t(dry, b.dry)};
    }
};
struct Patch {
    int last = 0;
    double span = 0., cell = 0.;
    V center;
    std::vector<Vertex> verts;
    std::vector<unsigned> indices;
    void make(const TerrainModel& t, BiomeRegistry* biomes, NodeId id) {
        ChunkMesh mesh;
        buildChunkMesh(t, id, {landscapeResolution(t, id), true}, mesh);
        center = mesh.origin;
        cell = mesh.cellSizeM;
        verts.reserve(mesh.surfaceVertexCount);
        indices.assign(mesh.indices.begin(), mesh.indices.begin() + mesh.surfaceIndexCount);
        for (unsigned i = 0; i < mesh.surfaceVertexCount; ++i) {
            V off = toDouble(mesh.positions[i]), p = center + off, n = toDouble(mesh.normals[i]);
            span = std::max(span, length(off));
            V d = normalized(p);
            TerrainSample s;
            s.heightM = mesh.heights[i];
            s.waterHeightM = mesh.waters[i];
            mesh.masks[i].applyToGround(s);
            double slope = std::acos(std::clamp(dot(n, d), -1., 1.)) / degree;
            auto g = groundMixAt(t, d, s, slope);
            auto m = meadowFootprintAt(t, biomes, d, s, slope, g.forest, mesh.cellSizeM, true);
            verts.push_back({p, n, float(m.projectedDensity), float(m.pasture), float(m.aspect),
                             float(g.forest), float(s.heightM > s.waterHeightM + .1)});
        }
    }
};
// On the pipe to meadow_capture.Grid, each sample is eight little-endian
// floats. Empty cells have zero camera depth.
struct Sample {
    float z, mu, den, tall, aspect, forest, dry, cell;
};
static_assert(sizeof(Sample) == 8 * 4);
struct Survey {
    int w, h;
    const TerrainModel& t;
    V eye, axis, right, top;
    LodParams lod;
    BiomeRegistry biomes;
    double focal;
    std::vector<Sample> screen;
    std::vector<V> rays;
    std::vector<Vertex> vertices;
    std::unordered_map<uint64_t, Patch> patches;
    int count = 0;
    Survey(const TerrainModel& src, int cols, int rows)
        : w(cols), h(rows), t(src), screen(w * h), rays(w * h) {
        lod.radiusM = t.radiusM();
        lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4;
        lod.maxLevel = levelForEdgeLength(lod.radiusM, 19.);
        lod.splitDistanceFactor = 1.18;
        if (!biomes.loadFromJsonFile("Content/Data/Planets/planet_biomes.json")) {
            throw std::runtime_error("Cannot load planet_biomes.json");
        }
    }
    V pose(V p) const {
        V r = p - eye;
        return {dot(r, right), -dot(r, top), dot(r, axis)};
    }
    void tri(const Vertex& a, const Vertex& b, const Vertex& c, float cell) {
        constexpr double nearZ = .05;
        if (a.p.z < nearZ || b.p.z < nearZ || c.p.z < nearZ) {
            if (std::max({a.p.z, b.p.z, c.p.z}) < nearZ) return;
            const Vertex* input[] = {&a, &b, &c, &a};
            Vertex v[4];
            int n = 0;
            for (int i = 0; i < 3; ++i) {
                const auto& p = *input[i];
                const auto& q = *input[i + 1];
                bool l = p.p.z >= nearZ, r = q.p.z >= nearZ;
                if (l) v[n++] = p;
                if (l != r) {
                    v[n] = p.interp(q, (nearZ - p.p.z) / (q.p.z - p.p.z));
                    v[n++].p.z = nearZ;
                }
            }
            for (int i = 2; i < n; ++i)
                tri(v[0], v[i - 1], v[i], cell);
            return;
        }
        // Work in sample-centre coordinates. Interpolate the attributes by
        // reciprocal depth just as a perspective rasterizer would.
        auto project = [&](V p) {
            return V(.5 * w + focal * p.x / p.z, .5 * h + focal * p.y / p.z, 1. / p.z);
        };
        V A = project(a.p), B = project(b.p), C = project(c.p);
        double u = B.x - A.x, v = B.y - A.y, s = C.x - A.x, t0 = C.y - A.y, det = u * t0 - v * s;
        if (det >= -1.e-12) return;
        // A triangle clipped against the near plane can project far outside
        // the image. Intersect its bounds before converting to integers.
        const int x0 = int(std::clamp(std::ceil(std::min({A.x, B.x, C.x}) - .50000001), 0., double(w)));
        const int x1 = int(std::clamp(std::floor(std::max({A.x, B.x, C.x}) - .49999999), -1., double(w - 1)));
        const int y0 = int(std::clamp(std::ceil(std::min({A.y, B.y, C.y}) - .50000001), 0., double(h)));
        const int y1 = int(std::clamp(std::floor(std::max({A.y, B.y, C.y}) - .49999999), -1., double(h - 1)));
        if (x0 > x1 || y0 > y1) return;
        for (int y = y0; y <= y1; ++y)
            for (int x = x0; x <= x1; ++x) {
                double X = x + .5 - A.x, Y = y + .5 - A.y;
                double l = (X * t0 - Y * s) / det, m = (Y * u - X * v) / det, k = 1. - l - m;
                if (std::min({k, l, m}) < -1.e-8) continue;
                double wa = k * A.z, wb = l * B.z, wc = m * C.z;
                double z = 1. / (wa + wb + wc);
                auto& p = screen[y * w + x];
                if (p.z > 0 && p.z <= z) continue;
                auto attr = [&](float first, float second, float third) {
                    return float((first * wa + second * wb + third * wc) * z);
                };
                V n = normalized(a.normal * wa + b.normal * wb + c.normal * wc);
                p = {float(z),
                     float(dot(n, rays[y * w + x])),
                     attr(a.den, b.den, c.den),
                     attr(a.tall, b.tall, c.tall),
                     attr(a.aspect, b.aspect, c.aspect),
                     attr(a.forest, b.forest, c.forest),
                     attr(a.dry, b.dry, c.dry),
                     cell};
            }
    }
    void frame(V at, V forward, V up, double fov) {
        ++count;
        eye = at;
        axis = normalized(forward);
        right = normalized(cross(axis, up));
        top = cross(right, axis);
        focal = w * .5 / std::tan(fov * .5 * degree);
        std::fill(screen.begin(), screen.end(), Sample{});
        for (int j = 0; j < h; ++j)
            for (int i = 0; i < w; ++i)
                rays[j * w + i] =
                    normalized(axis * (-focal) + right * (w * .5 - i - .5) + top * (j + .5 - h * .5));
        const double tx = .5 * w / focal, ty = .5 * h / focal;
        auto see = [&](V p, double r) {
            auto a = pose(p);
            return a.z + r > .05 && std::abs(a.x) < tx * a.z + r * std::sqrt(1. + tx * tx) &&
                   std::abs(a.y) < ty * a.z + r * std::sqrt(1. + ty * ty);
        };
        const auto ground = t.sampleAt(normalized(eye));
        std::vector<NodeId> leaves;
        selectLeaves(eye, std::max(ground.heightM, ground.waterHeightM), lod, leaves);
        for (auto id : leaves) {
            auto key = packNodeId(id);
            auto iter = patches.find(key);
            if (iter == patches.end()) {
                // Conservative prefilter saves sampling the reverse hemisphere.
                V radial = nodeCenterDirection(id);
                if (!see(radial * (lod.radiusM + t.heightAt(radial)),
                         nodeEdgeLengthM(id, lod.radiusM) * 2.5 + 230.))
                    continue;
                iter = patches.try_emplace(key).first;
                iter->second.make(t, &biomes, id);
            }
            auto& p = iter->second;
            p.last = count;
            if (!see(p.center, p.span + .25)) continue;
            vertices = p.verts;
            for (auto& v : vertices)
                v.p = pose(v.p);
            const auto& index = p.indices;
            for (size_t i = 0; i + 2 < index.size(); i += 3)
                tri(vertices[index[i]], vertices[index[i + 1]], vertices[index[i + 2]], float(p.cell));
        }
        for (auto it = patches.begin(); it != patches.end();)
            if (count - it->second.last > 4)
                it = patches.erase(it);
            else
                ++it;
        if (std::fwrite(screen.data(), sizeof(Sample), screen.size(), stdout) != screen.size())
            throw std::runtime_error("short write");
        std::fflush(stdout);
    }
};
} // namespace

int main(int argc, char** argv) try {
    if (argc != 3) throw std::runtime_error("Expected grid width and height");
    const int width = std::atoi(argv[1]), height = std::atoi(argv[2]);
    if (width < 10 || height < 10 || int64_t(width) * height > 2000000) {
        throw std::runtime_error("Unexpected grid size");
    }
    auto config = planet::makeEarthlikeParams(640000., 42);
    auto stamps = std::make_shared<planet::StampBank>();
    if (!stamps->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json")) {
        throw std::runtime_error("Missing Arden stamp bank");
    }
    config.stampBank = stamps;
    const planet::TerrainModel model(config);
    Survey survey(model, width, height);
    V eye, forward, up;
    double fov;
    while (std::cin >> eye.x >> eye.y >> eye.z >> forward.x >> forward.y >> forward.z >> up.x >> up.y >>
           up.z >> fov) {
        if (!(fov > 1. && fov < 180.)) throw std::runtime_error("Invalid field of view");
        survey.frame(eye, forward, up, fov);
    }
    if (!std::cin.eof()) throw std::runtime_error("Malformed camera");
    return 0;
} catch (const std::exception& e) {
    std::cerr << "Meadow probe: " << e.what() << "\n";
    return 1;
}
