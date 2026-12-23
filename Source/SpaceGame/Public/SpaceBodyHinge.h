#pragma once

#include "SpaceBodyHold.h"
#include "SpaceBodyJoints.h"

/**
 * An elbow and a knee bend about one line only. Whoever sets a hand and an elbow says nothing about how the upper arm is rolled, and then the
 * forearm folds sideways out of it: 40 to 90 degrees in half of what our people do, against 8 in anything captured. So at the very last the
 * bone above is rolled about its own length until the bend lies on its hinge, and the bone below until it is not wrung against it; what is
 * left goes into the wrist, where a forearm turns. No joint moves by this, only how the bones are rolled.
 */
namespace SpaceBody
{
	struct FHinge
	{
		bool bFresh = true, bSameWay = true; // (bSameWay: -PriorWrung)
		/** Off the hinge, in the captured clips: the middle and how far round it. */
		static constexpr double Elbow = -.12, Knee = .14, Slack = .16;
		TEase<double> Roll[2][2], Unwrung[2][2];

		static double Off(const FPose& P, int J, int Side, double& Sure)
		{
			const FV A = JointTurn(P, J, Side).Turn({1., 0., 0.});
			// (Nearly straight there is no telling, and nothing to see.)
			Sure = Ease(.12, .34, std::hypot(A.Y, A.Z));
			return Sure > 0. ? std::atan2(A.Z, A.Y)-(J == JElbow ? Elbow : Knee) : 0.;
		}

		void Solve(FPose& P, const FInput& In)
		{
			if (In.bDead) { bFresh = true; return; }
			for (int Side = 0; Side < 2; ++Side) for (int L = 0; L < 2; ++L)
			{
				const int J = L ? JKnee : JElbow;
				double Sure, A = Off(P, J, Side, Sure);
				TEase<double>& R = Roll[Side][L];
				// (Bent the wrong way round altogether, the way it went before is the way back.)
				if (std::abs(A) > 2.6 && A*R.At < 0.) { A += A < 0. ? 6.28319 : -6.28319; }
				const double Most = L ? 1.15 : 2.2;
				double Want = A > Slack ? A-Slack : A < -Slack ? A+Slack : 0.;
				Want = std::clamp(Want, -Most, Most)*Sure;
				if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { R = {Want, 0.}; } else { R.Go(Want, 28., In.Dt); }
				FX& Up = P.B[Of(L ? Thigh : Upper, Side)]; FX& Low = P.B[Of(L ? Calf : Lower, Side)];
				const FV Along = Up.R.Turn({1., 0., 0.});
				if (std::abs(R.At) > 1.e-4) { Up.R = (FQ::Of(Along*R.At)*Up.R).Unit(); }
				// How the lower one is wrung against the upper: what is not its bend.
				const FQ Q = (Up.R.Inv()*Low.R).Unit();
				const FV To = Q.Turn({1., 0., 0.});
				FQ Rest = (FQ::Between({1., 0., 0.}, To).Inv()*Q).Unit(); if (Rest.W < 0.) { Rest = {-Rest.X, -Rest.Y, -Rest.Z, -Rest.W}; }
				double Wrung = 2.*std::atan2(Rest.X, Rest.W)*(To.X > -.9 ? 1. : 0.);
				const double Give = L ? .1 : .2; TEase<double>& B = Unwrung[Side][L];
				// (Nearly half a turn round is as near from either side: the way it went before, or the forearm goes all the way back through the sleeve.)
				if (bSameWay && !bFresh && std::abs(Wrung) > 2.2 && Wrung*B.At < 0. && std::abs(B.At) > .8) { Wrung += Wrung < 0. ? 6.28319 : -6.28319; }
				const double Back = Wrung > Give ? Wrung-Give : Wrung < -Give ? Wrung+Give : 0.;
				if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { B = {Back, 0.}; } else { B.Go(Back, 40., In.Dt); }
				if (std::abs(B.At) > 1.e-4) { Low.R = (Low.R*FQ::Of({-B.At, 0., 0.})).Unit(); }
			}
			bFresh = false;
		}
	};
}
