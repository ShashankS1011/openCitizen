// CPU-only bedrock bake helper. This file belongs with fracture_bedrock.py.
// Distances and plane spacing use the original large wall's sculpting units.
// Geometry, including the smaller spines and ledges, leaves in local metres.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <map>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace bedrock {
using std::array;
using std::vector;
using Id = std::uint32_t;
using Face = array<Id, 3>;
constexpr double pi = 3.14159265358979323846;

struct V {
    double x=0., y=0., z=0.;
    double& operator[](int i) { return i==0 ? x : (i==1 ? y : z); }
    double operator[](int i) const { return i==0 ? x : (i==1 ? y : z); }
    V operator+(V v) const { return {x+v.x,y+v.y,z+v.z}; }
    V operator-(V v) const { return {x-v.x,y-v.y,z-v.z}; }
    V operator*(double s) const { return {x*s,y*s,z*s}; }
};
inline V components(V a,V b) { return {a.x*b.x,a.y*b.y,a.z*b.z}; }
inline double dot(V a,V b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
inline double sq(V a) { return dot(a,a); }
inline double length(V a) { return std::sqrt(sq(a)); }
inline V cross(V a,V b) { return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x}; }
inline V unit(V v) { return v*(1./std::max(length(v),1.e-20)); }
inline double sat(double x) { return std::clamp(x,0.,1.); }
inline double smooth(double x) { x=sat(x); return x*x*(3.-2.*x); }
inline double mix(double a,double b,double t) { return a+(b-a)*t; }
inline V axis(int i) { V v; v[i]=1.; return v; }
inline V roundtrip(V p) { return {float(p.x),float(p.y),float(p.z)}; }
inline void require(bool ok,const char* reason) { if (!ok) throw std::runtime_error(reason); }

struct Box {
    V lo{1.e20,1.e20,1.e20}, hi{-1.e20,-1.e20,-1.e20};
    void include(V p) {
        for (int i=0;i<3;++i) { lo[i]=std::min(lo[i],p[i]); hi[i]=std::max(hi[i],p[i]); }
    }
    double distance2(V p) const {
        return sq(p-V{std::clamp(p.x,lo.x,hi.x),std::clamp(p.y,lo.y,hi.y),std::clamp(p.z,lo.z,hi.z)});
    }
};

struct Mesh {
    vector<V> points;
    vector<Face> faces;
    double volume() const {
        double total=0.;
        for (auto [a,b,c]:faces) total+=dot(points[a],cross(points[b],points[c]));
        return total/6.;
    }
    Box bounds() const {
        Box b;
        for (V p:points) b.include(p);
        return b;
    }
    static Mesh read(double scale) {
        Mesh mesh;
        Id n=0;
        require(std::fread(&n,4,1,stdin)==1 && n>=4 && n<=40000,"Expected a closed source mesh");
        std::map<array<float,3>,Id> weld;
        mesh.faces.resize(n);
        for (Face& row:mesh.faces) for (Id& id:row) {
            array<float,3> p;
            require(std::fread(p.data(),4,3,stdin)==3,"Truncated input");
            for (float coord:p) require(std::isfinite(coord) && std::abs(coord)<=70.*scale,
                                        "Non-finite or out-of-bounds source position");
            auto [it,fresh]=weld.emplace(p,Id(weld.size()));
            if (fresh) mesh.points.push_back(V{p[0],p[1],p[2]}*(1./scale));
            id=it->second;
        }
        require(mesh.volume()>0.,"Expected outward winding");
        return mesh;
    }
};

// Exact closest distance preserves the input's broad, flat planes. Resolve
// the sign separately by winding along a vertical ray so a tiny turned facet
// near a deep valley cannot flip an entire region of the distance field.
struct Triangle {
    V a,ab,ac,normal;
    double aa,bb,cc;
    Box box;
    V middle;
    void prepare(V p,V q,V r) {
        a=p; ab=q-p; ac=r-p;
        normal=unit(cross(ab,ac));
        aa=sq(ab); bb=dot(ab,ac); cc=sq(ac);
        require(sq(normal)>.99,"Degenerate source face");
        box.include(p); box.include(q); box.include(r);
        middle=(p+q+r)*(1./3.);
    }
    void closest(V p,double& best) const {
        V w=p-a;
        const double d1=dot(ab,w), d2=dot(ac,w);
        const double d3=d1-aa, d4=d2-bb, d5=d1-bb, d6=d2-cc;
        V d;
        if (d1<=0 && d2<=0) { d=w; }
        else if (d3>=0 && d4<=d3) { d=w-ab; }
        else if (d6>=0 && d5<=d6) { d=w-ac; }
        else if (d1>=0 && d3<=0 && d1*d4<=d3*d2) { d=w-ab*(d1/aa); }
        else if (d2>=0 && d6<=0 && d5*d2<=d1*d6) { d=w-ac*(d2/cc); }
        else if (d4>=d3 && d5>=d6 && d3*d6<=d5*d4) {
            d=w-ab-(ac-ab)*((d4-d3)/((d4-d3)+(d5-d6)));
        } else {
            const double s=dot(w,normal);
            best=std::min(s*s,best);
            return;
        }
        const double distance=sq(d);
        best=std::min(distance,best);
    }
};

