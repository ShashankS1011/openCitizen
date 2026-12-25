#pragma once

#include "SpaceBodyBlend.h"
#include "SpaceBodyRest.h"

// The net under everything that puts a body somewhere: whatever goes wrong before it, nobody is shown to leap. If the hips or a big limb are
// further from their course in one frame than a body gets, the old motion is carried on and the new one fades in over it (FBlend, body's dead
// blending) instead of the leap being seen. It hides a fault and does not cure it: each time is written down, with what was going on.
// No engine types: Tools/qa/body plays it on what a run recorded.
namespace SpaceBody
{
	class FNet
	{
	public:
		/** The hips off their course in one frame by so many cm; and when it is no leap but another place altogether. */
		static constexpr double Moved = 26., Placed = 170.;
		/** What no joint turns by in a thirtieth of a second, degrees; the hips as they lie in the world. (On their feet body's own limit, SpaceBodyPace.h,
		 * holds arms to 31 and running legs to 46. A hit, a kick or a stride stays below these, and is never touched.) */
		static double Most(const int I)
		{
			if (I == Pelvis) { return 45.; }
			if (I < SideL) { return 34.; }
			switch ((I-SideL)%PerSide) { case Collar: return 34.; case Upper: case Lower: return 50.; case Thigh: return 50.; case Calf: return 62.; default: return 1.e9; }
		}

		struct FTold { int Bone = -1; double Deg = 0., Cm = 0.; bool bPut = false; } Told; // (what leapt furthest, against how it was last shown)
		int Times = 0;

		FNet() { Whole.Alone = Whole.Still = Whole.HipSlack = 1.e9; Whole.Least = 1000; Whole.Length = .24; } // (it is told, and does not listen for itself)
		void Drop() { Whole.Drop(); bHas = bPasses = false; for (double& T : Joined) { T = -9.; } }
		/** Still on the way from one to the other. (Dropped now, the rest of the way would be a leap of its own.) */
		bool Blends() const { return Whole.Has() && Whole.Blends(); }

