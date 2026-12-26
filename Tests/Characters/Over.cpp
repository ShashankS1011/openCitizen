// Somebody who stands makes room: one foot out, the weight over, the other closes up, in the time people take for it (StepOver, FPlant::Ahead).
#include "SpaceBodyPlant.h"
#include "SpaceBodyShort.h"
#include <cstdio>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }

int main()
{
	for (double Rate : {30., 60., 12.}) for (double Far : {48., -48., 30., -70.}) for (bool bToesIn : {false, true})
	{
		// (Toes turned in, the balls of the feet lie on top of each other and say nothing of left and right.)
		const double Dt = 1./Rate, Way = Far > 0. ? 1. : -1., Wide = bToesIn ? -1. : 9.;
		FPlant F; F.bShifts = true; FInput In; In.Dt = float(Dt);
		FPose P; P.B[Pelvis].T = {0., 0., 92.};
		for (int S = 0; S < 2; ++S) { P.B[Of(Ball, S)].T = {S ? -Wide : Wide, 0., 3.}; P.B[Of(Foot, S)].T = {S ? -9. : 9., -13., 9.}; }
		FV Was[2]; double Slid = 0., Fast = 0., Top = 0., Gone = 0., Pace = 0., Took = 0., Off = 0.; int Both = 0, First = -1;
		for (int I = 0; I < int(5.*Rate); ++I)
		{
			const double Left = I*Dt > 1. ? std::abs(Far)-Gone : 0.;
			Pace = Left > .05 ? StepOver(Left, Pace, Dt) : 0.; Gone += std::min(Left, Pace*Dt); Top = std::max(Top, Pace); Took += Left > .5 ? Dt : 0.;
			In.World[0] = float(Way*Gone); F.Ahead = {I*Dt > 1. ? Way*(std::abs(Far)-Gone) : 0., 0., 0.};
			FPose Q = P; F.Solve(Q, P, In, false);
			int Up = 0;
			for (int S = 0; S < 2; ++S)
			{
				const FV At = F.Goal[S].T+FV{Way*Gone, 0., 0.}, Rest = P.B[Of(Foot, S)].T+FV{Way*std::abs(Far), 0., 0.};
				const double V = I ? (At-Was[S]).Across({0., 0., 1.}).Size() : 0.; const bool bUp = At.Z > 9.4;
				if (bUp && First < 0) { First = S; }
				Up += bUp; if (At.Z < 9.15 && Was[S].Z < 9.15) { Slid += V; } // (from a frame on the floor to the next one there)
				 Fast = std::max(Fast, V/Dt); Was[S] = At; Off = std::max(S ? Off : 0., (At-Rest).Size());
			}
			Both += Up == 2;
		}
		std::printf("     %.0f a second, %.0f cm%s: %.2f s, top %.0f cm/s, %d steps, slid %.1f, feet up to %.0f cm/s, off by %.1f\n", Rate, Far, bToesIn ? ", toes in" : "", Took, Top, F.Steps, Slid, Fast, Off);
		Say(Took > .7+.008*std::abs(Far)-.2 && Took < 2.4 && Top < 62., "as calm as people are");
		Say(F.Steps == 2 && First == (Far > 0. ? 0 : 1), "one step each, the foot on that side first");
		Say(!Both && Slid < 6. && Off < 1., "never both in the air, no sliding, and it ends in the same stand");
	}
	std::printf("%s\n", Bad ? "FAILED" : "all well"); return Bad;
}
