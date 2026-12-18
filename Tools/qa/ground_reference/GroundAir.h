#pragma once
#include "GroundInland.h"
#include <cmath>

// Autonomous profile of an ascending, fixed radial camera. Never use this
// upload-time choice for normal play or a free camera.
namespace ground_air
{
    enum class Choice : unsigned char { Parent, Blend, Field, NearField };

    // Ordered #382 through #385 only. Reject unknown tokens, empty entries,
    // repeats and a return to a lower eye. Supports a single view as well.
    template<typename Char>
    double ceiling(const Char* Plan)
    {
        if (!Plan) { return 0.; }
        int Previous = 1;
        for (;;)
        {
            if (*Plan++ != '3' || *Plan++ != '8') { return 0.; }
            const int Index = int(*Plan++) - int('0');
            if (Index <= Previous || Index > 5) { return 0.; }
            Previous = Index;
            if (!*Plan) { break; }
            if (*Plan++ != '+') { return 0.; }
        }
        return Previous == 5 ? 345. : Previous == 4 ? 101. : Previous == 3 ? 28. : 1.72;
    }

    // Pure mesh properties are stable across changes of camera, terrain
    // rebases and weather. Include the downward skirts in the bound.
    struct Shape
    {
        double RadiusCm = 0.;
        bool bPlain = false;

        template<typename PatchType>
        bool describe(const PatchType& Patch, ground_inland::Kind Kind)
        {
            const int Count = Patch.Vertices.Num();
            if (Kind == ground_inland::Kind::General || Patch.bMapsOnly || Patch.DeferredTexels
                || Count < 3 || Count != Patch.Weights.Num() || Count != Patch.UV1.Num()) { return false; }
            double Radius2 = 0.;
            bPlain = Kind == ground_inland::Kind::Lowland;
            for (int I = 0; I < Count; ++I)
            {
                const double R2 = Patch.Vertices[I].SizeSquared();
                if (!(R2 >= 0.) || !std::isfinite(R2)) { return false; }
                if (R2 > Radius2) { Radius2 = R2; }
                bPlain = bPlain && Patch.Weights[I].A >= .98f && Patch.UV1[I].Y <= .49;
            }
            RadiusCm = std::sqrt(Radius2);
            // Tighter than GroundInland. The radial margin plus the
            // maximum filtered tilt stays below slopeVal=.016.
            bPlain = bPlain && Radius2 <= 2.5e-7 * Patch.OriginCm.SizeSquared();
            return true;
        }
    };

    template<typename PatchType, typename Point>
    Choice choose(const PatchType& Patch, ground_inland::Kind Kind, const Point& EyeCm,
                  double RiseCm, bool bField)
    {
        Shape Extent;
        if (!(RiseCm >= 0. && RiseCm <= 34600.) || !Extent.describe(Patch,Kind)) { return Choice::Parent; }

        const double EyeRadius = std::sqrt(EyeCm.SizeSquared());
        if (!(EyeRadius > 1.e6)) { return Choice::Parent; }
        const auto Axis = EyeCm / EyeRadius;
        const auto Relative = Patch.OriginCm - EyeCm;
        const double Offset = Relative.Dot(Axis);
        const double Along = Offset < 0. ? 0. : Offset > RiseCm ? RiseCm : Offset;
        const double Closest = std::sqrt((Relative - Axis*Along).SizeSquared());
        const auto Last = Relative - Axis*RiseCm;
        const double CentreFar = std::sqrt(Last.SizeSquared());
        const double CentreNear = std::sqrt(Relative.SizeSquared());
        // The sphere includes every triangle, transition and skirt.
        // Closest point on the remaining camera segment for the lower
        // bound. Maximum of its two endpoints for the upper bound.
        const double Radius = Extent.RadiusCm;
        const double Lower = Closest - Radius;
        const double Upper = (CentreNear > CentreFar ? CentreNear : CentreFar) + Radius;
        // A tighter radial margin than GroundInland. With its all-mip lean
        // bound the tilt stays under asin(22.415 / 127) + .0005 + .0001,
        // so slopeVal < .016. Wetness, dry-bank and erosion are untouched.
        const bool bPlain = bField && Extent.bPlain;
        if (Lower >= 22500.) { return bPlain ? Choice::Field : Choice::Blend; }
        // 72m leaves > 4.8cm per pixel in a 1920x1080 88-degree rectilinear
        // view. Grazing helper lanes still need the shader's actual test.
        if (bPlain && Lower >= 7200. && Upper <= 48500.) { return Choice::NearField; }
        return Choice::Parent;
    }
}
