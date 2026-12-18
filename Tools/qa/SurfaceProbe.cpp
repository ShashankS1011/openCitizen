// Offline, seed-42 surface_detail camera probe. Run from the repository root.
// c++ -std=c++20 -O2 -ISource/PlanetCore/Public Tools/qa/SurfaceProbe.cpp Source/PlanetCore/Private/Core/*.cpp -o /tmp/surface-probe
// /tmp/surface-probe 367 455 66 1230 143 1640 189
//
// Sample screen coordinates in the uncropped 1920x1080 reference frame. Use
// 960 540 for the optical axis. Multiply px_per_m by the baseline in metres
// for predicted leftward motion when the eye moves right. #368 uses its final
// +0.6 m pose. Only terrain is tested, even behind plants, props and water.
// No streaming delays, skirts, post effects or settlement modifications.
// slope3 and the mix columns use the analytical terrain at the triangle
// hit's radial direction. map_rock is the substrate underneath any snow.
// map_alpha is snow on living planets and darkness on bare ones.

#include "PlanetBiomes.h"
#include "PlanetChunkMesh.h"
#include "PlanetPreview.h"
#include "PlanetScatter.h"
#include "PlanetStamps.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace planet;
using V = Vec3d;
constexpr double degree = kPi / 180.;

struct Lens {
    std::string body;
    V up;
    double azimuth, eye, pitch, fov, offset = 0.;
};

// Read the camera table rather than keeping a second copy of the coordinates.
Lens lensFor(int id) {
    std::ifstream src("Source/SpaceGame/Private/SpaceSurfaceDetail.h");
    std::vector<Lens> lenses;
    int first = -1, dolly = -1, last = -1;
    double baseline = -1., track = -1.;
    for (std::string line; std::getline(src, line); ) {
        const char* s = line.c_str();
        std::sscanf(s, " inline constexpr int32 First = %d", &first);
        std::sscanf(s, " inline constexpr int32 Dolly = %d", &dolly);
        std::sscanf(s, " inline constexpr int32 Last = %d", &last);
        std::sscanf(s, " inline constexpr double BaselineM = %lf", &baseline);
        std::sscanf(s, " inline constexpr double TrackM = %lf", &track);
        char body[32];
        Lens l{};
        if (std::sscanf(s, " {FSpaceSystem::%31[^,], {%lf, %lf, %lf}, %lf, %lf, %lf, %lf",
                body, &l.up.x, &l.up.y, &l.up.z, &l.azimuth, &l.eye, &l.pitch, &l.fov) != 8) continue;
        l.body = line.find("TEXT(") == std::string::npos ? body : "site";
        lenses.push_back(l);
    }
    if (first < 0 || dolly != first + 2 || int(lenses.size()) != last - dolly + 1 ||
        baseline <= 0. || track <= 0.) throw std::runtime_error("Cannot read the surface_detail lens table");
    if (id < first || id > last) throw std::runtime_error("Expected a surface_detail view number");
    Lens l = lenses.at(std::max(0, id - dolly));
    if (l.body == "site") throw std::runtime_error("Site-relative cameras need the placed settlement");
    l.up = normalized(l.up);
    l.offset = id == first ? -.5*baseline : id < dolly ? .5*baseline : id == dolly ? .5*track : 0.;
    return l;
}

