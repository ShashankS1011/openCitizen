#pragma once

#include <algorithm>
#include <cmath>

// Round a corner. A way is a row of points, and the direction to the next one leaps by the whole corner in one frame: the body, a tenth of a second behind,
// lost a third of its pace there or stood, turned and set off again. People begin to turn before the corner and go round it in an arc that touches both
// legs of the way, hardly slower. No engine types (Tests/Characters/Corner.cpp).
namespace SpaceBody
{
	struct FCorner
	{
		static constexpr double Least = .3, Most = 2.1; // radians: less is no corner, more is turning back

		/** The arc they walk, cm: a stride and a bit across at an easy walk. */
		static double Radius(double Speed) { return std::clamp(.36*Speed, 22., 60.); }

		/** How far before the point the arc begins, cm. Turn: of the corner; Next: how long the leg after it is. */
		static double Early(double Turn, double Speed, double Next)
		{
			const double A = std::abs(Turn);
			return A < Least || A > Most ? 0. : std::min({Radius(Speed)*std::tan(.5*A), 62., .5*Next});
		}

		/** How far they may come round in this step. Left: still to turn; Far: to the point they are making for. (A point beside them that this arc would go
		 * round for ever is reached by a tighter one.) */
		static double Step(double Left, double Far, double Speed, double Dt)
		{
			const double A = std::abs(Left), Tight = A > .02 ? 2.5*std::sin(std::min(A, 1.5707963))/std::max(Far, 4.) : 0.;
			const double May = Speed*Dt*std::max(1./Radius(Speed), Tight);
			return std::clamp(Left, -May, May);
		}

		/** The share of their pace they keep with this much of the corner before them (radians): slower into it, and out of it at full pace. */
		static double Pace(double Left) { const double T = std::min(1., std::abs(Left)/1.6); return 1.-.14*T*T*(3.-2.*T); }
	};
}
