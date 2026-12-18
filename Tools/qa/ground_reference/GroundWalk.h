#pragma once
#include "GroundInland.h"

// Same worker that computed Patch.InlandKind, before immutable publication.
// Zero forest. No marsh, sea sand, snow or exposed cliff. Signed lean bytes
// keep the original shading projection on the same axis at every mip.
namespace ground_walk
{
	template<typename PatchType>
	bool eligible(const PatchType& Patch, ground_inland::Kind Kind)
	{
		const int Count = Patch.Vertices.Num();
		if (Kind != ground_inland::Kind::Lowland || Count < 1
			|| Patch.UV1.Num() != Count || Patch.UV2.Num() != Count
			|| Patch.Weights.Num() != Count || !Patch.DetailMips.Num()) { return false; }
		for (int J = 0; J != Count; ++J)
		{
			if (!(Patch.Weights[J].R == 0.f && Patch.UV2[J].X == 0.
				&& Patch.UV1[J].Y < .378)) { return false; }
		}

		// For projection p and each other axis q, prove
		// .74 * sign(Up[p]) * N[p] > abs(N[q]). Then even before
		// normalization the second contribution is at most .74^10
		// of the first (< .06), and the primary weight exceeds .91.
		const double Up[] = {Patch.DetailUp.X, Patch.DetailUp.Y, Patch.DetailUp.Z};
		const double E[] = {Patch.DetailEast.X, Patch.DetailEast.Y, Patch.DetailEast.Z};
		const double N[] = {Patch.DetailNorth.X, Patch.DetailNorth.Y, Patch.DetailNorth.Z};
		auto Magnitude = [](double Value) { return Value < 0. ? -Value : Value; };
		int P = Magnitude(Up[0]) > Magnitude(Up[1]) ? 0 : 1;
		if (Magnitude(Up[2]) > Magnitude(Up[P])) { P = 2; }
		const int Q = (P + 1) % 3, R = (P + 2) % 3;
		const double Factor = Up[P] < 0. ? -.74 : .74;
		if (!(Factor * Up[P] > Magnitude(Up[Q]) && Factor * Up[P] > Magnitude(Up[R]))) { return false; }

		// Lowland's tilt radius of 21 stays below 22.415 even with one
		// byte error in each filtered component. Thus the Up coefficient
		// is >125/127. All four plane inequalities have positive Up terms.
		// Replacing the coefficient with 125 leaves affine inequalities in
		// the two signed bytes, preserved by tri-linear filtering across
		// *all* levels. Margin 3 > sqrt(1+.74^2)*sqrt(2) for filter error.
		for (const auto& Mip : Patch.DetailMips)
		{
			for (int I = 0; I < Mip.Num(); I += 4)
			{
				const double East = int(Mip[I+2]) - 128;
				const double North = int(Mip[I+1]) - 128;
				const double Limit = Factor*(125.*Up[P] + East*E[P] + North*N[P]) - 3.;
				if (!(Limit > Magnitude(125.*Up[Q] + East*E[Q] + North*N[Q])
					&& Limit > Magnitude(125.*Up[R] + East*E[R] + North*N[R]))) { return false; }
			}
		}
		return true;
	}
}
