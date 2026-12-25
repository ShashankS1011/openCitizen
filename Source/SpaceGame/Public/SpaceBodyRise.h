#pragma once

#include "SpaceBodyFeet.h"

/** The captured stop from a sprint goes down by a third of a leg while the body skids on for metres. Ours stands after little over one, and over feet
 * that no longer go anywhere it looked like a squat: the hips go down by about half as much, the feet stay where the clip has them. */
namespace SpaceBody
{
	struct FRise
	{
		double Share = .5, Takes = .1; // of the way down that is spared; s until it has come in
		double Held = 0., Up = 0.;     // how far it is in; cm of the last frame

		void Solve(FPose& P, const FInput& In, const bool bStop)
		{
			Held = std::clamp(Held+(bStop && !In.bOther && !In.bAir && !In.bDead ? 1. : -1.)*In.Dt/Takes, 0., 1.);
			if (Held <= 0.) { Up = 0.; return; }
			double Tall = 0., Room = 1.e9;
			FX Feet[2];
			for (int S = 0; S < 2; ++S)
			{
				const FV H = P.B[Of(Thigh, S)].T, K = P.B[Of(Calf, S)].T, F = P.B[Of(Foot, S)].T;
				const double Leg = (K-H).Size()+(F-K).Size(), Aside = FV{F.X-H.X, F.Y-H.Y, 0.}.Size();
				Feet[S] = P.B[Of(Foot, S)];
				Tall += .5*(.97*Leg+8.+P.B[Pelvis].T.Z-H.Z);
				// (No higher than the legs can follow: out on a straight one in front, that low is right. A foot in the air comes along, the more the higher it is.)
				const double Most = .97*Leg; Room = std::min(Room, F.Z-H.Z+std::sqrt(std::max(0., Most*Most-Aside*Aside))+40.*Ease(18., 32., F.Z));
			}
			Up += std::clamp(Ease(Held)*std::clamp(std::min(Share*(Tall-P.B[Pelvis].T.Z), Room), 0., 30.)-Up, -100.*In.Dt, 130.*In.Dt);
			if (Up < .02) { return; }
			for (FX& B : P.B) { B.T.Z += Up; }
			for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, Feet[S]); }
		}
	};
}