		/** Body: where the space of the pose lies in the world. False when nothing was done to it. */
		bool Solve(FPose& P, const FX& Body, const double Dt, const bool bLaid = false)
		{
			static const std::uint8_t All[Count] = {};
			if (Dt > .15) { Drop(); }
			// How far they went on their own feet, or on whatever carries them, is not theirs to blend: a runner would brake for it. Only what they could
			// not have gone is left over, and a second frame of the same is how fast they go now.
			// (On the ground, and as they go down or get up, only the hips themselves say where they are: the place they are reckoned from is moved about under them.)
			const FV Went = Body.T-At, Due = Step*(Dt/std::max(StepDt, 1.e-4));
			const bool bGround = bLaid || bWasLaid, bGone = bHas && !bOff && !bGround && (Went-Due).Size() > Moved;
			if (!bHas) { Travel = Body.T; }  else if (!bGround) { Travel += bGone ? Due : Went; }
			else if (bLaid && !bWasLaid) { HipStep = HipStep+Step*(StepDt2/std::max(StepDt, 1.e-4)); } // (who falls out of a run has that way on them)
			bWasLaid = bLaid;
			if (!bGone) { Step = bHas && !bGround ? Went : FV{}; StepDt = std::max(Dt, 1.e-4); }
			bOff = bGone; At = Body.T;
			// (Whose hips go on smoothly through the world has not leapt, whatever was done with the place they are reckoned from: put aside, and put back.)
			{
				const FV Seen = Body.At(P.B[Pelvis].T), Goes = Seen-WasSeen, Off = Seen-Travel-RawHip-HipStep*(Dt/StepDt2); const double Far = Moved*std::max(1., Dt*30.);
				if (bHas && Off.Size() > Far && (Goes-SeenStep*(Dt/StepDt2)).Size() < Far) { Travel += Off; }
				SeenStep = bHas ? Goes : FV{}; WasSeen = Seen;
			}
			const FX To = {Body.R, Body.T-Travel};
			FQ Q[Count]; for (int I = 0; I < Count; ++I) { Q[I] = I == Pelvis ? (To.R*P.B[I].R).Unit() : (P.B[Above(I)].R.Inv()*P.B[I].R).Unit(); }
			FV Hip = To.At(P.B[Pelvis].T);
			// (Put down somewhere else altogether is not a leap: a scene being set up, or somebody met again.)
			Told = {}; bBegan = false; Told.bPut = bHas && (Hip-WasHip).Size() > Placed;
			if (Told.bPut) { Whole.Drop(); bHas = false; bOff = true; }
			const bool bJoined = bHas && Whole.Has();
			bool bLeaps = false;
			if (bJoined && Dt > 0.)
			{
				const double Wide = std::max(1., Dt*30.);
				Told.Cm = (Hip-RawHip).Size(); bLeaps = (Hip-RawHip-HipStep*(Dt/StepDt2)).Size() > Moved*Wide;
				double Worst = 1.;
				for (int I = 0; I < Count; ++I) { if (Most(I) > 1.e8) { continue; } const double D = (Q[I]*Raw[I].Inv()).Unit().Vec().Size()*57.29578, By = D/(Most(I)*Wide); if (By > Worst || (I == Pelvis && By <= Worst)) { Worst = std::max(Worst, By); Told.Deg = D; Told.Bone = I; bLeaps |= By > 1.; } }
			}
			HipStep = bLeaps || !bJoined ? FV{} : Hip-RawHip; StepDt2 = std::max(Dt, 1.e-4);
			for (int I = 0; I < Count; ++I) { Raw[I] = Q[I]; } RawHip = Hip;
			// (Told, a join begins anew each time. With a fault that goes back and forth in every frame hardly anything new would ever be shown, and the body
			// stand still while its place moves on: after three within .3 s it is let through until there is peace, for the fault to be seen and cured.)
			Clock += Dt; bGaveUp = false;
			if (bLeaps)
			{
				Leapt = Clock;
				if (!bPasses && Clock-Joined[2] < .3) { bPasses = bGaveUp = true; }
				if (!bPasses) { Joined[2] = Joined[1]; Joined[1] = Joined[0]; Joined[0] = Clock; }
			}
			else if (bPasses && Clock-Leapt > .3) { bPasses = false; }
			if (bPasses) { Whole.Drop(); bLeaps = false; }
			Whole.Go(Q, All, Count, Hip, bLeaps, Dt);
			bBegan = bLeaps; Times += bLeaps;
			WasHip = Hip; bHas = true;
			if (!Whole.Blends() || !bJoined) { return false; }
			const FPose Own = P;
			P.B[Pelvis] = {(To.R.Inv()*Q[Pelvis]).Unit(), To.Local(Hip)};
			for (int I = 1; I < Count; ++I) { P.B[I] = P.B[Above(I)]*FX{Q[I], Own.B[Above(I)].To(Own.B[I]).T}; }
			return true;
		}
		/** Every joint on its own way over, the hand comes off the weapon and a boot goes into the floor. So while it blends the left hand goes with the weapon as
		 * it is meant to (On: how much it is meant to hold it), and a boot that stands is no lower than it is meant to be. Own: the pose without the net. */
		bool Holds(FPose& P, const FPose& Own, const double On, const double Dt)
		{
			if (!Blends()) { Held = On; Lift[0] = Lift[1] = 0.; return false; }
			// (Neither from one frame to the next: that would be the leap again.)
			const double Hand1 = 7.*Dt, Foot1 = 150.*Dt;
			Held += std::clamp(On-Held, -Hand1, Hand1);
			for (int S = 0; S < 2; ++S)
			{
				const FX& Is = P.B[Of(Foot, S)]; const double Due = std::min(Own.B[Of(Foot, S)].T.Z, 13.);
				Lift[S] += std::clamp((Own.B[Of(Foot, S)].T.Z < 16. ? std::max(0., Due-Is.T.Z) : 0.)-Lift[S], -Foot1, Foot1);
				if (Lift[S] > .1) { FFeet::LayLeg(P, S, {Is.R, Is.T+FV{0., 0., Lift[S]}}); }
			}
			if (Held > .01)
			{
				const FX& Is = P.B[Of(Hand, 0)]; const FX Due = P.B[Of(Hand, 1)]*Own.B[Of(Hand, 1)].To(Own.B[Of(Hand, 0)]);
				ReachTo(P, 0, {Mix(Is.R, Due.R, Held), Mix(Is.T, Due.T, Held)});
			}
			return true;
		}
		bool Began() const { return bBegan; }
		/** It has just let go: one leap after the other. */
		bool GaveUp() const { return bGaveUp; }

	private:
		FBlend Whole;
		FQ Raw[Count]; FV RawHip, WasHip, HipStep, At, Travel, Step, WasSeen, SeenStep; double StepDt = 1., StepDt2 = 1.;
		double Held = 0., Lift[2] = {0., 0.};
		bool bHas = false, bBegan = false, bOff = false, bWasLaid = false, bPasses = false, bGaveUp = false;
		double Clock = 0., Leapt = -9., Joined[3] = {-9., -9., -9.}; // (bOff: the frame before was such a leap)
	};
}
