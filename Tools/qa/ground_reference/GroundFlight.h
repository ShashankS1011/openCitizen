#pragma once

#include "GroundPlateau.h"

// Dynamic companion to the fixed camera test. This version needs only the
// patch sphere and material classification. Never assume that the current
// camera, direction, lens or distance is the one used at mesh creation.
namespace ground_flight
{
    using ground_plateau::Lens;
    enum class Use : unsigned char { Parent, Wide, Bench, Meadow };
    using ground_plateau::Point;
    using ground_plateau::dot;
    using ground_plateau::sub;
    using ground_plateau::min2;
    using ground_plateau::max2;

    struct Footprint
    {
        double Inner=0.;
        double Outer=0.;

        bool contains(double D2,double Margin) const
        {
            const double A=Inner+Margin, B=Outer-Margin;
            return B>A && D2>=A*A && D2<=B*B;
        }
    };

    struct View
    {
        Lens Camera;
        Footprint Bench,Wide,Meadow;
        double Reserve=0.;

        explicit View(const Lens& In={},double StepM=0.,bool bMeadow=false):Camera(In)
        {
            if (!In.valid()) { return; }
            // GroundPlateau's full-sphere test is independent of the
            // triangle normals and of pitch. Re-evaluate the optical limits
            // once per frame even when zooming. Its .09m guard is included.
            const auto Limits=[&](bool bLow)
            {
                ground_plateau::Scope Bounds;
                Bounds.View=In;
                Bounds.bind({},0.,bLow);
                return Footprint{std::sqrt(Bounds.Inner2),std::sqrt(Bounds.Outer2)};
            };
            Bench=Limits(true);
            Wide=Limits(false);
            if (bMeadow)
            {
                // Protect the smallest physical texel anywhere on the
                // perspective frustum, even on an off-axis or zoomed view.
                // The near variant keeps both scan layers up to 220 m.
                const double F=In.Longest+.002;
                const double Ratio=(In.Focal-.001)/F;
                const double Physical=.047*F/min2(std::sqrt(Ratio),2.5*Ratio);
                Meadow={max2(36.,Physical)+.1,489.-.1};
            }
            // Keep time for the next camera update without requiring
            // smooth motion. A teleport still tests the destination first.
            Reserve=max2(1.,min2(StepM*1.5,80.));
        }
    };

    struct Patch
    {
        Point Centre;
        double Radius=0.;
        bool bPlain=false;
        Point Up{};
        double Low=0.,High=0.;

        template<typename PatchType>
        bool describe(const PatchType& P,bool bMeadow=false)
        {
            ground_air::Shape Shape;
            if (!Shape.describe(P,P.InlandKind)) { return false; }
            Centre={P.OriginCm.X*.01,P.OriginCm.Y*.01,P.OriginCm.Z*.01};
            Radius=Shape.RadiusCm*.01;
            bPlain=Shape.bPlain;
            Up={};
            const double R2=dot(Centre,Centre);
            if (!(R2>1.e8 && std::isfinite(R2) && Radius<2000.)) { return false; }
            if (bMeadow && bPlain)
            {
                // Project the actual vertices (including edge skirts) once.
                // A nearly flat tile can span 30 m horizontally but just
                // 40 cm vertically. A sphere alone overestimates how close
                // the aircraft can get to its surface.
                const double W=1./std::sqrt(R2);
                Up={Centre.X*W,Centre.Y*W,Centre.Z*W};
                Low=High=0.;
                for (const auto& V:P.Vertices)
                {
                    const double H=.01*(V.X*Up.X+V.Y*Up.Y+V.Z*Up.Z);
                    if (!std::isfinite(H)) { return false; }
                    Low=min2(Low,H);
                    High=max2(High,H);
                }
            }
            return true;
        }

        Use choose(const View& V,Use Current=Use::Parent) const
        {
            if (!V.Camera.valid()) { return Use::Parent; }
            const Point Diff=sub(V.Camera.Eye,Centre);
            const double D2=dot(Diff,Diff);
            const double Hold=Radius+V.Reserve;
            const double Enter=Hold+12.;
            // The entry guard limits churn. As soon as the physical bound
            // might fail, no amount of hysteresis can keep a cheaper path.
            if (bPlain && V.Bench.contains(D2, Current==Use::Bench?Hold:Enter)) { return Use::Bench; }
            if (bPlain && V.Meadow.Outer>0. && dot(Up,Up)>.99)
            {
                // The sphere supplies the far bound. The normal interval
                // and the circumscribed tangent disk give an independent
                // lower bound for the whole convex hull of each triangle.
                // Keep the parent near a silhouette where the derivative
                // helper lanes can cross an almost edge-on triangle.
                const double Guard=V.Reserve+(Current==Use::Meadow ? 0. : 4.);
                const double Upper=V.Meadow.Outer-Guard-Radius;
                const double Inner=V.Meadow.Inner+Guard;
                const double H=dot(Diff,Up);
                const double Rise=max2(H-High,Low-H);
                if (Upper>0. && D2<=Upper*Upper && Rise>Guard+2. && Rise*Rise>.0016*D2)
                {
                    const double Run=max2(0.,std::sqrt(max2(0.,D2-H*H))-Radius);
                    if (Rise*Rise+Run*Run>=Inner*Inner) { return Use::Meadow; }
                }
            }
            if (V.Wide.contains(D2, Current==Use::Wide?Hold:Enter)) { return Use::Wide; }
            return Use::Parent;
        }
    };
}

