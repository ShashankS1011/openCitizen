#include "PlanetPavement.h"
#include "PlanetChunkMesh.h"
#include "PlanetStamps.h"
#include "PlanetCubeSphere.h"
#include "TestHarness.h"

#include <algorithm>
#include <array>
#include <memory>

using namespace planet;

namespace {

void checkPavementFacet(const ChunkMesh& mesh, const PavementItem& item, double& maxGap) {
    const auto first = 3u*item.facet;
    CHECK(first+2u<mesh.surfaceIndexCount);
    if (first+2u>=mesh.surfaceIndexCount) return;
    const auto vertex = [&](unsigned offset) {
        return toDouble(mesh.positions[mesh.indices[first+offset]]);
    };
    const Vec3d a=vertex(0), b=vertex(1), c=vertex(2);
    const Vec3d normal = normalized(cross(b-a,c-a));
    const Vec3d p = item.form.position-mesh.origin;
    maxGap = std::max(maxGap,std::abs(dot(p-a,normal)));
    CHECK(dot(cross(b-a,p-a),normal)>-1.e-5);
    CHECK(dot(cross(c-b,p-b),normal)>-1.e-5);
    CHECK(dot(cross(a-c,p-c),normal)>-1.e-5);
    const auto up = toDouble(item.form.up);
    if (item.kind==PavementKind::DryGrass) {
        CHECK(dot(normalized(item.form.position),up)>.99);
    } else {
        CHECK(dot(normal,up)>.99999);
    }
}

} // namespace

TEST(pavement_tracks_exact_facets_across_scales_and_worlds) {
    TestRandom rng(70213);
    double worst = 0.;
    size_t contacts=0;
    for (auto params:{makeDesertParams(379550.,73u),makeEarthlikeParams(640000.,42u),
                      makeMoonParams(170000.,47u),makeAlpineParams(210000.,79u),
                      makeIceMoonParams(147000.,65u),makeOceanParams(510000.,89u),
                      makeCinderParams(257500.,53u),makeToxicParams(84000.,142u),
                      makeDesertParams(1425000.,157u)}) {
        params.rivers=false;
        const TerrainModel land(params);
        const int level = levelForEdgeLength(land.radiusM(),19.);
        bool found = false;
        for (int attempt=0;attempt<20000 && !found;++attempt) {
            const Vec3d up = rng.direction();
            if (land.sampleAt(up).underWater()) continue;
            const NodeId node = nodeContaining(up,level);
            std::vector<PavementItem> items;
            scatterPavement(land,node,items);
            if (items.empty()) continue;
            found=true;
            const size_t count = items.size();
            scatterPavement(land,node,items);
            CHECK(items.size()==2*count);
            if (items.size()!=2*count) break;
            ChunkMesh mesh;
            ChunkMeshParams grid;
            grid.skirts=false;
            CHECK(landscapeResolution(land,node)==grid.resolution);
            buildChunkMesh(land,node,grid,mesh);
            for (size_t i=0;i<count;++i) {
                const auto& item = items[i];
                const auto& copy = items[i+count];
                CHECK(length(item.form.position-copy.form.position)==0.);
                CHECK(length(toDouble(item.form.up)-toDouble(copy.form.up))==0.);
                CHECK(item.form.scale==copy.form.scale && item.form.yawRad==copy.form.yawRad);
                CHECK(item.form.variant==copy.form.variant && item.kind==copy.kind && item.facet==copy.facet);
                CHECK(item.depthScale==copy.depthScale && item.heightScale==copy.heightScale && item.sink==copy.sink);
                CHECK(item.form.scale>=.025f && item.form.scale<=.4f);
                CHECK(item.depthScale>=.68f && item.depthScale<=1.14f);
                CHECK(item.heightScale>=.53f && item.heightScale<=1.32f);
                CHECK(item.sink>=.03f && item.sink<=.68f);
                CHECK(item.kind!=PavementKind::DryGrass || params.terrainKind==EPlanetTerrainKind::Desert);
                checkPavementFacet(mesh,item,worst);
            }
            contacts+=count;
        }
        CHECK(found);
    }
    CHECK(contacts>1000);
    CHECK(worst<.00001);
    std::printf("    %zu stones and tufts, worst error from the drawn surface %.5f mm\n",contacts,1000.*worst);
}