struct Shell {
    struct Branch { Box box; int start=0, count=0, left=0, right=0; };
    vector<Triangle> faces;
    vector<Branch> tree;
    int build(int start,int end) {
        int idx=int(tree.size());
        tree.emplace_back();
        for (int i=start;i<end;++i) {
            tree[idx].box.include(faces[i].box.lo);
            tree[idx].box.include(faces[i].box.hi);
        }
        if (end-start<=5) {
            tree[idx].start=start;
            tree[idx].count=end-start;
        } else {
            const V size=tree[idx].box.hi-tree[idx].box.lo;
            int ax=(size.x>=size.y && size.x>=size.z)?0:(size.y>=size.z?1:2);
            std::stable_sort(faces.begin()+start,faces.begin()+end,[ax](auto& a,auto& b){
                return a.middle[ax]<b.middle[ax];
            });
            tree[idx].left=build(start,(start+end)/2);
            tree[idx].right=build((start+end)/2,end);
        }
        return idx;
    }
    explicit Shell(const Mesh& mesh) {
        faces.resize(mesh.faces.size());
        const auto& p=mesh.points;
        for (size_t i=0;i<faces.size();++i) {
            auto [a,b,c]=mesh.faces[i];
            faces[i].prepare(p[a],p[b],p[c]);
        }
        tree.reserve(2*faces.size());
        build(0,int(faces.size()));
        for (Id i=0;i<faces.size();++i) {
            auto& t=faces[i]; auto a=bin(t.box.lo),b=bin(t.box.hi);
            require(b.x<bins && b.y<bins && b.z<bins,"Source too large");
            for (int y=int(a.y);y<=int(b.y);++y) for (int x=int(a.x);x<=int(b.x);++x) {
                rays[bins*y+x].push_back(i);
            }
        }
    }
    static constexpr double pitch=2.5;
    static constexpr int bins=64;
    vector<vector<Id>> rays=vector<vector<Id>>(bins*bins);
    V bin(V p) const { return (p-tree[0].box.lo+V{6.,6.,6.})*(1./pitch); }
    double winding(V p) const {
        // Fixed sub-micron offset avoids rays through shared edges of a
        // flat original cap. It does not move the sampled distance.
        p.x+=1.31e-9;
        p.y-=2.57e-9;
        const V r=bin(p);
        int n=0;
        for (Id i:rays[bins*int(r.y)+int(r.x)]) {
            const auto& t=faces[i];
            if (p.x<t.box.lo.x || p.y<t.box.lo.y || p.x>t.box.hi.x || p.y>t.box.hi.y || p.z>t.box.hi.z) continue;
            const V a=t.ab,b=t.ac,c=p-t.a;
            const double det=a.x*b.y-a.y*b.x;
            if (std::abs(det)<1.e-15) continue;
            const double u=(c.x*b.y-c.y*b.x)/det;
            if (u<0. || u>1.) continue;
            const double v=(a.x*c.y-a.y*c.x)/det;
            if (v>=0. && u+v<=1. && c.z<u*a.z+v*b.z) n+=det>0.?1:-1;
        }
        return n>0 ? 1. : -1.;
    }
    void query(int node,V p,double& limit) const {
        const auto& b=tree[node];
        if (!b.count) {
            double l=tree[b.left].box.distance2(p), r=tree[b.right].box.distance2(p);
            int i=b.left, j=b.right;
            if (l>r) { std::swap(l,r); std::swap(i,j); }
            if (l<limit) query(i,p,limit);
            if (r<limit) query(j,p,limit);
        } else {
            for (int i=b.start;i<b.start+b.count;++i) {
                if (faces[i].box.distance2(p)<limit) faces[i].closest(p,limit);
            }
        }
    }

    // Coarse signed distances cull only points farther from the surface
    // than any possible displacement, using the distance Lipschitz bound.
    vector<float> coarse=vector<float>(bins*bins*bins,std::numeric_limits<float>::infinity());
    double distance(V p) {
        const auto& box=tree[0].box;
        if (box.distance2(p)>25.) return -5.;
        const V r=bin(p);
        int x=int(r.x),y=int(r.y),z=int(r.z);
        require(x>=0 && y>=0 && z>=0 && x<bins && y<bins && z<bins,"Outside source volume");
        float& near=coarse[(z*bins+y)*bins+x];
        if (!std::isfinite(near)) {
            const V c=V{x+.5,y+.5,z+.5}*pitch+box.lo-V{6.,6.,6.};
            double d=1.e10;
            query(0,c,d);
            near=float(std::sqrt(d)*winding(c));
        }
        const double lower=std::abs(near)-.867*pitch;
        if (lower>6.1) return std::copysign(6.1,near);
        double d=(std::abs(near)+.87*pitch)*(std::abs(near)+.87*pitch);
        query(0,p,d);
        return std::sqrt(d)*winding(p);
    }
};

// A continuous, piecewise planar mineral field. Use tetrahedral coordinates
// rather than a rounded interpolation kernel, so broken planes have corners.
inline Id mixbits(Id a) {
    a^=a>>16; a*=0x7feb352du; a^=a>>15; a*=0x846ca68bu; return a^(a>>16);
}
inline double signedUnit(Id key) { return (double(mixbits(key))+.5)*(2./4294967296.)-1.; }
inline double stone(V p,Id seed) {
    const int x=int(std::floor(p.x)),y=int(std::floor(p.y)),z=int(std::floor(p.z));
    const V f=p-V{double(x),double(y),double(z)};
    int u=0,v=1,w=2;
    if (f[u]<f[v]) std::swap(u,v);
    if (f[v]<f[w]) std::swap(v,w);
    if (f[u]<f[v]) std::swap(u,v);
    constexpr Id stride[3]={0x9e3779b9u,0x7f4a7c15u,0x68bc21ebu};
    Id base=Id(x)*stride[0]+Id(y)*stride[1]+Id(z)*stride[2]+seed;
    const double a=signedUnit(base),b=signedUnit(base+=stride[u]);
    const double c=signedUnit(base+=stride[v]),d=signedUnit(base+stride[w]);
    return a+(b-a)*f[u]+(c-b)*f[v]+(d-c)*f[w];
}
inline V tilt(V p) {
    return { .8*p.x+.6*p.z, .48*p.x+.6*p.y-.64*p.z, -.36*p.x+.8*p.y+.48*p.z };
}

// Keep only surfaces carried by a rock core. A thin source spike or a loose
// triangular flap has no inward support. Estimate the opening by translating
// the signed field over a small ball. This operation preserves broad planes,
// in contrast to rounding the entire wall with an image-space blur.
struct Core {
    struct Node { std::int16_t distance; std::uint16_t wear; };
    static constexpr double pitch=.4097;
    static constexpr double precision=4096.;
    int nx,ny,nz;
    V origin;
    vector<Node> samples;
    explicit Core(Shell& shell) {
        const auto& box=shell.tree[0].box;
        origin=box.lo-V{4.7129,5.01874,4.81719};
        const V span=(box.hi+V{5.,5.,5.}-origin)*(1./pitch);
        nx=int(span.x)+2;ny=int(span.y)+2;nz=int(span.z)+2;
        require(nx>10 && ny>10 && nz>10 && nx*ny*nz<16000000,"Unexpected source volume");
        size_t count=nx*ny*nz;
        vector<std::int16_t> raw(count);
        for (int z=0;z<nz;++z) for (int y=0;y<ny;++y) for (int x=0;x<nx;++x) {
            const V p=origin+V{double(x),double(y),double(z)}*pitch;
            const double value=std::clamp(shell.distance(p),-6.1,6.1);
            raw[(z*ny+y)*nx+x]=std::int16_t(std::lround(value*precision));
        }
        vector<std::pair<int,int>> test;
        for (int z=-4;z<=4;++z) for (int y=-4;y<=4;++y) for (int x=-4;x<=4;++x) {
            int d=x*x+y*y+z*z;
            if (d>=16 && d<=20) test.emplace_back((z*ny+y)*nx+x,int(std::lround(pitch*precision*std::sqrt(d))));
        }
        samples.resize(count);
        for (int z=0;z<nz;++z) for (int y=0;y<ny;++y) for (int x=0;x<nx;++x) {
            const int at=(z*ny+y)*nx+x, value=raw[at];
            int loss=0;
            if (value>-2.*precision && value<5.*precision && x>=4 && x<nx-4 && y>=4 && y<ny-4 && z>=4 && z<nz-4) {
                int support=-50000;
                for (const auto& [offset,margin]:test) support=std::max(support,raw[at+offset]-margin);
                loss=std::max(0,value-support-int(.259*precision));
            }
            samples[at]={std::int16_t(std::max(-32000,value-loss)),std::uint16_t(loss)};
        }
    }
    inline double sample(V p,double& edge) const {
        const V q=(p-origin)*(1./pitch);
        if (q.x<0 || q.y<0 || q.z<0 || q.x>=nx-1 || q.y>=ny-1 || q.z>=nz-1) return -4.;
        int x=int(q.x),y=int(q.y),z=int(q.z);
        const Node* base=samples.data()+(z*ny+y)*nx+x;
        double u=q.x-x,v=q.y-y,w=q.z-z;
        auto channel=[&](auto field) {
            auto lerp=[&](int k) { return mix(base[k].*field,base[k+1].*field,u); };
            return mix(mix(lerp(0),lerp(nx),v),mix(lerp(nx*ny),lerp(nx*(ny+1)),v),w)/precision;
        };
        edge=channel(&Node::wear);
        return channel(&Node::distance);
    }
};

