#pragma once

#include "SpaceBodyEase.h"
#include "SpaceBodyFeet.h"

// How somebody moves, for good. How they hold back, head and shoulders is SpaceBodyBearing.h; but all walkers play the same few captures, their
// elbows were bent alike to a degree or two, their arms hung out alike, everybody rocked and swung alike, and a street of them looked like one
// person many times over. Each has a lean at the walk, an elbow, a distance of the arms from the body, and a measure by which the swing of the
// arms, the turn of the chest and the sway of the hips are more or less than captured. None of it moves by itself: who stands still stands
// still. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	class FManner
	{
	public:
		bool bFresh = true;

		/** Everybody's own, from their number: -1 to 1 each. */
		void For(unsigned Who)
		{
			if (Who == Whose) { return; }
			Whose = Who;
			unsigned H = Who*2654435761u^0x5bd1e995u;
			for (double& V : Is) { H ^= H >> 15; H *= 2246822519u; H ^= H >> 13; H *= 3266489917u; H ^= H >> 16; V = (H>>16)/32767.5-1.; }
		}

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			if (In.bDead || In.bOther || In.bAir || In.bOwnEyes || Dt <= 0. || Dt > .3) { bFresh = true; return; }
			// (Weapons, seats and knees on the floor have a bearing of their own.)
			const double Free = (1.-Ease(0., .3, std::max({double(In.Seated), double(In.Kneel), double(In.Cover), double(In.Aim)})))*(In.Reload < 0.f ? 1. : 0.)*(1.-Ease(230., 380., In.Speed));
			const double WantGo = Free*Ease(35., 85., In.Speed)*(In.bWalking ? 1. : 0.);
			if (bFresh) { Stands = Free; Goes = WantGo; }
			const double Slow = 1.-std::exp(-Dt*3.);
			Stands += (Free-Stands)*Slow; Goes += (WantGo-Goes)*Slow;
			double Arm[2];
			for (int S = 0; S < 2; ++S)
			{
				const double Has = std::max({double(In.Hold[S]), double(In.OnBody[S]), In.Item[S] ? 1. : 0., std::min(1., 2.5*In.Link), double(In.Armed), .8*In.Act});
				if (bFresh) { Loose[S] = 1.-Has; }
				Loose[S] += (1.-Has-Loose[S])*Slow; Arm[S] = std::clamp(Loose[S], 0., 1.);
			}

			// What the walk does about its own middle, learnt over the last steps.
			const double Pitch[2] = {Hangs(P, 0), Hangs(P, 1)}, Twist = Turned(P.B[Pelvis].R, P.B[Spine5].R), Side = P.B[Pelvis].T.X;
			const double Learn = bFresh ? 1. : 1.-std::exp(-Dt*1.1);
			for (int S = 0; S < 2; ++S) { Mid[S] += (Pitch[S]-Mid[S])*Learn; }
			MidTwist += (Twist-MidTwist)*Learn; MidSide += (Side-MidSide)*Learn;
			// (Not yet known just after setting off: no more of it than has been seen.)
			Known = WantGo > .5 && !bFresh ? std::min(1., Known+Dt*.8) : std::max(0., Known-Dt*3.); bFresh = false;
			if (Stands < .004) { return; }

			const FQ Eyes = P.B[Head].R; const FX Feet[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
			const double Beat = Goes*Known;
			// The hips: how far they go over each foot.
			const double Sway = std::clamp((Side-MidSide)*(Is[0] > 0. ? .7 : .45)*Is[0]*Beat, -2.4, 2.4);
			if (std::abs(Sway) > .001) { for (FX& B : P.B) { B.T.X += Sway; } }
			// The trunk, from the hips. The head stays level.
			const FV Left{1., 0., 0.}, Up{0., 0., 1.};
			const double Lean = Rad*(.4+4.6*Is[1])*Mix(.45*Stands, 1., Goes), Wring = std::clamp((Twist-MidTwist)*.65*Is[3]*Beat, -.12, .12);
			static const double Low[3] = {.4, .35, .25};
			for (int I = 0; I < 3; ++I) { TurnFrom(P, Spine1+I, FQ::Of(Left*(-Lean*Low[I])+Up*(Wring*Low[I]))); }
			const FV Back = (Eyes*P.B[Head].R.Inv()).Unit().Vec();
			TurnFrom(P, Neck1, FQ::Of(Back*.25)); TurnFrom(P, Neck2, FQ::Of(Back*.33));
			TurnFrom(P, Head, (Eyes*P.B[Head].R.Inv()).Unit());
			// The arms: the swing, the elbow, how far they hang out. The left and the right are never quite alike.
			for (int S = 0; S < 2; ++S)
			{
				const double W = Arm[S]*Stands; if (W < .004) { continue; }
				const double Out = S ? -1. : 1., Odd = Is[5]*Out;
				const double Swing = std::clamp((Pitch[S]-Mid[S])*(.5*Is[2]+.16*Odd)*Beat, -.3, .3);
				const double Wide = Rad*(1.2+5.4*Is[4]+1.*Odd), Bend = Rad*(Mix(3., 5., Goes)+Mix(6., 14., Goes)*Is[6]+3.*Odd);
				// (A bent back takes the arms along: they hang down again, most of the way.)
				TurnFrom(P, Of(Upper, S), FQ::Of((Left*(Swing+.7*Lean)+FV{0., -Out*Wide, 0.})*W));
				const FV U = P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T, F = P.B[Of(Hand, S)].T-P.B[Of(Lower, S)].T;
				const FV Hinge = U.Unit().Cross(F.Unit()); const double Now = std::asin(std::min(1., Hinge.Size()));
				const FV Axis = Mix(Left.Across(U.Unit()).Unit(), Hinge.Unit(Left), Ease(.05, .2, Now)).Unit(Left);
				// (Never past straight, and what the arm hangs out more the hand gives half back.)
				TurnFrom(P, Of(Lower, S), FQ::Of(Axis*(std::max(Bend, .06-Now)*W)+FV{0., Out*Wide*.5*W, 0.}));
			}
			if (std::abs(Sway) > .001) { for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, Feet[S]); } } // (the feet stay where they were set)
		}

	private:
		static constexpr double Rad = 1./57.29578;
		/** How far ahead of the shoulder the arm is. */
		static double Hangs(const FPose& P, int S) { const FV U = P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T; return std::atan2(U.Y, std::max(4., -U.Z)); }
		/** How far one bone is turned round against another, about the upright. */
		static double Turned(const FQ& From, const FQ& To) { return (To*From.Inv()).Unit().Vec().Z; }

		unsigned Whose = 0; double Is[7] = {};
		double Mid[2] = {0., 0.}, MidTwist = 0., MidSide = 0., Known = 0., Stands = 0., Goes = 0., Loose[2] = {1., 1.};
	};
}
