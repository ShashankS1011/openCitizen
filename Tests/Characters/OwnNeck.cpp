// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/OwnNeck.cpp -o /tmp/ownneck && /tmp/ownneck
// Somebody who looks down at themselves sees their front and not into their own collar, however far they lean.
#include "SpaceBodyOwn.h"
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
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.4f\n", bOk ? "ok " : "BAD", What, V); };
	const double Eyes = 12.5; FInput In; In.Dt = 1.f/60.f; In.bOwnEyes = 1;
	const auto Leant = [](double A) { FPose P = Upright(); TurnFrom(P, Spine1, FQ::Of(FV{-.55*A, 0., 0.})); return P; };
	const double Way = Leant(1.).B[Neck1].T.Y; Say(Way > 15., "the runner of this test leans out before the eyes, cm", Way);
	// Leaning out and back, slowly.
	{
		FOwnNeck Own; Own.On = 1.; double Most = -99., Step = 0., Legs = 0., Last = 0.;
		for (int I = 0; I <= 240; ++I)
		{
			const FPose Was = Leant(.5-.5*std::cos(I*.0523599)); FPose P = Was; Own.Solve(P, In, Eyes);
			Most = std::max(Most, P.B[Neck1].T.Y); if (I) { Step = std::max(Step, std::abs(P.B[Neck1].T.Y-Last)); } Last = P.B[Neck1].T.Y;
			for (int S = 0; S < 2; ++S) { Legs = std::max(Legs, (P.B[Of(Foot, S)].T-Was.B[Of(Foot, S)].T).Size()); }
		}
		Say(Most < Eyes-6., "the neck stays behind the eyes, cm", Most); Say(Step < 1.2, "and never leaps, cm a frame", Step); Say(Legs < 1.e-9, "the feet stay, cm", Legs);
	}
	// A hand at something in the world stays at it.
	{
		FOwnNeck Own; Own.On = 1.; In.Hold[1] = 1.f; const FPose Was = [&] { FPose P = Leant(1.); ReachTo(P, 1, {FQ{}, P.B[Of(Upper, 1)].T+FV{0., 22., -14.}}); return P; }(); FPose P;
		for (int I = 0; I < 30; ++I) { P = Was; Own.Solve(P, In, Eyes); }
		const double Off = (P.B[Of(Hand, 1)].T-Was.B[Of(Hand, 1)].T).Size(); Say(Off < .1, "a hand that holds stays, cm", Off); In.Hold[1] = 0.f;
	}
	// The view goes in and out; at the sight and for everybody else nothing is changed.
	{
		FOwnNeck Own; double Last = Way, Step = 0.;
		for (int I = 0; I < 120; ++I) { In.bOwnEyes = I >= 20 && I < 70; FPose P = Leant(1.); Own.Solve(P, In, Eyes); Step = std::max(Step, std::abs(P.B[Neck1].T.Y-Last)); Last = P.B[Neck1].T.Y; }
		Say(Step < 5., "the change of view is no leap, cm a frame", Step); Say(std::abs(Last-Way) < 1.e-9, "outside nothing is changed, cm", std::abs(Last-Way));
		FOwnNeck Aims; Aims.On = 1.; In.bOwnEyes = 1; In.Aim = 1.f; FPose P = Leant(1.); Aims.Solve(P, In, Eyes); Say(std::abs(P.B[Neck1].T.Y-Way) < 1.e-9, "at the sight nothing is changed, cm", std::abs(P.B[Neck1].T.Y-Way));
	}
	return Bad;
}