struct Strata {
    Shell shell;
    Core core;
    int kind;
    V aspect;
    array<V,3> grid;
    double phase;
    Id seed;
    double ca,sa,dip,transverse,rate;
    explicit Strata(const Mesh& in,int variant):
        shell(in),core(shell),kind(variant),phase((variant+1)*2.39996323),seed(mixbits(Id(variant+719))) {
        // A, B and C also vary their dip and primary joint orientation.
        const double az=std::array<double,8>{-.31,.42,.26,.05,-.35,-.43,.235,.67}.at(variant);
        aspect=variant<3 ? V{.823,.879,1.421} : V{.916,.948,1.194};
        // Tilt the extraction lattice away from the dominant bedding
        // directions. Axis-aligned QEF bounds otherwise leave small square
        // flats at the deep toe and vertical voxel steps on exposed planes.
        grid[0]=unit({1.,.133,.147});
        grid[1]=unit(cross({-.167,.18,1.},grid[0]));
        grid[2]=cross(grid[0],grid[1]);
        ca=std::cos(az); sa=std::sin(az);
        dip=std::array<double,8>{.29,-.23,.19,.096,-.055,.43,.13,-.41}.at(variant);
        transverse=.14*signedUnit(seed+90);
        rate=variant==3||variant==4?1.32:(variant>=5?.92:1.);
    }

    V toSource(V q) const {
        return components(grid[0]*q.x+grid[1]*q.y+grid[2]*q.z,aspect);
    }
    V fromSource(V p) const {
        for (int i=0;i<3;++i) p[i]/=aspect[i];
        return {dot(p,grid[0]),dot(p,grid[1]),dot(p,grid[2])};
    }

    V ancestral(V p) const {
        // Match the deep taper and non-flat root of bedrock v1. Only
        // the buried portion keeps its distortion. Exposed planes remain
        // straight and finish along shallow irregular faults instead.
        const double x=p.x,y=p.y,z=p.z;
        if (z>10.) return p;
        const double toe=smooth((7.-z)/37.);
        const double taper=1.-toe*(.84+.107*std::cos(.19*x+.09*y+phase));
        const double fade=smooth((10.-z)/17.);
        return {
            x/(.033+.967*taper)+fade*(.385*std::sin(.128*y+.085*z+phase)+.125*std::sin(.424*z-.22*y)),
            y/taper+fade*(.335*std::cos(.219*x-.042*z)+.145*std::cos(.84*z-.13*x)),
            z+15.*smooth((2.-z)/34.)+fade*(.64*std::sin(.108*x+.07*y)-.37*std::cos(.185*y-.13*x+phase)
                                              +.087*std::sin(.39*y+.38*x))
        };
    }

