#pragma once
#include "GroundFlight.h"

// SwardWalk27 derivatives only. Eligibility is certified against the
// actual chosen parent, all per-vertex masks and the live perspective eye.
// Distances below are in metres. No assumption about orientation or FOV.
namespace ground_close
{
    enum class Use : unsigned char { Parent, Step, Foot, Rise };

    // Step preserves full relief. Foot also retains the full+field blend.
    // The two omit the transfer, which cannot start before .5*76 m in
    // grass modes 1 and 2. Rise keeps the transfer and the original blend,
    // but is always outside the 16.5 m relief ramp.
    inline Use chooseBand(double NearM,double FarM,double Reserve,Use Current)
    {
        if (!(NearM>=0. && FarM>=NearM && Reserve>=1. && FarM<105.)) { return Use::Parent; }
        const auto In=[&](Use Candidate,double MinM,double MaxM)
        {
            const double Guard=Reserve+.2+(Candidate==Current ? 0. : 1.5);
            return (MinM==0. || NearM>=MinM+Guard) && FarM<=MaxM-Guard;
        };
        if (In(Use::Step,0.,21.)) { return Use::Step; }
        if (In(Use::Rise,16.5,105.)) { return Use::Rise; }
        if (In(Use::Foot,0.,35.)) { return Use::Foot; }
        return Use::Parent;
    }

    inline Use choose(const ground_flight::Patch& P,const ground_flight::View& V,Use Current)
    {
        using ground_flight::dot; using ground_flight::sub;
        using ground_flight::min2; using ground_flight::max2;
        if (!(V.Camera.valid() && P.bPlain && P.Radius>0. && P.Radius<105. &&
              P.Low<=0. && P.High>=0. && std::abs(dot(P.Up,P.Up)-1.)<1.e-8)) { return Use::Parent; }
        const auto D=sub(V.Camera.Eye,P.Centre);
        const double D2=dot(D,D);
        if (!(D2>=0. && D2<=105.*105.)) { return Use::Parent; }
        const double H=dot(D,P.Up);
        const double Height=max2(0.,max2(H-P.High,P.Low-H));
        const double Span=max2(P.High-H,H-P.Low);
        const double Tangent=std::sqrt(max2(0.,D2-H*H));
        const double Run=max2(0.,Tangent-P.Radius);
        const double Outer=Tangent+P.Radius;
        const double CentreM=std::sqrt(D2);
        // Both the sphere and the oriented disk extruded over the recorded
        // height interval enclose the convex hull, including the skirts.
        const double NearM=max2(CentreM-P.Radius,std::sqrt(Height*Height+Run*Run));
        const double FarM=min2(CentreM+P.Radius,std::sqrt(Span*Span+Outer*Outer));
        return chooseBand(NearM,FarM,V.Reserve,Current);
    }
}
