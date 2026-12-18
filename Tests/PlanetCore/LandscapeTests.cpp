#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetPreview.h"
#include "PlanetStamps.h"
#include "TestHarness.h"

#include <memory>

using namespace planet;

namespace {

std::vector<GroundMix> mixFromSurface(const TerrainModel& t,const ChunkMesh& mesh) {
    std::vector<GroundMix> result;
    for (size_t v = 0; v < mesh.surfaceVertexCount; ++v) {
        const Vec3d at = normalized(mesh.origin + toDouble(mesh.positions[v]));
        const double angle = std::acos(clampd(dot(at,toDouble(mesh.normals[v])),-1.,1.))*180./kPi;
        TerrainSample s;
        s.heightM=mesh.heights[v];
        s.waterHeightM=mesh.waters[v];
        mesh.masks[v].applyToGround(s);
        result.push_back(groundMixAt(t,at,s,angle));
    }
    return result;
}

void checkGrid(const TerrainModel& t,const NodeId node,int n,bool skirts) {
    ChunkMesh mesh;
    buildChunkMesh(t,node,{n,skirts},mesh);
    CHECK(mesh.masks.size()==mesh.positions.size());
    CHECK(mesh.masks.size()==mesh.normals.size());
    CHECK(mesh.masks.size()==mesh.waters.size());
    CHECK(mesh.surfaceVertexCount==static_cast<unsigned>((n+1)*(n+1)));
    if (mesh.masks.size()!=mesh.positions.size()) return;
    const auto bounds=nodeBounds(node);
    for(int y=0;y<=n;++y) for(int x=0;x<=n;++x) {
        const Vec3d up=faceUvToDirection(node.face,bounds.u0+bounds.size*x/n,bounds.v0+bounds.size*y/n);
        const auto sample=t.sampleAt(up,chunkMinWavelengthM(node,t.radiusM(),n));
        const auto k=y*(n+1)+x;
        CHECK_NEAR(mesh.heights[k],sample.heightM,.001);
        CHECK_NEAR(mesh.masks[k].mountain,sample.mountain,1.e-6);
        CHECK_NEAR(mesh.masks[k].flow,sample.flowMask*255.,.501);
        CHECK_NEAR(mesh.masks[k].talus,sample.talusMask*255.,.501);
        CHECK_NEAR(mesh.masks[k].wear,sample.wearMask*255.,.501);
        CHECK_NEAR(mesh.masks[k].strata,sample.strataMask*255.,.501);
        CHECK_NEAR(mesh.masks[k].stampWeight,sample.stampWeight,1.e-6);
        CHECK_NEAR(mesh.masks[k].riverDistanceM,sample.riverDistanceM,1.e-6*(1.+sample.riverDistanceM));
    }

    // The visible map now comes from the terrain survey, independent of
    // the vertex grid. Check interior texels against their own footprint.
    const int side=chunkDetailResolution(node,t.radiusM(),{n,skirts});
    CHECK(side==(mesh.cellSizeM<25. ? 64 : 128));
    ChunkDetail detail;
    buildChunkDetail(t,node,side,detail);
    CHECK(detail.size==side);
    CHECK(detail.texels.size()==4u*side*side);
    CHECK(detail.erosionTexels.size()==(t.hasActiveStamps()?4u*side*side:0u));
    const double step=bounds.size/(side-1);
    const double wave=1.2*nodeEdgeLengthM(node,t.radiusM())/(side-1);
    const auto direction=[&](int x,int y) {
        return faceUvToDirection(node.face,bounds.u0+step*x,bounds.v0+step*y);
    };
    const auto point=[&](int x,int y) {
        const auto dir=direction(x,y);
        return dir*(t.radiusM()+t.sampleAt(dir,wave).heightM);
    };
    for (int y : {1,side/2,side-2}) for (int x : {1,side/2,side-2}) {
        const auto i=4*(y*side+x);
        const auto up=direction(x,y);
        const auto sample=t.sampleAt(up,wave);
        const auto normal=normalized(cross(point(x+1,y)-point(x-1,y),point(x,y+1)-point(x,y-1)));
        CHECK_NEAR(detail.texels[i],128.+127.*dot(normal,detail.east),.503);
        CHECK_NEAR(detail.texels[i+1],128.+127.*dot(normal,detail.north),.503);
        const auto m=groundDetailAt(t,up,sample,std::acos(clampd(dot(normal,up),-1.,1.))*180./kPi);
        CHECK_NEAR(detail.texels[i+2],255.*(m.snow<.999 ? m.rock/(1.-m.snow) : 1.),.503);
        CHECK_NEAR(detail.texels[i+3],255.*(t.params().living ? m.snow : m.dryness),.503);
        if (t.hasActiveStamps()) {
            CHECK_NEAR(detail.erosionTexels[i],sample.flowMask*255.,.501);
            CHECK_NEAR(detail.erosionTexels[i+1],sample.talusMask*255.,.501);
            CHECK_NEAR(detail.erosionTexels[i+2],sample.wearMask*255.,.501);
            CHECK_NEAR(detail.erosionTexels[i+3],sample.strataMask*255.,.501);
        }
    }
}

} // namespace

