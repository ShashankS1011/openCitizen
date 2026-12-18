// CPU orthographic projections of actual FullField geometry. Called synchronously
// by bake.py using contiguous arrays. Each row in the atlas has eight nested levels.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
constexpr float widthM = 5.5f, bottomM = -.12f, topM = 1.04f;
constexpr int width = 448, height = 96;

struct Rgb { uint8_t v[3]; };
struct Rgba { uint8_t v[4]; };
struct Source { float x,y,z,nx,ny,nz,u,v; };
struct Root { double x,y,z,c,s,width,height; };
struct Vertex { float x,y,depth,nx,ny,nz,u,v; };
struct Hit {
    float depth=-100.f;
    float u=0.f,v=0.f,nx=0.f,ny=0.f;
};
struct Mean {
    float alpha=0.f,r=0.f,g=0.f,b=0.f,ao=0.f,rough=0.f,trans=0.f,nx=0.f,ny=0.f,depth=0.f;
};
struct Range { float lo=100.f,hi=-100.f; };
static_assert(sizeof(Source)==8*sizeof(float));
static_assert(sizeof(Mean)==10*sizeof(float));
static_assert(sizeof(Root)==7*sizeof(double));
static_assert(sizeof(Rgb)==3 && sizeof(Rgba)==4);
static_assert(sizeof(Range)==2*sizeof(float));

float linear(int i) {
    const double s = double(i)/255.;
    return float(s <= .04045 ? s/12.92 : std::pow((s+.055)/1.055,2.4));
}
constexpr int w0=4096;
struct Material {
    float decode[256];
    const Rgba* colour;
    const Rgb* packed;
    int w;
    Material(const Rgba* a,const Rgb* b,int side):colour(a),packed(b),w(side) {
        for(int i=0;i<256;++i)decode[i]=linear(i);
    }
    void sample(const Hit& h, Mean& dst) const {
        const float u=h.u*float(w)-.5f, v=h.v*float(w)-.5f;
        const int x=int(std::floor(u)),y=int(std::floor(v));
        const float sx=u-float(x),sy=v-float(y);
        const int mask=w-1;
        const int row0=(y&mask)*w,row1=((y+1)&mask)*w;
        const int a=x&mask,b=(x+1)&mask;
        // Interpolate in linear space. Alpha of the raw atlas only controls
        // colour dilation. It must never punch holes in opaque GLB geometry.
        const auto add=[&](int pos,float weight) {
            auto c=colour[pos];
            dst.r+=decode[c.v[0]]*weight;
            dst.g+=decode[c.v[1]]*weight;
            dst.b+=decode[c.v[2]]*weight;
            auto p=packed[pos];
            const float s=weight/255.f;
            dst.ao+=p.v[0]*s;
            dst.rough+=p.v[1]*s;
            dst.trans+=p.v[2]*s;
        };
        add(row0+a,(1-sx)*(1-sy)); add(row0+b,sx*(1-sy));
        add(row1+a,(1-sx)*sy); add(row1+b,sx*sy);
        dst.nx+=h.nx; dst.ny+=h.ny; dst.depth+=h.depth;
    }
};