TEST(pavement_groups_fines_and_thins_towards_dune_crests) {
    const TerrainModel terrain(makeDesertParams(379550.,73u));
    const int level = levelForEdgeLength(terrain.radiusM(),19.);
    TestRandom rng(51512u);
    std::array<int,2> cells{},pieces{},coarse{};
    std::array<int,4> kinds{};
    int empty=0, full=0, bins=0;
    for (int trial=0;trial<5000 && (cells[0]<12 || cells[1]<12);++trial) {
        const Vec3d dir = rng.direction();
        const double province=terrain.duneProvinceAt(dir);
        if (province>.12 && province<.86) continue;
        const int erg = province>.5 ? 1 : 0;
        if (cells[erg]>=12 || terrain.sampleAt(dir).mountain>.10 || terrain.slopeDegAt(dir)>15.) continue;
        const auto node=nodeContaining(dir,level);
        std::vector<PavementItem> items;
        scatterPavement(terrain,node,items);
        std::array<int,64> pockets{};
        for (const auto& item:items) {
            const unsigned q = item.facet/2u;
            ++pockets[(q%32u)/4u+8u*(q/128u)];
            ++kinds[static_cast<unsigned>(item.kind)];
            if (item.kind==PavementKind::Block || item.kind==PavementKind::Stone) ++coarse[erg];
            ++pieces[erg];
        }
        if (!erg) {
            for (int count:pockets) {
                empty+=count<3;
                full+=count>20;
                ++bins;
            }
        }
        ++cells[erg];
    }
    CHECK(cells[0]==12 && cells[1]==12);
    CHECK(pieces[1]>100 && pieces[0]>2*pieces[1]);
    CHECK(coarse[0]>4*coarse[1]);
    for (int count:kinds) CHECK(count>12);
    CHECK(empty>bins/32 && full>bins/12);
    std::printf("    hardpan %d including %d coarse, dunes %d including %d coarse, %d sparse and %d rich pockets\n",
                pieces[0],coarse[0],pieces[1],coarse[1],empty,full);
}

TEST(pavement_preserves_dry_shingle_and_excludes_seabed_and_quarries) {
    const TerrainModel coast(makeOceanParams(510000.,89u));
    const int level=levelForEdgeLength(coast.radiusM(),19.);
    const auto shore=nodeContaining(normalized({.521108338893,.601357612698,.605652640369}),level);
    std::vector<PavementItem> grains;
    scatterPavement(coast,shore,grains);
    CHECK(grains.size()>25);
    for (const auto& item:grains) {
        CHECK(length(item.form.position)>coast.radiusM());
        CHECK(item.kind!=PavementKind::DryGrass);
    }
    TestRandom rng(332);
    int abyss=0;
    for (int i=0;i<100 && abyss<5;++i) {
        const auto up=rng.direction();
        if (coast.heightAt(up)>-120.) continue;
        grains.clear();
        scatterPavement(coast,nodeContaining(up,level),grains);
        CHECK(grains.empty());
        ++abyss;
    }
    CHECK(abyss==5);

    TerrainModel desert(makeDesertParams(379550.,73u));
    const auto dune=nodeContaining(normalized({.6,.5,.3}),levelForEdgeLength(desert.radiusM(),19.));
    const auto centre=nodeCenterDirection(dune);
    grains.clear();
    scatterPavement(desert,dune,grains);
    CHECK(!grains.empty());
    desert.addSite(centre,160.,32.,70.,35.,52.);
    grains.clear();
    scatterPavement(desert,dune,grains);
    CHECK(grains.empty());
}

TEST(pavement_keeps_fines_between_graded_footprints) {
    TerrainModel town(makeDesertParams(379550.,73u));
    const int level=levelForEdgeLength(town.radiusM(),19.);
    const auto node=nodeContaining(normalized({-.58581,-.75647,-.29083}),level);
    const auto centre=nodeCenterDirection(node);
    const auto east=normalized(cross({0.,0.,1.},centre));
    const auto north=cross(centre,east);
    const auto outside=nodeContaining(normalized(centre*town.radiusM()+east*82.),level);
    std::vector<PavementItem> old,verge,graded,nearby;
    scatterPavement(town,node,old);
    scatterPavement(town,outside,verge);
    TerrainModel::SitePadPatch pad;
    pad.halfX=28.;
    pad.halfY=28.;
    town.addMicroGradedSite(centre,north,145.,{pad});
    scatterPavement(town,node,graded);
    scatterPavement(town,outside,nearby);
    // The actor supplies building masks. Do not erase the gravel between
    // them just because an entire courtyard was graded or a site loaded.
    CHECK(graded.size()>30);
    CHECK(graded.size()<old.size());
    size_t chips=0;
    for (const auto& item:graded) if (item.kind==PavementKind::Chip) ++chips;
    CHECK(chips*10>graded.size()*9);
    CHECK(!verge.empty() && nearby.size()==verge.size());
    for (size_t i=0;i<std::min(nearby.size(),verge.size());++i) {
        CHECK(length(nearby[i].form.position-verge[i].form.position)<.000001);
        CHECK(nearby[i].form.variant==verge[i].form.variant);
    }
}

