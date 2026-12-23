#pragma once

#include "SpaceBodyEase.h"
#include "SpaceBodyRest.h"

/**
 * Hands that hold on to something far off bring the body with them. At a table people leaned back in the seat with both arms held out straight
 * to their cup; whoever sits at one comes forward from the hips until the elbows are bent again, and goes back when the hands do. On their feet
 * only a little: there one takes a step. No engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	struct FReach
	{
		static constexpr double Bent[2] = {.87, .785}; // of its length: how far an arm is held out at ease, on their feet and at a table (an elbow at 120 and at 104 degrees)
		bool bFresh = true;
		double Lean = 0.; // rad, for the tests

		void Solve(FPose& P, const FInput& In)
		{
			const FPose Raw = P;
			const FV Hips = (Raw.B[Of(Thigh, 0)].T+Raw.B[Of(Thigh, 1)].T)*.5, Left = (Raw.B[Of(Thigh, 0)].T-Raw.B[Of(Thigh, 1)].T).Across({0., 0., 1.}).Unit({1., 0., 0.}), Front = FV{0., 0., 1.}.Cross(Left);
			const bool bNone = In.bDead || In.bOther || In.bAir || In.bOwnEyes || In.Armed > .5f || In.bWalking || In.Speed > 20.f;
			// (By the thighs: a high stool is a seat like a low one.)
			double Sits = 0.;
			for (int S = 0; S < 2; ++S) { Sits += .5*Ease(.45, .75, std::abs((Raw.B[Of(Calf, S)].T-Raw.B[Of(Thigh, S)].T).Unit().Dot(Front))); }
			// (Nor any further down than somebody sits over a plate: who is bent low already stays as they are.)
			const FV Trunk = Raw.B[Neck1].T-Hips; const double Down = std::atan2(Trunk.Dot(Front), Trunk.Z);
			const double Most = std::min(Mix(8., 32., Sits*(1.-In.Kneel))/57.29578, std::max(0., .56-Down));
			const double AtEase = Mix(Bent[0], Bent[1], Sits);
			double Wants = 0.;
			for (int S = 0; S < 2 && !bNone; ++S)
			{
				const FV U = Raw.B[Of(Upper, S)].T, H = Raw.B[Of(Hand, S)].T;
				const double On = AtWork(Raw, In, S)*Ease(8., 24., (H-U).Dot(Front));
				if (On < .02) { continue; }
				const double Whole = (Raw.B[Of(Lower, S)].T-U).Size()+(H-Raw.B[Of(Lower, S)].T).Size();
				const auto Far = [&](double A) { return (Hips+FQ::Of(Left*-(A*.85)).Turn(U-Hips)-H).Size()/Whole; };
				if (Far(0.) <= AtEase) { continue; }
				double Lo = 0., Hi = Most;
				if (Far(Most) < AtEase) { for (int I = 0; I < 14; ++I) { const double M = .5*(Lo+Hi); (Far(M) > AtEase ? Lo : Hi) = M; } }
				Wants = std::max(Wants, Hi*On);
			}
			if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { bFresh = false; Goes = {{Wants, 0., 0.}, {}}; }
			Goes.Go({Wants, 0., 0.}, .65, 1., In.Dt);
			Lean = std::max(0., Goes.At.X);
			if (Lean < .003) { return; }

			// Hinged at the hips, a little of it all the way up the back; the legs stay where they are and the eyes as they were.
			const auto Tip = [&](double Share) { return FQ::Of(Left*-(Lean*Share)); };
			TurnFrom(P, Pelvis, Tip(.45));
			const FV Off = Hips-(P.B[Of(Thigh, 0)].T+P.B[Of(Thigh, 1)].T)*.5;
			for (FX& B : P.B) { B.T += Off; }
			for (int S = 0; S < 2; ++S) { for (int I = Of(Thigh, S); I <= Of(Ball, S); ++I) { P.B[I] = Raw.B[I]; } }
			static const double Share[5] = {.18, .14, .11, .08, .04};
			for (int I = 0; I < 5; ++I) { TurnFrom(P, Spine1+I, Tip(Share[I])); }
			TurnFrom(P, Neck1, Tip(-.35)); TurnFrom(P, Neck2, Tip(-.30)); TurnFrom(P, Head, Tip(-.35));
			for (int S = 0; S < 2; ++S)
			{
				// (What is at the mouth goes with the head, what is in the lap or on the thigh stays there, and a hand at nothing hangs as it did.)
				const FX& H = Raw.B[Of(Hand, S)]; const double Face = NearFace(Raw, S), World = AtWork(Raw, In, S);
				const FV Hangs = P.B[Of(Upper, S)].T+(H.T-Raw.B[Of(Upper, S)].T), Lies = Ease(Hips.Z-6., Hips.Z+14., H.T.Z) > .99 ? P.B[Spine4].At(Raw.B[Spine4].Local(H.T)) : Mix(H.T, P.B[Spine4].At(Raw.B[Spine4].Local(H.T)), Ease(Hips.Z-6., Hips.Z+14., H.T.Z));
				FV To = Mix(Hangs, Lies, In.OnBody[S]);
				To = Mix(To, H.T, World); To = Mix(To, H.T+P.B[Head].T-Raw.B[Head].T, Face);
				ReachTo(P, S, {H.R, To});
			}
		}

	private:
		FSway Goes;
		static double NearFace(const FPose& P, int S) { return 1.-Ease(16., 36., (P.B[Of(Hand, S)].T-P.B[Head].T).Size()); }
		/** How much this hand is out at something in the world, and not at their own mouth or on their own body. */
		static double AtWork(const FPose& P, const FInput& In, int S) { return In.Hold[S]*(1.-In.OnBody[S])*(1.-NearFace(P, S)); }
	};
}
