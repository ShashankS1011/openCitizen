// CPU regression for projected terrain coordinates, from the repository root:
// c++ -O2 -std=c++20 -ISource/PlanetCore/Public Tools/qa/probe_planet_uv.cpp Source/PlanetCore/Private/Core/*.cpp -o /tmp/probe-uv
// /tmp/probe-uv
//
// Lock the seed-42 review lenses and stamp banks. Compare (1) primitive UV0/UV1.x
// rounded at each vertex to IEEE binary16 and (2) primitive-local FP32 centimetres
// plus an FP32 material offset. Both use the same 96 m snapped texture frame.
// Interpolate with exact ray/triangle barycentrics and round once to FP32.
// Use the mesh normal for the dominant projection. Rasterizer precision, the
// filtered normal map, camera transforms and parallax are outside this probe.
#include "PlanetChunkMesh.h"
#include "PlanetScatter.h"
#include "PlanetStamps.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
#include <vector>

namespace {
using namespace planet;
using V = Vec3d;
constexpr double snapM = 96.;
constexpr int radius = 4; // Include at least one snapped-origin transition per view.
constexpr int side = radius * 2 + 1;
constexpr int cells = 32; // Verified against landscapeResolution at every leaf.

struct Shot {
    int id;
    const char* name;
    V dir;
    double bearing, eye, pitch, fov, shift, height;
    int level;
    float span, rotatedSpan;
};

// SpaceSurfaceDetail.h. The second stereo eye in #367 is displaced by 6 cm.
// Spans are the 4K dry substrate and rotated loose scan, or both shingle sizes.
constexpr Shot shots[] = {
    {367, "kharis", {-.132333266439,.892838994598,.430495570614}, 170.2492,.26,-11.5,65.,.06,1564.647,15,2.f,5.f},
    {376, "arden", {.87315731833,.077609377014,-.481220409008}, 164.,.54,-12.5,67.,0.,77.113,16,1.5f,.75f},
    {377, "vesper", {-.244012920296,.533869407947,.809593200309}, -241.559,.32,-14.5,67.,0.,572.571,14,2.f,2.f}
};

V ue(V p) { return {p.x,-p.y,p.z}; }
V fp32(V p) { return toDouble(toFloat(p)); }

// All coordinates in these leaf meshes lie well within the finite half range.
// Round with ties to even, including the subnormal interval.
double half(double a) {
    const float x = static_cast<float>(a);
    if (x == 0.f) return 0.;
    const int shift = 10 - std::max(-14, std::ilogb(std::abs(x)));
    return std::ldexp(std::nearbyint(std::ldexp(x,shift)), -shift);
}

struct Planar {
    double u, v;
};

Planar plane(V normal, V p) {
    const double x = std::abs(normal.x), y = std::abs(normal.y), z = std::abs(normal.z);
    if (x >= y && x >= z) return {p.z,p.y};
    return y >= z ? Planar{p.x,p.z} : Planar{p.x,p.y};
}

double norm(V up, V p) {
    const auto [u,v] = plane(up,p);
    return std::hypot(u,v);
}

// Reproduce FGroundProjection.Address for square tiles. Reduce the snapped
// origin to fractional turns before adding the interpolated local position.
Planar address(Planar origin, Planar local, float span, bool rotated) {
    const float c = rotated ? .7986355f : 1.f, s = rotated ? .6018150f : 0.f;
    auto component = [&](float a, float b) {
        auto reduce = [](float x) { return x-std::nearbyint(x); };
        auto frac = [](float x) { return x-std::floor(x); };
        const float x = std::round(static_cast<float>(origin.u/snapM));
        const float y = std::round(static_cast<float>(origin.v/snapM));
        const float hx = std::nearbyint(x/64.f), hy = std::nearbyint(y/64.f);
        const float ax = reduce(a*(96.f/span)), ay = reduce(b*(96.f/span));
        const float high = reduce(64.f*ax)*hx + reduce(64.f*ay)*hy;
        const float low = ax*(x-64.f*hx) + ay*(y-64.f*hy);
        const float cycle = frac(frac(high)+frac(low));
        return (a*static_cast<float>(local.u) + b*static_cast<float>(local.v))/span + cycle;
    };
    return {component(c,-s), component(s,c)};
}

struct Vertex {
    V exact, packed, primitiveCm, normal;
};
struct Tile {
    V snap, offset;
    std::vector<Vertex> points;