TerrainParams config(const std::string& body) {
    // Helion preset radii include SpaceSystem's terrain offsets.
    if (body == "Pelagos") return makeOceanParams(510000., 89);
    TerrainParams cfg;
    std::string name;
    if (body == "Kharis") { cfg = makeDesertParams(379550., 73); name = "kharis"; }
    else if (body == "Home") { cfg = makeEarthlikeParams(640000., 42); name = "arden"; }
    else if (body == "Vesper") { cfg = makeAlpineParams(210000., 79); name = "vesper"; }
    else if (body == "Cinder") { cfg = makeCinderParams(257500., 53); name = "cinder"; }
    else throw std::runtime_error("Unknown world preset");
    auto bank = std::make_shared<StampBank>();
    if (!bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"))
        throw std::runtime_error("Cannot read terrain stamps for " + name);
    cfg.stampBank = bank;
    return cfg;
}

struct Ray {
    double x, y;
    V direction;
    double distance = INFINITY, u = 0., v = 0., cell = 0.;
    NodeId tile{};
};

void intersect(const ChunkMesh& mesh, int cells, V eye, std::vector<Ray>& rays) {
    const V from = eye - mesh.origin;
    for (unsigned i = 0; i < mesh.surfaceIndexCount; i += 3) {
        const unsigned j = mesh.indices[i], k = mesh.indices[i+1], l = mesh.indices[i+2];
        const V p = toDouble(mesh.positions[j]), a = toDouble(mesh.positions[k])-p, b = toDouble(mesh.positions[l])-p;
        const V o = from-p, q = cross(o, a);
        for (auto& hit : rays) {
            const V h = cross(hit.direction, b);
            const double det = dot(a, h);
            if (std::abs(det) < 1.e-10) continue;
            const double u = dot(o, h)/det, v = dot(hit.direction, q)/det, d = dot(b, q)/det;
            if (u < 0. || v < 0. || u+v > 1. || d <= 0. || d >= hit.distance) continue;
            const unsigned n = cells+1;
            hit.distance = d;
            hit.tile = mesh.node;
            hit.cell = mesh.cellSizeM;
            hit.u = ((1.-u-v)*(j%n) + u*(k%n) + v*(l%n))/cells;
            hit.v = ((1.-u-v)*(j/n) + u*(k/n) + v*(l/n))/cells;
        }
    }
}

// Bilinear base mip from the selected tile. Displayed masks may be
// further filtered at grazing angles or modulated by the material.
std::array<double,8> masks(const ChunkDetail& detail, const Ray& hit) {
    std::array<double,8> m{};
    const int n = detail.size;
    const double x = hit.u*(n-1), y = hit.v*(n-1);
    const int ix = std::clamp(int(x), 0, n-2), iy = std::clamp(int(y), 0, n-2);
    for (int a : {0,1}) for (int b : {0,1}) {
        const double w = (a ? x-ix : 1.-x+ix)*(b ? y-iy : 1.-y+iy)/255.;
        const int offset = 4*((iy+b)*n+ix+a);
        for (int i=0; i<4; ++i) {
            m[i] += detail.texels[offset+i]*w;
            if (!detail.erosionTexels.empty()) m[i+4] += detail.erosionTexels[offset+i]*w;
        }
    }
    return m;
}

double number(const char* s, double limit) {
    char* end = nullptr;
    const double x = std::strtod(s, &end);
    if (end == s || *end || !(x >= 0. && x < limit)) throw std::runtime_error("Invalid number or coordinate");
    return x;
}
} // namespace

