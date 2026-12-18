#pragma once

#include <algorithm>
#include <cmath>

// Walking distances in centimetres. Positive side is the visitor's right.
// When two people meet directly head-on, both can pass on their own right.
namespace SpaceStreetPassing
{
	inline double Step(double Forward, double Side, double Rise, double Input, double Dt)
	{
		if (!(Input>.175 && Dt>0. && Forward>10. && Forward<158. && std::abs(Rise)<78. &&
			std::abs(Side)<94.)) { return 0.; }
		// A slight approach to speak shouldn't displace someone. Continue
		// yielding during an unambiguous attempt to walk through a crowd.
		if (Forward>90. && Input<.54) { return 0.; }
		const double Short=99.-std::abs(Side);
		const double Pace=std::min(153.,Short/std::max(.05,Dt));
		return Side>3. ? Pace : -Pace;
	}
}

