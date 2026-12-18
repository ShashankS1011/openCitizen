#pragma once

#include <algorithm>
#include <cmath>

// Support under a vertical capsule walking a measured comb of treads.
// At a nosing the curved foot starts to rise before its centre reaches
// the face. Test the comb independently of the route's linear projection.
namespace SpaceStairTreads
{
	struct FFlight
	{
		double Approach,FirstEdge,FirstTop,Run,Rise;
		int Count;

		double Support(double Centre,double Radius) const
		{
			double Level=Approach;
			for (int I=0; I<Count; ++I)
			{
				const double D=std::max(.0,FirstEdge+I*Run-Centre);
				if (D>Radius) { break; }
				const double Top=FirstTop+I*Rise;
				Level=std::max(Level,Top-Radius+std::sqrt(std::max(.0,Radius*Radius-D*D)));
			}
			return Level;
		}
	};

	// The two galleries in host-local metres and the library in site metres.
	inline constexpr FFlight ArcadeLower{.055,-4.2095,.2,6./22.,.2,22};
	inline constexpr FFlight ArcadeUpper{4.4,-3.3795,4.4+4.1/22.,6.74/22.,4.1/22.,22};
	inline constexpr FFlight Folio{13.73,908.7265,13.9005,.29,.2,20};
}
