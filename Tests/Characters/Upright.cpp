// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Upright.cpp -o /tmp/upright && /tmp/upright
// The trunk of a runner comes up once they are at full speed (SpaceBodyUpright.h): level face, legs untouched, nothing jumps, a walker is left alone.
#include "SpaceBodyUpright.h"
#include <cstdio>
using namespace SpaceBody;

static FPose Leaning(double Lean)
{
	FPose P; P.B[Pelvis] = {FQ{}, {0., 0., 92.}};
	for (int I = 1; I < Count; ++I)
	{
		FV To{0., 0., 9.};
		if (I >= SideL)
		{
			const int J = (I-SideL)%PerSide; const double Side = I < SideL+PerSide ? 1. : -1.;
			To = J == Collar ? FV{4.*Side, 0., 5.} : J == Upper ? FV{16.*Side, 0., 0.} : J == Thigh ? FV{10.*Side, 0., -4.} : J == Ball ? FV{0., 14., -6.} : J > Hand && J < Thigh ? FV{0., 0., -2.5} : FV{0., 0., -27.};
		}
		P.B[I] = P.B[Above(I)]*FX{FQ{}, To};
	}
	TurnFrom(P, Spine1, FQ::Of({-Lean/57.29578, 0., 0.})); TurnFrom(P, Neck1, FQ::Of({Lean/57.29578, 0., 0.}));
	return P;
}

int main()
{
	int Wrong = 0; const auto Say = [&](bool bGood, const char* What, double Is) { if (!bGood) { ++Wrong; std::printf("WRONG: %s (%.2f)\n", What, Is); } };
	const float Dt = 1.f/60.f;
	FUpright U; double Last = 0., Leap = 0., Early = 0., Late = 0.;
	for (int I = 0; I < 180; ++I)
	{
		FPose P = Leaning(45.); const FPose Was = P; FInput In; In.Dt = Dt; In.Speed = float(std::min(650., I*Dt*2000.)); In.bWalking = 1;
		U.Solve(P, In); const double Is = FUpright::LeanOf(P)*57.29578, From = FUpright::LeanOf(Was)*57.29578;
		if (I) { Leap = std::max(Leap, std::abs(Is-Last)); } Last = Is;
		if (I == 18) { Early = Is; } if (I == 179) { Late = Is; }
		Say(Is < From+.01 && Is > 5., "leans the wrong way", Is);
		const FV Face = P.B[Head].R.Turn({0., 1., 0.}), Then = Was.B[Head].R.Turn({0., 1., 0.}); Say(Face.Dot(Then) > .9999, "the face is no longer level", Face.Dot(Then));
		for (int S = 0; S < 2; ++S) { Say((P.B[Of(Foot, S)].T-Was.B[Of(Foot, S)].T).Size() < 1.e-6, "a foot moved", 0.); }
	}
	Say(Early > Late+4., "as upright while they push off as later", Early); Say(Late < 25., "still lies forward at full speed", Late); Say(Leap < 2.5, "the trunk jumps, degrees a frame", Leap);
	{ FUpright W; for (int I = 0; I < 60; ++I) { FPose P = Leaning(45.); const double Then = FUpright::LeanOf(P); FInput In; In.Dt = Dt; In.Speed = 160.f; W.Solve(P, In); Say(std::abs(FUpright::LeanOf(P)-Then) < 1.e-9, "a walker is changed", 0.); } }
	std::printf("pushing off %.1f, at full speed %.1f degrees, most in a frame %.2f; %d wrong\n", Early, Late, Leap, Wrong);
	return Wrong != 0;
}