    // Recesses are cuts by pairs of planes with a thickness limit. A
    // profile displacement alone follows the old rounded contour around
    // corners, giving each ledge the same character on every aspect.
    static double cleave(double mass, double coord, double period, double lip,
                          double depth, double opening, Id seed) {
        double t=coord/period;
        int i=int(std::floor(t));
        constexpr Id w=0x49db2347u;
        double a=period*(i+.226*signedUnit(seed+Id(i)*w));
        double b=period*(i+1.+.226*signedUnit(seed+Id(i+1)*w));
        if (coord-a>b-coord) { a=b; ++i; }
        const Id key=seed+Id(i)*w;
        const double side=(coord-a)*(signedUnit(key+7)<-.20?-1.:1.);
        const double width=lip*(1.+.27*signedUnit(key+11u));
        const double line=std::max(side-.83*width,-side-1.16*width);
        if (line>3.4) return mass;
        const double wall=std::max(side-.83*width+.63*opening*mass,-side-1.16*width+1.35*opening*mass);
        const double back=mass-depth*(1.+.37*signedUnit(key+55u));
        const double bevel=mass+line-width*.23;
        return std::min(mass,std::max({back,wall,.62*bevel}));
    }
    // Broad fracture systems in source metres. Seam width and depth change
    // together. A joint can die in a sound layer and resume on another bed.
    double major(V p,double d,double grain,double profile) const {
        const double x=p.x,y=p.y,z=p.z;
        const double bed=stone(tilt(V{x*.073,y*.062,z*.046}),seed+814);
        const double n=stone(tilt(V{x*.326,y*.221,z*.162}),seed+221);
        auto joint=[&](double position,double width,double depth,double lean,double activity) {
            activity=smooth(activity*.87+.067);
            const double t=position+.24*grain+.41*profile+.42*bed+.29*n;
            const double lip=width*std::clamp(.19+.55*activity+.39*n+.318*grain,.14,1.24);
            const double u=std::max(t-.67*lip,-t-lip);
            const double wall=std::max(t-.67*lip+.134*d,-t-lip+lean*d);
            const double back=d-depth*activity*(.92+.58*profile+.311*grain+.29*bed);
            // Crack off a different amount on each shoulder.
            const double chip=std::max(0.,.13-.59*profile+.86*n+.72*grain);
            const double breakage=.51*(d+u-.42*lip-chip*.85);
            return std::min(d,std::max({wall,back,breakage}));
        };
        if (kind==2) {
            const double jointA=x+.18*y-.419*z+.36*bed;
            const double a=joint(jointA+4.58,.823,2.24,.53,.49+.43*bed+.29*profile+.029*(z-18.));
            const double b=joint(jointA-17.29-.082*(y-5),.745,2.41,.46,.73-.38*bed+.43*n);
            const double c=joint(x-.26*y-.286*z+19.43,.695,1.88,.47,.61+.053*(z-22.)-.58*profile);
            const double e=joint(z+.62*x-.21*y-39.3,.714,1.66,.36,.68-.74*bed+.032*x);
            const double step=z-.54*(x-14.)+.34*(y-16.)-22.;
            const double strata=smooth((z-6.)/11.)*smooth((std::abs(step)-1.51)/3.4);
            const double trace=x+.312*z-.17*y-18.75+.61*bed-.41*profile+.913*smooth((step+2.)/4.)-.28;
            const double f=joint(trace,.743,2.04,.536,strata*(.84-.33*profile+.44*bed+.015*(z-22.)));
            return std::min({a,b,c,e,f});
        }
        if (kind==1) {
            const double stress=.83+.46*bed+.39*profile;
            const double line=x-.37*y+.105*z;
            const double a=joint(line+11.47,.794,2.23,.36,stress+.031*(z-30.));
            const double b=joint(line+14.7,.52,1.29,.46,.58-.71*bed+.057*(z-31.));
            const double c=joint(z-.36*x+.43*y-38.12,.785,1.83,.52,.74-.54*bed+.17*profile);
            const double e=joint(x+.32*y+.09*z-2.47,.73,1.96,.491,.73+.62*bed-.27*n);
            return std::min({a,b,c,e});
        }
        if (kind==0) {
            const double a=joint(x-.24*y+.27*z+5.97,.83,1.985,.53,.77+.57*bed+.16*profile);
            const double b=joint(z+.38*x-.249*y-15.94+.55*bed,.692,1.59,.452,.668-.78*bed+.38*n);
            const double c=joint(x+.37*y-.31*z-16.,.94,2.2,.42,.89+.32*bed+.18*n);
            return std::min({a,b,c});
        }
        return d;
    }
    // Expose hard mineral faces behind the flaky mantle. Each open wedge
    // runs out in more gently inclined adjacent planes. All intersections
    // are volumetric, including the lower tips of the chips.
    double face(V p,double d,double grit,double plate,double lap) const {
        const double x=p.x,y=p.y,z=p.z;
        const double patina=.066*grit+.194*plate+.056*lap;
        const double worn=patina-.38*std::max(0.,lap+.53*grit-.19);
        double clip=d;
        if (kind==2) {
            const double l=18.51-y-.147*(x-14.)-.061*(z-16.);
            const double cheek=l+std::max({0.,(x-18.)*.85+(z-18.)*.063,
                .43*(10.-x)-(z-16.)*.087,-.41*(z-9.+(x-16.)*.52)});
            const double crest=55.48-z-.24*x-.22*y;
            clip=std::min(cheek+worn,crest+patina);
        } else if (kind==1) {
            const double l=13.836-y+.157*(x+13.)-.044*(z-24.);
            const double socket=l+std::max({0.,.79*(-14.-x)+.21*(z-24.),
                .72*(x+9.)-.16*(z-26.),-.42*(z-23.4-.31*(x+11.))});
            clip=std::max(d-1.21*smooth((z-19.)/6.),socket+worn);
        }
        return std::min(d,std::max(clip,d-3.28));
    }
    double carve(V p,double rim,double solid) const {
        // The placed wall is flattened on local Z. Work in its physical
        // aspect so erosion doesn't compress into a stack of thin shelves.
        V q={p.x*ca+p.y*sa,p.y*ca-p.x*sa,p.z*(rate==1.?.405:.622)};
        q.z=q.z-dip*q.x+transverse*q.y;
        const double x=q.x, y=q.y, z=q.z;
        const V lamina={x*.83,y*.93,z*1.26};
        const V r=tilt(lamina);
        const V layer=tilt(V{x*.78,y*.91,z*1.28});
        const double block=stone(r*.081,seed+31);
        const double sheet=stone(layer*.115,seed+52);
        const double scar=stone(tilt(r)*.33,seed+49);
        const double grit=stone(tilt(layer)*.76,seed+91);
        const double fissure=stone(tilt(q)*.12,seed+94);
        const double hardness=smooth(.49+.91*block+.67*sheet);
        const double weather=smooth(.46-1.04*block+.46*scar);
        const double strike=x+.38*z+.142*y;
        const double oblique=y-.31*x-.344*z;
        const double offset=stone(q*.062,seed+301);
        const double seam=strike+.49*offset+.11*fissure+.138*scar+3.23*phase;
        const double bed=rate*z+.36*block+.19*offset+.082*scar+phase;
        const double joint=oblique+.37*block+.24*fissure+.053*grit+1.9*phase;
        const double lap=stone(layer*.237,seed+712);
        const double plate=stone(tilt(r)*.153,seed+305);
        const double shale=stone(lamina*.695,seed+821);
        const double stress=smooth(.59+1.31*sheet-.32*block-.21*lap);
        const double damage=smooth(.27+rim*4.43+weather*.43+.45*scar);
        const double flakes=std::max(0.,grit*.77+shale*.48+.37*lap-.18);
        const double volume=(kind==1?-.125:-.067)-.18*block+.197*sheet+.29*plate-.135*offset;
        const double broad=stone(tilt(lamina)*.273,seed+125);
        const double splinter=stone(tilt(tilt(layer))*.545,seed+210);
        const double vein=.88*broad+.254*splinter-.159*lap;
        const double bite=.52*std::max(0.,.32+scar+.57*grit-.31*plate);
        const double cleft=smooth(.84-std::abs(vein)*5.1);
        const double exposed=smooth(.46+1.25*sheet-.61*plate+.32*scar);
        const double wear=volume+(.31+.69*exposed)*(.077*grit+.059*shale+.119*lap+.138*scar)
            +damage*(.94*flakes+.205*scar-.077+cleft*bite+.042*splinter);
        const double core=face(p,solid-std::clamp(wear,-.75,1.42),grit,plate,lap);
        const double first=cleave(core,seam,10.13,.55+.149*scar,1.87*stress+.176,.225,seed+41);
        const double second=cleave(core,joint,8.03,.51+.129*grit,1.53*weather+.22,.334,seed+12);
        const double third=cleave(core,bed,5.84,.42+.117*shale,.13+1.13*hardness,.57,seed+24);
        const double column=major(p,core,shale,lap);
        const double fixed=std::min({first,second,third,column});
        const double split=std::abs(vein*2.74)-.281+.226*core;
        const double line=std::max(split,core-.40*smooth(.16+splinter+.61*plate+.49*scar));
        const double jointFace=std::min(fixed,line);
        return mix(jointFace,core,.36*smooth(rim*2.8));
    }

