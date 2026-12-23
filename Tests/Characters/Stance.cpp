// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Stance.cpp -o /tmp/stance && /tmp/stance
#include "SpaceBodyStance.h"
#include "SpaceBodyFeet.h"
#include <cstdio>
using namespace SpaceBody;

/** Somebody upright with arms that hang a little bent, feet Toe radians round to their left. */
static FPose Upright(const double Toe = 0.)
{
	FPose P; P.B[Pelvis] = {FQ{}, {0., 0., 88.}};
	for (int I = 1; I < Count; ++I)
	{
		FV Off{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.;
			Off = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{14.*Side, 0., 0.} : J == Lower ? FV{3.*Side, -4., -26.} : J == Hand ? FV{0., 7., -23.} : J == Thigh ? FV{10.*Side, 0., -4.} : J == Calf ? FV{0., 5., -40.} : J == Foot ? FV{0., -5., -39.} : J == Ball ? FV{0., 13., -3.} : FV{0., 1., -3.};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ{}, Off};
	}
	for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, {(FQ::Of(FV{0., 0., Toe})*P.B[Of(Foot, S)].R).Unit(), P.B[Of(Foot, S)].T}); }
	return P;
}

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.3f\n", bOk ? "ok " : "BAD", What, V); };
	const FPose Was = Upright(); FInput In; In.Dt = 1.f/30.f;
	double Slide = 0., Carries = 0., Near = 99., Most = 0.; int Steps = 0;
	for (int Who = 0; Who < 200; ++Who)
	{
		FFootprints F; F.Own = Who/100.-1.; FPose P, Last = Was; bool bWent[2] = {};
		// A minute and a half on their feet, the weight changing legs every twelve seconds; then half a turn on the spot, then away.
		for (int I = 0; I < 3000; ++I)
		{
			const bool bGoes = I >= 2760; P = Was; In.Speed = bGoes ? 120.f : 0.f; In.bWalking = bGoes;
			const double Yaw = std::clamp((I-2700)/30., 0., 1.)*1.5; const FQ Faces = FQ::Of({0., 0., Yaw}); In.WorldTurn[2] = float(Faces.Z); In.WorldTurn[3] = float(Faces.W);
			if (bGoes) { const double W = std::sin(I*.2); for (int S = 0; S < 2; ++S) { FX Goal = P.B[Of(Foot, S)]; Goal.T.Z += std::max(0., (S ? W : -W)*9.); FFeet::LayLeg(P, S, Goal); } }
			F.Load = ((I/360)%2 ? .7 : -.7)*(bGoes ? 0. : 1.); F.Solve(P, In);
			for (int S = 0; S < 2; ++S)
			{
				const FV Off = P.B[Of(Foot, S)].T-Last.B[Of(Foot, S)].T; const double Go = std::hypot(Off.X, Off.Y)*30.; const bool bLow = P.B[Of(Foot, S)].T.Z < Was.B[Of(Foot, S)].T.Z+.25;
				if (I > 0 && I < 2700) { if (bLow) { Slide = std::max(Slide, Go); } if ((S ? -F.Load : F.Load) > 0.) { Carries = std::max(Carries, Go); } if (Go > 3. && !bWent[S]) { ++Steps; } bWent[S] = Go > 3.; }
			}
			if (I < 2700) { Near = std::min(Near, P.B[Of(Foot, 0)].T.X-P.B[Of(Foot, 1)].T.X); Most = std::max(Most, (P.B[Of(Foot, 0)].T-Was.B[Of(Foot, 0)].T).Size()); }
			Last = P;
		}
	}
	Say(Slide < 6., "a foot on the ground does not slide, cm a second", Slide); Say(Carries < .01, "the foot that carries stays, cm a second", Carries); Say(Near > 11., "the feet stay apart, cm", Near); Say(Most < 13., "never further than, cm", Most);
	Say(Steps/200. > 1.5 && Steps/200. < 7., "steps in a minute and a half", Steps/200.);
	std::printf(Bad ? "%d BAD\n" : "all well\n", Bad); return Bad;
}
