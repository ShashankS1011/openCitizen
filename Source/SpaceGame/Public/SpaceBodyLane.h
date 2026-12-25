#pragma once

#include <algorithm>
#include <cmath>

// Running among people. Somebody at a run began to go round a person half a second before them, and between two of them the two ways round cancelled out:
// straight through both. A runner looks a second ahead, reckons with where the others will be by then, and makes for the nearest gap that is free of
// everybody. No engine types (Tests/Characters/Lane.cpp).
namespace SpaceBody
{
	/** Somebody else, as the runner has them: so far ahead, so far to the side, how fast they go in the same two directions. Room: middle to middle, passing. */
	struct FInTheWay { double Ahead = 0., Side = 0., GoesAhead = 0., GoesSide = 0., Room = 60.; };

	struct FLane
	{
		static constexpr double Sees = 1.15; // seconds
		double Last = 0.;             // the way round they are on, cm to the side
		double Shut[2] = {0., 0.};    // for how long a side is known to be no way: a wall

		void Blocked(double Side) { Shut[Side > 0.] = 1.5; }

		/** How fast to the side, cm/s. */
		double Choose(const FInTheWay* All, int N, double Speed, double Dt)
		{
			for (double& S : Shut) { S = std::max(0., S-Dt); }
			double Soon = 1.e9;
			const auto When = [&](const FInTheWay& O) { const double Closing = Speed-O.GoesAhead; return Closing < 40. || O.Ahead < -15. ? 1.e9 : std::max(0., O.Ahead)/Closing; };
			const auto In = [&](const FInTheWay& O, double T, double Lane) { return O.Room-std::abs(O.Side+O.GoesSide*std::min(T, .8)-Lane); };
			for (int I = 0; I < N; ++I) { const double T = When(All[I]); if (T < Sees && In(All[I], T, 0.) > 0.) { Soon = std::min(Soon, T); } }
			if (Soon > Sees) { Last = 0.; return 0.; }
			double Best = 1.e9, Lane = 0.;
			for (int K = -14; K <= 14; ++K)
			{
				const double S = 12.*K;
				double Cost = std::abs(S)+(S*Last < 0. ? 30. : 0.)+(S != 0. && Shut[S > 0.] > 0. ? 400. : 0.);
				for (int I = 0; I < N; ++I)
				{
					const double T = When(All[I]);
					// (With a hand's breadth to spare: what just fits now is a brush by the time they are there.)
					if (T < Sees) { Cost += 9.*std::max(0., In(All[I], T, S)+3.)*(1.5-T); }
				}
				if (Cost < Best-1.e-9) { Best = Cost; Lane = S; }
			}
			Last = Lane;
			return std::clamp(Lane/std::max(.2, Soon-.08), -.62*Speed, .62*Speed);
		}
	};
}
