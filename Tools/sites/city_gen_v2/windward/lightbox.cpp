// Small offline renderer for the two depth planes of a glazed bay.
// Coordinates are in metres. Run via python -m Tools.sites.city_gen_v2.windward.atlas.
// A single native thread, no engine dependencies, fixed per-pixel sample sequence.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <numeric>
#include <vector>

namespace {
struct V {
    float x,y,z;
    float operator[](int axis) const { return axis == 0 ? x : axis == 1 ? y : z; }
};
V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V operator*(V a,float w){return {a.x*w,a.y*w,a.z*w};}
V operator*(V a,V b){return {a.x*b.x,a.y*b.y,a.z*b.z};}
V min3(V a,V b){return {std::min(a.x,b.x), std::min(a.y,b.y), std::min(a.z,b.z)};}
V max3(V a,V b){return {std::max(a.x,b.x), std::max(a.y,b.y), std::max(a.z,b.z)};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V unit(V a){return a*(1.f/std::sqrt(std::max(dot(a,a),1.e-24f)));}
struct Ray {
    V eye,dir,inv;
    static float reciprocal(float v){return 1.f/(std::abs(v)<1.e-12f ? 1.e-12f : v);}
    Ray(V p,V d):eye(p),dir(d),inv{reciprocal(d.x),reciprocal(d.y),reciprocal(d.z)}{}
};
struct Bounds {
    V lo{1.e8f,1.e8f,1.e8f},hi{-1.e8f,-1.e8f,-1.e8f};
    void add(V v){lo=min3(lo,v);hi=max3(hi,v);}
    bool hit(const Ray& r,float maxT) const {
        V a=(lo-r.eye)*r.inv,b=(hi-r.eye)*r.inv;
        V p=min3(a,b), q=max3(a,b);
        return std::max(std::max(p.x,p.y),std::max(0.f,p.z)) <=
               std::min(std::min(q.x,q.y),std::min(maxT,q.z))+.000002f;
    }
};
struct Panel { V a,b,c,albedo; float flux; };
struct Lamp { V origin, halfSize, colour; };
static_assert(sizeof(Panel)==13*sizeof(float) && sizeof(Lamp)==9*sizeof(float));
struct Face {
    V a,u,v,n,mid,colour;
    float flux;
    int tag;
    bool hit(const Ray& r,float& distance) const {
        V b=cross(r.dir,v);
        const float det=dot(u,b);
        if(std::abs(det)<1.e-10f)return false;
        V c=r.eye-a;
        const float x=dot(c,b)/det;
        if(x<0.f || x>1.f)return false;
        V d=cross(c,u);
        const float y=dot(d,r.dir)/det;
        if(y<0.f || x+y>1.f)return false;
        const float t=dot(d,v)/det;
        if(t<.0001f || t>=distance)return false;
        distance=t;
        return true;
    }
};
struct Node {
    Bounds box;
    int begin,end,child=-1;
};
struct Scene {
    std::vector<Face> faces;
    std::vector<Node> nodes;

    bool load(int count){
        std::vector<Panel> input(count);
        if(fread(input.data(),sizeof(Panel),count,stdin)!=size_t(count))return false;
        faces.reserve(count);
        for(auto& p:input){
            V u=p.b-p.a,v=p.c-p.a,n=cross(u,v);
            if(dot(n,n)<1.e-17f)continue;
            faces.push_back({p.a,u,v,unit(n),(p.a+p.b+p.c)*(1.f/3.f),
                             p.albedo,p.flux,int(faces.size())});
        }
        if(!faces.empty()){
            nodes.resize(1);
            build(0,0,static_cast<int>(faces.size()));
        }
        return true;
    }
    void build(int idx,int a,int b){
        Node current;
        current.begin=a; current.end=b;
        Bounds centres;
        for(int i=a;i<b;i++){
            const auto& f=faces[i];
            current.box.add(f.a);current.box.add(f.a+f.u);current.box.add(f.a+f.v);
            centres.add(f.mid);
        }
        if(b-a>5){
            V d=centres.hi-centres.lo;
            int axis=(d.x>d.y ? 0 : 1);
            if(d.z>d[axis])axis=2;
            int m=(a+b)/2;
            std::nth_element(faces.begin()+a,faces.begin()+m,faces.begin()+b,
                [axis](const Face& f,const Face& g){
                    return f.mid[axis]==g.mid[axis]?f.tag<g.tag:f.mid[axis]<g.mid[axis];
                });
            current.child=int(nodes.size());
            nodes.resize(nodes.size()+2);
            build(current.child,a,m);build(current.child+1,m,b);
        }
        nodes[idx]=current;
    }
    template<bool Any> const Face* first(const Ray& r,float& closest) const {
        if(nodes.empty())return nullptr;
        const Face* best=nullptr;
        int stack[48]={0};
        int depth=1;
        while(depth>0){
            auto& node=nodes[stack[--depth]];
            if(!node.box.hit(r,closest))continue;
            if(node.child>=0){
                stack[depth++]=node.child;stack[depth++]=node.child+1;
            }else{
                for(int i=node.begin;i<node.end;i++){
                    auto& face=faces[i];
                    if(face.hit(r,closest)){
                        if(Any)return &face;
                        best=&face;
                    }
                }
            }
        }
        return best;
    }
};

struct Samples {
    uint32_t seed;
    float next(){
        seed=seed*747796405u+2891336453u;
        uint32_t word=((seed>>((seed>>28u)+4u))^seed)*277803737u;
        return float(((word>>22u)^word)>>8u)*(1.f/16777216.f);
    }
    V volume(){return {next()-.5f,next()-.5f,next()-.5f};}
};

struct Room {
    Scene rear,front;
    std::vector<Lamp> lamps;
    V ambient;
    float width,depth,height;
    bool occluded(const Ray& r,float far) const{
        return rear.first<true>(r,far) || front.first<true>(r,far);
    }
    V colour(const Ray& r,const Face& f,float t,Samples& s) const{
        V n=dot(f.n,r.dir)>0.f?f.n*(-1.f):f.n;
        V p=r.eye+r.dir*t+n*.0012f;
        V light=ambient*(.83f+.28f*n.z);
        // Short rays darken joints and the feet of the furniture.
        for(int j=0;j<2;j++){
            V ao=unit(unit(s.volume())+n);
            if(occluded(Ray(p,ao),.83f))light=light*.58f;
        }
        for(const auto& lamp:lamps){
            V delta=lamp.origin+(lamp.halfSize*s.volume())*2.f-p;
            const float cosine=dot(n,delta);
            if(cosine<=0.f)continue;
            float d2=std::max(dot(delta,delta),.002f);
            if(occluded(Ray(p,delta),.996f))continue;
            light=light+lamp.colour*(cosine/((d2+.40f)*std::sqrt(d2)));
        }
        // The atlas is linear HDR until packing. Glints come from the real
        // game sky, glass and mullions. The interior holds diffuse light.
        return f.colour*light+f.colour*f.flux;
    }
    bool render(int k,int size,int side,int samples) const {
        std::vector<std::array<float,4>> line(size);
        for(int y=0;y<size;y++){
            for(int x=0;x<size;x++){
                Samples s{uint32_t(((k*2+side)*size+y)*size+x)};
                V sum{};int coverage=0;
                for(int a=0;a<samples;a++){
                    for(int b=0;b<samples;b++){
                        float u=(x+(a+s.next())/samples)/size;
                        float v=(y+(b+s.next())/samples)/size;
                        V pane{(u-.5f)*width,.0001f,(1-v)*height};
                        V travel=side ? V{0,1,0}:V{pane.x,depth,pane.z-height*.5f};
                        Ray r(pane,unit(travel));
                        float t=128.f;
                        const Face* f=(side?front:rear).first<false>(r,t);
                        if(f){
                            sum=sum+colour(r,*f,t,s);coverage++;
                        }
                    }
                }
                V v=sum*(1.f/std::max(1,coverage));
                line[x]={v.x,v.y,v.z,float(coverage)/(samples*samples)};
            }
            if(fwrite(line.data(),16,size,stdout)!=size_t(size))return false;
        }
        return true;
    }
};

// Share the exact intersection implementation with the editor-independent
// fit checks. Each probe reports signed clearance from the probe origin.
int survey(){
    std::array<int32_t,2> header;
    if(fread(header.data(),4,2,stdin)!=2)return 7;
    const auto [count,queries]=header;
    if(count<1 || count>2000000 || queries<1 || queries>2000000)return 8;
    Scene scene;
    if(!scene.load(count))return 9;
    std::vector<float> distance(queries,-1.f);
    for(int i=0;i<queries;i++){
        V points[2];
        if(fread(points,sizeof(V),2,stdin)!=2)return 10;
        float d=65535.f;
        if(scene.first<false>(Ray(points[0],unit(points[1])),d))distance[i]=d;
    }
    return fwrite(distance.data(),sizeof(float),queries,stdout)==size_t(queries)?0:11;
}
}
int main(int argc,char** argv){
    if(argc==2 && std::strcmp(argv[1],"--survey")==0)return survey();
    std::array<int32_t,6> header;
    if(fread(header.data(),4,6,stdin)!=6)return 1;
    auto [index,size,quality,a,b,n]=header;
    if(index<0 || index>=64 || size<8 || size>2048 || quality<1 || quality>12 ||
       a<=0 || b<0 || a>1000000 || b>1000000 || n<1 || n>32)return 2;
    Room room;
    std::array<float,6> parameters;
    if(fread(parameters.data(),4,6,stdin)!=6)return 3;
    room.width=parameters[0];room.depth=parameters[1];room.height=parameters[2];
    room.ambient={parameters[3],parameters[4],parameters[5]};
    room.lamps.resize(n);
    if(fread(room.lamps.data(),sizeof(Lamp),n,stdin)!=size_t(n))return 4;
    if(!room.rear.load(a) || !room.front.load(b))return 5;
    if(!room.render(index,size,0,quality) || !room.render(index,size,1,quality))return 6;
    return 0;
}

