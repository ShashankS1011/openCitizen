#pragma once

#include "SpaceSaffronClock.h"
#include <algorithm>

// Layout in site metres from city_gen_v2/saffron/plan.py. The continuous
// centreline is used for camera rails and for identifying the stair bay.
// Foot placement and collisions always use the physical mesh.
namespace SpaceSaffron
{
	inline constexpr double BottomY=726.88, LandingY=734.725, UpperY=742.374, StripX=-360.2;
	inline constexpr double Approach=728.087, Going=.331, Rest=1.36;
	inline constexpr double Second=Approach+18.*Going+Rest;
	inline constexpr double Third=Second+19.*Going+Rest;
	inline constexpr double UpperEnd=Third+18.*Going;
	inline constexpr double Descent=769.31, Base=Descent+17.*.342;

	constexpr double Elevation(double Y)
	{
		const double Up=std::clamp((Y-Approach)/Going,0.,18.)+std::clamp((Y-Second)/Going,0.,19.)
			+std::clamp((Y-Third)/Going,0.,18.);
		const double Down=std::clamp((Y-Descent)/(Base-Descent),0.,1.);
		return 17.64+.16*Up-2.8*Down;
	}

	constexpr bool OnFlight(FFoot Point)
	{
		if (Point.X<Landing-1.95 || Point.X>Landing+1.95) { return false; }
		if (Point.Y<Approach-.60 || (Point.Y>UpperEnd+.60 && Point.Y<Descent-.60)
			|| Point.Y>Base+.60) { return false; }
		// A full riser plus the height of a nosing. The street under
		// the elevated deck must retain its regular pavement checks.
		const double Delta=Point.Z-Elevation(Point.Y);
		return Delta>=-.24 && Delta<=.24;
	}
}
