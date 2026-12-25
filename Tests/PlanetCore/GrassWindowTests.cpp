// The page query is deterministic for a complete shown frontier. A temporary
// hole or a request budget failure must never replace the last complete list.
#include "PlanetGrassWindow.h"
#include "PlanetCubeSphere.h"
#include "TestHarness.h"
#include <algorithm>
#include <limits>

using namespace planet;
namespace {
namespace fg=planet::grass;
constexpr int L=fg::pageLevel;
constexpr unsigned mid=1u<<(L-1);
constexpr double radius=L==16 ? 1280000. : 640000.; // a page as long on either size of world
fg::PagePatch fieldQuad(NodeId id,int resolution=1,double height=0.,float density=1.f) {
    const auto b=nodeBounds(id);
    fg::PagePatch p{id,nodeCenterDirection(id)*radius,resolution,{}};
    for(int y=0;y<=resolution;++y) for(int x=0;x<=resolution;++x) {
        const auto v=faceUvToDirection(id.face,b.u0+b.size*x/resolution,b.v0+b.size*y/resolution);
        p.vertices.push_back({toFloat(v*(radius+height)-p.origin),density,.5f,.2f,.5f});
    }
    return p;
}
fg::PageWindow overhead() {
    return {{{0.,0.,radius+550.},{0.,0.,-1.},{0.,1.,0.},{1.,0.,0.},90.,16./9.},0.,0.,0.,0.,4.};
}
}

TEST(field_window_orders_coarse_pages_and_refuses_partial_results) {
    auto w=overhead();
    auto patch=fieldQuad({4,uint8_t(L-2),mid/4,mid/4});
    auto west=fieldQuad({4,uint8_t(L-2),mid/4-1,mid/4},3);
    std::vector<const fg::PagePatch*> p{&patch,&west};
    std::vector<fg::PageRequest> a,b;
    CHECK(fg::visiblePages(p,w,32,a)==fg::PageResult::Ready);
    CHECK(a.size()==32);
    std::reverse(p.begin(),p.end());
    CHECK(fg::visiblePages(p,w,32,b)==fg::PageResult::Ready);
    CHECK(b.size()==a.size());
    for(size_t i=0;i<std::min(a.size(),b.size());++i) {
        CHECK(a[i].page==b[i].page);
        CHECK(a[i].page.level==L);
        for(auto source:a[i].source.quadrants) CHECK(source==(a[i].page.x<mid?&west:&patch));
        if(i) CHECK(a[i].distanceM>=a[i-1].distanceM);
    }
    CHECK(fg::visiblePages(p,w,31,b)==fg::PageResult::Overflow);
    CHECK(b.empty());
    p.push_back(nullptr);
    CHECK(fg::visiblePages(p,w,100,a)==fg::PageResult::Incomplete);
    CHECK(a.empty());
    p.pop_back();
    auto bad=fieldQuad({4,uint8_t(L-1),mid/2,mid/2});
    p.push_back(&bad);
    CHECK(fg::visiblePages(p,w,100,a)==fg::PageResult::Incomplete);
    CHECK(a.empty());
}

TEST(field_window_attaches_fine_contacts_in_quadrant_order) {
    auto w=overhead();
    fg::PagePatch children[4];
    std::vector<const fg::PagePatch*> p;
    for(unsigned q:{1u,3u,0u,2u}) {
        children[q]=fieldQuad({4,uint8_t(L+1),2*mid+(q&1),2*mid+(q>>1)},4);
        p.push_back(&children[q]);
    }
    std::vector<fg::PageRequest> pages;
    CHECK(fg::visiblePages(p,w,1,pages)==fg::PageResult::Ready);
    CHECK(pages.size()==1);
    if(pages.size()==1) {
        for(unsigned q=0;q<4;++q) CHECK(pages.front().source.quadrants[q]==&children[q]);
    }
    p.pop_back();
    CHECK(fg::visiblePages(p,w,5,pages)==fg::PageResult::Incomplete);
    CHECK(pages.empty());
}

