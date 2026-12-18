#pragma once

#include <algorithm>
#include <cmath>

namespace SpaceStrideView
{
	struct FResponse
	{
		double Velocity = 0.;
		double FilteredSpeed = 0.;
		double Forward = 0.;
		double Dip = 0.;

		// Exact critical damping relative to a moving surface. Treat a
		// single curb as an impulse. On stairs follow the rising mean tread
		// line so a long climb never leaves the camera a step behind.
		double Follow(double Dt, double Old, double Rise, double Level, double Rate)
		{
			if (!(Dt>0. && Dt<.102 && std::abs(Rise)<95. && std::isfinite(Level) && std::isfinite(Rate)))
			{
				*this = {};
				return 0.;
			}
			constexpr double W = 19.;
			Rate = std::clamp(Rate,-355.,355.);
			Level = std::clamp(Level,-22.,12.);
			const double Initial = Old-Rise-Level+Rate*Dt;
			const double Relative = Velocity-Rate;
			const double B = Relative+W*Initial;
			const double Decay = std::exp(-W*Dt);
			Velocity = std::clamp(Rate+(Relative-W*B*Dt)*Decay,-430.,430.);
			return std::clamp(Level+(Initial+B*Dt)*Decay,-55.,55.);
		}

		// A short displacement on acceleration and release. No periodic
		// camera bob, rotation, or change to the movement controller.
		void Balance(double Dt, double Speed, bool Active)
		{
			if (!(Dt>0. && Dt<.102 && Speed>=0. && Speed<980.))
			{
				FilteredSpeed = Forward = Dip = 0.;
				return;
			}
			if (!Active) { FilteredSpeed = Speed; }
			const double Push = std::clamp((FilteredSpeed-Speed)*.0042,-1.16,1.62);
			FilteredSpeed += (Speed-FilteredSpeed)*(1.-std::exp(-9.5*Dt));
			const double Weight = 1.-std::exp(-17.*Dt);
			Forward += (Push-Forward)*Weight;
			Dip += (-std::abs(Push)*.61-Dip)*Weight;
		}
	};
}