TEST(pavement_wash_line_is_additive_and_grounded) {
    constexpr const char* manifest = "Content/Terrain/Stamps/arden/arden_stamps_manifest.json";
    std::FILE* file = std::fopen("Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp", "rb");
    if (!file) {
        std::printf("    River check needs the optional Arden stamp bank.\n");
        return;
    }
    std::fclose(file);
    auto stamps = std::make_shared<StampBank>();
    CHECK(stamps->loadManifest(manifest));
    if (!stamps->isLoaded()) return;
    auto params = makeEarthlikeParams(640000.,42u);
    params.stampBank = stamps;
    const TerrainModel terrain(params);
    const auto up = normalized(Vec3d(.87315731833,.077609377014,-.481220409008));
    const auto east = normalized(cross(Vec3d(0.,0.,1.),up));
    const double angle = 164.*kPi/180.;
    const auto front = east*std::sin(angle)+cross(up,east)*std::cos(angle);
    const auto right = cross(front,up);
    const auto origin = up*(terrain.radiusM()+terrain.heightAt(up));
    std::vector<NodeId> cells;
    nodesWithinRange(up,terrain.radiusM(),levelForEdgeLength(terrain.radiusM(),19.),20.,cells);
    const auto same = [](const PavementItem& a, const PavementItem& b) {
        return a.kind==b.kind && a.facet==b.facet && a.depthScale==b.depthScale &&
               a.heightScale==b.heightScale && a.sink==b.sink && a.form.variant==b.form.variant &&
               a.form.scale==b.form.scale && a.form.yawRad==b.form.yawRad &&
               length(a.form.position-b.form.position)==0. &&
               length(toDouble(a.form.up)-toDouble(b.form.up))==0.;
    };
    double worst=0.;
    size_t stock=0, extra=0, nearBank=0;
    for (const auto& cell:cells) {
        std::vector<PavementItem> ordinary, on, repeat;
        scatterPavement(terrain,cell,ordinary);
        scatterPavement(terrain,cell,on,true);
        scatterPavement(terrain,cell,repeat,true);
        CHECK(on.size()>=ordinary.size() && repeat.size()==on.size());
        if (on.size()<ordinary.size() || repeat.size()!=on.size()) continue;
        stock+=ordinary.size();
        extra+=on.size()-ordinary.size();
        for (size_t i=0;i<ordinary.size();++i) CHECK(same(on[i],ordinary[i]));
        for (size_t i=0;i<on.size();++i) CHECK(same(on[i],repeat[i]));
        if (on.size()==ordinary.size()) continue;
        ChunkMesh mesh;
        ChunkMeshParams grid;
        grid.skirts=false;
        buildChunkMesh(terrain,cell,grid,mesh);
        for (size_t i=ordinary.size();i<on.size();++i) {
            const auto& stone=on[i];
            checkPavementFacet(mesh,stone,worst);
            CHECK(stone.kind==PavementKind::Stone);
            CHECK(stone.form.scale>=.132f && stone.form.scale<=.207f);
            const double above=length(stone.form.position)-terrain.radiusM();
            const auto w=3u*stone.facet;
            if (w+2u>=mesh.surfaceIndexCount) continue;
            const auto level=[&](unsigned k) { return double(mesh.waters[mesh.indices[w+k]]); };
            CHECK(std::min({level(0),level(1),level(2)})>=.5);
            CHECK(above>=std::min({level(0),level(1),level(2)})-.0111);
            CHECK(above<=std::max({level(0),level(1),level(2)})+.2401);
            const auto delta=stone.form.position-origin;
            if (std::abs(dot(delta,right))<.45 && dot(delta,front)>1. && dot(delta,front)<2.) ++nearBank;
        }
    }
    CHECK(worst<.00001);
    CHECK(stock>1000 && extra>0 && extra<stock/12u);
    CHECK(nearBank>0 && nearBank<=3);
    std::printf("    %zu unchanged shingle, %zu wash-line accents, %zu close, maximum gap %.6f mm\n",
                stock,extra,nearBank,worst*1000.);
}
