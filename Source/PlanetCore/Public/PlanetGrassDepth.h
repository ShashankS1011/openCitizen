// Conservative camera-space terrain visibility. All inputs in metres, forward X,
// right Y, up Z. Feed opaque, actually drawn geometry in the same camera frame.
// No world coordinates, engine types, exceptions, RTTI or global state.
#pragma once

#include "PlanetTypes.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <unordered_map>
#include <vector>

namespace planet::grass {

enum class Faces : uint8_t { Both, Positive, Negative }; // projected signed area, Y down

struct PixelRect {
    int x0=0, y0=0, x1=0, y1=0; // inclusive start, exclusive end
    bool empty() const { return x1<=x0 || y1<=y0; }
    uint64_t pixels() const { return empty()?0:uint64_t(x1-x0)*uint64_t(y1-y0); }
};

class DepthBuffer {
    struct Screen { double x,y,q; }; // reciprocal forward depth
    struct Edge {
        Screen lo,hi;
        bool operator==(const Edge& r) const {
            return lo.x==r.lo.x&&lo.y==r.lo.y&&lo.q==r.lo.q&&
                   hi.x==r.hi.x&&hi.y==r.hi.y&&hi.q==r.hi.q;
        }
    };
    struct Hash {
        static uint64_t bits(double d) {
            if(d==0.)return 0;
            uint64_t v;std::memcpy(&v,&d,sizeof v);
            return v;
        }
        size_t operator()(const Edge& e) const {
            // Equality checks all six doubles, so collisions never merge cracks.
            uint64_t h=0x9E3779B97F4A7C15ull;
            for(double v:{e.lo.x,e.lo.y,e.lo.q,e.hi.x,e.hi.y,e.hi.q}) {
                h^=bits(v)+0x9E3779B97F4A7C15ull+(h<<6)+(h>>2);
            }
            h=(h^(h>>30))*0xBF58476D1CE4E5B9ull;
            h=(h^(h>>27))*0x94D049BB133111EBull;
            return size_t(h^(h>>31));
        }
    };
    struct Sample {
        float closest=0.f; // largest reciprocal depth at pixel centre
        float spread=0.f;  // conservative q variation from centre to any corner
        float solid=0.f;   // certified by one triangle covering the whole square
        float open=0.f;    // upper bound on q at every unmatched edge
    };
    struct Level {
        int width=0,height=0;
        size_t offset=0;
    };
    int w_=0,h_=0,last_=0;
    double focal_=1.,near_=0.05,edgeEpsilon_=0.;
    Faces faces_=Faces::Both;
    bool ready_=false;
    std::array<Level,32> levels_{};
    std::vector<float> minQ_;
    std::vector<Sample> samples_;
    std::unordered_map<Edge,int,Hash> edges_;