TEST(landscape_final_maps_match_survey_and_erosion) {
    const TerrainModel dry(makeDesertParams(380000.,73));
    checkGrid(dry,{1,6,4,42},32,true);
    const TerrainModel snow(makeAlpineParams(210000.,79));
    checkGrid(snow,{5,4,0,0},64,false);
    CHECK(landscapeResolution(snow,nodeContaining(kArdenValley,15))==32);
    CHECK(landscapeResolution(snow,nodeContaining(kArdenValley,1))==32);
    const TerrainModel home(makeEarthlikeParams(640000.,42));
    checkGrid(home,{3,8,101,171},32,false);
    checkGrid(home,nodeContaining(kArdenValley,16),32,true);
}

TEST(landscape_refines_the_summit_without_changing_valley_collisions) {
    const char* manifest="Content/Terrain/Stamps/arden/arden_stamps_manifest.json";
    std::FILE* file=std::fopen("Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp","rb");
    if (!file) { std::printf("    Local Arden stamp bank unavailable.\n"); return; }
    std::fclose(file);
    auto bank=std::make_shared<StampBank>();
    CHECK(bank->loadManifest(manifest));
    auto params=makeEarthlikeParams(640000.,42);
    params.stampBank=bank;
    const TerrainModel t(params);
    CHECK(t.hasActiveStamps());
    const Vec3d east=normalized(cross({0.,0.,1.},kArdenValley));
    const Vec3d north=cross(kArdenValley,east);
    const Vec3d top=normalized(kArdenValley*t.radiusM()+east*9883.+north*2465.);
    const auto node=nodeContaining(top,8);
    const int n=landscapeResolution(t,node);
    CHECK(n==64);
    checkGrid(t,node,n,true);
    for (int i=9;i<19;++i) {
        CHECK(landscapeResolution(t,nodeContaining(top,i))==32);
        CHECK(landscapeResolution(t,nodeContaining(kArdenValley,i))==32);
    }
    // Compare the interpolated height at the same 16,384 off-grid
    // locations against the full terrain evaluation. Match the diagonal
    // of the tessellation used for the actual surface.
    const auto b=nodeBounds(node);
    double error[2]={};
    for (int pass=0;pass<2;++pass) {
        const int resolution=pass==0 ? 32 : n;
        ChunkMesh mesh;
        buildChunkMesh(t,node,{resolution,false},mesh);
        for(int y=0;y<128;++y) for(int x=0;x<128;++x) {
            const double u=(x+.21)/128.,v=(y+.64)/128.;
            const double h=t.heightAt(faceUvToDirection(node.face,b.u0+b.size*u,b.v0+b.size*v));
            const int i=int(u*resolution),j=int(v*resolution);
            const double a=u*resolution-i,d=v*resolution-j;
            const int side=resolution+1,p=j*side+i;
            const auto& z=mesh.heights;
            const double height=z[p]*(1.-std::max(a,d))+z[p+side+1]*std::min(a,d)
                +z[p+1]*std::max(0.,a-d)+z[p+side]*std::max(0.,d-a);
            error[pass]+=std::abs(height-h);
        }
    }
    std::printf("    Arden 344 summit mean absolute error %.2fm -> %.2fm\n",error[0]/16384.,error[1]/16384.);
    CHECK(error[1]<error[0]*.85);
}


TEST(landscape_ground_masks_preserve_rivers_and_partial_stamp_weight) {
    SurfaceMasks masks;
    masks.mountain=.25f;
    masks.flow=204; masks.talus=71; masks.wear=237; masks.strata=39;
    masks.stampWeight=.37f;
    masks.riverDistanceM=57.25f;
    TerrainSample s;
    s.heightM=314.; s.waterHeightM=17.;
    masks.applyToGround(s);
    CHECK(s.heightM==314. && s.waterHeightM==17.);
    CHECK(s.mountain==masks.mountain);
    CHECK(s.riverDistanceM==57.25);
    CHECK(s.stampWeight==masks.stampWeight);
    CHECK_NEAR(s.flowMask,204./255.,1.e-7);
    CHECK_NEAR(s.wearMask,237./255.,1.e-7);
    CHECK_NEAR(s.talusMask,71./255.,1.e-7);
    CHECK_NEAR(s.strataMask,39./255.,1.e-7);
    SurfaceMasks{}.applyToGround(s);
    CHECK(s.riverDistanceM==1.e9);
    CHECK(s.stampWeight==0.f);
    CHECK(s.flowMask==0.f && s.wearMask==0.f && s.talusMask==0.f && s.strataMask==0.f);
}

