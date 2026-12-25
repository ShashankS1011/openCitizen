#pragma once

#include "SpaceBodyRig.h"

// A knee bends to one side only. Captured walkers put the heel down on a leg that their marker skeleton had bent the wrong way by up to 19 degrees, for a frame or
// three; everything that then moves the foot keeps "the way the knee bends", and made a bird's leg of it. Such a knee is mirrored to the front of the line from hip
// to ankle, and those two stay. (Mirrored, not laid to a bend of our choosing: that was a step of its own as the leg went through straight, which the join took for
// another motion and drew both feet along for it.) (-PriorKneeAhead)
namespace SpaceBody
{
	struct FAhead
	{
		/** Of people on their feet only: who kneels, sits, lies or fights keeps their knees. */
		static bool For(const FInput& In) { return In.Seated < .02f && In.Kneel < .02f && In.Aim < .02f && !In.bOther && !In.bDead; }

		/** How far a knee is behind the line from hip to ankle, cm; below 0: ahead of it, as it should be. */
		static double Behind(const FPose& P, int Side) { return -(P.B[Of(Calf, Side)].T-P.B[Of(Thigh, Side)].T).Dot(Front(P, Side)); }

		/** How many knees had to come round. */
		static int Solve(FPose& P)
		{
			int Turned = 0;
			for (int S = 0; S < 2; ++S)
			{
				const double Back = Behind(P, S);
				if (Back <= 0.) { continue; }
				++Turned;
				const FV H = P.B[Of(Thigh, S)].T, K = P.B[Of(Calf, S)].T, F = P.B[Of(Foot, S)].T, Knee = K+Front(P, S)*(2.*Back);
				P.B[Of(Thigh, S)].R = (FQ::Between(K-H, Knee-H)*P.B[Of(Thigh, S)].R).Unit();
				P.B[Of(Calf, S)] = {(FQ::Between(F-K, F-Knee)*P.B[Of(Calf, S)].R).Unit(), Knee};
			}
			return Turned;
		}

	private:
		/** Square to the line from hip to ankle, to where the thigh itself has its front: by foot and hips a sound knee only turned a little against them
		 * counted as behind. (Measured on recorded walkers: left +Y, right -Y.) */
		static FV Front(const FPose& P, int Side)
		{
			const FV Dir = (P.B[Of(Foot, Side)].T-P.B[Of(Thigh, Side)].T).Unit({0.,0.,-1.});
			return P.B[Of(Thigh, Side)].R.Turn({0., Side ? -1. : 1., 0.}).Across(Dir).Unit({0.,1.,0.});
		}
	};
}
