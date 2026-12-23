#include "SpaceGait.h"

#include <cassert>
#include <cmath>
#include <cstdio>

using namespace SpaceGait;

// A boot that was held on its print, 9 cm ahead of where the clip has it, lifts and swings through. How much of its speed over the
// ground does it lose again once it has got going?
static double Lost(double Fps, double Speed, bool bLet)
{
	const double Dt = 1./Fps, Off = 9., Swing = .42*std::sqrt(130./Speed), Far = Speed*(Swing+.33);
	FToeRelease Release; double Was = 0., Left = 0., Peak = 0., Worst = 0., Back = 0.; bool bFirst = true;
	for (double T = -.2; T < Swing; T += Dt)
	{
		// The clip's toe: still, then away with a smooth start and end. Unloading takes two frames.
		const double U = std::clamp(T/Swing, 0., 1.), Clip = -Off+(Far+Off)*U*U*(3.-2.*U);
		const double Full = T < 0. ? 1. : std::max(0., 1.-T/.05);
		double Hold = Off*Full, X = 0., Y = 0.;
		if (bLet) { if (Release.Let(Dt, true, Full, Speed, 0., Hold, X, Y)) { Hold += std::max(Y-Hold, -.45*std::max(0., Clip+Hold-Was)); } }
		else { const double W = Release.Advance(Dt, true, Full > 0., 0., Hold); if (W > 0.) { Hold = W*Release.Y; } }
		const double At = Clip+Hold, V = bFirst ? 0. : (At-Was)/Dt;
		if (T > 0. && T < .5*Swing) { Peak = std::max(Peak, V); Worst = std::max(Worst, Peak-V); Back = std::max(Back, -V); }
		Was = At; Left = At-Clip; bFirst = false;
	}
	if (bLet) { assert(Back < 2.); assert(Left < 2.); }
	return Worst;
}

int main()
{
	for (double Fps : {20., 30., 60., 120.})
	{
		for (double Speed : {90., 125., 160., 320., 480.})
		{
			const double Old = Lost(Fps, Speed, false), New = Lost(Fps, Speed, true);
			assert(New <= Old+1.); assert(New < 30.);
			if (Speed == 125.) { std::printf("%3.0f Hz: loses %3.0f cm/s before, %3.0f now\n", Fps, Old, New); }
		}
	}
	std::puts("A boot leaves its print without hanging in the air");
}
