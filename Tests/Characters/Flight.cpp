// Three steps of 15 by 34 cm walked up and down by the captured flight (SpaceGround::FGrade, SpaceBodyStairs.h).
#include "SpaceGroundProfile.h"
#include <cassert>
#include <cstdio>
#include <vector>

using namespace SpaceGround;

static FProfile Look(double At, int Up, double Riser, double Run)
{
	const auto Floor = [&](double Y) { double Z = 0.; for (int I=0; I<3; ++I) { if (Y >= I*Run) { Z += Up*Riser; } } return Z; };
	const double Mine = Floor(At);
	FProfile P;
	P.Trace([&](double Y) { FPlane A; A.Hit = true; A.Z = Floor(At+Y)-Mine; return A; },
		[&](double A, double B, double, double) { FEdge E; E.Y = 1.e9; for (int I=0; I<3; ++I) { const double Y = I*Run-At; if (Y>=A-.6 && Y<=B+.6) { E.Y = Y; } } return E; },
		{Up*Riser,Run,2.*Run-At});
	return P;
}

int main()
{
	bStairSteps = true;
	for (int Up : {1,-1}) for (double Run : {30.,34.}) for (double Start=0.; Start<1.; Start+=.13)
	{
		FGrade G;
		double At = -260., Step = Start, Speed = 125., Slowest = 1.e9, Hardest = 0., Most = 0., Worst = 0., First = 0.;
		int Landed = 0, On = 0;
		const double Dt = 1./30.;
		for (int F=0; F<600 && At<260.; ++F)
		{
			const FProfile S = Look(At,Up,15.,Run);
			const double Goal = S.Stairs() ? std::min(125.,FGrade::Pace(S,0.)) : 125.;
			const double Was = Speed;
			Speed += std::clamp(Goal-Speed,-20.,12.);
			Hardest = std::max(Hardest,(Was-Speed)/Dt);
			Slowest = std::min(Slowest,Speed);
			At += Speed*Dt;
			G.Advance(S,Dt,1.,Speed,true);
			assert(std::abs(G.Steps)+std::abs(G.Blend) <= 1.0001 && G.Steps*Up >= 0.);
			const double Long = G.Pair(G.Stride(150.,S),S), Before = Step;
			Step = G.Meet(Step+Speed*Dt/Long,S,Speed*Dt,Long);
			assert(Step >= Before);
			Most = std::max(Most,std::abs(G.Steps));
			On += std::abs(G.Steps)>.8;
			// A boot comes down every half stride: where, on its tread. (The first has a step's warning; what it lacks the placement gives it.)
			if (std::floor(2.*Step) > std::floor(2.*Before) && std::abs(G.Steps)>.8 && S.Stairs())
			{
				const double Ball = At+(Up>0 ? 36.8 : 31.3)*Run/34.;
				if (Ball > 0. && Ball < 2.*Run) { const double In = Ball-Run*std::floor(Ball/Run)-.5*Run-6.*Run/34.; (Landed ? Worst : First) = std::max(Landed ? Worst : First,std::min(std::abs(In),Run-std::abs(In))); ++Landed; }
			}
		}
		printf("%s run %.0f start %.2f: slowest %.0f, brakes %.0f, share %.2f for %d frames, %d boots, the first %.1f and the rest %.1f cm off the middle\n", Up>0 ? "up" : "down", Run, Start, Slowest, Hardest, Most, On, Landed, First, Worst);
		assert(Slowest > 40. && Slowest < 70. && Hardest < 260. && Most > .8 && First < 17. && Landed > 1 && Worst < 12.);
	}
	// Without the switch nothing of it is there.
	bStairSteps = false;
	FGrade G;
	for (int I=0; I<60; ++I) { G.Advance(Look(20.,1,15.,34.),1./30.,1.,60.,true); }
	assert(G.Steps == 0. && G.Blend > .02 && G.Meet(.3,Look(20.,1,15.,34.),2.,68.) == .3);
	puts("flight ok");
}
