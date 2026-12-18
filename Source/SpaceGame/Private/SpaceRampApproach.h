#pragma once

#include <algorithm>
#include <cmath>

namespace SpaceRampApproach
{
	// Metres, relative to the toe of the deployed Wyvern ramp. The toe
	// moves with the suspension. Y is starboard. Keep a 34 cm capsule and
	// a little space for the foot turning across the side of the ramp.
	constexpr double HalfLane = 1.58;
	constexpr double ClearSide = 2.25;
	constexpr double Behind = -1.12;
	struct FPoint { double X, Y; };

	inline bool Crosses(FPoint A,FPoint B)
	{
		double Near = 0., Far = 1.;
		const auto Clip = [&](double From,double To,double Low,double High)
		{
			if (std::abs(To-From)<1.e-7) { return From>=Low && From<=High; }
			double Enter = (Low-From)/(To-From), Exit=(High-From)/(To-From);
			if (Enter>Exit) { std::swap(Enter,Exit); }
			Near = std::max(Near,Enter);
			Far = std::min(Far,Exit);
			return Near<=Far;
		};
		return Clip(A.X,B.X,-.47,4.78) && Clip(A.Y,B.Y,-HalfLane,HalfLane);
	}
}
