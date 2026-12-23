// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/FirstLook.cpp -o /tmp/firstlook && /tmp/firstlook
#include "SpaceBodyPace.h"
#include "SpaceBodyRound.h"
#include <cstdio>
using namespace SpaceBody;

/** Somebody upright: every bone a little turned against the one above it, legs that reach the ground. Hips turned by Yaw. */
static FPose Upright(const double Yaw)
{
	FPose P; const FQ Hips = FQ::Of(FV{0., 0., Yaw});
	P.B[Pelvis] = {Hips, {0., 0., 92.}};
	for (int I = 1; I < Count; ++I)
	{
		FV Off{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.;
			Off = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{14.*Side, 0., 0.} : J == Thigh ? FV{10.*Side, 0., -4.} : J == Calf ? FV{0., 3., -42.} : J == Foot ? FV{0., -3., -42.} : J == Ball ? FV{0., 13., -3.} : FV{0., 1., -(J < Hand ? 27. : J == Hand ? 25. : 3.)};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ::Of(FV{.21, .13, -.17}*(I < SideL ? .2 : (I-SideL)%PerSide >= Thigh ? 0. : 1.)), Off};
	}
	return P;
}

int main()
{
	int Bad = 0;
	{
		// The first look comes before any time has gone by: the next one may not start from bones at nought.
		FPace Pace; FInput In; FPose P = Upright(0.); const FPose Meant = P;
		In.Dt = 0.f; Pace.Solve(P, In); P = Meant; In.Dt = 1.f/30.f; Pace.Solve(P, In);
		double Off = 0.; for (int I = 0; I < Count; ++I) { Off = std::max(Off, (P.B[I].T-Meant.B[I].T).Size()); }
		Bad += Off > .01; std::printf("%s after a first look without time everybody stands as they should, to %.3f cm\n", Off > .01 ? "BAD" : "ok ", Off);
	}
	{
		// Hips told to swing a quarter turn in four frames: at a pace people have, there in the end, feet and shoulders where they were.
		FRound Round; FInput In; In.Dt = 1.f/30.f; double Was = 0., Fast = 0., Slip = 0., Last = 0.;
		for (int I = 0; I < 60; ++I)
		{
			const double Yaw = 1.5*std::clamp((I-10)/4., 0., 1.); FPose P = Upright(Yaw); const FPose Meant = P;
			Round.Solve(P, In);
			const FV L = P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T; const double Now = std::atan2(L.Y, L.X);
			if (I) { Fast = std::max(Fast, std::abs(Now-Was)*30.*57.29578); } Was = Now; Last = Yaw-Now;
			for (int S = 0; S < 2; ++S) { Slip = std::max(Slip, (P.B[Of(Foot, S)].T-Meant.B[Of(Foot, S)].T).Size()); }
		}
		const bool Ok = Fast < 485. && std::abs(Last) < .01 && Slip < 1.;
		Bad += !Ok; std::printf("%s hips swung round: %.0f degrees a second at most, %.3f off at the end, feet moved %.2f cm\n", Ok ? "ok " : "BAD", Fast, Last, Slip);
	}
	return Bad;
}
