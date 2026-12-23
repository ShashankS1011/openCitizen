#include "SpaceSeatedLife.h"

#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace SpaceSeatedLife;
	void Check(const bool Good, const char* What) { if (!Good) { std::fprintf(stderr, "FAIL  %s\n", What); std::exit(1); } }
}

int main()
{
	for (std::uint32_t Seed = 0; Seed < 40; ++Seed)
	{
		FLife Life(Seed); FInput In; In.Pilot = true;
		FPose Was = Life.Step(1./60., In);
		double Screen = 0., Window = 0., Pilot = 0., Fastest = 0., Low = 1., High = -1.;
		for (int I = 0; I < 60*600; ++I)
		{
			const FPose Now = Life.Step(1./60., In);
			(Now.Look == ELook::Screen ? Screen : Now.Look == ELook::Window ? Window : Pilot) += 1./600./60.;
			Fastest = std::max({Fastest, std::fabs(Now.Lean-Was.Lean)*60., std::fabs(Now.Roll-Was.Roll)*60.});
			Check(std::fabs(Now.U) <= 1. && std::fabs(Now.V) <= 1. && std::fabs(Now.Lean) <= 1. && std::fabs(Now.Roll) <= 1. && Now.Slide >= 0. && Now.Slide <= 1. && Now.Sigh >= 0. && Now.Sigh <= 1., "in range");
			Low = std::min(Low, Now.Lean); High = std::max(High, Now.Lean); Was = Now;
		}
		const double PerMinute = Life.Fixations/10.;
		Check(PerMinute > 40. && PerMinute < 150., "eyes stop forty to a hundred and fifty times a minute");
		Check(Screen > .4 && Window > .15 && Pilot > .005 && Pilot < .06, "mostly the screen, often the window, now and then the pilot");
		Check(Life.Settles >= 15 && Life.Settles <= 45, "they shift every quarter to half minute");
		Check(Fastest < 1.8, "no lurching");
		Check(High-Low > .8, "both back and in");
		if (Seed == 1) { std::printf("fixations %.0f a minute; screen %.0f%%, window %.0f%%, pilot %.1f%%; %d shifts in ten minutes, fastest %.2f/s\n", PerMinute, 100.*Screen, 100.*Window, 100.*Pilot, Life.Settles, Fastest); }

		// A fight: in to the glass within five seconds, whatever they were at, and never lounging while it lasts.
		In.Alert = true;
		for (int I = 0; I < 300; ++I) { Life.Step(1./60., In); }
		for (int I = 0; I < 3600; ++I) { Check(Life.Step(1./60., In).Lean > .6, "close to the glass in a fight"); }
	}
	// With a hand at the keys they do not start to shift.
	FLife Still(3); FInput Keys; Keys.Busy = true;
	for (int I = 0; I < 6000; ++I) { Still.Step(1./60., Keys); }
	Check(Still.Settles == 0, "still while typing");
	return 0;
}
