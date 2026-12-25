#pragma once

#include <algorithm>
#include <cmath>

// A step or two to a place beside them. Told a pace by how far it is, they were at 120 cm/s in the first instant and ran down from there: a lunge,
// with the arms flying. A quiet step gathers and lets go; 45 cm take a little over a second. No engine types (Tests/Characters/ShortStep.cpp).
namespace SpaceBody
{
	/** How far one goes sideways or backwards, cm. Keeps: out of the way of somebody and with their eyes on those they talk to. */
	inline double Aside(bool bKeeps) { return bKeeps ? 135. : 70.; }

	/** cm/s now: Far cm to go, Was the pace a moment ago, Most what they walk at, Faces how much they face the way (cosine). */
	inline double ShortStep(double Far, double Was, double Most, double Faces, double Dt, bool bKeeps = false)
	{
		constexpr double Gathers = 105., Slows = 105.;
		// (Close by they may step sideways or back; further, they come round to it first, on the spot where they stand.)
		const double T = std::clamp((Faces-(Was < 8. ? .6 : .25))/(Was < 8. ? .3 : .6), 0., 1.), Turned = T*T*(3.-2.*T), Free = std::clamp((Aside(bKeeps)-Far)/30., 0., 1.);
		const double Want = std::min({Most, std::sqrt(2.*Slows*std::max(Far-4., 0.))+12., Most*std::max(Turned, .45*Free)});
		return Want > Was ? std::min(Want, Was+Gathers*Dt) : std::max(Want, Was-260.*Dt);
	}

	/** The same for somebody who keeps the stand they are in and takes one step out and one to close up (SpaceBodyPlant.h, Ahead): half a metre in a second and a quarter, until the second foot is down.
	 * People captured while they stood about (CMU 14, 40, 62, 137) took 1.2 to 2.4 s for 25 to 55 cm and got no faster than 30 to 90 cm/s. */
	inline double StepOver(double Far, double Was, double Dt)
	{
		const double Want = std::min(56., std::sqrt(2.*125.*std::max(Far, 0.))+2.);
		return Want > Was ? std::min(Want, Was+140.*Dt) : Want;
	}

	/** Whether they look along the way still, or already where they will look from there. */
	inline bool LooksAhead(double Far, double Faces, bool bKeeps = false) { return bKeeps ? Far > (Faces > .85 ? 18. : 120.) : Far > (Faces > .5 ? 18. : 55.); }
}
