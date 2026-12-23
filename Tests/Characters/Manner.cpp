// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Manner.cpp -o /tmp/manner && /tmp/manner
#include "SpaceBodyManner.h"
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
	double Slip = 0., Bones = 0., Still = 0., Eyes = 0., Most = 0., Held = 0., Lo[2] = {99., 99.}, Hi[2] = {-99., -99.};
	for (unsigned Who = 1; Who < 400; ++Who)
	{
		FManner M; M.For(Who*31); FPose P, Last;
		// Standing for two seconds, walking for six, standing again.
		for (int I = 0; I < 300; ++I)
		{
			P = Was; const bool bGoes = I >= 60 && I < 240; In.Speed = bGoes ? 130.f : 0.f; In.bWalking = bGoes;
			if (bGoes) { const double W = std::sin(I*.21); for (FX& B : P.B) { B.T.X += 1.5*W; } for (int S = 0; S < 2; ++S) { TurnFrom(P, Of(Upper, S), FQ::Of({(S ? .3 : -.3)*W, 0., 0.})); } }
			const FPose Given = P; M.Solve(P, In);
			for (int S = 0; S < 2; ++S) { Slip = std::max(Slip, (P.B[Of(Foot, S)].T-Given.B[Of(Foot, S)].T).Size()); }
			for (int B = 1; B < Count; ++B) { Bones = std::max(Bones, std::abs((P.B[B].T-P.B[Above(B)].T).Size()-(Given.B[B].T-Given.B[Above(B)].T).Size())); }
			Eyes = std::max(Eyes, 57.3*(P.B[Head].R*Given.B[Head].R.Inv()).Unit().Vec().Size());
			if ((I > 5 && I < 60) || I > 290) { for (int B = 0; B < Count; ++B) { Still = std::max(Still, (P.B[B].T-Last.B[B].T).Size()*30.); } }
			if (I == 50) { for (int S = 0; S < 2; ++S) { const double Off = P.B[Of(Hand, S)].T.X-Was.B[Of(Hand, S)].T.X; Lo[S] = std::min(Lo[S], Off); Hi[S] = std::max(Hi[S], Off); Most = std::max(Most, (P.B[Of(Hand, S)].T-Was.B[Of(Hand, S)].T).Size()); } }
			Last = P; 
		}
		// A hand in a pocket or on a cup is none of this solve's business but for the trunk it hangs from.
		FManner H; H.For(Who*31); In.Speed = 0.f; In.bWalking = 0; In.Hold[0] = In.Hold[1] = 1.f; P = Was; for (int I = 0; I < 30; ++I) { P = Was; H.Solve(P, In); }
		Held = std::max(Held, 57.3*((P.B[Of(Lower, 0)].R*P.B[Of(Collar, 0)].R.Inv())*(Was.B[Of(Lower, 0)].R*Was.B[Of(Collar, 0)].R.Inv()).Inv()).Unit().Vec().Size()); In.Hold[0] = In.Hold[1] = 0.f;
	}
	Say(Slip < .3, "feet stay where they were set, cm", Slip); Say(Bones < .05, "bones keep their length, cm", Bones); Say(Still < .5, "who stands still stands still, cm a second", Still);
	Say(Eyes < 1., "nobody looks elsewhere for it, degrees", Eyes); Say(Hi[0]-Lo[0] > 6., "hands hang closer or further out by, cm", Hi[0]-Lo[0]); Say(Most < 16., "and never further off than, cm", Most); Say(Held < .5, "a held hand keeps its bend, degrees", Held); 
	std::printf(Bad ? "%d BAD\n" : "all well\n", Bad); return Bad;
}