    double operator()(V p) {
        p=toSource(p);
        if (kind==0 && p.y>0.) {
            const double buttress=.52+.43*smooth((p.z-14.)/21.);
            p.y-=buttress*smooth((p.y-2.)/9.)*smooth((p.z+6.)/13.)*smooth((28.-std::abs(p.x+7.))/14.);
        }
        if (kind==2 && p.y>0.) {
            p.y+=.73*smooth((p.x-20.)/8.)*smooth((p.z-13.)/13.)*smooth(p.y/4.);
        }
        if (kind==2 && p.z>30. && p.y>0.) {
            // The high crown rakes back along an eroded saddle.
            p.y+=2.57*smooth((p.z-30.)/11.)*smooth((p.y-1.)/4.)*smooth((12.-std::abs(p.x-8.))/7.);
        }
        if (kind==1 && p.y>4.) {
            // Carry the narrow upper buttresses into a broad, shared toe.
            p.y-=1.62*smooth((p.y-5.)/6.)*smooth((32.-p.z)/11.)*smooth((p.z+4.)/12.)
                  *smooth((8.-std::abs(p.x+8.))/4.);
        }
        double edge=0.;
        const double d=core.sample(ancestral(p),edge);
        if (d<=-1. || d>=5.7) return d;
        return mix(d,carve(p,edge,d),smooth((5.7-d)/1.7));
    }
};

// Only two z slabs of signed samples, Hermite data and connectivity are
// resident. Every crossing owns one oriented quad. A cube with two separate
// contour loops gets two separate vertices. Split saddle arcs at their
// midpoints to prevent different sheets from sharing one topological edge.
struct Cut { V p,n; };
struct GridPoint { double distance; Cut edge[3]; };
struct Cell {
    Id corner[12];
    Id across[12][2];
};
struct Set {
    int parent[12];
    Set() { std::iota(parent,parent+12,0); }
    int find(int a) { while (a!=parent[a]) a=parent[a]; return a; }
    void join(int a,int b) { parent[find(a)]=find(b); }
};
constexpr int edge(int axis,int corner) {
    return 4*axis+((corner>>((axis+1)%3))&1)+2*((corner>>((axis+2)%3))&1);
}
constexpr int start(int e) {
    return ((e&1)<<((e/4+1)%3))+(((e&2)/2)<<((e/4+2)%3));
}
struct Contour {
    Strata& rock;
    const double step;
    V origin;
    int nx,ny,nz;
    vector<GridPoint> layers[2];
    vector<Cell> cache[2];
    Mesh mesh;
    int saddle=0;
    explicit Contour(Strata& field,double spacing): rock(field),step(spacing) {
        const auto& source=rock.shell.tree[0].box;
        const V low=source.lo-V{2.618,2.623,19.741};
        const V high=source.hi+V{2.62,2.83,2.62};
        Box lattice;
        for (int c=0;c<8;++c) {
            lattice.include(rock.fromSource({(c&1)?high.x:low.x,(c&2)?high.y:low.y,(c&4)?high.z:low.z}));
        }
        origin=lattice.lo;
        auto span=(lattice.hi-origin)*(1./step);
        nx=int(span.x)+2; ny=int(span.y)+2; nz=int(span.z)+2;
        require(nx>5 && ny>5 && nz>5 && nx<=840 && ny<=840 && nz<=840,"Unsupported grid size");
        for (int i=0;i<2;++i) {
            layers[i].resize(nx*ny);
            cache[i].resize(nx*ny);
        }
    }
    V world(int x,int y,int z) const { return origin+V{double(x),double(y),double(z)}*step; }
    GridPoint& sample(int x,int y,int z) { return layers[z&1][y*nx+x]; }
    Cell& cell(int x,int y,int z) { return cache[z&1][y*nx+x]; }
    Id point(V v) { mesh.points.push_back(v); return Id(mesh.points.size()-1); }

