#include "PlanetGrassPages.h"
#include "PlanetGrassOffsets.h"
#include "PlanetCubeSphere.h"
#include "PlanetScatter.h"
#include "PlanetWoodland.h"
#include "TestHarness.h"

#include <algorithm>
#include <array>
#include <limits>

using namespace planet;

namespace {
using namespace planet::grass;
constexpr double radius = pageLevel == 16 ? 1280000. : 640000.; // a page as long on either size of world
constexpr uint8_t L = uint8_t(pageLevel);
constexpr uint32_t S = pageLevel == 16 ? 2 : 1;
constexpr int side = 1<<pageLevel;

TerrainModel fixtureTerrain() {
    auto params=makeEarthlikeParams(radius,42);
    params.rivers=false; // The tests provide the grid and flow samples directly.
    return TerrainModel(params);
}

PagePatch makePatch(NodeId id, double height, int n, bool rough=false) {
    PagePatch patch{id, nodeCenterDirection(id)*(radius+height),n,{}};
    const auto bounds = nodeBounds(id);
    for (int j=0; j<=n; ++j) for (int i=0; i<=n; ++i) {
        const double u = bounds.u0+bounds.size*(double(i)/n);
        const double v = bounds.v0+bounds.size*(double(j)/n);
        const Vec3d d = faceUvToDirection(id.face,u,v);
        const double h = height+(rough ? .23*std::sin(u*160000.)*std::cos(v*250000.) : 0.);
        patch.vertices.push_back({toFloat(d*(radius+h)-patch.origin),
            float(meadowSiteCorrection(d,radius,h)),.42f,0.f,.25f});
    }
    return patch;
}

struct Split {
    std::array<PagePatch,4> patches;
    explicit Split(NodeId id, double height, bool rough=false) {
        for (unsigned i=0; i<4; ++i)
            patches[i] = makePatch({id.face,pageLevel+1,id.x*2+(i&1),id.y*2+(i>>1)},height,8,rough);
    }
    PageSource borrow() const {
        return {{&patches[0], &patches[1], &patches[2], &patches[3]}};
    }
};

// Independent brute-force intersection with every actual outward triangle.
bool pointOnFace(const PagePatch& patch, Vec3d dir, Vec3d point, Vec3d normal) {
    const auto stride = size_t(patch.resolution)+1;
    const auto at = [&](size_t i) { return patch.origin+toDouble(patch.vertices[i].offset); };
    for (size_t j=0; j+1<stride; ++j) for (size_t i=0; i+1<stride; ++i) {
        const auto index = j*stride+i;
        const auto a = at(index);
        for (bool diagonal : {false,true}) {
            const auto b = at(index+(diagonal ? stride+1 : 1));
            const auto c = at(index+(diagonal ? stride : stride+1));
            const auto n = normalized(cross(b-a,c-a));
            const auto hit = dir*(dot(n,a)/dot(n,dir));
            if (dot(n,cross(b-a,hit-a))< -1.e-5 || dot(n,cross(c-b,hit-b))< -1.e-5 ||
                dot(n,cross(a-c,hit-c))< -1.e-5) continue;
            if (length(point-hit)<.00008 && length(n-normal)<1.e-6) return true;
        }
    }
    return false;
}

Vec3d rootCentre(const Page& page, const PageGroup& group) {
    return page.origin+toDouble(group.offset)+toDouble(group.normal)*.01;
}
} // namespace

// The game lays pages only if this holds for the living world as it really is; on the wrong size the field stood empty and nothing said so.
TEST(grass_pages_fit_the_finest_tile_of_the_living_world) {
    CHECK(pagesFit(levelForEdgeLength(kArdenRadiusM, 19.0)));
    CHECK(!pagesFit(pageLevel - 1));
    CHECK(!pagesFit(pageLevel + 2));
}

