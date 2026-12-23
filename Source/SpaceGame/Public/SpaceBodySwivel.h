#pragma once

#include "SpaceBodyFeet.h"
#include "SpaceBodyHold.h"

/**
 * A foot that is left standing while the body goes round turns on its ball before the leg is wrung. Up to 75 degrees from where the hips face
 * nothing changes, from there it comes ever more with them, and further than 95 it does not stay behind. Not on the run or in a brisk turn: there a
 * captured foot does stay behind like that for a moment. No engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	struct FSwivel
	{
		static constexpr double Free = 75./57.29578, Room = 20./57.29578;
		bool bFresh = true;
		TEase<double> By[2]; double Was[2] = {0., 0.};

		void Solve(FPose& P, const FInput& In)
		{
			if (In.bDead || In.bOther || In.bAir || In.Seated > .1f || In.Dt <= 0.f || In.Dt > .3f) { bFresh = true; return; }
			const FV Hip = P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T, Front = FV{-Hip.Y, Hip.X, 0.}.Unit({0., 1., 0.});
			for (int S = 0; S < 2; ++S)
			{
				const FV Toe = P.B[Of(Ball, S)].T-P.B[Of(Foot, S)].T, Flat{Toe.X, Toe.Y, 0.};
				double Is = std::atan2(Front.X*Flat.Y-Front.Y*Flat.X, Front.Dot(Flat)); // (to their left is more than nothing)
				if (!bFresh && std::abs(Is) > 2.3 && Is*Was[S] < 0.) { Is += Is < 0. ? 6.28319 : -6.28319; } // (straight behind them: the way it went)
				Was[S] = Is;
				const double Over = std::abs(Is)-Free, Sure = Ease(.35, .7, Flat.Size()/std::max(Toe.Size(), 1.e-6))*(1.-Ease(70., 150., In.Speed));
				const double Want = Over > 0. ? (Is > 0. ? -1. : 1.)*Sure*(Over-Room*(1.-std::exp(-Over/Room))) : 0.;
				if (bFresh) { By[S] = {Want, 0.}; } else { By[S].Go(Want, 26., In.Dt); }
				if (std::abs(By[S].At) < .003) { continue; }
				const FQ Q = FQ::Of(FV{0., 0., By[S].At}); const FX F = P.B[Of(Foot, S)]; const FV Pivot = P.B[Of(Ball, S)].T;
				FFeet::LayLeg(P, S, {(Q*F.R).Unit(), Pivot+Q.Turn(F.T-Pivot)});
			}
			bFresh = false;
		}
	};
}
