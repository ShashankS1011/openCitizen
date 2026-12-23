// Going down and getting up aboard: the two meet, nothing jumps, nobody goes through the deck, limbs keep their length.
#include "SpaceDownedPose.h"
#include <cstdio>
using SpaceBerth::FPoint; using SpaceBerth::FPose;
static int Bad = 0;
static void Check(bool Ok, const char* What, double A = 0., double B = 0.) { if (!Ok) { ++Bad; std::printf("FAIL %s (%.3f, %.3f)\n", What, A, B); } }
static FPoint Arm(const FPose& P, const FPoint& Q) { return P.Pelvis + FPoint{1.,0.,0.}*Q.X + P.Ahead*Q.Y + P.Up*Q.Z; }
static double Far(const FPose& A, const FPose& B)
{
	double Most = (A.Pelvis-B.Pelvis).Size();
	for (int I = 0; I < 2; ++I)
	{
		Most = std::max({Most, (A.Knee[I]-B.Knee[I]).Size(), (A.Ankle[I]-B.Ankle[I]).Size(), (Arm(A,A.Wrist[I])-Arm(B,B.Wrist[I])).Size(), (Arm(A,A.Elbow[I])-Arm(B,B.Elbow[I])).Size()});
	}
	return std::max(Most, (Arm(A,{0,0,.62})-Arm(B,{0,0,.62})).Size());
}

int main()
{
	for (double S : {.9, 1., 1.12})
	{
		Check(Far(SpaceDowned::Fall(1.,S), SpaceDowned::Rise(0.,S)) < .02, "the lying poses meet", Far(SpaceDowned::Fall(1.,S), SpaceDowned::Rise(0.,S)));
		Check(Far(SpaceDowned::Fall(0.,S), SpaceDowned::Rise(1.,S)) < .02, "up again as they stood", Far(SpaceDowned::Fall(0.,S), SpaceDowned::Rise(1.,S)));
		for (int Way = 0; Way < 2; ++Way)
		{
			const double Length = Way ? SpaceDowned::RiseSec : SpaceDowned::FallSec, Dt = 1./240.;
			FPose Was; bool First = true; double Fast = 0., When = 0.;
			for (double T = 0.; T <= Length; T += Dt)
			{
				const FPose Now = Way ? SpaceDowned::Rise(T/Length, S) : SpaceDowned::Fall(T/Length, S);
				if (!First) { const double V = Far(Now, Was)/Dt; if (V > Fast) { Fast = V; When = T; } }
				Was = Now; First = false;
				Check(Now.Pelvis.Z > .11*S, "hips on the deck, not in it", T, Now.Pelvis.Z);
				Check(Arm(Now,{0,0,.62}).Z > .1*S, "head above the deck", T, Arm(Now,{0,0,.62}).Z);
				for (int I = 0; I < 2; ++I)
				{
					const FPoint Hip = Now.Pelvis + FPoint{I ? -1. : 1.,0.,0.}*(.092*S) - Now.Up*(.02*S);
					Check(std::abs((Now.Knee[I]-Hip).Size()-.43*S) < .004, "thigh", T, (Now.Knee[I]-Hip).Size());
					Check(std::abs((Now.Ankle[I]-Now.Knee[I]).Size()-.42*S) < .012, "shin", T, (Now.Ankle[I]-Now.Knee[I]).Size());
					Check(Now.Knee[I].Z > .045*S, "knee above the deck", T, Now.Knee[I].Z);
					Check(Now.Ankle[I].Z > .07*S, "ankle above the deck", T, Now.Ankle[I].Z);
					Check(Arm(Now,Now.Wrist[I]).Z > .015, Way ? "rising hand above the deck" : "falling hand above the deck", T, Arm(Now,Now.Wrist[I]).Z);
				}
			}
			std::printf("%s size %.2f: fastest %.1f m/s at %.2f s\n", Way ? "up" : "down", S, Fast, When);
			// (A head falling from sitting reaches about four metres a second.)
			Check(Fast < (Way ? 2.6 : 5.2), "nothing jumps", Fast, When);
		}
	}
	if (!Bad) { std::puts("downed pose ok"); }
	return Bad ? 1 : 0;
}