    void build(const ChunkMesh& mesh) {
        auto snapAxis = [](double cm) { return snapM * std::floor(cm/9600.); };
        const V origin = ue(mesh.origin)*100.;
        snap = {snapAxis(origin.x),snapAxis(origin.y),snapAxis(origin.z)};
        offset = fp32(origin*.01-snap);
        points.reserve(mesh.surfaceVertexCount);
        for (unsigned i=0; i<mesh.surfaceVertexCount; ++i) {
            const V localCm = ue(toDouble(mesh.positions[i]))*100.;
            const V p = (origin+localCm-snap*100.)*.01;
            points.push_back({p, {half(p.x),half(p.y),half(p.z)}, fp32(localCm), ue(toDouble(mesh.normals[i]))});
        }
    }
    V rebuilt(const Vertex& p) const {
        const V localM = fp32(fp32(p.primitiveCm)*double(.01f));
        return fp32(localM + offset);
    }
};

struct Errors {
    std::vector<double> oldM, newM;
    void add(double oldValue, double newValue) {
        oldM.push_back(oldValue);
        newM.push_back(newValue);
    }
    void sample(const Tile& tile, const Vertex& p) {
        add(norm(p.normal,fp32(p.packed)-p.exact), norm(p.normal,tile.rebuilt(p)-p.exact));
    }
    bool report(const Shot& shot, const char* set, float span, bool requireSignal) {
        if (oldM.empty()) return false;
        std::sort(oldM.begin(),oldM.end());
        std::sort(newM.begin(),newM.end());
        const size_t n = oldM.size(), p = (n-1)*95/100;
        const double texels = 4096./span;
        std::printf("%d,%s,%s,%.2f,%zu,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.4f,%.6f\n",
                    shot.id,shot.name,set,span,n,oldM[n/2]*1.e3,oldM[p]*1.e3,oldM.back()*1.e3,
                    newM[n/2]*1.e3,newM[p]*1.e3,newM.back()*1.e3,oldM[p]*texels,newM[p]*texels);
        return std::isfinite(newM.back()) && newM.back()*texels < .25 &&
               (!requireSignal || (oldM[p]*texels > 1. && oldM[p] > 100.*newM[p]));
    }
};

// Unlike a constant coordinate offset, a change of projected area distorts
// the pattern and its derivatives. Compare both paths on the same triangles.
struct AreaErrors {
    std::vector<double> oldPct, newPct;
    void measure(const Tile& tile, const ChunkMesh& mesh) {
        for (unsigned i=0; i<mesh.surfaceIndexCount; i+=3) {
            const Vertex& a=tile.points[mesh.indices[i]];
            const Vertex& b=tile.points[mesh.indices[i+1]];
            const Vertex& c=tile.points[mesh.indices[i+2]];
            const V face=cross(b.exact-a.exact,c.exact-a.exact);
            auto determinant = [&](V p, V q, V r) {
                const Planar e=plane(face,q-p), f=plane(face,r-p);
                return e.u*f.v-e.v*f.u;
            };
            const double exact=determinant(a.exact,b.exact,c.exact);
            const double old=determinant(a.packed,b.packed,c.packed);
            const double now=determinant(tile.rebuilt(a),tile.rebuilt(b),tile.rebuilt(c));
            oldPct.push_back(std::abs(old/exact-1.)*100.);
            newPct.push_back(std::abs(now/exact-1.)*100.);
        }
    }
    bool report() {
        if (oldPct.empty()) return false;
        const size_t p=(oldPct.size()-1)*95/100;
        std::sort(oldPct.begin(),oldPct.end());
        std::sort(newPct.begin(),newPct.end());
        std::fprintf(stderr,"triangles=%zu area_error_pct old_p95=%.6f new_p95=%.6f old_max=%.6f new_max=%.6f\n",
                     oldPct.size(),oldPct[p],newPct[p],oldPct.back(),newPct.back());
        return oldPct[p]>1. && newPct.back()<.05;
    }
};

struct Ray { V dir; double nearest = 8.; };
struct Camera {
    V eye;
    std::vector<Ray> rays;

