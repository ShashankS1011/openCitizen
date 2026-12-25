#include "PlanetGrassWindow.h"
#include "PlanetCubeSphere.h"
#include <algorithm>
#include <cmath>
#include <limits>
#include <unordered_map>
#include <unordered_set>

namespace planet::grass {
namespace {

constexpr double huge=std::numeric_limits<double>::infinity();
using V=Vec3d;
struct Bounds {
    V lo{huge,huge,huge},hi{-huge,-huge,-huge};
    void add(V v) {
        lo.x=std::min(lo.x,v.x); lo.y=std::min(lo.y,v.y); lo.z=std::min(lo.z,v.z);
        hi.x=std::max(hi.x,v.x); hi.y=std::max(hi.y,v.y); hi.z=std::max(hi.z,v.z);
    }
    void pad(double r) {
        const V margin{r,r,r};
        lo=lo-margin; hi=hi+margin;
    }
    double nearest() const {
        return length({std::max(0.,std::max(lo.x,-hi.x)),std::max(0.,std::max(lo.y,-hi.y)),std::max(0.,std::max(lo.z,-hi.z))});
    }
};

struct Span { double left,right,low,high; };

// Each station is a vertical slice through the actual displayed triangles.
// For each interval across that slice, keep its lowest elevation only when
// the entire interval has terrain. A hole or ambiguous span cannot occlude.
struct Station {
    static constexpr int half=4096;
    double distance,scale;
    std::vector<Span> spans;
    std::vector<float> floor;
    explicit Station(double d):distance(d),scale(1365./d) {}

    void add(const V& a,const V& b,const V& c) {
        const V p[]={a,b,c,a};
        V q[2];
        int n=0;
        for(int k=0;k<3;++k) {
            V u=p[k],v=p[k+1];
            if((u.x<distance)==(v.x<distance)) continue;
            if(u.x>v.x) std::swap(u,v);
            q[n++]=u+(v-u)*((distance-u.x)/(v.x-u.x));
        }
        if(n!=2) return;
        if(q[0].y>q[1].y) std::swap(q[0],q[1]);
        const double l=q[0].y*scale+half,r=q[1].y*scale+half;
        if(l<half*2 && r>0. && r>l) spans.push_back({l,r,q[0].z,q[1].z});
    }

    void finish() {
        if(spans.empty()) return;
        std::sort(spans.begin(),spans.end(),[](const Span& a,const Span& b){return a.left<b.left;});
        std::vector<double> stop(half*2);
        floor.resize(half*2,std::numeric_limits<float>::infinity());
        for(int i=0;i<half*2;++i) stop[i]=double(i);
        const double seam=1.e-4*scale; // a tenth of a millimetre: the corners of neighbouring patches are floats about middles of their own
        for(const auto& s:spans) {
            const int first=int(std::max(0.,s.left));
            const int last=int(std::min(2.*half,std::ceil(s.right)));
            for(int i=first;i<last;++i) {
                if(s.left>stop[i]+seam) continue;
                const double x=s.low<s.high ? std::max(double(i),s.left):std::min(double(i+1),s.right);
                const double z=s.low+(s.high-s.low)*((x-s.left)/(s.right-s.left));
                floor[i]=std::min(floor[i],float(z));
                stop[i]=std::max(s.right,stop[i]);
            }
        }
        for(int i=0;i<half*2;++i) {
            if(stop[i]<i+1.-seam || !std::isfinite(floor[i])) floor[i]=-std::numeric_limits<float>::infinity();
        }
    }

