#pragma once

#include "SpaceBodyFeet.h"

// Down a flight of stairs the leg in front reaches for the tread: it is nearly straight and the toes point down, while the other knee
// lowers the body. The clip for a slope swings that foot through high and flat, and people came down with both knees bent, as if they
// were creeping. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FDescend
	{
	public:
		bool bFresh = true;

		/** Floor: how high it is under a place ahead of the body (cm, both in the body's own space). bStairs: what is under them now is a flight. */
		template <typename F> void Solve(FPose& P, const FInput& In, bool bStairs, F&& Floor)
		{
			const double Dt = In.Dt;
			if (bFresh || In.bDead || In.bOther || In.bAir || In.Seated > .02f || Dt <= 0. || Dt > .1) { *this = {}; bFresh = false; return; }
			const bool bDown = bStairs && In.Speed > 40.f && Floor(-30.)-Floor(28.) > 7.;
			Share += std::clamp((bDown ? 1. : 0.)-Share, -2.4*Dt, 7.*Dt);
			if (Share <= .001) { Off[0] = Off[1] = 0.; Tip[0] = Tip[1] = 0.; return; }
			for (int S = 0; S < 2; ++S)
			{
				const FX Is = P.B[Of(Foot, S)]; const FV Hip = P.B[Of(Thigh, S)].T, Ball0 = P.B[Of(Ball, S)].T;
				const double Leg = .965*((P.B[Of(Calf, S)].T-Hip).Size()+(Is.T-P.B[Of(Calf, S)].T).Size());
				const double X = Is.T.X-Hip.X, Y = Is.T.Y-Hip.Y, Ahead = Ease(-2., 16., Y);
				// (Heel and toe, and a little beyond them: it comes down past an edge, not through it.)
				const double Under = std::max({Floor(Is.T.Y-7.), Floor(Is.T.Y+4.), Floor(Ball0.Y+7.)});
				const double Free = std::min(Is.T.Z-Under-9.5, Ball0.Z-Under-2.6);
				const double Due = Hip.Z-std::sqrt(std::max(0., Leg*Leg-X*X-Y*Y));
				const double Wants = Share*Ahead*std::clamp(Is.T.Z-Due, 0., std::max(0., Free));
				Off[S] += std::clamp(Wants-Off[S], -190.*Dt, 125.*Dt);
				Off[S] = std::clamp(Off[S], 0., std::max(0., Free));
				const double Point = .5*Share*Ahead*Ease(2., 9., Free-Off[S]);
				Tip[S] += std::clamp(Point-Tip[S], -4.*Dt, 3.*Dt);
				if (Off[S] < .05 && Tip[S] < .005) { continue; }
				// (About the ankle, and no toe goes into the floor for it.)
				const FV Side = FV{1., 0., 0.};
				const double Low = std::max(0., Ball0.Z-Off[S]-Under-2.6), Reach = std::max(6., (Ball0-Is.T).Size());
				const double Turn = std::min(Tip[S], std::asin(std::min(.9, Low/Reach)));
				FFeet::LayLeg(P, S, {(FQ::Of(Side*-Turn)*Is.R).Unit(), Is.T-FV{0., 0., Off[S]}});
			}
		}

		double Share = 0., Off[2] = {0., 0.}, Tip[2] = {0., 0.};
	};
}
