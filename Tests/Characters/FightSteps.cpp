// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/FightSteps.cpp -o /tmp/steps && /tmp/steps
// A made-up turn of 90 degrees in two steps and a made-up start, bent to fit: the feet that stand have to stay where they are (SpaceFightFeet.h).
#include "SpaceFightFeet.h"
#include <cstdio>

using namespace SpaceBody;

static int Bad = 0;
static void Check(bool bOk, const char* What, double Got) { if (!bOk) { ++Bad; } std::printf("%s %s (%.2f)\n", bOk ? "ok  " : "FAIL", What, Got); }
static double Ease(double A, double B, double T) { const double U = std::clamp((T-A)/(B-A), 0., 1.); return U*U*(3.-2.*U); }

/** Feet stand in the world between their steps; the root goes as told. */
template <typename R, typename F> FStrideTake Make(EStride Kind, double Long, R Root, F Foot)
{
	FStrideTake T; T.Kind = Kind;
	for (int I = 0; I/FStrideTake::Rate <= Long; ++I)
	{
		const double At = I/FStrideTake::Rate; const FSpot P = Root(At); FStance S;
		for (int Side = 0; Side < 2; ++Side) { const FSpot Q = Seen(P, Foot(Side, At)); S.Foot[Side][0] = Q.X; S.Foot[Side][1] = Q.Y; }
		T.Root.push_back(P); T.Feet.push_back(S);
	}
	T.Measure(); return T;
}

struct FRun { double Slide = 0., Turned = 0., Bears = 0., Left = 0.; };
static FRun Run(FStride St)
{
	FRun Out; const FStrideTake& T = *St.Take; const auto Swings = SpaceFight::FSwings::Of(T);
	SpaceFight::FFeet Feet; Feet.Begin(); FSpot Root, Stood[2]; bool bOn[2] = {false, false};
	while (!St.Done())
	{
		const FStride Was = St; const FSpot D = St.Step(1./60.); Feet.Step(Was, St, D, Swings); Root = Put(Root, D);
		for (int S = 0; S < 2; ++S)
		{
			const double F = St.Time*FStrideTake::Rate; const size_t I = std::min(size_t(F), T.Feet.size()-2); const double A = F-double(I);
			const FSpot At = Put(Root, {T.Feet[I].Foot[S][0]*(1.-A)+T.Feet[I+1].Foot[S][0]*A+Feet.Off[S].X, T.Feet[I].Foot[S][1]*(1.-A)+T.Feet[I+1].Foot[S][1]*A+Feet.Off[S].Y, 0.});
			if (Swings.At(S, St.Time)) { bOn[S] = false; continue; }
			if (!bOn[S]) { bOn[S] = true; Stood[S] = At; }
			Out.Slide = std::max(Out.Slide, std::hypot(At.X-Stood[S].X, At.Y-Stood[S].Y));
		}
	}
	Out.Turned = Root.Turn*57.29578; Out.Bears = std::atan2(-Root.X, Root.Y)*57.29578;
	Out.Left = std::max(std::hypot(Feet.Off[0].X, Feet.Off[0].Y), std::hypot(Feet.Off[1].X, Feet.Off[1].Y));
	return Out;
}

int main()
{
	const double Quarter = 1.5707963;
	const auto Turn = Make(EStride::Turn, 1.3, [&](double T) { return FSpot{0., 0., Quarter*Ease(.2, .7, T)}; },
		[&](int S, double T) { return Put({0., 0., Quarter*(S ? Ease(.15, .45, T) : Ease(.5, .8, T))}, {S ? -14. : 14., S ? -6. : 8., 0.}); });
	const std::vector<FStrideTake> Turns = {Turn}; // (the stride keeps a pointer into it)
	for (const double Want : {45., 90., 135.})
	{
		FStride St; St.Bends = .96; FWanted W; W.Kind = EStride::Turn; W.To.Turn = Want/57.29578;
		if (!St.Choose(Turns, W, 40.)) { Check(false, "a turn is found", Want); continue; }
		const FRun R = Run(St);
		Check(std::abs(R.Turned-Want) < .5, "comes round as far as asked", R.Turned); Check(R.Slide < 1.2, "and no foot is dragged along, cm", R.Slide); Check(R.Left < 2., "and stands as it was filmed at the end, cm", R.Left);
	}
	const auto Start = Make(EStride::Start, 2., [](double T) { return FSpot{0., T < .5 ? 400.*T*T : 100.+400.*(T-.5), 0.}; },
		[](int S, double T) { double Y = 0.; for (int I = 0; I < 6; ++I) { Y += (I ? 160. : 80.)*Ease(.1+.4*I+.2*S, .3+.4*I+.2*S, T); } return FSpot{S ? -9. : 9., Y, 0.}; });
	const std::vector<FStrideTake> Starts = {Start};
	for (const double Want : {0., 50., -50.})
	{
		FStride St; St.Bends = .96; St.bAtOnce = true; FWanted W; W.Kind = EStride::Start; W.To.Turn = Want/57.29578; W.Pace = 400.; W.Straight = 1.e6; W.bAside = true;
		if (!St.Choose(Starts, W, 40.)) { Check(false, "a start is found", Want); continue; }
		const FRun R = Run(St);
		Check(std::abs(R.Bears-Want) < 1.5, "goes the way it is sent from the first step, degrees", R.Bears); Check(R.Slide < 1.5, "and no foot is dragged along, cm", R.Slide);
	}
	std::printf("%d wrong\n", Bad); return Bad ? 1 : 0;
}
