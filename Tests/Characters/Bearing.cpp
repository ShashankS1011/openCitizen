// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Bearing.cpp -o /tmp/bearing && /tmp/bearing
#include "SpaceBodyBearing.h"
#include "SpaceBodySwivel.h"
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
static double Yaw(const FPose& P, int S) { const FV T = P.B[Of(Ball, S)].T-P.B[Of(Foot, S)].T; return 57.29578*std::atan2(-T.X, T.Y); }

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.3f\n", bOk ? "ok " : "BAD", What, V); };
	FInput In; In.Dt = 1.f/30.f;
	{
		double Hands = 0., Feet = 0., Bones = 0., Least = 1.e9, Most = -1.e9, Again = 0.;
		for (std::uint32_t Who = 1; Who < 400; ++Who)
		{
			FInput Held = In; Held.Hold[0] = Held.Hold[1] = 1.f; const FPose Was = Upright(); FPose P = Was, Q = Was;
			FBearing One, Two; One.For(Who); Two.For(Who); One.Solve(P, Held); Two.Solve(Q, Held);
			for (int S = 0; S < 2; ++S) { Hands = std::max(Hands, (P.B[Of(Hand, S)].T-Was.B[Of(Hand, S)].T).Size()); Feet = std::max(Feet, (P.B[Of(Foot, S)].T-Was.B[Of(Foot, S)].T).Size()); }
			for (int I = 1; I < Count; ++I) { Bones = std::max(Bones, std::abs((P.B[I].T-P.B[Above(I)].T).Size()-(Was.B[I].T-Was.B[Above(I)].T).Size())); Again = std::max(Again, (P.B[I].T-Q.B[I].T).Size()); }
			const double Ahead = P.B[Head].T.Y-Was.B[Head].T.Y; Least = std::min(Least, Ahead); Most = std::max(Most, Ahead);
		}
		Say(Hands < .6, "hands that hold something stay, cm", Hands); Say(Feet < .01, "ankles stay, cm", Feet); Say(Bones < .05, "bones keep their length, cm", Bones);
		Say(Again == 0., "the same person stands the same every time, cm", Again); Say(Most-Least > 2. && Most < 6. && Least > -4., "heads are further forward on some than on others, cm between them", Most-Least);
	}
	{
		// The body goes round 140 degrees in half a second over feet that stay.
		FSwivel Turn; double Worst = 0., Fast = 0., Last = 0.;
		for (int I = 0; I < 60; ++I)
		{
			FPose P = Upright(2.44*Ease((I-10)/15.)); Turn.Solve(P, In);
			const double Is = std::abs(Yaw(P, 0)); if (I > 40) { Worst = std::max(Worst, Is); } if (I) { Fast = std::max(Fast, std::abs(Is-Last)*30.); } Last = Is;
		}
		Say(Worst < 97., "a foot is not left behind by more than, degrees", Worst); Say(Fast < 600., "and does not whip round, degrees a second", Fast);
		FSwivel Still; FPose P = Upright(1.2); const FPose Was = P; Still.Solve(P, In); Still.Solve(P, In);
		Say((P.B[Of(Foot, 0)].T-Was.B[Of(Foot, 0)].T).Size() < 1.e-6, "at 69 degrees nothing moves, cm", (P.B[Of(Foot, 0)].T-Was.B[Of(Foot, 0)].T).Size());
	}
	std::printf(Bad ? "%d BAD\n" : "all well\n", Bad); return Bad;
}