    bool hides(const Bounds& target,double d,double z) const {
        if(floor.empty() || distance<=d || distance>=target.lo.x) return false;
        // Intersect every possible sightline through the moving eye box
        // with this plane. A target is hidden only if even the highest ray
        // is below every intervening interval over the swept width.
        const double a=(distance-d)/(target.hi.x-d),b=(distance+d)/(target.lo.x+d);
        const double l=-d+std::min(a*(target.lo.y+d),b*(target.lo.y+d));
        const double r= d+std::max(a*(target.hi.y-d),b*(target.hi.y-d));
        const double h=z+std::max(a*(target.hi.z-z),b*(target.hi.z-z))+.25;
        if(l*scale< -half || r*scale>=half) return false;
        const int i=int(std::floor(l*scale))+half,j=int(std::floor(r*scale))+half;
        if(!(floor[(i+j)/2]>h)) return false;
        for(int k=i;k<=j;++k) if(!(floor[k]>h)) return false;
        return true;
    }
};

struct Horizon {
    const PageWindow& window;
    V along,right,up;
    V planes[5];
    double rotation;
    std::vector<Station> stations;
    std::vector<double> depths;
    explicit Horizon(const PageWindow& w):window(w) {
        const auto& lens=w.lens;
        up=normalized(lens.eye);
        const V flat=lens.forward-up*dot(lens.forward,up);
        along=length(flat)>.00001?normalized(flat):normalized(cross(lens.right,up));
        right=cross(up,along);
        const V local=axes(lens.forward);
        const V x=axes(lens.right),y=axes(lens.up);
        planes[0]=local;
        planes[1]=normalized(local*lens.tx+x);planes[2]=normalized(local*lens.tx-x);
        planes[3]=normalized(local*lens.ty+y);planes[4]=normalized(local*lens.ty-y);
        rotation=2.*std::sin(.5*w.turnRad);
        for(double x0=8.126;x0<196608.;x0*=1.112) {
            depths.push_back(x0); stations.emplace_back(x0);
        }
    }
    V axes(V delta) const {return {dot(delta,along),dot(delta,right),dot(delta,up)};}
    V project(V p) const {return axes(p-window.lens.eye);}
    void triangle(const V& a,const V& b,const V& c) {
        const double end=std::max({a.x,b.x,c.x});
        if(end<depths.front() || std::min({a.y,b.y,c.y})>3.01*end || std::max({a.y,b.y,c.y})< -3.01*end) return;
        const double start=std::min({a.x,b.x,c.x});
        size_t k=std::lower_bound(depths.begin(),depths.end(),start)-depths.begin();
        while(k<stations.size() && depths[k]<=end) stations[k++].add(a,b,c);
    }
    bool sees(Bounds p) const {
        p.pad(window.crownM);
        if(p.nearest()<=window.nearM) return true;
        const double d=window.horizontalM,z=window.verticalM;
        const V center=(p.lo+p.hi)*.5;
        const V extent=(p.hi-p.lo)*.5+V{d,d,z};
        const double margin=rotation*(length(center)+length(extent));
        for(const V& n:planes) {
            if(dot(n,center)+std::abs(n.x)*extent.x+std::abs(n.y)*extent.y+std::abs(n.z)*extent.z+margin<0.) return false;
        }
        size_t k=std::lower_bound(depths.begin(),depths.end(),p.lo.x)-depths.begin();
        while(k>0 && depths[k-1]>d) if(stations[--k].hides(p,d,z)) return false;
        return true;
    }
};

// A triangle on a coarse leaf may span many L15 ownership cells. Intersect
// it with the four radial page planes before testing the smaller footprint.
struct Polygon {
    int count;
    V p[12];
    bool clip(V n) {
        if(!count) return true;
        V next[12]; int size=0;
        for(int i=0;i<count;++i) {
            const V a=p[i],b=p[(i+1)%count];
            const double x=dot(n,a),y=dot(n,b);
            if(x>=0.) next[size++]=a;
            if((x>=0.)!=(y>=0.)) next[size++]=a+(b-a)*(x/(x-y));
            if(size>10) return false;
        }
        std::copy_n(next,size,p); count=size;
        return true;
    }
};

bool partlyVisible(V a,V b,V c,V n,V u,V v,NodeId page,const Horizon& horizon) {
    const auto r=nodeBounds(page);
    const auto t=[](double x){return std::tan(x*kPi*.25);};
    Polygon p{3,{a,b,c}};
    if(!p.clip(u-n*t(r.u0)) || !p.clip(n*t(r.u0+r.size)-u) ||
       !p.clip(v-n*t(r.v0)) || !p.clip(n*t(r.v0+r.size)-v)) return true;
    if(!p.count) return false;
    Bounds bounds;
    for(int i=0;i<p.count;++i) bounds.add(horizon.project(p.p[i]));
    return horizon.sees(bounds);
}

template<class Fn>
void triangles(const PagePatch& patch,Fn&& fn) {
    const int n=patch.resolution;
    for(int j=0;j<n;++j) for(int i=0;i<n;++i) {
        const int a=j*(n+1)+i;
        fn(i,j,a,a+1,a+n+2);fn(i,j,a,a+n+2,a+n+1);
    }
}
} // namespace


PageResult visiblePages(std::span<const PagePatch* const> terrain,const PageWindow& window,
                        size_t maxPages,std::vector<PageRequest>& requests) {
    requests.clear();
    const auto& l=window.lens;
    const auto unit=[](V d){return std::abs(dot(d,d)-1.)<1.e-5;};
    if(!(length(l.eye)>0. && length(l.eye)<1.e12 && unit(l.forward) &&
         unit(l.right) && unit(l.up) && std::abs(dot(l.right,l.forward))<1.e-5 &&
         std::abs(dot(l.up,l.forward))<1.e-5 && std::abs(dot(l.up,l.right))<1.e-5 &&
         l.tx>0. && l.ty>0. && std::isfinite(l.tx+l.ty) &&
         window.turnRad>=0. && window.turnRad<=kPi &&
         window.horizontalM>=0. && window.verticalM>=0. && window.crownM>=0. && window.nearM>=0. &&
         std::isfinite(window.horizontalM+window.verticalM+window.crownM+window.nearM)))
        return PageResult::Invalid;
    std::unordered_map<uint64_t,const PagePatch*> shown;
    if(terrain.empty()) return PageResult::Incomplete;
    shown.reserve(terrain.size());
    for(auto patch:terrain) {
        if(!patch) return PageResult::Incomplete;
        const auto node=patch->node;
        const int n=patch->resolution;
        if(node.face>=6 || node.level>pageLevel+1 || node.x>=(1u<<node.level) || node.y>=(1u<<node.level) ||
           n<1 || n>1024 || patch->vertices.size()!=size_t((n+1)*(n+1)) ||
           !(length(patch->origin)>0. && length(patch->origin)<1.e12) ||
           !shown.emplace(packNodeId(node),patch).second) return PageResult::Invalid;
    }
    Horizon horizon(window);
    struct Projection { Bounds full; size_t first; bool meadow=false; };
    std::vector<Projection> bounds;
    bounds.reserve(terrain.size());
    size_t size=0;
    for(auto patch:terrain) size+=patch->vertices.size();
    std::vector<V> projected;
    projected.reserve(size);
    for(auto patch:terrain) {
        auto ancestor=patch->node;
        while(ancestor.level>0) {
            --ancestor.level; ancestor.x>>=1; ancestor.y>>=1;
            if(shown.count(packNodeId(ancestor))) return PageResult::Incomplete;
        }
        const size_t start=projected.size();
        auto& b=bounds.emplace_back(Projection{{},start});
        const V centre=horizon.project(patch->origin);
        for(auto& v:patch->vertices) {
            const V local=centre+horizon.axes(toDouble(v.offset));
            if(!std::isfinite(local.x+local.y+local.z) ||
               !std::isfinite(v.density+v.pasture+v.flow+v.forest)) return PageResult::Invalid;
            b.full.add(local);
            projected.push_back(local);
            b.meadow|=v.density>0.;
        }
        if(b.full.hi.x<horizon.depths.front() || b.full.lo.y>3.01*b.full.hi.x ||
           b.full.hi.y< -3.01*b.full.hi.x) continue;
        const V* p=projected.data()+start;
        triangles(*patch,[&](int,int,int a,int j,int c){horizon.triangle(p[a],p[j],p[c]);});
    }
    for(auto& slice:horizon.stations) slice.finish();

    std::vector<PageRequest> ready;
    std::unordered_set<uint64_t> added;
    for(size_t k=0;k<terrain.size();++k) {
        const auto& bound=bounds[k];
        if(!bound.meadow || !horizon.sees(bound.full)) continue;
        const auto& patch=*terrain[k];
        const auto& vtx=patch.vertices;
        const auto node=patch.node;
        const V* p=projected.data()+bound.first;
        const unsigned n=unsigned(patch.resolution);
        const unsigned side=1u<<std::max(0,pageLevel-int(node.level));
        const unsigned x0=node.level>pageLevel ? node.x>>1 : node.x*side;
        const unsigned y0=node.level>pageLevel ? node.y>>1 : node.y*side;
        V normal,u,v;
        faceAxes(node.face,normal,u,v);
        PageResult status=PageResult::Ready;
        triangles(patch,[&](unsigned i,unsigned j,int a,int b,int c){
            if(status!=PageResult::Ready || std::max({vtx[a].density,vtx[b].density,vtx[c].density})<=0.f) return;
            const unsigned lx=x0+i*side/n,hx=x0+((i+1)*side-1)/n;
            const unsigned ly=y0+j*side/n,hy=y0+((j+1)*side-1)/n;
            const bool split=lx!=hx || ly!=hy;
            if(!split && added.count(packNodeId({node.face,pageLevel,lx,ly}))) return;
            Bounds tri;
            tri.add(p[a]);tri.add(p[b]);tri.add(p[c]);
            if(!horizon.sees(tri)) return;
            // A single unrefined triangle covering most of a face is
            // inappropriate for a ground view. Bound even a rejected query.
            if(uint64_t(hx-lx+1)*(hy-ly+1)>std::max<size_t>(maxPages,65536)) {
                status=PageResult::Overflow; return;
            }
            for(unsigned y=ly;y<=hy;++y) for(unsigned x=lx;x<=hx;++x) {
                const NodeId page{node.face,pageLevel,x,y};
                const uint64_t key=packNodeId(page);
                if(added.count(key)) continue;
                if(split && !partlyVisible(patch.origin+toDouble(vtx[a].offset),patch.origin+toDouble(vtx[b].offset),
                                           patch.origin+toDouble(vtx[c].offset),normal,u,v,page,horizon)) continue;
                if(ready.size()>=maxPages) { status=PageResult::Overflow; return; }
                PageSource source=PageSource::whole(patch);
                if(node.level>pageLevel) {
                    for(unsigned q=0;q<4;++q) {
                        const NodeId child{page.face,pageLevel+1,2*x+(q&1u),2*y+(q>>1)};
                        const auto it=shown.find(packNodeId(child));
                        if(it==shown.end()) { status=PageResult::Incomplete; return; }
                        source.quadrants[q]=it->second;
                    }
                }
                added.insert(key);
                const double distance=length(nodeCenterDirection(page)*length(patch.origin)-l.eye);
                ready.push_back({page,source,distance});
            }
        });
        if(status!=PageResult::Ready) return status;
    }
    std::sort(ready.begin(),ready.end(),[](const PageRequest& a,const PageRequest& b) {
        if(a.distanceM!=b.distanceM) return a.distanceM<b.distanceM;
        return packNodeId(a.page)<packNodeId(b.page);
    });
    requests.swap(ready);
    return PageResult::Ready;
}


PageResult nearbyPages(std::span<const PagePatch* const> terrain,const FieldRegion& region,
                       size_t maxPages,std::vector<PageRequest>& requests) {
    requests.clear();
    const auto eye=region.eye;
    const double radius=region.radiusM;
    const double altitude=length(eye);
    const double reach=region.limitM+region.clearanceM;
    if(!(radius>0. && radius<1.e12 && region.limitM>=0. && region.clearanceM>=0. &&
         reach>=0. && altitude>reach && altitude<1.e12)) return PageResult::Invalid;
    if(terrain.empty()) return PageResult::Incomplete;
    std::unordered_map<uint64_t,const PagePatch*> owners;
    owners.reserve(terrain.size());
    for(auto patch:terrain) {
        if(!patch) return PageResult::Incomplete;
        const auto node=patch->node;
        const int n=patch->resolution;
        if(node.face>=6 || node.level>pageLevel+1 || node.x>=(1u<<node.level) || node.y>=(1u<<node.level) ||
           n<1 || n>1024 || patch->vertices.size()!=size_t((n+1)*(n+1)) ||
           !owners.emplace(packNodeId(node),patch).second) return PageResult::Invalid;
    }
    // Any supporting surface close enough to contribute must fall inside
    // the cone tangent to a sphere around the eye. Its angular aperture is
    // independent of the altitude of the actual supporting surface.
    const double arc=radius*std::asin(reach/altitude);
    const double side=radius*(kPi*.5)/double(1u<<pageLevel);
    const double width=arc/side;
    if(width>std::sqrt(double(maxPages)+1.)*8.+32.) return PageResult::Overflow;
    std::vector<NodeId> nodes;
    nodesWithinRange(normalized(eye),radius,pageLevel,arc+side,nodes);
    std::vector<PageRequest> result;
    result.reserve(std::min(maxPages,nodes.size()));
    for(const auto& page:nodes) {
        auto node=page;
        const PagePatch* ancestor=nullptr;
        for(;;) {
            auto it=owners.find(packNodeId(node));
            if(it!=owners.end()) { ancestor=it->second; break; }
            if(!node.level) break;
            --node.level;node.x>>=1;node.y>>=1;
        }
        PageSource source;
        if(ancestor) {
            source=PageSource::whole(*ancestor);
        } else {
            int found=0;
            for(unsigned i=0;i<4;++i) {
                const NodeId child{page.face,pageLevel+1,page.x*2+(i&1u),page.y*2+(i>>1)};
                auto it=owners.find(packNodeId(child));
                if(it!=owners.end()) { source.quadrants[i]=it->second; ++found; }
            }
            // On a partial frontier, areas with no terrain cannot require
            // geometry. A visible sibling without its neighbours must wait.
            if(!found) continue;
            if(found!=4) return PageResult::Incomplete;
        }
        Bounds bounds;
        bool meadow=false;
        for(int q=0;q<(ancestor?1:4);++q) {
            const auto& patch=*source.quadrants[q];
            const unsigned n=unsigned(patch.resolution);
            const unsigned scale=1u<<std::max(0,pageLevel-int(patch.node.level));
            const unsigned i0=(page.x%scale)*n,j0=(page.y%scale)*n;
            const unsigned highX=(i0+n+scale-1)/scale,highY=(j0+n+scale-1)/scale;
            const auto delta=patch.origin-eye;
            for(unsigned j=j0/scale;j<=highY;++j) for(unsigned i=i0/scale;i<=highX;++i) {
                const auto& v=patch.vertices[j*(n+1)+i];
                const auto p=delta+toDouble(v.offset);
                if(!std::isfinite(p.x+p.y+p.z) || !std::isfinite(v.density+v.pasture+v.flow+v.forest))
                    return PageResult::Invalid;
                bounds.add(p);
                meadow|=v.density>0.f;
            }
        }
        if(!meadow || bounds.nearest()>reach) continue;
        if(result.size()>=maxPages) return PageResult::Overflow;
        result.push_back({page,source,length((bounds.lo+bounds.hi)*.5)});
    }
    requests.swap(result);
    return PageResult::Ready;
}

} // namespace planet::grass