    Cut crossing(V p,int a,double d0,double d1) {
        const V delta=axis(a)*step;
        double lo=0.,hi=1.;
        double t=sat(d0/(d0-d1));
        const double sign=d0>0.?1.:-1.;
        // One nonlinear correction at a chipped corner. A true plane
        // already intersects the segment at the first linear estimate.
        const double at=rock(p+delta*t);
        if (at*sign>0.) { lo=t; d0=at; }
        else { hi=t; d1=at; }
        t=std::clamp(mix(lo,hi,d0/(d0-d1)),.015,.985);
        const V hit=p+delta*t;
        V n;
        for (int b=0;b<3;++b) {
            const V h=axis(b)*(.062*step);
            n[b]=rock(hit-h)-rock(hit+h);
        }
        n=unit(n);
        if (n[a]*sign<.035) n=axis(a)*sign;
        return {hit,n};
    }
    void prepare(int k) {
        for (int y=0;y<ny;++y) for (int x=0;x<nx;++x) {
            auto& now=sample(x,y,k);
            const V p=world(x,y,k);
            now.distance=rock(p);
            const bool inside=now.distance>0.;
            if (x==0 || y==0 || k==0 || x+1==nx || y+1==ny || k+1==nz) require(!inside,"Root or crown outside grid");
            for (int a=0;a<3;++a) {
                if ((a==0 && !x) || (a==1 && !y) || (a==2 && !k)) continue;
                auto& last=sample(x-(a==0),y-(a==1),k-(a==2));
                if (inside!=(last.distance>0.)) {
                    last.edge[a]=crossing(p-axis(a)*step,a,last.distance,now.distance);
                }
            }
        }
    }
    V fit(V local,const Cut* cuts[],Set& groups,int key) {
        V mid,rows[3],rhs;
        double count=0.;
        for (int e=0;e<12;++e) if (cuts[e] && groups.find(e)==key) {
            V p=(cuts[e]->p-local)*(1./step), n=cuts[e]->n;
            mid=mid+p;
            rhs=rhs+n*dot(p,n);
            for (int j=0;j<3;++j) rows[j]=rows[j]+n*n[j];
            count+=1.;
        }
        require(count>=3.,"Contour loop has fewer than three sides");
        mid=mid*(1./count);
        // Solve the sum of squared distances to all incident planes.
        // Regularise in grid space, never towards the centre of the cell.
        const double mass=.019*count;
        for (int j=0;j<3;++j) rows[j][j]+=mass;
        rhs=rhs+mid*mass;
        const V a=cross(rows[1],rows[2]), b=cross(rows[2],rows[0]), c=cross(rows[0],rows[1]);
        V q=V{dot(a,rhs),dot(b,rhs),dot(c,rhs)}*(1./dot(rows[0],a));
        for (int j=0;j<3;++j) {
            const double wall=std::clamp(q[j],.058,.942);
            q[j]=mix(wall,mid[j],.095*smooth((std::abs(q[j]-.5)-.36)*9.));
        }
        return local+q*step;
    }
    void connect(int x,int y,int z) {
        GridPoint* nodes[8];
        unsigned mask=0;
        for (int c=0;c<8;++c) {
            nodes[c]=&sample(x+(c&1),y+((c>>1)&1),z+(c>>2));
            mask|=unsigned(nodes[c]->distance>0.)<<c;
        }
        if (mask==0 || mask==255) return;
        Cell& here=cell(x,y,z);
        Set groups;
        const Cut* cuts[12]{};
        constexpr Id invalid=Id(-1);
        for (int i=0;i<12;++i) {
            int c=start(i), d=c|(1<<(i/4));
            if (((mask>>c)^(mask>>d))&1) {
                cuts[i]=&nodes[c]->edge[i/4];
                here.across[i][0]=here.across[i][1]=invalid;
            }
        }
        for (int a=0;a<3;++a) for (int side=0;side<=1;++side) {
            const int b=(a+1)%3, c=(a+2)%3;
            const int p=side<<a, q=p|(1<<b), r=q|(1<<c), s=p|(1<<c);
            int seq[4], count=0;
            for (int e:{edge(b,p),edge(c,q),edge(b,s),edge(c,p)}) if (cuts[e]) seq[count++]=e;
            if (count==2) groups.join(seq[0],seq[1]);
            if (count!=4) continue;
            const int offset=nodes[p]->distance*nodes[r]->distance< nodes[q]->distance*nodes[s]->distance;
            for (int j=0;j<4;j+=2) {
                int u=seq[j+offset],v=seq[(j+1+offset)%4];
                groups.join(u,v);
                if (side==0) {
                    Id id=point((cuts[u]->p+cuts[v]->p)*.5);
                    for (int i:{u,v}) here.across[i][(a+3-i/4)%3-1]=id;
                    ++saddle;
                }
            }
        }
        V local=world(x,y,z);
        for (int i=0;i<12;++i) if (cuts[i] && groups.find(i)==i) here.corner[i]=point(fit(local,cuts,groups,i));
        for (int i=0;i<12;++i) if (cuts[i]) here.corner[i]=here.corner[groups.find(i)];
        for (int a=0;a<3;++a) if (cuts[4*a]) {
            const int b=(a+1)%3,c=(a+2)%3;
            auto previous=[&](int d,int e)->Cell& {
                return cell(x-(b==0)*d-(c==0)*e,y-(b==1)*d-(c==1)*e,z-(b==2)*d-(c==2)*e);
            };
            const Cell& prevB=previous(1,0);
            const Cell& prevC=previous(0,1);
            const int l=4*a;
            Id quad[4]={here.corner[l],prevB.corner[l+1],previous(1,1).corner[l+3],prevC.corner[l+2]};
            Id mids[4]={here.across[l][0],prevB.across[l+1][1],prevC.across[l+2][0],here.across[l][1]};
            auto tri=[&](Id i,Id j,Id k){mesh.faces.push_back((mask&1)?Face{i,j,k}:Face{k,j,i});};
            const auto& points=mesh.points;
            auto quality=[&](Id i,Id j,Id k) {
                auto u=points[j]-points[i],v=points[k]-points[i];
                return cross(u,v)[a]/(sq(u)+sq(v)+sq(u-v));
            };
            int best=-1;
            double score=.0005;
            if (mids[0]==invalid && mids[1]==invalid && mids[2]==invalid && mids[3]==invalid) {
                for (int h=0;h<2;++h) {
                    double q=std::min(quality(quad[h],quad[h+1],quad[h+2]),
                                      quality(quad[h+2],quad[(h+3)%4],quad[h]));
                    if (q>score) { score=q; best=h; }
                }
            }
            if (best>=0) {
                tri(quad[best],quad[best+1],quad[best+2]);
                tri(quad[best+2],quad[(best+3)%4],quad[best]);
            } else {
                Id centre=point(cuts[l]->p);
                for (int h=0;h<4;++h) {
                    if (mids[h]==invalid) tri(quad[h],quad[(h+1)%4],centre);
                    else { tri(quad[h],mids[h],centre); tri(mids[h],quad[(h+1)%4],centre); }
                }
            }
        }
    }
    Mesh emit() {
        prepare(0);
        for (int k=0;k+1<nz;++k) {
            prepare(k+1);
            for (int j=0;j+1<ny;++j) for (int i=0;i+1<nx;++i) connect(i,j,k);
        }
        for (V& p:mesh.points) p=rock.toSource(p);
        return std::move(mesh);
    }
};

struct Islands {
    vector<Id> parent, size;
    explicit Islands(size_t n):parent(n),size(n,1) { std::iota(parent.begin(),parent.end(),0); }
    Id find(Id x) {
        while (parent[x]!=x) { parent[x]=parent[parent[x]]; x=parent[x]; }
        return x;
    }
    void join(Id a,Id b) {
        a=find(a); b=find(b);
        if (a==b) return;
        if (size[a]<size[b]) std::swap(a,b);
        parent[b]=a; size[a]+=size[b];
    }
};

void retain(Mesh& mesh) {
    Islands sets(mesh.points.size());
    for (const Face& f:mesh.faces) { sets.join(f[0],f[1]); sets.join(f[1],f[2]); }
    Id root=Id(std::max_element(sets.size.begin(),sets.size.end())-sets.size.begin());
    require(sets.size[root]>.96*mesh.points.size(),"Unexpected large detached mass");
    vector<Id> idx(mesh.points.size());
    Id n=0;
    for (Id i=0;i<mesh.points.size();++i) if (sets.find(i)==root) {
        idx[i]=n; mesh.points[n++]=mesh.points[i];
    }
    mesh.points.resize(n);
    n=0;
    for (Face f:mesh.faces) if (sets.find(f[0])==root) {
        for (Id& i:f) i=idx[i];
        mesh.faces[n++]=f;
    }
    mesh.faces.resize(n);
}

