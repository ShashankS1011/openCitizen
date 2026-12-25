// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Shift.cpp -o /tmp/t && /tmp/t
// Somebody stands, and is mixed over .7 s into another stand whose feet are elsewhere: the feet step there, one after the other, with the weight on the one that stays.
#include "SpaceBodyPlant.h"
#include <cstdio>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }
struct FRun { double Slid = 0., Both = 0., Off = 0., Fast = 0., Over[2] = {0., 0.}, Near = 99.; int Steps = 0; };
static FRun Go(bool bShifts, FV LeftTo, FV RightTo, double Hips)
{
	const double Dt = 1./30.; FPlant F; F.bShifts = bShifts; FRun R; FV Was[2]; FInput In; In.Dt = float(Dt);
	const FV From[2] = {{11., 4., 3.}, {-11., 4., 3.}}, To[2] = {LeftTo, RightTo};
	for (int I = 0; I < 120; ++I)
	{
		const double T = std::clamp((I*Dt-1.)/.7, 0., 1.), W = T*T*(3.-2.*T);
		FPose P; P.B[Pelvis].T = {Hips*W, 0., 92.};
		for (int S = 0; S < 2; ++S) { P.B[Of(Ball, S)].T = Mix(From[S], To[S], W); P.B[Of(Foot, S)].T = P.B[Of(Ball, S)].T+FV{0., -13., 6.}; }
		F.Solve(P, P, In, false);
		FV At[2]; for (int S = 0; S < 2; ++S) { At[S] = F.Goal[S].T+FV{0., 13., -6.}; }
		if (I)
		{
			int Up = 0;
			for (int S = 0; S < 2; ++S) { const double V = (At[S]-Was[S]).Across({0., 0., 1.}).Size(); Up += At[S].Z > 3.4; if (At[S].Z < 3.15) { R.Slid += V; } R.Fast = std::max(R.Fast, V/Dt); }
			R.Both += Up == 2;
			for (int S = 0; S < 2; ++S) { if (At[S].Z > 4.) { const double Side = P.B[Pelvis].T.X+F.Lean.X; R.Over[S] = std::max(R.Over[S], std::abs(Side-At[1-S].X)); } }
			R.Near = std::min(R.Near, (At[0]-At[1]).Across({0., 0., 1.}).Size());
		}
		for (int S = 0; S < 2; ++S) { Was[S] = At[S]; R.Off = (At[S]-To[S]).Size(); }
	}
	R.Steps = F.Steps; return R;
}
int main()
{
	const FRun Old = Go(false, {20., -6., 3.}, {-6., 12., 3.}, 5.), New = Go(true, {20., -6., 3.}, {-6., 12., 3.}, 5.);
	std::printf("     slid %.1f cm before, %.1f now; %d steps, fastest %.0f cm/s, hips at most %.1f and %.1f cm beside the foot that stands\n", Old.Slid, New.Slid, New.Steps, New.Fast, New.Over[0], New.Over[1]);
	Say(Old.Slid > 15., "without it both feet slide"); Say(New.Slid < 3., "with it neither does"); Say(New.Steps == 2, "one step for each foot");
	Say(New.Both < .5, "never both in the air"); Say(New.Off < .3, "and they end where the new stand has them"); Say(New.Fast < 160., "without haste");
	const FRun Cross = Go(true, {-9., 6., 3.}, {-27., 2., 3.}, -18.);
	std::printf("     moved over by 20 cm: %d steps, the feet never nearer than %.1f cm, slid %.1f\n", Cross.Steps, Cross.Near, Cross.Slid);
	Say(Cross.Near > 10., "no foot goes through the other"); Say(Cross.Slid < 3., "nor slides");
	const FRun Small = Go(true, {12.5, 5., 3.}, {-12., 3., 3.}, 0.); std::printf("     %d steps, slid %.1f, off by %.1f\n", Small.Steps, Small.Slid, Small.Off); Say(Small.Steps == 0 && Small.Slid < 1., "a finger's breadth is not worth a step");
	std::printf("%s\n", Bad ? "FAILED" : "all well"); return Bad;
}