TEST(field_window_uses_the_shown_terrain_as_a_sightline_guard) {
    fg::PageWindow w{{{0.,0.,radius+15.},{1.,0.,0.},{0.,1.,0.},{0.,0.,1.},88.,16./9.},0.,0.,0.,0.,4.};
    auto near=fieldQuad({4,uint8_t(L),mid-1,mid});
    auto far=fieldQuad({4,uint8_t(L),mid+33,mid});
    auto hill=fieldQuad({4,uint8_t(L-1),mid/2+4,mid/2},8,70.,0.f);
    auto left=fieldQuad({4,uint8_t(L-1),mid/2+4,mid/2-1},8,70.,0.f);
    auto side=fieldQuad({4,uint8_t(L),mid+22,mid+26});
    std::vector<fg::PageRequest> rows;
    std::vector<const fg::PagePatch*> p{&near,&far,&side};
    const auto has=[&](const fg::PagePatch& expected){
        return std::any_of(rows.begin(),rows.end(),[&](auto& r){return r.page==expected.node;});
    };
    CHECK(fg::visiblePages(p,w,16,rows)==fg::PageResult::Ready);
    CHECK(has(far)); CHECK(!has(side));
    p.push_back(&hill); p.push_back(&left);
    CHECK(fg::visiblePages(p,w,16,rows)==fg::PageResult::Ready);
    CHECK(!has(far));
    p.pop_back();
    CHECK(fg::visiblePages(p,w,16,rows)==fg::PageResult::Ready);
    CHECK(has(far));
    p.push_back(&left);
    w.verticalM=180.; w.turnRad=.25; w.nearM=48.;
    CHECK(fg::visiblePages(p,w,16,rows)==fg::PageResult::Ready);
    CHECK(has(far));CHECK(has(near));CHECK(has(side));
}

TEST(field_window_reports_bad_camera_and_mesh_data) {
    auto w=overhead();
    std::vector<fg::PageRequest> rows;
    auto patch=fieldQuad({4,uint8_t(L),mid,mid},2,0.,0.f);
    std::vector<const fg::PagePatch*> p{&patch};
    CHECK(fg::visiblePages(p,w,8,rows)==fg::PageResult::Ready);
    CHECK(rows.empty());
    w.turnRad=-1.;
    CHECK(fg::visiblePages(p,w,8,rows)==fg::PageResult::Invalid);
    w=overhead();w.lens.forward=w.lens.up;
    CHECK(fg::visiblePages(p,w,8,rows)==fg::PageResult::Invalid);
    w=overhead();patch.vertices[2].density=std::numeric_limits<float>::infinity();
    CHECK(fg::visiblePages(p,w,8,rows)==fg::PageResult::Invalid);
    patch.vertices.erase(patch.vertices.begin());
    CHECK(fg::visiblePages(p,w,8,rows)==fg::PageResult::Invalid);
    CHECK(rows.empty());
}

TEST(field_region_contains_all_directions_and_uses_physical_contact_height) {
    std::vector<fg::PageRequest> out;
    fg::FieldRegion region{{0.,0.,radius+1.7},radius,55.,6.};
    auto a=fieldQuad({4,uint8_t(L-2),mid/4,mid/4},16);
    auto b=fieldQuad({4,uint8_t(L-2),mid/4-1,mid/4},16);
    std::vector<const fg::PagePatch*> input{&a,&b};
    CHECK(fg::nearbyPages(input,region,32,out)==fg::PageResult::Ready);
    CHECK(out.size()>=8 && out.size()<32);
    const auto count=out.size();
    int west=0;
    for(auto& q:out) {
        west+=int(q.page.x<mid);
        CHECK(q.distanceM<94.);
        CHECK(q.source.quadrants[0]==(q.page.x<mid?&b:&a));
    }
    CHECK(west*2==int(count));
    CHECK(fg::nearbyPages(input,region,1,out)==fg::PageResult::Overflow);
    CHECK(out.empty());
    region.eye.z+=1000.;
    CHECK(fg::nearbyPages(input,region,32,out)==fg::PageResult::Ready);
    CHECK(out.empty());
    a=fieldQuad(a.node,16,1000.);
    CHECK(fg::nearbyPages(input,region,32,out)==fg::PageResult::Ready);
    CHECK(out.size()==count/2);
    region.eye.z=std::numeric_limits<double>::quiet_NaN();
    CHECK(fg::nearbyPages(input,region,32,out)==fg::PageResult::Invalid);
    CHECK(out.empty());
}

TEST(field_region_supports_fine_siblings_across_cube_seams) {
    const auto dir=faceUvToDirection(4,1.,0.);
    const fg::FieldRegion region{dir*(radius+1.),radius,88.,6.};
    auto a=fieldQuad(nodeContaining(faceUvToDirection(4,.999999,.000001),L),6);
    auto across=nodeContaining(faceUvToDirection(4,1.000001,.000001),L);
    CHECK(a.node.face!=across.face);
    fg::PagePatch children[4];
    std::vector<const fg::PagePatch*> input{&a};
    for(unsigned i=0;i<4;++i) {
        children[i]=fieldQuad({across.face,uint8_t(L+1),across.x*2+(i&1u),across.y*2+(i>>1)},3);
        input.push_back(&children[i]);
    }
    std::vector<fg::PageRequest> out;
    CHECK(fg::nearbyPages(input,region,12,out)==fg::PageResult::Ready);
    CHECK(out.size()==2);
    input.pop_back();
    CHECK(fg::nearbyPages(input,region,12,out)==fg::PageResult::Incomplete);
    CHECK(out.empty());
}