struct Topology {
    using Key=std::uint64_t;
    vector<Id> twin,head;
    static Id next(Id e) { return e%3==2 ? e-2 : e+1; }
    static Id from(const Mesh& mesh,Id e) { return mesh.faces[e/3][e%3]; }
    explicit Topology(const Mesh& mesh,Id maxDegree=64):twin(mesh.faces.size()*3),head(mesh.points.size()) {
        const size_t count=twin.size();
        vector<Id> order(count),degree(head.size(),0);
        vector<Key> edge(count);
        std::iota(order.begin(),order.end(),0);
        for (Id e=0;e<count;++e) {
            Id a=from(mesh,e),b=from(mesh,next(e));
            require(a!=b && a<head.size() && b<head.size(),"Repeated or out-of-range index");
            head[a]=e; degree[a]++;
            edge[e]=(Key(std::min(a,b))<<32)+std::max(a,b);
        }
        std::sort(order.begin(),order.end(),[&](Id a,Id b){return edge[a]<edge[b];});
        require(!(count&1),"Open output");
        for (Id i=0;i<count;i+=2) {
            Id a=order[i],b=order[i+1];
            require(edge[a]==edge[b] && (i<2 || edge[a]!=edge[order[i-1]]),"Non-manifold output edge");
            require(from(mesh,a)!=from(mesh,b),"Reversed surface");
            twin[a]=b; twin[b]=a;
        }
        for (Id i=0;i<head.size();++i) {
            require(degree[i]>=3 && degree[i]<=maxDegree,"Invalid vertex degree");
            Id e=head[i],n=0;
            do { e=next(twin[e]); ++n; } while (e!=head[i] && n<=degree[i]);
            require(n==degree[i],"Multiple vertex fans");
        }
    }
};

// Check non-local contacts after the final float32 round trip. Narrow
// saddle cells can put a fitted sharp corner on the wrong side of a
// neighbouring triangle even if the edge incidence alone is correct.
namespace verify {
struct SmallBox {
    float lo[3],hi[3];
    SmallBox(const Mesh& m,const Face& f) {
        for (int d=0;d<3;++d) {
            double a=m.points[f[0]][d],b=m.points[f[1]][d],c=m.points[f[2]][d];
            lo[d]=float(std::min({a,b,c})); hi[d]=float(std::max({a,b,c}));
        }
    }
    bool hits(const SmallBox& b) const {
        for(int i=0;i<3;++i) if(lo[i]>b.hi[i]||hi[i]<b.lo[i]) return false;
        return true;
    }
};
// Handle contacts at shared vertices separately from intersections inside faces.
bool pierces(const Mesh& m,const Face& u,const Face& v,int shared) {
    const auto& p=m.points;
    const V a=p[u[0]],b=p[u[1]],c=p[u[2]];
    const V normal=unit(cross(b-a,c-a));
    double height[3];
    for (int k=0;k<3;++k) height[k]=dot(p[v[k]]-a,normal);
    const double low=std::min({height[0],height[1],height[2]});
    const double high=std::max({height[0],height[1],height[2]});
    constexpr double eps=2.e-10;
    if (low>eps || high< -eps) return false;
    if (low>=-eps && high<=eps) {
        for (const auto& f:{u,v}) {
            V n=cross(p[f[1]]-p[f[0]],p[f[2]]-p[f[0]]);
            for (int j=0;j<3;++j) {
                V x=p[f[j]],line=unit(cross(n,p[f[(j+1)%3]]-x));
                const auto& g=f==u?v:u;
                double reach=-1.e9;
                for (Id i:g) reach=std::max(reach,dot(line,p[i]-x));
                if (reach<(shared?eps:-eps)) return false;
            }
        }
        return true;
    }
    if (shared>=2) return false;
    for (int k=0;k<3;++k) {
        const int j=(k+1)%3;
        if (shared && (std::find(u.begin(),u.end(),v[k])!=u.end()
                    || std::find(u.begin(),u.end(),v[j])!=u.end())) continue;
        if (height[k]*height[j]>0. || std::abs(height[k]-height[j])<eps) continue;
        const double t=height[k]/(height[k]-height[j]);
        const V pt=p[v[k]]+(p[v[j]]-p[v[k]])*t;
        if (dot(cross(b-a,pt-a),normal)>=-eps && dot(cross(c-b,pt-b),normal)>=-eps &&
            dot(cross(a-c,pt-c),normal)>=-eps) return true;
    }
    return false;
}
vector<Id> conflicts(const Mesh& mesh,double spacing) {
    const Box span=mesh.bounds();
    const double bin=2.42*spacing;
    vector<SmallBox> bounds;
    bounds.reserve(mesh.faces.size());
    double reach=0.;
    for (auto f:mesh.faces) {
        auto& b=bounds.emplace_back(mesh,f);
        for (int d=0;d<3;++d) reach=std::max(reach,.5*(b.hi[d]-b.lo[d]));
    }
    const int nx=int((span.hi.x-span.lo.x+2.*reach)/bin)+4;
    const int ny=int((span.hi.y-span.lo.y+2.*reach)/bin)+4;
    const int nz=int((span.hi.z-span.lo.z+2.*reach)/bin)+4;
    require(nx*ny*nz<12000000,"Oversized intersection index");
    const Id none=Id(-1);
    vector<Id> bins(nx*ny*nz,none),link(mesh.faces.size(),none),issues;
    auto key=[&](double x,int dim){ return int((x-span.lo[dim]+reach)/bin)+1; };
    for (Id i=0;i<bounds.size();++i) {
        const auto& a=bounds[i];
        int l[3],h[3],centre[3];
        for (int k=0;k<3;++k) {
            l[k]=key(a.lo[k]-reach,k); h[k]=key(a.hi[k]+reach,k);
            centre[k]=key(.5*double(a.lo[k])+.5*double(a.hi[k]),k);
        }
        for (int z=l[2];z<=h[2];++z) for (int y=l[1];y<=h[1];++y) for (int x=l[0];x<=h[0];++x) {
            for (Id j=bins[(z*ny+y)*nx+x];j!=none;j=link[j]) {
                if (!a.hits(bounds[j])) continue;
                const auto &s=mesh.faces[i],&t=mesh.faces[j];
                int shared=0;
                for (Id f:s) for (Id g:t) shared+=int(f==g);
                if (pierces(mesh,s,t,shared) || pierces(mesh,t,s,shared)) {
                    issues.push_back(i); issues.push_back(j);
                }
            }
        }
        Id& head=bins[(centre[2]*ny+centre[1])*nx+centre[0]];
        link[i]=head; head=i;
    }
    return issues;
}
}

// Relax only crossing loops, preserving the fitted planes elsewhere.
// Check the entire result after each pass so a correction cannot hide
// a second collision on the far side of a narrow split.
void untangle(Mesh& m,const Topology& topo,double spacing) {
    for (int attempt=0;attempt<=8;++attempt) {
        auto hits=verify::conflicts(m,spacing);
        if (!hits.empty()) std::fprintf(stderr,"Relaxing %zu crossing pairs\n",hits.size()/2);
        if (hits.empty()) return;
        if (attempt==8) break;
        vector<Id> ids;
        for (Id f:hits) for (Id v:m.faces[f]) ids.push_back(v);
        std::sort(ids.begin(),ids.end());
        ids.erase(std::unique(ids.begin(),ids.end()),ids.end());
        vector<V> targets;
        for (Id i:ids) {
            Id e=topo.head[i];
            int n=0;
            V p;
            do {
                p=p+m.points[Topology::from(m,topo.twin[e])];
                ++n;
                e=Topology::next(topo.twin[e]);
            } while (e!=topo.head[i]);
            targets.push_back(roundtrip(m.points[i]*.41+p*(.59/n)));
        }
        for (size_t j=0;j<ids.size();++j) m.points[ids[j]]=targets[j];
    }
    throw std::runtime_error("Unresolved triangle crossings");
}

