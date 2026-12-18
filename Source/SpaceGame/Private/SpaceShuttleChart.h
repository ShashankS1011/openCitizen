#pragma once

#include "SpaceShuttleRun.h"

namespace Starling
{
	// Metres in the moving cabin. These are the brass gimbals clear of
	// the window centre, 10 cm inside the base of the front windscreen.
	constexpr V Dial(int Side) { return {.594*Side,10.271,1.062}; }

	inline bool Reading(const Service& Ride,V Eye,V Aim)
	{
		if (!Ride.Travelling() || Eye.Z<.90 || Eye.Z>1.66) { return false; }
		for (int Side : {-1,1})
		{
			const V To=Dial(Side)-Eye;
			if (To.Length()<1.52 && To.Unit().Dot(Aim.Unit())>.974) { return true; }
		}
		return false;
	}

	inline int ArrivalMinutes(const Service& Ride,double Clock,double SecondsPerDay)
	{
		if (!std::isfinite(Clock) || SecondsPerDay<=0.) { return 0; }
		const double Value=8.*60.+(Clock+Ride.Seconds())*1440./SecondsPerDay;
		return int(std::floor(std::fmod(std::max(Value,0.),1440.)));
	}

	inline double Stick(double Axis)
	{
		if (!std::isfinite(Axis)) { return 0.; }
		const double Trim=std::clamp((std::abs(Axis)-.163)/.837,0.,1.);
		return std::copysign((.31+.69*Trim)*Trim,Axis);
	}
}