TEST(grass_pages_match_all_nested_fullfield_recipes) {
    size_t n=0;
    for (int type=0; type<3; ++type) {
        const auto full=grass::rootRecipe(type,8);
        CHECK(full.size()==97);
        if (full.size()!=97) return;
        for (int d=1; d<=8; ++d) {
            const auto recipe=grass::rootRecipe(type,d);
            CHECK(recipe.size()==size_t(grass::roots[d]));
            int count[3]{};
            int first[3]={0,64,89};
            int lastLayer=10;
            for (const auto& p : recipe) {
                CHECK(p.layer>=lastLayer && p.layer<=12);
                if (p.layer<10 || p.layer>12) return;
                lastLayer=p.layer;
                CHECK(p.rank==count[p.layer-10]++);
                const int source=first[p.layer-10]+p.rank;
                if (source>=97) { CHECK(false); return; }
                const auto& original=full[size_t(source)];
                CHECK(length(toDouble(original.offset)-toDouble(p.offset))==0.);
                CHECK(p.width==original.width && p.height==original.height && p.spin==original.spin);
                CHECK(p.width>0.f && p.height>0.f && p.offset.z==-.02f);
                CHECK(std::abs(p.offset.x)<=1.2f && std::abs(p.offset.y)<=1.2f);
                ++n;
            }
            CHECK(count[0]==8*d && count[1]==grass::roots[d]-9*d && count[2]==d);
        }
    }
    CHECK(n==1308);
    CHECK(grass::rootRecipe(-1,1).empty() && grass::rootRecipe(3,1).empty());
    CHECK(grass::rootRecipe(1,0).empty() && grass::rootRecipe(1,9).empty());
    // First glTF anchor was (0.122038559, -.020, -.749869776).
    const auto first=grass::rootRecipe(0,1);
    if (first.empty()) { CHECK(false); return; }
    CHECK_NEAR(first[0].offset.x,.122038559,1.e-7);
    CHECK_NEAR(first[0].offset.y,.749869776,1.e-7);
    CHECK_NEAR(first[0].spin,-3.87955165,1.e-6);
}

TEST(grass_pages_keep_native_rounded_area_on_all_faces) {
    const TerrainModel terrain=fixtureTerrain();
    CHECK(levelForEdgeLength(radius,19.)==L+1);
    // 4x4 L17 nodes of 26^2 candidates, 2x2 L16 of 32^2, one L15 of 36^2.
    constexpr double perTile=(16.*26*26+4.*32*32+36.*36)/(grass::pageSide*grass::pageSide);
    double total=0.,rounded=0.;
    grass::Page page;
    for (uint8_t face=0; face<6; ++face) for (uint32_t px : {0u,16384u*S,32768u*S-1})
    for (uint32_t py : {0u,16384u*S,32768u*S-1}) {
        const NodeId id{face,L,px,py};
        const auto patch=makePatch(id,180.,12);
        CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(patch),page));
        CHECK(page.node==id);
        CHECK_NEAR(length(page.east),1.,1.e-10);
        CHECK_NEAR(dot(page.east,normalized(page.origin)),0.,1.e-10);
        const auto bounds=nodeBounds(id);
        double expected=0.;
        for (int y=0; y<grass::pageSide; ++y) for (int x=0; x<grass::pageSide; ++x) {
            const auto d=faceUvToDirection(face,bounds.u0+bounds.size*(x+.5)/grass::pageSide,
                                               bounds.v0+bounds.size*(y+.5)/grass::pageSide);
            const auto g=groundGrowthAt(d*radius,42,0.,.25);
            expected+=g.grassChance*perTile;
        }
        CHECK_NEAR(page.requested,expected,.002);
        uint32_t count=0;
        int prior=-1;
        for (const auto& group : page.groups) {
            const int idInPage=(group.tile*3+group.type)*256+group.copy;
            CHECK(idInPage>prior);
            prior=idInPage;
            CHECK(nodeContaining(rootCentre(page,group),L)==id);
            count+=uint32_t(grass::rootRecipe(group.type,group.level).size());
        }
        CHECK(count==page.rootCount);
        total+=expected;rounded+=count;
    }
    CHECK_NEAR(rounded/total,1.,.005);
}

