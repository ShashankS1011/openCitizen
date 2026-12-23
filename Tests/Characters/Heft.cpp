// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Heft.cpp -o /tmp/heft && /tmp/heft
#include "SpaceBodyHeft.h"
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
	const auto Gone = [&](const FPose& P, int B) { return (P.B[B].T-Was.B[B].T).Size(); };
	{
		// Empty hands, then a tool box in the right one for four seconds, then nothing again.
		FHeft H; double Idle = 0., Fast = 0., Least = 9., Bones = 0.; FPose P, Last = Was; double Sunk = 0., Settled = 0., Over = 0., Head0 = 0., After = 0.;
		for (int I = 0; I < 300; ++I)
		{
			P = Was; In.Item[1] = I >= 30 && I < 150 ? 17 : 0; H.Solve(P, In);
			if (I < 30) { Idle = std::max(Idle, Gone(P, Of(Hand, 1))); }
			for (int B = 0; B < Count; ++B) { Fast = std::max(Fast, (P.B[B].T-Last.B[B].T).Size()*30.); if (B) { Bones = std::max(Bones, std::abs((P.B[B].T-P.B[Above(B)].T).Size()-(Was.B[B].T-Was.B[Above(B)].T).Size())); } }
			const double Down = P.B[Of(Upper, 0)].T.Z-P.B[Of(Upper, 1)].T.Z; Sunk = std::max(Sunk, Down);
			if (I == 149) { Settled = Down; Over = P.B[Spine5].T.X-Was.B[Spine5].T.X; Head0 = 57.29578*(P.B[Head].R*Was.B[Head].R.Inv()).Unit().Vec().Size(); }
			if (I == 299) { After = Gone(P, Of(Hand, 1)); }
			Last = P;
		}
		Say(Idle == 0., "with empty hands nothing moves, cm", Idle); Say(Settled > 1.2 && Settled < 4., "the shoulder with the load is lower by, cm", Settled);
		Say(Sunk > Settled+.1 && Sunk < Settled*1.5, "and gives a little more at first, cm", Sunk); Say(Over > .8 && Over < 4., "the chest goes over to the other side, cm", Over);
		Say(Head0 < 1.5, "the head stays level, degrees", Head0); Say(Fast < 45., "nothing goes faster than, cm a second", Fast); Say(After < .02, "put down it is all gone, cm", After); Say(Bones < .05, "bones keep their length, cm", Bones);
	}
	{
		// A cup at rest on a table in the other hand stays; a bag in each hand leans nobody.
		FHeft H; In.Item[1] = 17; In.Hold[0] = 1.f; FPose P; for (int I = 0; I < 90; ++I) { P = Was; H.Solve(P, In); }
		Say(Gone(P, Of(Hand, 0)) < .3, "the other hand stays on what it holds, cm", Gone(P, Of(Hand, 0)));
		FHeft Two; In.Hold[0] = 0.f; In.Item[0] = In.Item[1] = 18; for (int I = 0; I < 90; ++I) { P = Was; Two.Solve(P, In); }
		Say(std::abs(P.B[Neck1].T.X-Was.B[Neck1].T.X) < .01, "a bag in each hand: the trunk stays straight, cm", std::abs(P.B[Neck1].T.X-Was.B[Neck1].T.X));
	}
	{
		// The walk goes up and down by two centimetres twice a second: the box comes after it.
		FHeft H; In.Item[0] = 0; In.Item[1] = 17; double Lo = 99., Hi = -99.;
		for (int I = 0; I < 240; ++I) { FPose P = Was; In.World[2] = float(2.*std::sin(12.*I/30.)); H.Solve(P, In); if (I > 120) { const double D = P.B[Of(Upper, 1)].T.Z-Was.B[Of(Upper, 1)].T.Z; Lo = std::min(Lo, D); Hi = std::max(Hi, D); } }
		Say(Hi-Lo > .3 && Hi-Lo < 3., "at a walk the shoulder gives with every step, cm", Hi-Lo);
	}
	std::printf(Bad ? "%d BAD\n" : "all well\n", Bad); return Bad;
}
