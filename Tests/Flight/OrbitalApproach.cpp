// Offline path replay, from the true flight solver and stamped spherical Arden.
// Body-space rotations are in the game's frame. Terrain queries use a mirrored
// Y basis. Weather here is deliberately synthetic and constant to bound drift.
// No Unreal renderer, actor collisions, shake, input remapping or streaming.
#include "SpaceOrbitalApproach.h"
#include "SpaceFlightModel.h"
#include "PlanetPreview.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>

namespace {
using namespace planet;
using namespace meadow_approach;
using V = Vec3d;
constexpr double degree = kPi / 180.;
void require(bool ok, const char* what) {
    if (!ok) { std::fprintf(stderr, "FAIL  %s\n", what); std::exit(1); }
}

double height(const TerrainModel& planet, V p) {
    return length(p)-planet.radiusM()-planet.heightAt(normalized(p));
}

struct Case { int hz; double wind, rating; };
void flight(const TerrainModel& planet, Case test) {
    const double R=planet.radiusM();
    const auto route=orbital_approach::Start(planet);
    const auto start=normalized(route.Point);
    const auto axis=normalized(route.Nose-start*dot(start,route.Nose));
    const auto right=normalized(cross(axis,start));
    V at=route.Point;
    require(std::abs(length(at)-R-orbital_approach::AltitudeM)<1.e-4,"orbital height");
    const double angle=-std::asin(dot(start,route.Nose));
    V x{std::cos(angle),0.,-std::sin(angle)},y{0.,1.,0.},z{std::sin(angle),0.,std::cos(angle)};
    const auto local=[&](const V& v) { return V(dot(v,x),dot(v,y),dot(v,z)); };
    const auto inertial=[&](const V& v) { return x*v.x+y*v.y+z*v.z; };
    const auto world=[&](const V& v) { return axis*v.x+right*v.y+start*v.z; };
    const auto limit=[&](double h) { return clampd(25.+.35*h,25.,4000.)*test.rating*1.05; };
    spaceflight::State helm;
    spaceflight::Environment e;
    e.Agility=1.05;
    e.EnginePower=test.rating;
    V velocity,rate;
    double prev=limit(orbital_approach::AltitudeM), time=0., flown=0., settle=0., recovery=0., minEye=1.e6;
    double minFov=360., maxFov=0., speed=0., lastPitch=0.;
    int n=0, gate=0;
    while (recovery<4.2 && time<220.) {
        const auto radial=normalized(at);
        const V up{dot(radial,axis),dot(radial,right),dot(radial,start)};
        const auto pitch=std::asin(dot(x,up));
        const auto agl=height(planet,at);
        const bool warm=settle<5.;
        const auto tick=test.hz>0 ? 1./test.hz : n%43==15 ? .189 : n%29==1 ? .103 : (.013+.009*(n%6));
        ++n;
        const auto dt=spaceflight::MotionSeconds(tick);
        const auto stick=warm ? Stick{} : orbital_approach::Fly(agl,pitch,prev,dot(velocity,up),tick,recovery);
        if (warm) { settle+=tick; }
        else { time+=tick; flown+=dt; }
        require(std::abs(stick.PitchRate)<=.36 && stick.Throttle>=0. && stick.Throttle<=1.
            && std::abs(stick.Lift)<=1., "bounded pilot input");
        e.LimitMps=prev=limit(agl);
        e.Density=std::exp(-.000145*(length(at)-R));
        e.Gravity=9.81;
        e.GroundGapM=agl-1.3;
        const V air{test.wind,.55*test.wind,0.};
        spaceflight::Controls input;
        input.Stick={stick.Throttle,0.,stick.Lift};
        input.Rates={0.,-stick.PitchRate,0.};
        const int steps=int(std::ceil(dt*120.));
        for (int step=0; step<steps; ++step) {
            const double sub=dt/steps;
            e.WindMps=local(air);
            const auto result=spaceflight::Step(sub,e,input,helm,local(velocity),local(up),rate);
            rate=result.Rate;
            const auto rot=inertial(result.RotationRad);
            x=spaceflight::Rotate(x,rot); y=spaceflight::Rotate(y,rot); z=spaceflight::Rotate(z,rot);
            const V dv=inertial(result.DeltaMps);
            at=at+world(velocity+dv*.5)*sub;
            velocity=velocity+dv;
        }
        if (warm) continue;
        const V eye=at+world(x*7.+z*1.32);
        const auto h=height(planet,eye);
        const auto p=std::asin(dot(x,up))/degree-4.5;
        const auto fov=90.+length(velocity)/prev;
        minEye=std::min(minEye,h);
        minFov=std::min(minFov,fov);
        maxFov=std::max(maxFov,fov);
        speed=std::max(speed,length(velocity));
        lastPitch=p;
        if (gate<orbital_approach::Photos && h<orbital_approach::ShotsM[gate]) {
            if(test.hz==30) std::printf("%7.1fm  %5.2fs speed=%.1f  pitch=%.1f\n",h,time,length(velocity),p);
            const double target=orbital_approach::ShotsM[gate];
            require(h>target-std::max(10.,.08*target) && p< -13. && length(velocity)>16., "checkpoint crossed in flight");
            ++gate;
        }
        if (h<8.) break;
    }
    require(recovery>=4.2 && gate==orbital_approach::Photos, "all gates reached, pulled out safely");
    require(minEye>20. && height(planet,at)<65. && std::abs(lastPitch+4.5)<4., "safe level recovery");
    require(minFov>=89.5 && maxFov<=93.5 && maxFov-minFov>.2, "pilot lens in range");
    require(speed>1400. && flown>35., "orbital descent at speed");
    if (test.hz<0) require(time>flown+.25, "game and flight clocks separated");
    std::printf("hz=%2d wind=%5.1f rating=%.2f t=%.2fs min=%.2fm gate=%d speed=%.0f end=%.2fm p=%.2f\n",
        test.hz,test.wind,test.rating,time,minEye,gate,speed,height(planet,at),lastPitch);
}
}

int main() {
    auto setup=makeEarthlikeParams(640000.,42);
    if (std::FILE* probe=std::fopen("Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp","rb")) {
        std::fclose(probe);
        auto bank=std::make_shared<StampBank>();
        require(bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"), "Arden stamp bank");
        setup.stampBank=bank;
    } else {
        std::printf("NOTE  Optional binary Arden .pstamp files not synced; running orbital descent on procedural Arden.\n");
    }
    const TerrainModel terrain(setup);
    flight(terrain,{30,0.,1.});
    for (int hz : {-1,10,15,24,48,60}) {
        for (double wind : {-14.,11.}) flight(terrain,{hz,wind,1.});
    }
    for (double rating : {.9,1.1}) flight(terrain,{24,4.,rating});
}