struct Projector {
    int ss,w,h;
    float ax,ay;
    std::vector<Hit> hits;
    Range bounds[height];
    Projector(int ssIn,int view)
        :ss(ssIn),w(width*ss),h(height*ss),
         ax(float((view==0)-(view==2))),ay(float((view==1)-(view==3))),
         hits(size_t(w)*h){}
    // Work in raw GLB XYZ first, then use UE XZY. The object-to-eye direction
    // in the UE horizontal plane is (ax,ay), screen right is (ay,-ax).
    bool vertex(const Source& v,const Root& r,Vertex& o) {
        const auto gx=float((r.c*v.x+r.s*v.z)*r.width+r.x);
        const auto gy=float(r.height*v.y+r.y);
        const auto gz=float((-r.s*v.x+r.c*v.z)*r.width+r.z);
        const auto nx=(r.c*v.nx+r.s*v.nz)/r.width;
        const auto ny=v.ny/r.height;
        const auto nz=(-r.s*v.nx+r.c*v.nz)/r.width;
        const double len=std::sqrt(nx*nx+ny*ny+nz*nz);
        if(!(len>1.e-8))return false;
        const float x=ay*gx-ax*gz;
        const float tx=x/widthM+.5f;
        const float ty=(topM-gy)/(topM-bottomM);
        if(!(tx>0.f && tx<1.f && ty>0.f && ty<1.f))return false;
        const int y=std::clamp(int(ty*height),0,height-1);
        bounds[y].lo=std::min(bounds[y].lo,x);
        bounds[y].hi=std::max(bounds[y].hi,x);
        o={tx*float(w)-.5f,ty*float(h)-.5f,ax*gx+ay*gz,
           float((ay*nx-ax*nz)/len),float(ny/len),float((ax*nx+ay*nz)/len),v.u,v.v};
        return true;
    }
    void triangle(const Vertex& a,const Vertex& b,const Vertex& c) {
        const float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y;
        const float det=bx*cy-cx*by;
        if(std::abs(det)<1.e-10f)return;
        const float inv=1.f/det;
        const int x0=std::max(0,int(std::ceil(std::min({a.x,b.x,c.x}))));
        const int y0=std::max(0,int(std::ceil(std::min({a.y,b.y,c.y}))));
        const int x1=std::min(w-1,int(std::floor(std::max({a.x,b.x,c.x}))));
        const int y1=std::min(h-1,int(std::floor(std::max({a.y,b.y,c.y}))));
        // Double sided. Depth, UV and normal all use the same sample ray.
        for(int y=y0;y<=y1;++y) {
            const float py=float(y)-a.y;
            auto* line=hits.data()+size_t(y)*w;
            for(int x=x0;x<=x1;++x) {
                const float px=float(x)-a.x;
                const float tb=(px*cy-cx*py)*inv;
                if(tb< -2.e-6f || tb>1.000002f) continue;
                const float tc=(bx*py-px*by)*inv;
                const float ta=1.f-tb-tc;
                if(tc< -2.e-6f || ta< -2.e-6f)continue;
                const auto interp=[&](float Vertex::*f){return ta*(a.*f)+tb*(b.*f)+tc*(c.*f);};
                const float depth=interp(&Vertex::depth);
                auto& h0=line[x];
                if(!(depth>h0.depth))continue;
                const float nx=interp(&Vertex::nx),ny=interp(&Vertex::ny),nz=interp(&Vertex::nz);
                const float side=nz<0.f?-1.f:1.f;
                const float scale=side/std::sqrt(std::max(nx*nx+ny*ny+nz*nz,1.e-14f));
                h0={depth,interp(&Vertex::u),interp(&Vertex::v),nx*scale,ny*scale};
            }
        }
    }
    void resolve(const Material& mat,Mean* result) const {
        for(int y=0;y<height;++y) for(int x=0;x<width;++x) {
            Mean m{};
            int used=0;
            for(int j=0;j<ss;++j) {
                const Hit* line=hits.data()+size_t(y*ss+j)*w+x*ss;
                for(int i=0;i<ss;++i) {
                    const auto& h0=line[i];
                    if(h0.depth< -50.f)continue;
                    mat.sample(h0,m);
                    ++used;
                }
            }
            if(used) {
                m.alpha=float(used)/float(ss*ss);
                const float inv=1.f/float(used);
                m.r*=inv; m.g*=inv; m.b*=inv; m.ao*=inv; m.rough*=inv;
                m.trans*=inv; m.nx*=inv; m.ny*=inv; m.depth*=inv;
            }
            result[y*width+x]=m;
        }
    }
};

// Native opaque source maps use 6 rounds of local eight-way colour expansion,
// then a 2x2 pull-push for distant empty regions. Keep this stage independent
// of the billboard's final subpixel alpha and mip padding.
struct Linear { float c[3]; };
void pullPush(Linear* values,uint8_t* valid,int n) {
    if(n<2)return;
    const int half=n/2;
    std::vector<Linear> next(size_t(half)*half);
    std::vector<uint8_t> present(next.size());
    bool missing=false;
    for(int j=0;j<half;++j)for(int i=0;i<half;++i) {
        const auto id=j*half+i;
        auto& v=next[id];
        int count=0;
        for(int y=0;y<2;++y)for(int x=0;x<2;++x) {
            const int k=(2*j+y)*n+2*i+x;
            if(!valid[k])continue;
            for(int l=0;l<3;++l)v.c[l]+=values[k].c[l];
            ++count;
        }
        if(count) {
            for(auto& z:v.c)z/=float(count);
            present[id]=1;
        } else missing=true;
    }
    if(missing)pullPush(next.data(),present.data(),half);
    for(int y=0;y<n;++y)for(int x=0;x<n;++x) {
        const int k=y*n+x;
        if(!valid[k])values[k]=next[(y/2)*half+x/2];
    }
}
} // namespace