TEST(grass_pages_use_the_shifted_triangle_even_across_child_boundaries) {
    const TerrainModel terrain=fixtureTerrain();
    int crossed=0;
    for (uint8_t face=0; face<6; ++face) {
        const NodeId id{face,L,17632*S,30401*S};
        const Split split(id,173.,true);
        grass::Page page;
        CHECK(grass::buildPage(terrain,id,split.borrow(),page));
        const auto bounds=nodeBounds(id);
        for (const auto& g : page.groups) {
            const int x=g.tile%grass::pageSide, y=g.tile/grass::pageSide;
            const int gx=(face*side+int(id.x))*grass::pageSide+x, gy=int(id.y)*grass::pageSide+y;
            const auto hash=grass::key(gx,gy,42);
            const auto choice=mix64(hash^((g.type+1)*0x9E3779B97F4A7C15ull));
            const auto plan=grass::offsets::plan(gx,gy,g.type,g.copy,choice);
            CHECK(g.spin==float(plan.spin));
            const double u=x+.5+plan.offset.x,v=y+.5+plan.offset.y;
            const int owner=int(u>=.5*grass::pageSide)+2*int(v>=.5*grass::pageSide);
            crossed+=int(owner!=(int(x>=grass::pageSide/2)+2*int(y>=grass::pageSide/2)));
            auto ray=faceUvToDirection(face,bounds.u0+bounds.size*u/grass::pageSide,
                                            bounds.v0+bounds.size*v/grass::pageSide);
            CHECK(pointOnFace(split.patches[owner],ray,rootCentre(page,g),toDouble(g.normal)));
            CHECK(g.width>0.f && g.height>0.f && g.soil[0]>=0.f && g.soil[0]<=1.f);
        }
    }
    // (A tuft stays in its own square. Only an odd count has a middle square that lies on both children.)
    CHECK(grass::pageSide%2 ? crossed>100 : crossed==0);
}

TEST(grass_pages_reuse_ids_across_coarse_and_fine_terrain) {
    const TerrainModel terrain=fixtureTerrain();
    const NodeId id=nodeContaining(kArdenValley,L);
    const auto coarse=makePatch({id.face,uint8_t(L-1),id.x/2,id.y/2},180.,8);
    const auto regular=makePatch(id,180.,16);
    const Split split(id,200.);
    grass::Page a,b;
    CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(coarse),a));
    CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(regular),b));
    const auto* storage=b.groups.data();
    CHECK(!a.groups.empty() && a.groups.size()==b.groups.size() && a.rootCount==b.rootCount);
    CHECK(grass::buildPage(terrain,id,split.borrow(),b));
    CHECK(storage==b.groups.data());
    CHECK(a.groups.size()==b.groups.size() && a.rootCount==b.rootCount);
    for (size_t i=0; i<std::min(a.groups.size(),b.groups.size()); ++i) {
        const auto& left=a.groups[i];const auto& right=b.groups[i];
        CHECK(left.tile==right.tile && left.type==right.type && left.level==right.level && left.copy==right.copy);
        CHECK(left.spin==right.spin);
        const auto p=rootCentre(a,left),q=rootCentre(b,right);
        CHECK(length(normalized(p)-normalized(q))*radius<.0001);
        CHECK_NEAR(length(q)-length(p),20.,.0001);
    }
}

