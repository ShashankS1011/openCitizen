// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Reach.cpp -o /tmp/reach && /tmp/reach
#include "SpaceBodyReach.h"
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

/** The same on a seat: thighs level, the trunk a third of a radian back. */
static FPose Sitting()
{
	FPose P = Upright(); const FPose Was = P;
	TurnFrom(P, Pelvis, FQ::Of(FV{.34, 0., 0.}));
	for (int S = 0; S < 2; ++S)
	{
		for (int I = Of(Thigh, S); I <= Of(Ball, S); ++I) { P.B[I] = Was.B[I]; }
		P.B[Of(Thigh, S)].T = (P.B[Pelvis]*Was.B[Pelvis].To(Was.B[Of(Thigh, S)])).T;
		FFeet::LayLeg(P, S, {P.B[Of(Foot, S)].R, P.B[Of(Thigh, S)].T+FV{0., 36., -44.}});
	}
	return P;
}

int main()
{
	int Bad = 0; const auto Say = [&](bool bOk, const char* What, double V) { Bad += !bOk; std::printf("%s %s: %.3f\n", bOk ? "ok " : "BAD", What, V); };
	const FPose Was = Sitting(); const auto Gone = [&](const FPose& P, int B) { return (P.B[B].T-Was.B[B].T).Size(); };
	const auto Bent = [](const FPose& P, int S) { return (P.B[Of(Hand, S)].T-P.B[Of(Upper, S)].T).Size()/((P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T).Size()+(P.B[Of(Hand, S)].T-P.B[Of(Lower, S)].T).Size()); };
	{
		// Hands in the lap; then the left one on a table at the end of its reach for four seconds; then back.
		FReach R; FInput In; In.Dt = 1.f/30.f; double Idle = 0., Fast = 0., Slips = 0., Bones = 0., Legs = 0.; FPose P, Last = Was; double Long0 = 0., Long1 = 0., Lean = 0., Eyes = 0., After = 0.;
		const FV U = Was.B[Of(Upper, 0)].T; const FV On = U+FV{-4., 40., -26.}.Unit()*(.97*((Was.B[Of(Lower, 0)].T-U).Size()+(Was.B[Of(Hand, 0)].T-Was.B[Of(Lower, 0)].T).Size()));
		for (int I = 0; I < 330; ++I)
		{
			P = Was; const double Out = I < 30 ? 0. : I < 165 ? Ease((I-30)/15.) : 1.-Ease((I-165)/15.); In.Hold[0] = float(Out);
			ReachTo(P, 0, {P.B[Of(Hand, 0)].R, Mix(Was.B[Of(Hand, 0)].T, On, Out)}); const FPose Given = P;
			if (I == 149) { Long0 = Bent(P, 0); }
			R.Solve(P, In);
			if (I < 30) { for (int B = 0; B < Count; ++B) { Idle = std::max(Idle, Gone(P, B)); } }
			if (Out > .999) { Slips = std::max(Slips, (P.B[Of(Hand, 0)].T-On).Size()); }
			for (int S = 0; S < 2; ++S) { for (int B = Of(Thigh, S); B <= Of(Ball, S); ++B) { Legs = std::max(Legs, Gone(P, B)); } }
			for (int B : {int(Head), int(Spine5)}) { if (I) { Fast = std::max(Fast, (P.B[B].T-Last.B[B].T).Size()*30.); } }
			for (int B = 1; B < Count; ++B) { Bones = std::max(Bones, std::abs((P.B[B].T-P.B[Above(B)].T).Size()-(Given.B[B].T-Given.B[Above(B)].T).Size())); }
			if (I == 149) { Long1 = Bent(P, 0); Lean = R.Lean*57.3; Eyes = 57.3*(P.B[Head].R*Was.B[Head].R.Inv()).Unit().Vec().Size(); }
			Last = P;
		}
		After = Gone(P, Neck1);
		Say(Idle < .001, "with the hands in the lap nothing moves, cm", Idle); Say(Long0 > .95 && Long1 < .82, "the arm comes from its whole length to, of it", Long1); Say(Lean > 8. && Lean < 33., "for that they come forward by, degrees", Lean);
		Say(Slips < .4, "the hand stays on the table, cm", Slips); Say(Legs < .01, "and the legs on the seat, cm", Legs); Say(Eyes < 1., "the eyes stay level, degrees", Eyes); Say(Fast < 70., "nobody throws themselves forward, cm a second", Fast);
		Say(After < .05, "and it is all gone again, cm", After); Say(Bones < .05, "bones keep their length, cm", Bones);
	}
	{
		// A cup at the lips comes along with them, and a walker is let be.
		FReach R; FInput In; In.Dt = 1.f/30.f; In.Hold[0] = In.Hold[1] = 1.f; FPose P; const FV U = Was.B[Of(Upper, 0)].T, On = U+FV{-4., 40., -26.}.Unit()*47., Cup = Was.B[Head].T+FV{-4., 13., 2.};
		for (int I = 0; I < 120; ++I) { P = Was; ReachTo(P, 0, {P.B[Of(Hand, 0)].R, On}); ReachTo(P, 1, {P.B[Of(Hand, 1)].R, Cup}); R.Solve(P, In); }
		Say(((P.B[Of(Hand, 1)].T-P.B[Head].T)-(Cup-Was.B[Head].T)).Size() < 1.5, "a cup at the lips stays at the lips, cm", ((P.B[Of(Hand, 1)].T-P.B[Head].T)-(Cup-Was.B[Head].T)).Size());
		FReach W; In.Speed = 120.f; In.bWalking = 1; for (int I = 0; I < 60; ++I) { P = Was; ReachTo(P, 0, {P.B[Of(Hand, 0)].R, On}); W.Solve(P, In); } Say(W.Lean == 0., "walking: nothing", W.Lean);
	}
	std::printf(Bad ? "%d BAD\n" : "all well\n", Bad); return Bad;
}
