// Position-only low-angle silhouette replay. The benchmark uses no material
// opacity or lighting. Each true source triangle is clipped against z = sink.
// The ordinates span +/-3 m so a foreshortened crown remains fully inside.
#include "cards.cpp"
namespace {
struct Column {
    int w,h;
    double ax,ay,cz,sz,scale;
    std::vector<uint8_t> filled;
    std::vector<int> touched;
    Column(double angle,double pitch,int ppm)
        :w(int(widthM*float(ppm))),h(6*ppm),ax(std::cos(angle)),ay(std::sin(angle)),
         cz(std::cos(pitch)),sz(std::sin(pitch)),scale(ppm),filled(size_t(w)*h) {}
    Vertex transform(const Source& v,const Root& r) const {
        const double x=(r.c*v.x+r.s*v.z)*r.width+r.x;
        const double y=(-r.s*v.x+r.c*v.z)*r.width+r.z;
        const double z=r.height*v.y+r.y;
        const double xx=ay*x-ax*y;
        const double zz=cz*z-sz*(ax*x+ay*y);
        return {float(.5*w+xx*scale-.5),float(.5*h-zz*scale-.5),float(z),0,0,0,0,0};
    }
    void triangle(const Vertex& a,const Vertex& b,const Vertex& c,float sink) {
        const float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y;
        const float det=bx*cy-cx*by;
        if(std::abs(det)<1.e-10f || std::max({a.depth,b.depth,c.depth})<sink)return;
        const float inv=1.f/det;
        const int x0=std::max(0,int(std::ceil(std::min({a.x,b.x,c.x}))));
        const int y0=std::max(0,int(std::ceil(std::min({a.y,b.y,c.y}))));
        const int x1=std::min(w-1,int(std::floor(std::max({a.x,b.x,c.x}))));
        const int y1=std::min(h-1,int(std::floor(std::max({a.y,b.y,c.y}))));
        for(int y=y0;y<=y1;++y) {
            const float py=float(y)-a.y;
            for(int x=x0;x<=x1;++x) {
                const int idx=y*w+x;
                if(filled[idx])continue;
                const float px=float(x)-a.x;
                const float tb=(px*cy-cx*py)*inv;
                if(tb< -2.e-6f || tb>1.000002f)continue;
                const float tc=(bx*py-px*by)*inv;
                const float ta=1.f-tb-tc;
                if(tc< -2.e-6f || ta< -2.e-6f)continue;
                if(ta*a.depth+tb*b.depth+tc*c.depth<sink)continue;
                filled[idx]=1;
                touched.push_back(idx);
            }
        }
    }
    void add(const Source* raw,const uint32_t* idx,int ni,const Root& root,std::vector<Vertex>& scratch,float sink) {
        for(size_t i=0;i<scratch.size();++i)scratch[i]=transform(raw[i],root);
        for(int j=0;j<ni;j+=3)triangle(scratch[idx[j]],scratch[idx[j+1]],scratch[idx[j+2]],sink);
    }
    double area() const {return double(touched.size())/(scale*scale);}
};
} // namespace

extern "C" int measure_angle(const Source* raw,int nv,const uint32_t* idx,int ni,const Root* roots,
                              const int32_t* counts,double yaw,double off,double pitch,int ppm,float sink,
                              double* results) {
    if(!(raw && nv>2 && idx && ni>2 && ni%3==0 && roots && counts && results))return 1;
    if(!(pitch>=0. && pitch<1.5 && ppm>=16 && ppm<1024 && ppm%2==0))return 2;
    for(int i=0;i<ni;++i)if(idx[i]>=uint32_t(nv))return 3;
    Column trueView(yaw+off,pitch,ppm),card(yaw,0.,ppm);
    std::vector<Vertex> scratch(static_cast<size_t>(nv));
    int root=0;
    for(int d=0;d<8;++d) {
        if(counts[d]<=root||counts[d]>97)return 4;
        while(root<counts[d]){
            const auto& r=roots[root++];
            trueView.add(raw,idx,ni,r,scratch,sink);
            card.add(raw,idx,ni,r,scratch,sink);
        }
        double* row=results+4*d;
        row[0]=trueView.area();
        row[1]=card.area()*trueView.cz;
        double mean=0.,base=0.;
        for(int idx2:trueView.touched)mean+=.5*trueView.h-idx2/trueView.w-.5;
        for(int idx2:card.touched)base+=.5*card.h-idx2/card.w-.5;
        row[2]=mean/(double(trueView.touched.size())*ppm);
        row[3]=base*trueView.cz/(double(card.touched.size())*ppm);
    }
    return 0;
}