TEST(landscape_valley_forest_matches_scatter_inputs_at_displayed_resolution) {
    const char* manifest="Content/Terrain/Stamps/arden/arden_stamps_manifest.json";
    std::FILE* file=std::fopen("Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp","rb");
    if (!file) { std::printf("    Local Arden stamp bank unavailable.\n"); return; }
    std::fclose(file);
    auto bank=std::make_shared<StampBank>();
    CHECK(bank->loadManifest(manifest));
    auto params=makeEarthlikeParams(640000.,42);
    params.stampBank=bank;
    const TerrainModel t(params);
    const auto east=normalized(cross({0.,0.,1.},kArdenValley));
    const auto north=cross(kArdenValley,east);
    const auto view=normalized(kArdenValley*t.radiusM()+east*8400.-north*900.);
    // The lower hill in #344, approaching the grove on the west side.
    const auto node=nodeContaining(view,11);
    const int n=landscapeResolution(t,node);
    ChunkMesh mesh;
    buildChunkMesh(t,node,{n,true},mesh);
    const auto actual=mixFromSurface(t,mesh);
    const auto bounds=nodeBounds(node);
    const double wave=chunkMinWavelengthM(node,t.radiusM(),n);
    int corrected=0;
    for (int y=0;y<=n;++y) for (int x=0;x<=n;++x) {
        const auto k=y*(n+1)+x;
        const auto dir=faceUvToDirection(node.face,bounds.u0+bounds.size*x/n,bounds.v0+bounds.size*y/n);
        const auto sample=t.sampleAt(dir,wave);
        const auto slope=std::acos(clampd(dot(dir,toDouble(mesh.normals[k])),-1.,1.))*180./kPi;
        const auto expected=groundMixAt(t,dir,sample,slope);
        // Flow, talus and exposure are packed as bytes. The smooth forest
        // response can amplify a half-byte quantization error.
        CHECK_NEAR(actual[k].forest,expected.forest,.025);
        CHECK_NEAR(actual[k].forestFloor,expected.forestFloor,.025);
        TerrainSample bare;
        bare.heightM=sample.heightM;
        bare.waterHeightM=sample.waterHeightM;
        bare.mountain=sample.mountain;
        corrected+=std::abs(forestCoverAt(t,dir,bare,slope)-expected.forest)>.10;
    }
    // Guard against replacing the fixture with a uniformly treeless tile.
    CHECK(corrected>10);
}

TEST(landscape_riparian_cover_matches_the_visible_bank) {
    const char* manifest="Content/Terrain/Stamps/arden/arden_stamps_manifest.json";
    std::FILE* file=std::fopen("Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp","rb");
    if (!file) { std::printf("    Local Arden stamp bank unavailable.\n"); return; }
    std::fclose(file);
    auto bank=std::make_shared<StampBank>();
    CHECK(bank->loadManifest(manifest));
    auto params=makeEarthlikeParams(640000.,42);
    params.stampBank=bank;
    const TerrainModel t(params);
    // The two banks of #376 at the same angular resolution as a visible hillside.
    const auto view=normalized(Vec3d(.87315731833,.077609377014,-.481220409008));
    const auto node=nodeContaining(view,11);
    const int n=landscapeResolution(t,node);
    ChunkMesh mesh;
    buildChunkMesh(t,node,{n,true},mesh);
    const auto actual=mixFromSurface(t,mesh);
    const auto bounds=nodeBounds(node);
    const double wave=chunkMinWavelengthM(node,t.radiusM(),n);
    int affected=0;
    for (int y=0;y<=n;++y) for (int x=0;x<=n;++x) {
        const auto k=y*(n+1)+x;
        const auto dir=faceUvToDirection(node.face,bounds.u0+bounds.size*x/n,bounds.v0+bounds.size*y/n);
        auto s=t.sampleAt(dir,wave);
        const auto slope=std::acos(clampd(dot(dir,toDouble(mesh.normals[k])),-1.,1.))*180./kPi;
        const double expected=forestCoverAt(t,dir,s,slope);
        CHECK_NEAR(actual[k].forest,expected,.025);
        s.riverDistanceM=1.e9;
        affected+=std::abs(expected-forestCoverAt(t,dir,s,slope))>.1;
    }
    CHECK(affected>100);
}