// Under a gorge wall the vertices of a coarse patch stand a ten-thousandth of a
// cell off their own line. The page was refused, and with it all grass of the
// session. Every tile centre lies on a grid line here: the worst case.
TEST(grass_pages_bear_vertices_a_little_off_their_line) {
    const TerrainModel terrain=fixtureTerrain();
    const NodeId id=nodeContaining(kArdenValley,L);
    const int n=2*grass::pageSide, stride=n+1;
    const auto shifted=[&](double share) {
        auto patch=makePatch(id,180.,n);
        for (int j=0; j<=n; ++j) {
            auto& v=patch.vertices[size_t(j*stride+13)];
            v.offset=toFloat(toDouble(v.offset)+(toDouble(patch.vertices[size_t(j*stride+14)].offset)-toDouble(v.offset))*share);
        }
        return patch;
    };
    grass::Page plain,page;
    const auto straight=makePatch(id,180.,n);
    CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(straight),plain));
    for (double share : {1.e-4,3.e-4,3.e-3}) {
        const auto patch=shifted(share);
        CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(patch),page));
        CHECK(page.groups.size()==plain.groups.size() && page.miss<=share*1.1);
    }
    const auto broken=shifted(.2);
    CHECK(!grass::buildPage(terrain,id,grass::PageSource::whole(broken),page));
    CHECK(page.why[0]!=0 && page.miss>.01 && page.groups.empty());
}

TEST(grass_pages_reject_partial_frontiers_and_reuse_empty_output) {
    const TerrainModel terrain=fixtureTerrain();
    const NodeId id=nodeContaining(kArdenValley,L);
    auto patch=makePatch(id,180.,8);
    auto src=grass::PageSource::whole(patch);
    grass::Page page;
    CHECK(grass::buildPage(terrain,id,src,page));
    CHECK(!page.groups.empty());
    const auto* storage=page.groups.data();
    const auto rejects=[&](NodeId pageId, const grass::PageSource& source) {
        CHECK(!grass::buildPage(terrain,pageId,source,page));
        CHECK(page.groups.empty() && page.rootCount==0 && page.requested==0.);
        CHECK(page.groups.data()==storage);
    };
    rejects(id,{});
    rejects({id.face,uint8_t(L-1),id.x/2,id.y/2},src);
    rejects({id.face,uint8_t(L),id.x+1,id.y},src);
    rejects({6,uint8_t(L),id.x,id.y},src);
    const Split split(id,180.);
    auto kids=split.borrow();
    kids.quadrants[0]=nullptr;
    rejects(id,kids);
    kids=split.borrow();
    std::swap(kids.quadrants[1],kids.quadrants[2]);
    rejects(id,kids);
    kids=split.borrow();kids.quadrants[2]=&patch;rejects(id,kids);
    patch.vertices.back().density=std::numeric_limits<float>::quiet_NaN();
    rejects(id,src);
    patch.vertices.pop_back();rejects(id,src);
    patch=makePatch(id,180.,8);
    for (auto& v : patch.vertices) v.density=0.;
    CHECK(grass::buildPage(terrain,id,src,page));
    CHECK(page.node==id && page.groups.empty() && page.rootCount==0 && page.requested==0.);
    CHECK(page.groups.data()==storage);
    for (auto& v : patch.vertices) v.offset={};
    rejects(id,src);
}

TEST(grass_pages_preserve_full_copies_and_centre_soil) {
    const auto terrain=fixtureTerrain();
    const NodeId id{1,L,2842*S,18431*S};
    auto patch=makePatch(id,145.,12);
    // Exercise the full-copy path independently of Arden's usual suitability.
    for (auto& v : patch.vertices) {
        v.density*=3.5f;
        v.pasture=0.f;
    }
    grass::Page page;
    CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(patch),page));
    const auto bounds=nodeBounds(id);
    size_t cursor=0;
    for (int y=0; y<grass::pageSide; ++y) for (int x=0; x<grass::pageSide; ++x) {
        const auto d=faceUvToDirection(id.face,bounds.u0+bounds.size*(x+.5)/grass::pageSide,
                                               bounds.v0+bounds.size*(y+.5)/grass::pageSide);
        const auto growth=groundGrowthAt(d*radius,42,0.,.25);
        const auto target=3.5*growth.grassChance*16208./(grass::pageSide*grass::pageSide);
        const auto key=grass::key((side+int(id.x))*grass::pageSide+x,int(id.y)*grass::pageSide+y,42);
        const auto choice=mix64(key^0x9E3779B97F4A7C15ull);
        const auto dry=1.-smoothstep(.2,.6,terrain.climateAt(d,145.).moisture);
        const auto age=.52*hashToUnit(mix64(key^0xDABE69AF41ull))+.48*growth.senescence;
        grass::groups(target,choice,[&](int level,int copy) {
            CHECK(cursor<page.groups.size());
            if (cursor>=page.groups.size()) return;
            const auto& g=page.groups[cursor++];
            CHECK(g.type==0 && g.level==level && g.copy==copy && g.tile==y*grass::pageSide+x);
            CHECK_NEAR(g.soil[0],dry,1.e-6);
            CHECK_NEAR(g.soil[1],growth.shade,1.e-6);
            CHECK_NEAR(g.soil[2],growth.phase,1.e-6);
            CHECK_NEAR(g.soil[3],age,1.e-6);
            CHECK_NEAR(g.width,growth.grassSpread,1.e-6);
            CHECK_NEAR(g.height,growth.grassHeight,1.e-6);
        });
    }
    CHECK(cursor==page.groups.size() && cursor>2*grass::pageSide*grass::pageSide);
}