    explicit Camera(const Shot& shot, const TerrainModel& terrain) {
        const V up = normalized(shot.dir), east = normalized(cross({0.,0.,1.},up));
        const double a = shot.bearing*kPi/180., b = shot.pitch*kPi/180.;
        const V front = east*std::sin(a) + cross(up,east)*std::cos(a);
        const V right = normalized(cross(front,up));
        const V axis = front*std::cos(b) + up*std::sin(b);
        const V top = cross(right,axis);
        eye = up*(terrain.radiusM()+terrain.heightAt(up)+shot.eye) + right*shot.shift;
        const double focal = 960./std::tan(shot.fov*kPi/360.);
        // One ray per 32x16 block of the foreground of the 1920x1080 frame.
        for (int y=608; y<1080; y+=16)
            for (int x=16; x<1920; x+=32)
                rays.push_back({normalized(axis*focal + right*(x-960.) + top*(540.-y))});
    }
};

// The rays use the actual surface triangles, without skirts, water or scatter.
void intersect(Camera& camera, const ChunkMesh& mesh, const Tile& tile, std::vector<std::array<double,2>>& errors) {
    const V localEye = camera.eye - mesh.origin;
    for (unsigned i=0; i<mesh.surfaceIndexCount; i+=3) {
        const auto j=mesh.indices[i], k=mesh.indices[i+1], l=mesh.indices[i+2];
        const V p=toDouble(mesh.positions[j]), e=toDouble(mesh.positions[k])-p, f=toDouble(mesh.positions[l])-p;
        const V origin=localEye-p, crossE=cross(origin,e);
        if (length(origin)>8.+length(e)+length(f)) continue;
        for (size_t r=0; r<camera.rays.size(); ++r) {
            Ray& ray=camera.rays[r];
            const V h=cross(ray.dir,f);
            const double det=dot(e,h);
            if (std::abs(det)<1.e-12) continue;
            const double u=dot(origin,h)/det, v=dot(ray.dir,crossE)/det, t=dot(f,crossE)/det;
            if (u<0. || v<0. || u+v>1. || t<=0. || t>=ray.nearest) continue;
            ray.nearest=t;
            auto interp = [&](V Vertex::* field) {
                return (tile.points[j].*field)*(1.-u-v)+(tile.points[k].*field)*u+(tile.points[l].*field)*v;
            };
            Vertex hit{interp(&Vertex::exact),interp(&Vertex::packed),interp(&Vertex::primitiveCm),interp(&Vertex::normal)};
            errors[r] = {norm(hit.normal,fp32(hit.packed)-hit.exact), norm(hit.normal,tile.rebuilt(hit)-hit.exact)};
        }
    }
}

bool probe(const Shot& shot) {
    // Helion radius offsets and seed increments from SpaceSystem.cpp.
    auto config = shot.id==367 ? makeDesertParams(379550.,73) : shot.id==376 ?
        makeEarthlikeParams(640000.,42) : makeAlpineParams(210000.,79);
    auto bank=std::make_shared<StampBank>();
    const std::string name=shot.name;
    if (!bank->loadManifest("Content/Terrain/Stamps/"+name+"/"+name+"_stamps_manifest.json")) {
        std::fprintf(stderr, "Missing %s terrain stamps. Run from the repository root.\n",shot.name);
        return false;
    }
    config.stampBank=bank;
    const TerrainModel terrain(config);
    Camera camera(shot,terrain);
    std::vector<std::array<double,2>> errors(camera.rays.size());
    const int level=levelForEdgeLength(terrain.radiusM(),19.);
    const auto center=nodeContaining(normalized(camera.eye),level);
    const double height=terrain.heightAt(normalized(shot.dir));
    std::fprintf(stderr,"#%d seed=%u height=%.5f L%d face=%u x=%u y=%u\n",shot.id,config.seed,
                 height,level,unsigned(center.face),center.x,center.y);
    if (std::abs(height-shot.height)>.002 || level!=shot.level) return false;

    Errors vertices, cameraHits, ordinary, changed, rotated;
    AreaErrors area;
    std::array<Tile,side*side> tiles;
    double maxPositionGap=0.;
    auto compare = [&](const Tile& a, const Tile& b, bool right) {
        for (int i=0; i<=cells; ++i) {
            const Vertex& va=a.points[right ? i*(cells+1)+cells : cells*(cells+1)+i];
            const Vertex& vb=b.points[right ? i*(cells+1) : i];
            // Compare the same physical point on both tiles. Tiny differences
            // remain because PlanetCore stores two independent local offsets.
            maxPositionGap=std::max(maxPositionGap,length(a.snap-b.snap+va.exact-vb.exact));
            const V n=va.normal+vb.normal;
            const bool same=norm(n,a.snap-b.snap)==0.;
            auto jump = [&](V pa, V pb, float span, bool turn) {
                const auto uv=address(plane(n,a.snap),plane(n,pa),span,turn);
                const auto st=address(plane(n,b.snap),plane(n,pb),span,turn);
                return span*std::hypot(std::remainder(uv.u-st.u,1.),std::remainder(uv.v-st.v,1.));
            };
            const V ra=a.rebuilt(va), rb=b.rebuilt(vb);
            (same?ordinary:changed).add(jump(va.packed,vb.packed,shot.span,false),jump(ra,rb,shot.span,false));
            if (!same) rotated.add(jump(va.packed,vb.packed,shot.rotatedSpan,true),
                                   jump(ra,rb,shot.rotatedSpan,true));
        }
    };

    for (int y=0; y<side; ++y) for (int x=0; x<side; ++x) {
        auto node=center;
        node.x=static_cast<uint32_t>(static_cast<int>(node.x)+x-radius);
        node.y=static_cast<uint32_t>(static_cast<int>(node.y)+y-radius);
        if (landscapeResolution(terrain,node)!=cells) return false;
        ChunkMesh mesh;
        buildChunkMesh(terrain,node,{cells,false},mesh);
        const int i=y*side+x;
        Tile& tile=tiles[i];
        tile.build(mesh);
        for (const auto& p : tile.points) vertices.sample(tile,p);
        area.measure(tile,mesh);
        if (std::abs(x-radius)<=1 && std::abs(y-radius)<=1) intersect(camera,mesh,tile,errors);
        if (x) compare(tiles[i-1],tile,true);
        if (y) compare(tiles[i-side],tile,false);
    }
    for (size_t i=0; i<camera.rays.size(); ++i)
        if (camera.rays[i].nearest<8.) cameraHits.add(errors[i][0],errors[i][1]);
    std::fprintf(stderr,"matched_edge_vertices=%zu position_gap_max_mm=%.6f\n",
                 ordinary.oldM.size()+changed.oldM.size(),maxPositionGap*1.e3);
    bool ok=cameraHits.oldM.size()==camera.rays.size() && maxPositionGap<1.e-5;
    ok &= area.report();
    ok &= vertices.report(shot,"vertices",shot.span,true);
    ok &= cameraHits.report(shot,"foreground",shot.span,true);
    ok &= ordinary.report(shot,"shared-origin",shot.span,false);
    ok &= changed.report(shot,"snap-boundary",shot.span,true);
    ok &= rotated.report(shot,"snap-rot37",shot.rotatedSpan,true);
    return ok;
}
} // namespace

int main() {
    if (half(64.03125)!=64. || half(64.09375)!=64.125 || half(-.5)!=-.5) return 2;
    std::puts("shot,body,set,span_m,count,old_p50_mm,old_p95_mm,old_max_mm,new_p50_mm,new_p95_mm,new_max_mm,old_p95_texels,new_p95_texels");
    bool ok=true;
    for (const auto& shot : shots) ok &= probe(shot);
    if (!ok) std::fprintf(stderr,"Terrain coordinate regression. Check lens heights, coverage, joins and mesh resolution.\n");
    return ok ? 0 : 1;
}