// Original opacity and core RGB bytes are retained. The source opacity is
// useful only as a dilation seed. Opaque geometry determines final coverage.
extern "C" int card_dilate(Rgba* pixels,int n) {
    if(!pixels||n<2 || n>w0 || (n&(n-1)))return 1;
    const size_t total=size_t(n)*n;
    std::vector<Linear> data(total);
    std::vector<uint8_t> valid(total);
    std::array<float,256> decode;
    for(int k=0;k<256;++k)decode[k]=linear(k);
    size_t count=0;
    for(size_t i=0;i<total;++i) {
        if(pixels[i].v[3]<199)continue;
        for(int k=0;k<3;++k)data[i].c[k]=decode[pixels[i].v[k]];
        valid[i]=1;
        ++count;
    }
    if(!count)return 2;
    for(int round=1;round<=6 && count<total;++round) {
        const size_t before=count;
        for(int j=0;j<n;++j)for(int i=0;i<n;++i) {
            const int idx=j*n+i;
            if(valid[idx])continue;
            auto& q=data[idx];
            float weight=0.f;
            for(int y=std::max(0,j-1);y<=std::min(n-1,j+1);++y) {
                for(int x=std::max(0,i-1);x<=std::min(n-1,i+1);++x) {
                    const int k=y*n+x;
                    if(!valid[k] || valid[k]>round)continue;
                    const float w=x==i || y==j ? 1.f : .7071f;
                    for(int c=0;c<3;++c)q.c[c]+=w*data[k].c[c];
                    weight+=w;
                }
            }
            if(weight>0.f) {
                for(auto& c:q.c)c/=weight;
                valid[idx]=uint8_t(round+1);
                ++count;
            }
        }
        if(before==count)break;
    }
    if(count<total)pullPush(data.data(),valid.data(),n);
    std::array<uint8_t,65536> encode;
    for(int i=0;i<65536;++i) {
        const double l=double(i)/65535.;
        encode[i]=uint8_t(std::lround(255.*(l<=.0031308?12.92*l:1.055*std::pow(l,1./2.4)-.055)));
    }
    for(size_t k=0;k<total;++k)if(valid[k]!=1) {
        for(int c=0;c<3;++c) {
            const float s=std::clamp(data[k].c[c],0.f,1.f);
            pixels[k].v[c]=encode[size_t(s*65535.f+.5f)];
        }
    }
    return 0;
}

extern "C" int card_row(const Source* source,int nv,const uint32_t* indices,int ni,
                        const Root* roots,const int32_t* counts,int levels,int view,int ss,
                        const Rgba* colour,const Rgb* packed,int side,Mean* output,Range* spans) {
    if(!source||!indices||!roots||!counts||!colour||!packed||!output||!spans)return 1;
    if(nv<3||ni<3||ni%3||levels<1||levels>8||view<0||view>3||ss<1||ss>12)return 2;
    if(side<1 || side>w0 || (side&(side-1)))return 3;
    for(int i=0;i<ni;++i)if(indices[i]>=uint32_t(nv))return 4;
    for(int i=0;i<levels;++i)if(counts[i]<= (i==0 ? 0 : counts[i-1]) || counts[i]>97)return 5;
    Material mat(colour,packed,side);
    Projector screen(ss,view);
    std::vector<Vertex> vertices(static_cast<size_t>(nv));
    int root=0;
    for(int d=0;d<levels;++d) {
        while(root<counts[d]) {
            const auto& r=roots[root++];
            if(!(r.height>0. && r.width>0.))return 6;
            for(int i=0;i<nv;++i)if(!screen.vertex(source[i],r,vertices[i]))return 7;
            for(int i=0;i<ni;i+=3)screen.triangle(vertices[indices[i]],vertices[indices[i+1]],vertices[indices[i+2]]);
        }
        std::copy(std::begin(screen.bounds),std::end(screen.bounds),spans+d*height);
        screen.resolve(mat,output+d*width*height);
    }
    return 0;
}