TEST(grass_pages_forest_shelter_is_applied_once) {
    const auto terrain=fixtureTerrain();
    const NodeId id=nodeContaining(kArdenValley,L);
    auto patch=makePatch(id,170.,8);
    for (auto& v : patch.vertices) { v.forest=.92f; v.pasture=1.f; }
    const auto src=grass::PageSource::whole(patch);
    grass::Page open,understory;
    CHECK(grass::buildPage(terrain,id,src,open,false));
    CHECK(grass::buildPage(terrain,id,src,understory,true));
    CHECK(understory.rootCount<open.rootCount);
    const auto b=nodeBounds(id);
    double with=0.,without=0.;
    for (int y=0; y<grass::pageSide; ++y) for (int x=0; x<grass::pageSide; ++x) {
        const auto d=faceUvToDirection(id.face,b.u0+b.size*(x+.5)/grass::pageSide,
                                               b.v0+b.size*(y+.5)/grass::pageSide);
        auto growth=groundGrowthAt(d*radius,42,.92f,.25);
        without+=growth.grassChance*16208./(grass::pageSide*grass::pageSide);
        shelterForestFloor(growth,d*radius,42,.92f);
        with+=growth.grassChance*16208./(grass::pageSide*grass::pageSide);
    }
    CHECK_NEAR(open.requested,without,.002);
    CHECK_NEAR(understory.requested,with,.002);
    for (const auto& g : understory.groups) CHECK(g.type==1 || g.type==2);
}

TEST(grass_pages_fit_one_common_tangent_and_settle_only_on_convex_ground) {
    const TerrainModel terrain=fixtureTerrain();
    const NodeId id{0,L,16384*S,16384*S};
    const auto up=nodeCenterDirection(id);
    const auto east=normalized(cross({0.,0.,1.},up)), north=cross(up,east);
    for(double bend : {-.015,0.,.015}) {
        auto patch=makePatch(id,180.,32);
        for (auto& vertex : patch.vertices) {
            const auto p=patch.origin+toDouble(vertex.offset);
            const auto x=dot(east,p), y=dot(north,p);
            vertex.offset=toFloat(p+normalized(p)*(bend*(x*x+y*y))-patch.origin);
        }
        grass::Page page;
        CHECK(grass::buildPage(terrain,id,grass::PageSource::whole(patch),page));
        int checked=0;
        for(const auto& g:page.groups) {
            const auto p=page.origin+toDouble(g.offset);
            const auto x=dot(east,p), y=dot(north,p);
            if (x*x+y*y>36.) continue;
            const auto expected=normalized(up-(east*x+north*y)*(2.*bend));
            const auto gap=radius+180.+bend*(x*x+y*y)-length(p);
            CHECK(dot(expected,toDouble(g.normal))>.9999);
            if (bend<0.) CHECK(gap>.019 && gap<.045);
            if (bend==0.) CHECK_NEAR(gap,.01,.00001);
            if (bend>0.) CHECK(gap>0. && gap<.012);
            ++checked;
        }
        CHECK(checked>20);
    }
}