    static bool finite(Vec3d p) {
        return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);
    }
    static bool first(Screen a,Screen b) {
        if(a.x!=b.x)return a.x<b.x;
        if(a.y!=b.y)return a.y<b.y;
        return a.q<b.q;
    }
    static double area2(Screen a,Screen b,Screen c) {
        return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
    }
    void boundary(Screen a,Screen b) {
        if(std::min(a.x,b.x)>w_+1. || std::max(a.x,b.x)<-1. ||
           std::min(a.y,b.y)>h_+1. || std::max(a.y,b.y)<-1.)return;
        const bool order=first(a,b);
        Edge key=order?Edge{a,b}:Edge{b,a};
        auto pair=edges_.try_emplace(key,0);
        pair.first->second+=order?1:-1;
        if(!pair.first->second)edges_.erase(pair.first);
    }
    void markOpen(Screen a,Screen b) {
        if(a.y>b.y)std::swap(a,b);
        constexpr double guard=.0001;
        const double dy=b.y-a.y;
        const float boundaryQ=float(std::max(a.q,b.q)*1.0001);
        const int y0=std::max(0,int(std::floor(a.y-guard)));
        const int y1=std::min(h_-1,int(std::floor(b.y+guard)));
        for(int y=y0;y<=y1;++y) {
            double lo=a.x,hi=b.x;
            if(dy>guard) {
                lo=a.x+(b.x-a.x)*std::clamp((y-guard-a.y)/dy,0.,1.);
                hi=a.x+(b.x-a.x)*std::clamp((y+1.+guard-a.y)/dy,0.,1.);
            }
            const int x0=std::max(0,int(std::floor(std::min(lo,hi)-guard)));
            const int x1=std::min(w_-1,int(std::floor(std::max(lo,hi)+guard)));
            for(int x=x0;x<=x1;++x) {
                float& open=samples_[size_t(y)*w_+x].open;
                open=std::max(open,boundaryQ);
            }
        }
    }
    void raster(Screen a,Screen b,Screen c) {
        double det=area2(a,b,c);
        if(std::abs(det)<=64.*edgeEpsilon_)return;
        if((faces_==Faces::Positive&&det<0.)||(faces_==Faces::Negative&&det>0.))return;
        if(det<0.) {std::swap(b,c);det=-det;}
        const double dx=( (b.q-a.q)*(c.y-a.y)-(c.q-a.q)*(b.y-a.y))/det;
        const double dy=(-(b.q-a.q)*(c.x-a.x)+(c.q-a.q)*(b.x-a.x))/det;
        if(!std::isfinite(dx)||!std::isfinite(dy))return;
        const double spread=.5001*(std::abs(dx)+std::abs(dy));
        const double guard=.0001;
        const int x0=std::max(0,int(std::floor(std::min({a.x,b.x,c.x})-guard)));
        const int x1=std::min(w_-1,int(std::floor(std::max({a.x,b.x,c.x})+guard)));
        const int y0=std::max(0,int(std::floor(std::min({a.y,b.y,c.y})-guard)));
        const int y1=std::min(h_-1,int(std::floor(std::max({a.y,b.y,c.y})+guard)));
        if(x1<x0||y1<y0)return;
        boundary(a,b);boundary(b,c);boundary(c,a);
        const auto extent=[this](Screen p,Screen q){
            return .5*(std::abs(q.x-p.x)+std::abs(q.y-p.y))+edgeEpsilon_;
        };
        const double ea=extent(b,c),eb=extent(c,a),ec=extent(a,b);
        const double sa=b.y-c.y,sb=c.y-a.y,sc=a.y-b.y;
        for(int y=y0;y<=y1;++y) {
            const Screen p={double(x0)+.5,double(y)+.5,0.};
            const double u=area2(b,c,p),v=area2(c,a,p),s=area2(a,b,p);
            const double base=a.q+dx*(p.x-a.x)+dy*(p.y-a.y);
            Sample* row=samples_.data()+size_t(y)*w_;
            for(int x=x0;x<=x1;++x) {
                const double t=double(x-x0);
                const double ha=u+t*sa,hb=v+t*sb,hc=s+t*sc;
                if(ha< -ea||hb< -eb||hc< -ec)continue;
                Sample& sample=row[x];
                sample.spread=std::max(sample.spread,float(spread));
                if(ha< -edgeEpsilon_||hb< -edgeEpsilon_||hc< -edgeEpsilon_)continue;
                const double q=base+t*dx;
                sample.closest=std::max(sample.closest,float(q));
                if(ha>ea&&hb>eb&&hc>ec)sample.solid=std::max(sample.solid,float(q-spread));
            }
        }
    }
    double plane(Vec3d p,int side) const {
        switch(side) {
            case 0:return p.x-near_;
            case 1:return (.5*w_+2.)*p.x+focal_*p.y;
            case 2:return (.5*w_+2.)*p.x-focal_*p.y;
            case 3:return (.5*h_+2.)*p.x+focal_*p.z;
            default:return (.5*h_+2.)*p.x-focal_*p.z;
        }
    }
    Screen project(Vec3d p) const {
        double q=1./p.x;
        return {.5*w_+focal_*p.y*q,.5*h_-focal_*p.z*q,q};
    }
    static Vec3d cut(Vec3d outside,Vec3d inside,double a,double b) {
        // Always from outside to inside so shared clipped endpoints match exactly.
        if(b==0.)return inside;
        return inside+(outside-inside)*(b/(b-a));
    }
    PixelRect whole() const {return {0,0,w_,h_};}
    bool pass(const PixelRect& r,int lod,int x,int y,float threshold) const {
        const Level& l=levels_[lod];
        if(x>=l.width||y>=l.height)return false;
        const int span=1<<lod,ix=x*span,iy=y*span;
        if(ix>=r.x1||iy>=r.y1||ix+span<=r.x0||iy+span<=r.y0)return false;
        if(minQ_[l.offset+size_t(y)*l.width+x]>=threshold)return false;
        if(!lod||(ix>=r.x0&&iy>=r.y0&&ix+span<=r.x1&&iy+span<=r.y1))return true;
        return pass(r,lod-1,2*x,2*y,threshold)||pass(r,lod-1,2*x+1,2*y,threshold)||
               pass(r,lod-1,2*x,2*y+1,threshold)||pass(r,lod-1,2*x+1,2*y+1,threshold);
    }
public:
    bool reset(int width,int height,double horizontalFovDegrees=88.,
               double nearM=.05,Faces faces=Faces::Both) {
        ready_=false;w_=0;h_=0;last_=0;edges_.clear();minQ_.clear();samples_.clear();
        if(width<1||height<1||width>32768||height>32768||
           !(horizontalFovDegrees>.01&&horizontalFovDegrees<179.999)||
           !(nearM>=1.e-6&&nearM<1.e8))return false;
        w_=width;h_=height;near_=nearM;faces_=faces;
        focal_=.5*width/std::tan(horizontalFovDegrees*(kPi/360.));
        edgeEpsilon_=128.*std::numeric_limits<double>::epsilon()*
                     double(std::max(w_,h_)+4)*double(std::max(w_,h_)+4);
        samples_.resize(size_t(w_)*h_);
        return true;
    }
    void addTriangle(Vec3d a,Vec3d b,Vec3d c) {
        if(!w_||ready_||!finite(a)||!finite(b)||!finite(c))return;
        const auto classification=[this](Vec3d p){
            unsigned bits=0;
            for(int k=0;k<5;++k)bits|=unsigned(plane(p,k)<0.)<<k;
            return bits;
        };
        const unsigned ca=classification(a),cb=classification(b),cc=classification(c);
        if(ca&cb&cc)return;
        unsigned active=ca|cb|cc;
        Vec3d buf[2][10]={{a,b,c},{}};
        int n=3,src=0;
        for(int side=0;side!=5;++side) {
            if(!(active&(1u<<side)))continue;
            Vec3d* p=buf[src];
            Vec3d* q=buf[src^1];
            int m=0;
            Vec3d prev=p[n-1];double u=plane(prev,side);
            for(int j=0;j<n;++j) {
                Vec3d cur=p[j];double v=plane(cur,side);
                if((v<0.)!=(u<0.))q[m++]=u<0.?cut(prev,cur,u,v):cut(cur,prev,v,u);
                if(v>=0.)q[m++]=cur;
                prev=cur;u=v;
            }
            if(m<3)return;
            src^=1;n=m;
        }
        Screen pts[10];
        for(int i=0;i<n;++i) {
            Vec3d p=buf[src][i];
            if(p.x<.99*near_)return;
            pts[i]=project(p);
            const Screen v=pts[i];
            if(!(v.x>=-4.&&v.y>=-4.&&v.x<=w_+4.&&v.y<=h_+4.&&v.q>0.))return;
        }
        for(int i=2;i<n;++i)raster(pts[0],pts[i-1],pts[i]);
    }
    void build() {
        if(!w_||ready_)return;
        for(const auto& pair:edges_)markOpen(pair.first.lo,pair.first.hi);
        edges_.clear();
        size_t size=0;
        for(int w=w_,h=h_; ;w=(w+1)/2,h=(h+1)/2) {
            levels_[last_]={w,h,size};
            size+=size_t(w)*h;
            if(w==1&&h==1)break;
            ++last_;
        }
        minQ_.resize(size);
        // A near open boundary needs a single-triangle proof. A known
        // farther open edge cannot break continuity of a nearer sheet.
        // Its reciprocal depth is continuous piecewise affine. The largest
        // per-triangle half-pixel L1 gradient bounds the change along any
        // segment from the centre, even when it crosses several triangles.
        for(size_t i=0;i<samples_.size();++i) {
            const Sample s=samples_[i];
            const float bound=s.closest-s.spread;
            const float q=bound>s.open?std::max(s.solid,bound):s.solid;
            minQ_[i]=std::isfinite(q)&&q>0.f?q*.99998f:0.f;
        }
        for(int k=1;k<=last_;++k) {
            const auto& p=levels_[k-1];
            const auto& l=levels_[k];
            for(int y=0;y<l.height;++y)for(int x=0;x<l.width;++x) {
                int a=2*x,b=std::min(2*x+1,p.width-1);
                size_t i=p.offset+size_t(2*y)*p.width,j=p.offset+size_t(std::min(2*y+1,p.height-1))*p.width;
                minQ_[l.offset+size_t(y)*l.width+x]=std::min(std::min(minQ_[i+a],minQ_[i+b]),
                                                              std::min(minQ_[j+a],minQ_[j+b]));
            }
        }
        ready_=true;
    }
    bool ready() const{return ready_;}
    int width() const{return w_;}
    int height() const{return h_;}
    // Outward rounded bounding rectangle including a guard for jitter.
    PixelRect projected(Vec3d c,double radiusM,double guardPixels=1.) const {
        if(!w_)return {};
        if(!finite(c)||!std::isfinite(radiusM)||radiusM<0.||!std::isfinite(guardPixels))return whole();
        if(c.x+radiusM<near_)return {};
        if(c.x-radiusM<=near_)return whole();
        const double den=(c.x-radiusM)*(c.x+radiusM);
        if(!std::isfinite(den)||den<=0.)return whole();
        const auto bounds=[&](double v,int n,int& lo,int& hi){
            double m=v*c.x;
            double s=radiusM*std::sqrt(den+v*v);
            double p=std::max(0.,guardPixels)+1.e-7;
            double low=.5*n+focal_*((m-s)/den)-p;
            double high=.5*n+focal_*((m+s)/den)+p;
            if(!std::isfinite(low)||!std::isfinite(high)) {lo=0;hi=n;return;}
            lo=int(std::floor(std::clamp(low,0.,double(n))));
            hi=int(std::ceil(std::clamp(high,0.,double(n))));
        };
        PixelRect result;
        bounds(c.y,w_,result.x0,result.x1);
        bounds(-c.z,h_,result.y0,result.y1);
        return result;
    }
    // True means potentially visible. A sphere entirely outside the frame
    // returns false. A near crossing, missing data or doubtful depth stays.
    bool visible(Vec3d c,double radiusM,double guardPixels=1.,double depthBiasM=.05) const {
        if(!ready_||!finite(c)||!(radiusM>=0.)||!std::isfinite(radiusM)||
           !std::isfinite(depthBiasM)||!std::isfinite(guardPixels))return true;
        PixelRect rect=projected(c,radiusM,guardPixels);
        if(rect.empty())return false;
        const double front=c.x-radiusM-std::max(0.,depthBiasM);
        if(front<=near_)return true;
        const float limit=float(1./front);
        if(!(limit>0.f))return true;
        if(rect.pixels()<=64){
            for(int y=rect.y0;y<rect.y1;++y){
                const float* row=minQ_.data()+size_t(y)*w_;
                for(int x=rect.x0;x<rect.x1;++x)if(row[x]<limit)return true;
            }
            return false;
        }
        return pass(rect,last_,0,0,limit);
    }
    // Counts potentially exposed pixels in the projected rectangle. This
    // upper bound includes its corners, even where the sphere itself ends.
    uint64_t visiblePixels(Vec3d c,double radiusM,double guardPixels=1.,double depthBiasM=.05) const {
        PixelRect rect=projected(c,radiusM,guardPixels);
        if(!ready_||!finite(c)||!(radiusM>=0.)||!std::isfinite(radiusM)||
           !std::isfinite(depthBiasM)||!std::isfinite(guardPixels))return rect.pixels();
        const double front=c.x-radiusM-std::max(0.,depthBiasM);
        if(front<=near_)return rect.pixels();
        const float limit=float(1./front);
        if(!(limit>0.f))return rect.pixels();
        uint64_t n=0;
        for(int y=rect.y0;y<rect.y1;++y)for(int x=rect.x0;x<rect.x1;++x)
            n+=minQ_[size_t(y)*w_+x]<limit;
        return n;
    }
    // Diagnostic only. Count native pixel centres inside the outward-rounded
    // rectangle whose nearest sample may be behind the front of the sphere.
    // A centre sample cannot certify an entire pixel. Keep visible() as
    // the geometric visibility test for any tile or instance selection.
    uint64_t exposedSamples(Vec3d c,double radiusM,double guardPixels=1.,double depthBiasM=.05) const {
        const PixelRect rect=projected(c,radiusM,guardPixels);
        if(!ready_||!finite(c)||!(radiusM>=0.)||!std::isfinite(radiusM)||
           !std::isfinite(depthBiasM)||!std::isfinite(guardPixels))return rect.pixels();
        const double front=c.x-radiusM-std::max(0.,depthBiasM);
        if(front<=near_)return rect.pixels();
        const float limit=float(1.00002/front);
        if(!(limit>0.f))return rect.pixels();
        uint64_t n=0;
        for(int y=rect.y0;y<rect.y1;++y)for(int x=rect.x0;x<rect.x1;++x)
            n+=samples_[size_t(y)*w_+x].closest<limit;
        return n;
    }
    double farthestM(int x,int y) const {
        if(!ready_||x<0||y<0||x>=w_||y>=h_)return std::numeric_limits<double>::infinity();
        const float q=minQ_[size_t(y)*w_+x];
        return q>0.f?1./double(q):std::numeric_limits<double>::infinity();
    }
};
} // namespace planet::grass
