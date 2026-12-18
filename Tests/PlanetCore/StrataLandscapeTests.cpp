#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetPreview.h"
#include "PlanetStamps.h"
#include "TestHarness.h"

#include <algorithm>
#include <cmath>
#include <memory>
#include <vector>

using namespace planet;

namespace {

// Compare the two rendered surfaces at the same directions. Sample inside
// every original quad, away from its fixed lower-left to upper-right split.
double elevation(const ChunkMesh& mesh, int n, double u, double v) {
    const int i = static_cast<int>(u*n), j = static_cast<int>(v*n);
    const double a = u*n-i, b = v*n-j;
    const size_t base = static_cast<size_t>(j*(n+1)+i);
    const auto& z = mesh.heights;
    return (1.-std::max(a,b))*z[base] + std::min(a,b)*z[base+n+2]
         + std::abs(a-b)*z[base+(a>b ? 1 : n+1)];
}

void checkRelief(const TerrainModel& terrain, NodeId id, int expected, bool subdivide) {
    const int base = landscapeResolution(terrain, id);
    const ChunkMeshParams plan = strataLandscape(terrain, id);
    CHECK(plan.resolution == expected);
    CHECK(plan.strataEdge == base);
    CHECK(plan.resolution == (subdivide ? 2*base : base));
    if (plan.resolution != expected || plan.strataEdge != base) return;
    const auto again = strataLandscape(terrain, id);
    CHECK(again.resolution == plan.resolution && again.strataEdge == plan.strataEdge);

    ChunkMesh oldMesh, mesh;
    buildChunkMesh(terrain, id, {base,true}, oldMesh);
    buildChunkMesh(terrain, id, plan, mesh);
    const int n = plan.resolution, stride = n/base;
    CHECK(n <= 64);
    CHECK(mesh.surfaceVertexCount == static_cast<uint32_t>((n+1)*(n+1)));
    CHECK(mesh.surfaceIndexCount == static_cast<uint32_t>(n*n*6));
    CHECK(mesh.positions.size() == mesh.surfaceVertexCount+8u*(n+1));
    CHECK(mesh.normals.size() == mesh.positions.size());
    CHECK(mesh.masks.size() == mesh.positions.size());
    CHECK(length(mesh.origin-oldMesh.origin) == 0.);
    CHECK_NEAR(mesh.cellSizeM*stride, oldMesh.cellSizeM, 1.e-9);

    // At every original edge vertex keep the surface and curtain
    // endpoint in place. Only the underside lip receives a radial recess.
    for (int k=0; k<=base; ++k) {
        for (int side=0; side<4; ++side) {
            const auto index = [side](int s, int a) {
                const int x = (side < 2 ? a : (side == 2 ? 0 : s));
                const int y = (side < 2 ? (side == 0 ? 0 : s) : a);
                return static_cast<size_t>(y*(s+1)+x);
            };
            const size_t p = index(n,k*stride), q = index(base,k);
            CHECK(length(toDouble(mesh.positions[p])-toDouble(oldMesh.positions[q])) == 0.);
            CHECK(length(toDouble(mesh.normals[p])-toDouble(oldMesh.normals[q])) == 0.);
            if (subdivide && k<base) {
                const Vec3d odd = toDouble(mesh.positions[index(n,k*2+1)]);
                const Vec3d mid = (toDouble(oldMesh.positions[q])+toDouble(oldMesh.positions[index(base,k+1)]))*.5;
                CHECK(length(odd-mid) < .0004);
            }
        }
        for (int side=0; side<8; ++side) {
            const size_t p = mesh.surfaceVertexCount+side*(n+1)+k*stride;
            const size_t q = oldMesh.surfaceVertexCount+side*(base+1)+k;
            const Vec3d old = toDouble(oldMesh.positions[q]);
            const Vec3d recess = side<4 ? normalized(oldMesh.origin+old)*(.6*oldMesh.cellSizeM) : Vec3d{};
            CHECK(length(toDouble(mesh.positions[p])-old+recess) < .0006);
        }
    }
    bool valid = true;
    for (const auto i : mesh.indices) valid &= i<mesh.positions.size();
    for (const auto& pos : mesh.positions) valid &= length(toDouble(pos))<=mesh.boundingRadiusM+.001;
    CHECK(valid);

    const auto bounds = nodeBounds(id);
    double oldError = 0., newError = 0.;
    for (int y=0; y<base; ++y) for (int x=0; x<base; ++x) {
        const double u = (x+.32)/base, v = (y+.67)/base;
        const auto d = faceUvToDirection(id.face,bounds.u0+u*bounds.size,bounds.v0+v*bounds.size);
        const double truth = terrain.heightAt(d);
        oldError += std::abs(elevation(oldMesh,base,u,v)-truth);
        newError += std::abs(elevation(mesh,n,u,v)-truth);
    }
    CHECK(newError < oldError*(subdivide ? .72 : .95));

    // Subdividing the triangle grid must not downgrade the final survey.
    const int side=chunkDetailResolution(id,terrain.radiusM(),plan);
    CHECK(side==chunkDetailResolution(id,terrain.radiusM(),{base,true}));
    ChunkDetail detail;
    buildChunkDetail(terrain,id,side,detail);
    CHECK(detail.size==side);
    CHECK(detail.texels.size()==4u*side*side && detail.erosionTexels.size()==4u*side*side);
}

void checkUnchanged(const TerrainModel& t, NodeId id) {
    const auto plan = strataLandscape(t,id);
    CHECK(plan.resolution == landscapeResolution(t,id));
    CHECK(plan.strataEdge == 0);
}

} // namespace

TEST(strata_landscape_preserves_default_and_ineligible_grids) {
    const TerrainModel plain(makeDesertParams(379550.,73));
    checkUnchanged(plain,{2,10,802,416});
    const TerrainModel moon(makeMoonParams(175000.,87));
    checkUnchanged(moon,{4,8,45,103});
}

TEST(strata_landscape_stamped_faces_get_cleaner_profiles_with_the_original_edge) {
    for (const bool desert : {false,true}) {
        const char* path = desert ? "Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"
                                  : "Content/Terrain/Stamps/arden/arden_stamps_manifest.json";
        const char* sampleBin = desert ? "Content/Terrain/Stamps/kharis/kharis_dunes_barchan_erg.pstamp"
                                       : "Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp";
        auto* file = std::fopen(sampleBin,"rb");
        if (!file) continue;
        std::fclose(file);
        auto bank = std::make_shared<StampBank>();
        CHECK(bank->loadManifest(path));
        auto p = desert ? makeDesertParams(379550.,73) : makeEarthlikeParams(640000.,42);
        p.stampBank = bank;
        const TerrainModel terrain(p);
        if (desert) {
            checkRelief(terrain,{2,10,802,416},64,true);
            checkRelief(terrain,{2,9,400,208},32,false);
        } else {
            checkRelief(terrain,{0,9,287,95},64,true);
            checkRelief(terrain,{0,8,143,47},64,false);
            const int top = levelForEdgeLength(terrain.radiusM(),19.);
            for (int level : {4, top-1, top}) checkUnchanged(terrain,nodeContaining(kArdenValley,level));
        }
    }
}
