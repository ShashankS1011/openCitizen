#include "SpaceWalkPace.h"
#include <cassert>

using namespace SpaceWalk;

static void Follow(double Hz)
{
	const double Dt = 1. / Hz;
	FPace P;
	double G = 0., Guest = -128., Speed = 0., WaitAt = -1., Talk = 0.;
	int Greet = 0, Call = 0, Resume = 0, Meet = 0, Left = 0;
	for (int I = 0; I < 90*Hz; ++I)
	{
		Talk -= Dt;
		const auto Line = P.Step(Dt, std::abs(G - Guest), 2840. - G, true, true, Talk);
		switch (Line)
		{
		case ECue::Depart: ++Greet; Talk = 1.5; break;
		case ECue::Call: ++Call; Talk = 1.8; WaitAt = G; break;
		case ECue::CatchUp: ++Resume; Talk = .8; break;
		case ECue::Introduce: ++Meet; Talk = 3.3; break;
		case ECue::Finish: ++Left; assert(Talk <= 0.); break;
		case ECue::GiveUp: assert(false); break;
		default: break;
		}
		assert(P.Speed >= 0. && P.Speed <= 148. && std::abs(P.Speed - Speed) <= Dt*445. + .00001);
		G += P.Speed * Dt;
		Speed = P.Speed;
		if (Call && !Resume) { assert(std::abs(G - WaitAt) < .1); }
		if (Call && !Left && Talk < .52)
		{
			Guest = std::min(Guest + 241.*Dt, G - 132.);
		}
		if (Left) { break; }
	}
	assert(Greet == 1 && Call == 1 && Resume == 1 && Meet == 1 && Left == 1);
	assert(WaitAt > 357. && WaitAt < 385. && G >= 2810. && G <= 2840.);
}

int main()
{
	for (double Hz : {20., 30., 60., 97., 144.}) { Follow(Hz); }
	FPace P;
	assert(P.Step(.01, 270., 4500., true, true, 0.) == ECue::Depart);
	for (int I=0; I<60; ++I) { P.Step(.01, 300., 4500., false, true, 0.); }
	assert(P.Phase == EPhase::TakingLead);
	P.Step(.03, 312., 4500., false, true, 0.);
	assert(P.Phase == EPhase::Waiting);
	int Calls = 0, Left = 0;
	for (int I=0; I<2700; ++I)
	{
		const auto Say = P.Step(.01, 277., 4500., false, true, 0.);
		Calls += Say == ECue::Call;
		Left += Say == ECue::GiveUp;
	}
	assert(Calls == 1 && Left == 1 && P.Phase == EPhase::Home);
	FPace Close;
	Close.Step(.01, 124., 610., true, true, 0.);
	Close.Step(.01, 412., 19., true, true, 0.);
	assert(Close.Phase == EPhase::Waiting);
	Close.Step(.01, 280., 19., true, true, 0.);
	assert(Close.Step(.01, 280., 19., true, true, .1) == ECue::Quiet);
	assert(Close.Step(.01, 280., 19., true, true, 0.) == ECue::Introduce);
	assert(Close.Step(.01, 280., 19., true, false, 0.) == ECue::GiveUp);
	assert(FPace{}.Step(.01, 2630., 480., true, true, 0.) == ECue::GiveUp);
}
