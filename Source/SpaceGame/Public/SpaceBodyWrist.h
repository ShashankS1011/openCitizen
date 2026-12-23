#pragma once

#include "SpaceBodyRig.h"

/**
 * How far a hand turns about its forearm while a magazine is changed: about 90 degrees either way. The elbow has come away from the belly by
 * then and the forearm has turned under the hand. This was done after the limit of how fast a joint turns, at a pace of its own, and the two
 * together threw the hand round by a quarter turn within a frame; now it comes before, and that limit has the last word.
 */
namespace SpaceBody
{
	struct FWrist
	{
		bool bFresh = true;
		double Turned = 0.; // (radians, counted on past half a turn: or a hand turned that far flips over to the stop on the other side)

		/** Rest: the hand on a straight forearm. Weight: 0 to 1, how much the stop counts. */
		void Solve(FPose& P, const int Side, const FQ& Rest, const double Weight)
		{
			constexpr double Pi = 3.14159265358979, Most = 94./57.29578, Soft = 20./57.29578;
			const int H = Of(Hand, Side), L = Of(Lower, Side);
			const FQ Local = (P.B[L].R.Inv()*P.B[H].R*Rest.Inv()).Unit();
			double Turn = 2.*std::atan2(Local.X, Local.W);
			while (Turn-(bFresh ? 0. : Turned) > Pi) { Turn -= 2.*Pi; }
			while (Turn-(bFresh ? 0. : Turned) < -Pi) { Turn += 2.*Pi; }
			if (std::abs(Turn) > 1.4*Pi) { Turn -= std::copysign(2.*Pi, Turn); } // (so far round that the other way is plainly the shorter)
			bFresh = false; Turned = Turn;
			const double Over = std::abs(Turn)-(Most-Soft);
			if (Over <= 0. || Weight <= 0.) { return; }
			const double By = (std::copysign(Most-Soft+Soft*(1.-std::exp(-Over/Soft)), Turn)-Turn)*std::min(Weight, 1.);
			const FX Held[1] = {P.B[H]};
			const FQ To = (P.B[L].R*Local*FQ{std::sin(.5*By), 0., 0., std::cos(.5*By)}*Rest).Unit();
			// (The fingers go with it.)
			for (int I = H; I < Of(Thigh, Side); ++I) { const FX In = Held[0].To(P.B[I]); P.B[I] = FX{To, Held[0].T}*In; }
		}
	};
}
