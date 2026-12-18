#pragma once
#include <algorithm>
#include <cmath>

// Route to the location sent on the call. Never chase the player through
// town. It is fine to intercept each other in the street on the way.
namespace SpaceVisit
{
enum class ECue { Walk, Here, Wait, Leave };

struct FVisit
{
	double Age = 0.;
	double Rest = 0.;
	double Speed = 0.;
	bool bHere = false;

	ECue Step(double Dt, double Gap, double Remaining, bool bSight)
	{
		if (Dt <= 0.) { return bHere ? ECue::Wait : ECue::Walk; }
		Age += Dt;
		const bool bMet = bSight && Gap < 174.;
		const double Aim = bMet ? 0. : Remaining;
		const double Desired = bHere || Aim <= 29. ? 0. : std::min(166., std::sqrt(516.*(Aim - 26.)));
		Speed += std::clamp(Desired - Speed, -420.*Dt, 216.*Dt);
		if (bHere) { Rest += Dt; }
		if (Gap > 6600. || Age > 116. || Rest >= 39.) { Speed = 0.; return ECue::Leave; }
		if (bHere) { return ECue::Wait; }
		if (Speed <= 1. && Aim <= 29.)
		{
			bHere = true;
			return ECue::Here;
		}
		return ECue::Walk;
	}
};
}