struct Attribute {
    float p[3], normal[3], uv[2];
};
static_assert(sizeof(Attribute)==32,"Unexpected attribute padding");
struct Render {
    vector<Attribute> points;
    vector<Face> faces;
    explicit Render(const Mesh& mesh,const Topology& topology,double sharpness) {
        const auto& p=mesh.points;
        vector<V> normals(mesh.faces.size());
        vector<int> axes(mesh.faces.size());
        points.reserve(p.size()*2);
        faces.resize(mesh.faces.size());
        for (size_t i=0;i<mesh.faces.size();++i) {
            auto [a,b,c]=mesh.faces[i];
            V n=normals[i]=unit(cross(p[b]-p[a],p[c]-p[a]));
            int k=std::abs(n.y)>std::abs(n.x)?1:0;
            axes[i]=std::abs(n.z)>std::abs(n[k])?2:k;
        }
        const double threshold=std::cos(sharpness*pi/180.);
        for (Id i=0;i<p.size();++i) {
            Id edges[64];
            V weighted[64];
            int n=0,first=0;
            double worst=1.;
            Id a=topology.head[i];
            do {
                V u=p[Topology::from(mesh,Topology::next(a))]-p[i];
                V v=p[Topology::from(mesh,Topology::next(Topology::next(a)))]-p[i];
                const double angle=std::atan2(length(cross(u,v)),dot(u,v));
                weighted[n]=normals[a/3]*angle;
                edges[n++]=a;
                Id b=Topology::next(topology.twin[a]);
                double score=dot(normals[a/3],normals[b/3]);
                if (score<worst) { worst=score; first=n; }
                a=b;
            } while (a!=topology.head[i]);
            // Smooth within each fan between two hard breaks. Stop around
            // tightly wound tips even if no individual turn is very large.
            int start=first;
            while (start<first+n) {
                V axisSum;
                int end=start;
                do {
                    Id e=edges[end%n];
                    if (end>start && (dot(normals[e/3],normals[edges[(end-1)%n]/3])<threshold ||
                                      dot(normals[e/3],unit(axisSum))<.785)) break;
                    axisSum=axisSum+weighted[(end++)%n];
                } while (end<first+n);
                V normal=unit(axisSum);
                require(sq(normal)>.99,"Zero normal");
                Id map[3]={Id(-1),Id(-1),Id(-1)};
                for (;start<end;++start) {
                    Id e=edges[start%n];
                    int k=axes[e/3];
                    if (map[k]==Id(-1)) {
                        V q=p[i];
                        double u=(k==0?-q.y:q.x)*.25, v=(k==2?q.y:-q.z)*.25;
                        map[k]=Id(points.size());
                        points.push_back({{float(q.x),float(q.y),float(q.z)},
                                          {float(normal.x),float(normal.y),float(normal.z)},
                                          {float(u),float(v)}});
                    }
                    faces[e/3][e%3]=map[k];
                }
            }
        }
    }
};

void emit(const Mesh& mesh,double sharpness) {
    const Render model(mesh,Topology(mesh),sharpness);
    const Id n=Id(model.points.size()),m=Id(model.faces.size()),welded=Id(mesh.points.size());
    require(n>0 && m>0,"Empty render data");
    std::fwrite(&n,4,1,stdout); std::fwrite(&m,4,1,stdout); std::fwrite(&welded,4,1,stdout);
    std::fwrite(model.points.data(),sizeof(Attribute),n,stdout);
    std::fwrite(model.faces.data(),4,3*m,stdout);
    require(!std::ferror(stdout),"Mesh write failed");
}
Mesh sculpt(const Mesh& input,int variant,double step,double scale) {
    Mesh output=[&](){ Strata field(input,variant); return Contour(field,step).emit(); }();
    size_t fragments=output.faces.size();
    retain(output);
    for (V& p:output.points) p=roundtrip(p*scale);
    const Topology topology(output);
    untangle(output,topology,step*scale);
    double minArea=1.e10,area=0.;
    for (auto [i,j,k]:output.faces) {
        const auto& p=output.points;
        double a=.5*length(cross(p[j]-p[i],p[k]-p[i]));
        minArea=std::min(minArea,a); area+=a;
    }
    require(minArea>1.e-11,"Collapsed output face");
    const double ratio=output.volume()/(input.volume()*scale*scale*scale);
    require(ratio>.68 && ratio<1.17,"Volume out of bounds");
    // All of the UV and crease splits below must still weld one-to-one
    // to the vertices whose incidence and intersections were verified.
    {
        vector<Id> order(output.points.size());
        std::iota(order.begin(),order.end(),0);
        const auto& positions=output.points;
        std::sort(order.begin(),order.end(),[&](Id i,Id j) {
            V p=positions[i],q=positions[j];
            return std::tie(p.x,p.y,p.z)<std::tie(q.x,q.y,q.z);
        });
        for (size_t i=1;i<order.size();++i)
            require(sq(positions[order[i]]-positions[order[i-1]])>0.,"Coincident output vertices");
    }
    std::fprintf(stderr,"faces %zu removed %zu volume %.4f area %.2f min %.2g Euler %d\n",
                 output.faces.size(),fragments-output.faces.size(),ratio,area,minArea,
                 int(output.points.size())-int(output.faces.size()/2));
    return output;
}
} // namespace bedrock

#ifndef BEDROCK_TEST
int main(int argc,char** argv) {
    using namespace bedrock;
    try {
        require(argc==4 || argc==5,"Use fracture_bedrock.py to run this helper");
        int variant=std::stoi(argv[1]);
        double step=std::stod(argv[2]),scale=std::stod(argv[3]);
        require(variant>=0 && variant<=7 && step>=.32 && step<=.70 && scale>=.3 && scale<=1.,
                "Invalid sculpt settings");
        const double sharpness=argc==5 ? std::stod(argv[4]) : 33.;
        require(sharpness>0. && sharpness<80.,"Invalid crease threshold");
        const Mesh mesh=Mesh::read(scale);
        Topology sourceTopology(mesh,1024);
        emit(sculpt(mesh,variant,step,scale),sharpness);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"Bedrock generation failed (%s)\n",e.what());
        return 1;
    }
}
#endif