int main(int argc, char** argv) try {
    if (argc < 4 || argc%2 != 0) throw std::runtime_error("Usage  surface-probe SHOT X Y [X Y ...]");
    const double id = number(argv[1], 1.e6);
    if (id != int(id)) throw std::runtime_error("Expected an integer shot number");
    const Lens l = lensFor(int(id));
    const TerrainModel t(config(l.body));
    BiomeRegistry biomes;
    if (!biomes.loadFromJsonFile("Content/Data/Planets/planet_biomes.json")) throw std::runtime_error("Missing biome registry");
    const V east = normalized(cross({0.,0.,1.}, l.up));
    const V forward = east*std::sin(l.azimuth*degree) + cross(l.up,east)*std::cos(l.azimuth*degree);
    const V right = normalized(cross(forward,l.up));
    const V axis = forward*std::cos(l.pitch*degree) + l.up*std::sin(l.pitch*degree);
    const V top = cross(right,axis);
    const double focal = 960./std::tan(.5*l.fov*degree);
    const double height = t.heightAt(l.up);
    const V eye = l.up*(t.radiusM()+height+l.eye) + right*l.offset;
    const double ground = t.heightAt(normalized(eye));
    std::fprintf(stderr, "#%.0f %s  height=%.4f  air=%.4f  shift=%+.3f m  fov=%.1f\n",
                 id, l.body.c_str(), height, length(eye)-t.radiusM()-ground, l.offset, l.fov);
    std::vector<Ray> rays;
    for (int i=2; i<argc; i+=2) {
        const double x = number(argv[i], 1920.), y = number(argv[i+1], 1080.);
        rays.push_back({x,y,normalized(axis*focal + right*(x-960.) + top*(540.-y))});
    }

    LodParams lod;
    lod.radiusM = t.radiusM();
    lod.minLevel = 4;
    lod.maxLevel = levelForEdgeLength(t.radiusM(),19.);
    lod.maxHeightM = t.maxHeightM();
    lod.splitDistanceFactor = 1.18;
    std::vector<NodeId> nodes;
    selectLeaves(eye,ground,lod,nodes);
    for (const auto& node : nodes) {
        ChunkMesh mesh;
        const int cells = landscapeResolution(t,node);
        buildChunkMesh(t,node,{cells,false},mesh);
        intersect(mesh,cells,eye,rays);
    }

    std::map<uint64_t, ChunkDetail> maps;
    std::puts("x\ty\trange_m\tpx_per_m\tlevel\tcell_m\ttexel_m\tslope3_deg\tmap_deg\tmap_rock\tmap_alpha"
              "\tflow\ttalus\twear\tstrata\tstamp\tmix_sand\tmix_rock\tmix_snow\tmix_forest\tbiome\tpatch_biome");
    for (const auto& h : rays) {
        std::printf("%.2f\t%.2f\t", h.x,h.y);
        if (!std::isfinite(h.distance)) {
            for (int i=0; i<18; ++i) std::putchar('\t');
            std::puts("miss\tmiss");
            continue;
        }
        const auto point = normalized(eye+h.direction*h.distance), centre = nodeCenterDirection(h.tile);
        const auto sample = t.sampleAt(point);
        const double slope = t.slopeDegAt(point,3.);
        const auto mix = groundMixAt(t,point,sample,slope);
        const auto biome = biomes.resolveAt(t,point,sample,slope);
        const auto patch = biomes.resolveAt(t,centre,t.sampleAt(centre,20.),t.slopeDegAt(centre,8.));
        auto& d = maps[packNodeId(h.tile)];
        if (!d.size) buildChunkDetail(t,h.tile,h.cell < 25. ? 64 : 128,d);
        const auto m = masks(d,h);
        const double eastLean = (255.*m[0]-128.)/127., northLean = (255.*m[1]-128.)/127.;
        const V normal = normalized(d.east*eastLean + d.north*northLean +
            d.up*std::sqrt(std::max(0.,1.-eastLean*eastLean-northLean*northLean)));
        const double slopeMap = std::acos(std::clamp(dot(normal,point),-1.,1.))/degree;
        std::printf("%.4f\t%.4f\t%d\t%.4f\t%.4f\t%.2f\t%.2f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f"
                    "\t%.3f\t%.3f\t%.3f\t%.3f\t%s\t%s\n",
            h.distance, focal/(dot(h.direction,axis)*h.distance), int(h.tile.level), h.cell,
            nodeEdgeLengthM(h.tile,t.radiusM())/(d.size-1), slope, slopeMap, m[2],m[3],m[4],m[5],m[6],m[7],sample.stampWeight,
            mix.sand, mix.rock, mix.snow, mix.forest,
            BiomeRegistry::biomeIdToString(biome.primary), BiomeRegistry::biomeIdToString(patch.primary));
    }
} catch (const std::exception& e) {
    std::fprintf(stderr,"%s\n",e.what());
    return 1;
}

