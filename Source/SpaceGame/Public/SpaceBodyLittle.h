#pragma once

#include <algorithm>
#include <cmath>

// Whether a turn on the spot is worth a step. The feet stay where they are for a little of it and the hips give; every correction by five degrees began the take of a
// quarter turn, and whoever had just stopped lifted their feet four times more to come round by sixteen. (-PriorTurnSettles)
// Radians and seconds. No engine types.
namespace SpaceBody
{
	inline bool bTurnSettles = false; // (the game sets it: SpaceBodySteps.cpp)

	struct FLittle
	{
		static constexpr double Little = .35; // twenty degrees: what the hips give over feet that stand
		static constexpr double Stood = .5;   // of a stop, until the second foot is down
		static constexpr double Settles = .4; // from the last of the walk to the first of a turn, whether or not there was a stop of its own between them

		double Whole = 9.; // how far this turn goes in all; a lot, where nobody knows
		double Quiet = 0.;

		/** Left is what is still to go, below 0 where that is not known; Rate how fast they turn. */
		void Advance(double Dt, double Left, double Rate)
		{
			if (!bTurnSettles || !(Left >= 0.) || !std::isfinite(Left)) { *this = {}; return; }
			Quiet = std::abs(Rate) < .05 ? Quiet+Dt : 0.;
			// (A large one counts until the last foot has come after.)
			if (Quiet > (Whole < Little ? .25 : 1.) || Whole > 8.) { Whole = 0.; }
			Whole = std::max(Whole, std::min(Left, 3.2));
		}
		bool Small() const { return Whole < Little; }
		bool Known() const { return Whole < 8.; }
	};
}
