#pragma once

#include "SpaceBodyRest.h"

// Down on one knee and up again. A free left hand goes to the raised knee, bears a little of the weight there, and only then goes to the
// floor on the inner side of the leg. (It used to hang outside the leg and was taken through the thigh to the work in a straight line.)
// No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FKneeHand
	{
	public:
		bool bFresh = true;
		double Share = 0.;

		/** Raw: the pose as it came in, which has the hand at its work the moment that begins. */
		void Solve(FPose& P, const FPose& Raw, const FInput& In)
		{
			if (bFresh || In.bDead || In.bOther || In.Dt <= 0.f || In.Dt > .3f) { Share = 0.; bFresh = false; return; }
			const FV Hip = P.B[Of(Thigh, 0)].T, Knee = P.B[Of(Calf, 0)].T, Shoulder = P.B[Of(Upper, 0)].T, Own = Raw.B[Of(Hand, 0)].T;
			// (Not with hands behind the head, nor for somebody who huddles on both feet.)
			const double Raised = Ease(5., 14., Knee.Z-P.B[Of(Calf, 1)].T.Z), Low = Ease(20., 34., Shoulder.Z-Own.Z);
			const bool bFree = In.Armed < .5f && !In.Item[0] && In.Hold[0] < .5f && In.OnBody[0] < .5f && In.Link < .1f && !In.bWalking;
			const double Wants = bFree ? Ease(.25, .7, In.Kneel)*Raised*Low : 0.;
			Share += std::clamp(Wants-Share, -In.Dt/.5, In.Dt/.45);
			if (Share < .001) { return; }
			const double W = Ease(Share);
			const FV Thigh = (Knee-Hip).Unit(), Top = FV{0., 0., 1.}.Across(Thigh).Unit();
			// The wrist behind the kneecap, the fingers over it and a little inward.
			FX Rest; Rest.T = Knee-Thigh*13.+Top*10.5;
			const FX& Is = P.B[Of(Hand, 0)];
			const FV Along = Is.R.Inv().Turn(P.B[Of(Middle1, 0)].T-Is.T).Unit(), Wide = Is.R.Inv().Turn(P.B[Of(Pinky1, 0)].T-P.B[Of(Index1, 0)].T).Across(Along).Unit();
			const FV Way = (Thigh-Top*.18+FV{-.22, 0., 0.}).Unit(), Side = Way.Cross(Top).Unit();
			const FQ First = FQ::Between(Along, Way); const FV Now = First.Turn(Wide), Due = (Side*(Side.X > 0. ? 1. : -1.)).Across(Way).Unit(); // (the little finger to the outside: the palm is down)
			Rest.R = (FQ::Of(Way*std::atan2(Way.Dot(Now.Cross(Due)), Now.Dot(Due)))*First).Unit();
			const double Direct = Ease(2.*Share)*(In.Hold[0] > .5f ? 1. : 0.);
			const FV From = Mix(Is.T, Own, Direct);
			ReachTo(P, 0, {Mix(Mix(Is.R, Raw.B[Of(Hand, 0)].R, Direct), Rest.R, W), Mix(From, Rest.T, W)});
		}
	};
}
